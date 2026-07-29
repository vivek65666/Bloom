"""
Views for the BLOOM flower store.

The module is split into three sections:

* page views      - render full HTML templates
* cart / checkout - session-authenticated POST handlers
* AJAX endpoints  - return `JsonResponse` payloads consumed by jQuery
"""

from decimal import Decimal, InvalidOperation

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import Q, Sum
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_http_methods, require_POST

from .forms import CheckoutForm, LoginForm, ProfileForm, RegisterForm
from .models import CartItem, Category, Order, OrderItem, Product

# Marketing copy for the three "why shop with us" tiles on the home page.
SERVICE_HIGHLIGHTS = [
    {
        "icon": "truck",
        "title": "Free Delivery",
        "text": "Same-day delivery on every order above $50 within the city.",
    },
    {
        "icon": "leaf",
        "title": "Always Fresh",
        "text": "Cut this morning, arranged by hand, delivered within hours.",
    },
    {
        "icon": "headset",
        "title": "Florist Support",
        "text": "Talk to a real florist seven days a week for custom bouquets.",
    },
]


def _product_payload(product, request):
    """Serialise a `Product` for the JSON endpoints."""
    return {
        "id": product.ap_id,
        "name": product.ap_name,
        "price": f"{product.ap_price:.2f}",
        "image": request.build_absolute_uri(product.image_url),
        "description": product.ap_description,
        "category_id": product.category_id,
        "category": product.category.ca_name,
        "in_stock": product.in_stock,
        "url": product.get_absolute_url(),
    }


def _cart_queryset(user):
    return CartItem.objects.filter(user=user).select_related("product", "product__category")


def _cart_total(items):
    return sum((item.subtotal for item in items), Decimal("0.00"))


# --------------------------------------------------------------------------- #
# Page views                                                                  #
# --------------------------------------------------------------------------- #


def index(request):
    """Home page: hero banners, services, gallery, product grid, categories."""
    products = Product.objects.filter(ap_is_active=True).select_related("category")
    context = {
        "banners": [
            {
                "title": "Say it with flowers",
                "subtitle": "Hand-tied bouquets delivered fresh to your door.",
                "cta": "Shop the collection",
                "image": "images/hero-1.svg",
            },
            {
                "title": "Seasonal favourites",
                "subtitle": "Tulips, peonies and ranunculus picked at their peak.",
                "cta": "Browse seasonal",
                "image": "images/hero-2.svg",
            },
        ],
        "services": SERVICE_HIGHLIGHTS,
        # The grid is also refreshable over AJAX; this keeps the first paint
        # useful (and the page usable without JavaScript).
        "featured_products": products.filter(ap_is_featured=True)[:8] or products[:8],
        "gallery": [f"images/gallery-{i}.svg" for i in range(1, 7)],
        "categories": Category.objects.all(),
    }
    return render(request, "web/index.html", context)


def shop(request):
    """Product listing with category / search / price-sort filters."""
    products = Product.objects.filter(ap_is_active=True).select_related("category")

    category_id = request.GET.get("category") or ""
    if category_id.isdigit():
        products = products.filter(category_id=int(category_id))

    query = (request.GET.get("q") or "").strip()
    if query:
        products = products.filter(Q(ap_name__icontains=query) | Q(ap_description__icontains=query))

    sort = request.GET.get("sort") or ""
    if sort == "price_asc":
        products = products.order_by("ap_price")
    elif sort == "price_desc":
        products = products.order_by("-ap_price")
    elif sort == "name":
        products = products.order_by("ap_name")

    context = {
        "products": products,
        "categories": Category.objects.all(),
        "selected_category": category_id,
        "query": query,
        "sort": sort,
    }
    return render(request, "web/shop.html", context)


def product_single(request, product_id=None):
    """Detail page; the id may arrive as `/product-single/<id>/` or `?id=<id>`."""
    if product_id is None:
        raw_id = request.GET.get("id", "")
        if not raw_id.isdigit():
            messages.error(request, "No product was selected.")
            return redirect("web:shop")
        product_id = int(raw_id)

    product = get_object_or_404(
        Product.objects.select_related("category"), ap_id=product_id, ap_is_active=True
    )
    related = (
        Product.objects.filter(category=product.category, ap_is_active=True)
        .exclude(ap_id=product.ap_id)[:4]
    )
    return render(request, "web/product_single.html", {"product": product, "related": related})


