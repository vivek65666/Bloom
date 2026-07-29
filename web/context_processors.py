"""Template context processors shared by every page of the storefront."""

from django.db.models import Sum

from .models import Category, CartItem


def storefront(request):
    """Expose the category menu and the cart badge count to all templates."""
    cart_count = 0
    if request.user.is_authenticated:
        cart_count = (
            CartItem.objects.filter(user=request.user).aggregate(total=Sum("quantity"))["total"] or 0
        )
    return {
        "nav_categories": Category.objects.all(),
        "cart_count": cart_count,
    }
