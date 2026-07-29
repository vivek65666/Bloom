"""
Populate the store with demo categories, products and accounts.

    python manage.py seed_demo_data

The command is idempotent: rows are matched on their natural key so it can be
run repeatedly (for example after `migrate`) without creating duplicates.
"""

from decimal import Decimal

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand

from web.models import Category, Product

CATEGORIES = {
    "Bouquets": "Hand-tied arrangements ready to gift.",
    "Roses": "Classic long-stem roses in every shade.",
    "Seasonal": "Whatever is at its best this month.",
    "Plants": "Long-lasting greenery for the home.",
}

# (name, category, price, stock, featured, image slug, description)
PRODUCTS = [
    ("Rose Romance", "Roses", "48.00", 25, True, "rose-romance",
     "Twelve deep-red long-stem roses with eucalyptus, wrapped in kraft paper."),
    ("Sunlit Tulips", "Seasonal", "32.50", 40, True, "sunlit-tulips",
     "A bright bunch of twenty seasonal tulips - the fastest way to a sunny room."),
    ("Lavender Dream", "Bouquets", "39.00", 18, True, "lavender-dream",
     "Lavender, lisianthus and soft grasses in a calming purple palette."),
    ("Coral Peonies", "Seasonal", "62.00", 12, True, "coral-peonies",
     "Seven coral peonies at peak season, delivered in bud so they open at home."),
    ("White Lily Grace", "Bouquets", "44.00", 20, False, "white-lily-grace",
     "Oriental lilies and white freesia - understated and highly scented."),
    ("Eucalyptus Mint", "Plants", "28.00", 30, False, "eucalyptus-mint",
     "A fresh foliage bundle of eucalyptus and mint that dries beautifully."),
    ("Sunflower Burst", "Seasonal", "35.00", 22, True, "sunflower-burst",
     "Five tall sunflowers with solidago and grasses in a rustic wrap."),
    ("Orchid Elegance", "Plants", "58.00", 10, False, "orchid-elegance",
     "A double-stem phalaenopsis orchid in a ceramic pot - flowers for months."),
    ("Wildflower Basket", "Bouquets", "52.00", 15, True, "wildflower-basket",
     "A loose, meadow-style basket arrangement in soft pinks and creams."),
    ("Succulent Trio", "Plants", "26.00", 35, False, "succulent-trio",
     "Three easy-care succulents in matte stoneware pots."),
    ("Birthday Brights", "Bouquets", "41.00", 28, True, "birthday-brights",
     "Gerberas, roses and chrysanthemums in a cheerful mix of hot colours."),
    ("Everyday Posy", "Bouquets", "22.00", 50, False, "everyday-posy",
     "A small seasonal posy - the just-because bunch for the kitchen table."),
]


class Command(BaseCommand):
    help = "Create demo categories, products, a customer and an admin account."

    def add_arguments(self, parser):
        parser.add_argument(
            "--admin-password",
            default="bloomadmin123",
            help="Password for the demo `admin` superuser.",
        )
        parser.add_argument(
            "--customer-password",
            default="bloomdemo123",
            help="Password for the demo `demo` customer.",
        )

    def handle(self, *args, **options):
        categories = {}
        for name, description in CATEGORIES.items():
            category, _ = Category.objects.update_or_create(
                ca_name=name, defaults={"ca_description": description}
            )
            categories[name] = category

        for name, category_name, price, stock, featured, slug, description in PRODUCTS:
            Product.objects.update_or_create(
                ap_name=name,
                defaults={
                    "category": categories[category_name],
                    "ap_price": Decimal(price),
                    "ap_stock": stock,
                    "ap_is_featured": featured,
                    "ap_description": description,
                    # Files are produced by tools/generate_assets.py and live
                    # under MEDIA_ROOT/products/.
                    "ap_image": f"products/{slug}.png",
                    "ap_is_active": True,
                },
            )

        admin, created = User.objects.get_or_create(
            username="admin",
            defaults={"email": "admin@bloom.example", "is_staff": True, "is_superuser": True},
        )
        if created:
            admin.set_password(options["admin_password"])
            admin.save()

        customer, created = User.objects.get_or_create(
            username="demo",
            defaults={"email": "demo@bloom.example", "first_name": "Demo", "last_name": "Customer"},
        )
        if created:
            customer.set_password(options["customer_password"])
            customer.save()
            customer.profile.phone = "+1 555 0142"
            customer.profile.address = "18 Orchard Lane, Springfield"
            customer.profile.city = "Springfield"
            customer.profile.postal_code = "49007"
            customer.profile.save()

        self.stdout.write(
            self.style.SUCCESS(
                f"Seeded {len(categories)} categories, {len(PRODUCTS)} products, "
                "users: admin / demo"
            )
        )