@login_required
def cart(request):
    """Cart page with line items, totals and the checkout form."""
    items = _cart_queryset(request.user)
    total = _cart_total(items)
    context = {
        "items": items,
        "total": total,
        # Free above $50, otherwise a flat fee (mirrors SERVICE_HIGHLIGHTS).
        "shipping": Decimal("0.00") if total >= Decimal("50.00") or not items else Decimal("6.50"),
        "checkout_form": CheckoutForm(
            initial={"shipping_address": request.user.profile.address}
        ),
    }
    context["grand_total"] = total + context["shipping"]
    return render(request, "web/cart.html", context)


@require_http_methods(["GET", "POST"])
def web_login(request):
    """Customer login (and sign-up) page."""
    if request.user.is_authenticated:
        return redirect("web:index")

    login_form = LoginForm(request.POST or None)
    register_form = RegisterForm()

    if request.method == "POST":
        action = request.POST.get("action", "login")
        if action == "register":
            login_form = LoginForm()
            register_form = RegisterForm(request.POST)
            if register_form.is_valid():
                user = register_form.save()
                login(request, user)
                messages.success(request, f"Welcome to BLOOM, {user.username}!")
                return redirect("web:index")
        elif login_form.is_valid():
            user = authenticate(
                request,
                username=login_form.cleaned_data["username"],
                password=login_form.cleaned_data["password"],
            )
            if user is None:
                messages.error(request, "Invalid username or password.")
            else:
                login(request, user)
                messages.success(request, f"Signed in as {user.username}.")
                return redirect(request.GET.get("next") or reverse("web:index"))

    return render(
        request,
        "web/login.html",
        {"login_form": login_form, "register_form": register_form},
    )


@require_http_methods(["GET", "POST"])
def admin_login(request):
    """Staff-only login that hands off to the Django admin."""
    form = LoginForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = authenticate(
            request,
            username=form.cleaned_data["username"],
            password=form.cleaned_data["password"],
        )
        if user is None:
            messages.error(request, "Invalid administrator credentials.")
        elif not user.is_staff:
            messages.error(request, "This account does not have administrator access.")
        else:
            login(request, user)
            return redirect("/admin/")
    return render(request, "web/admin_login.html", {"form": form})


def user_logout(request):
    """Log the current user out and return to the home page."""
    logout(request)
    messages.info(request, "You have been signed out.")
    return redirect("web:index")


@login_required
@require_http_methods(["GET", "POST"])
def web_profile(request):
    """Profile details plus the signed-in user's order history."""
    profile = request.user.profile
    form = ProfileForm(request.POST or None, instance=profile)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Profile updated.")
        return redirect("web:web_profile")

    orders = (
        Order.objects.filter(user=request.user)
        .prefetch_related("items")
        .order_by("-order_date")
    )
    return render(request, "web/profile.html", {"form": form, "orders": orders})


# --------------------------------------------------------------------------- #
# Cart & checkout actions                                                     #
# --------------------------------------------------------------------------- #


@login_required
@require_POST
def add_to_cart(request):
    """Add a product to the cart; answers JSON when called over AJAX."""
    product = get_object_or_404(Product, ap_id=request.POST.get("product_id", 0), ap_is_active=True)
    try:
        quantity = max(1, int(request.POST.get("quantity", 1)))
    except (TypeError, ValueError):
        quantity = 1

    item, created = CartItem.objects.get_or_create(
        user=request.user, product=product, defaults={"quantity": quantity}
    )
    if not created:
        item.quantity += quantity
        item.save(update_fields=["quantity"])

    if request.headers.get("x-requested-with") == "XMLHttpRequest":
        count = CartItem.objects.filter(user=request.user).aggregate(t=Sum("quantity"))["t"] or 0
        return JsonResponse(
            {
                "status": "success",
                "message": f"{product.ap_name} added to your cart.",
                "cart_count": count,
            }
        )

    messages.success(request, f"{product.ap_name} added to your cart.")
    return redirect(request.POST.get("next") or "web:cart")


@login_required
@require_POST
def update_cart(request):
    """Set a new quantity for a cart line (quantity 0 removes the line)."""
    item = get_object_or_404(CartItem, pk=request.POST.get("item_id", 0), user=request.user)
    try:
        quantity = int(request.POST.get("quantity", 1))
    except (TypeError, ValueError):
        quantity = item.quantity

    if quantity <= 0:
        item.delete()
    else:
        item.quantity = quantity
        item.save(update_fields=["quantity"])
    return redirect("web:cart")


@login_required
@require_POST
def remove_from_cart(request):
    """Delete a single line from the cart."""
    CartItem.objects.filter(pk=request.POST.get("item_id", 0), user=request.user).delete()
    return redirect("web:cart")


@login_required
@require_POST
def checkout(request):
    """Turn the cart into an `Order` with immutable `OrderItem` snapshots."""
    items = list(_cart_queryset(request.user))
    if not items:
        messages.error(request, "Your cart is empty.")
        return redirect("web:cart")

    form = CheckoutForm(request.POST)
    if not form.is_valid():
        messages.error(request, "Please provide a shipping address.")
        return redirect("web:cart")

    with transaction.atomic():
        order = Order.objects.create(
            user=request.user,
            shipping_address=form.cleaned_data["shipping_address"],
            payment_status=Order.PAYMENT_PENDING,
        )
        OrderItem.objects.bulk_create(
            [
                OrderItem(
                    order=order,
                    product=item.product,
                    product_name=item.product.ap_name,
                    unit_price=item.product.ap_price,
                    quantity=item.quantity,
                )
                for item in items
            ]
        )
        order.recalculate_total()
        CartItem.objects.filter(user=request.user).delete()

    messages.success(request, f"Order #{order.pk} placed. Thank you for shopping with BLOOM!")
    return redirect("web:web_profile")


# --------------------------------------------------------------------------- #
# AJAX / JSON endpoints                                                       #
# --------------------------------------------------------------------------- #


@require_http_methods(["GET", "POST"])
def get_product_details(request):
    """
    Return the product catalogue as JSON.

    Accepted filters (GET query string or POST body):
      `id`        - a single product
      `category`  - restrict to one category id
      `q`         - free-text search on name/description
      `min_price` / `max_price`
      `limit`     - cap the number of rows (default 24, max 100)
    """
    data = request.POST if request.method == "POST" else request.GET
    products = Product.objects.filter(ap_is_active=True).select_related("category")

    product_id = (data.get("id") or "").strip()
    if product_id.isdigit():
        products = products.filter(ap_id=int(product_id))

    category_id = (data.get("category") or "").strip()
    if category_id.isdigit():
        products = products.filter(category_id=int(category_id))

    query = (data.get("q") or "").strip()
    if query:
        products = products.filter(Q(ap_name__icontains=query) | Q(ap_description__icontains=query))

    for key, lookup in (("min_price", "ap_price__gte"), ("max_price", "ap_price__lte")):
        raw = (data.get(key) or "").strip()
        if raw:
            try:
                products = products.filter(**{lookup: Decimal(raw)})
            except InvalidOperation:
                return JsonResponse(
                    {"status": "error", "message": f"`{key}` must be a number."}, status=400
                )

    try:
        limit = min(max(int(data.get("limit", 24)), 1), 100)
    except (TypeError, ValueError):
        limit = 24

    rows = [_product_payload(p, request) for p in products[:limit]]
    return JsonResponse({"status": "success", "count": len(rows), "products": rows})


@require_http_methods(["GET", "POST"])
def web_get_categories(request):
    """Return every category as JSON for the navbar / filter dropdowns."""
    rows = [
        {
            "id": category.ca_id,
            "name": category.ca_name,
            "description": category.ca_description,
            "product_count": category.product_count,
        }
        for category in Category.objects.all()
    ]
    return JsonResponse({"status": "success", "count": len(rows), "categories": rows})
