"""Database models for the BLOOM flower store."""

from decimal import Decimal

from django.contrib.auth.models import User
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models.signals import post_save
from django.dispatch import receiver
from django.urls import reverse


class Category(models.Model):
    """A product family such as "Bouquets", "Roses" or "Indoor Plants"."""

    ca_id = models.AutoField(primary_key=True)
    ca_name = models.CharField(max_length=120, unique=True)
    ca_description = models.TextField(blank=True)
    ca_created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "web_category"
        ordering = ["ca_name"]
        verbose_name_plural = "categories"

    def __str__(self):
        return self.ca_name

    @property
    def product_count(self):
        """Number of products currently published in this category."""
        return self.products.filter(ap_is_active=True).count()


class Product(models.Model):
    """A single item for sale in the shop."""

    ap_id = models.AutoField(primary_key=True)
    ap_name = models.CharField(max_length=200)
    ap_price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.00"))],
    )
    # Uploaded to <MEDIA_ROOT>/products/; templates fall back to a placeholder
    # when the field is empty (see `image_url`).
    ap_image = models.ImageField(upload_to="products/", blank=True, null=True)
    ap_description = models.TextField(blank=True)
    ap_stock = models.PositiveIntegerField(default=0)
    ap_is_active = models.BooleanField(default=True)
    ap_is_featured = models.BooleanField(default=False)
    ap_created_at = models.DateTimeField(auto_now_add=True)

    category = models.ForeignKey(
        Category,
        on_delete=models.CASCADE,
        related_name="products",
        db_column="ca_id",
    )

    class Meta:
        db_table = "web_product"
        ordering = ["-ap_created_at", "ap_name"]

    def __str__(self):
        return self.ap_name

    def get_absolute_url(self):
        return f"{reverse('web:product_single')}?id={self.ap_id}"

    @property
    def image_url(self):
        """Safe image URL usable straight from a template."""
        if self.ap_image:
            return self.ap_image.url
        return "/static/images/placeholder.svg"

    @property
    def in_stock(self):
        return self.ap_stock > 0


class UserProfile(models.Model):
    """Extra, store-specific fields attached to Django's built-in `User`."""

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    phone = models.CharField(max_length=20, blank=True)
    address = models.TextField(blank=True)
    city = models.CharField(max_length=100, blank=True)
    postal_code = models.CharField(max_length=20, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "web_user_profile"

    def __str__(self):
        return f"Profile of {self.user.username}"


@receiver(post_save, sender=User)
def ensure_user_profile(sender, instance, created, **kwargs):
    """Create the matching `UserProfile` row whenever a `User` is created."""
    if created:
        UserProfile.objects.create(user=instance)


class CartItem(models.Model):
    """One product line inside a user's shopping cart."""

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="cart_items")
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="cart_items")
    quantity = models.PositiveIntegerField(default=1)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "web_cart_item"
        # A product appears at most once per cart; quantity carries the count.
        unique_together = ("user", "product")
        ordering = ["created_at"]

    def __str__(self):
        return f"{self.quantity} x {self.product.ap_name} ({self.user.username})"

    @property
    def subtotal(self):
        return self.product.ap_price * self.quantity


class Order(models.Model):
    """A checked-out cart."""

    PAYMENT_PENDING = "pending"
    PAYMENT_PAID = "paid"
    PAYMENT_FAILED = "failed"
    PAYMENT_STATUS_CHOICES = [
        (PAYMENT_PENDING, "Pending"),
        (PAYMENT_PAID, "Paid"),
        (PAYMENT_FAILED, "Failed"),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="orders")
    total_amount = models.DecimalField(max_digits=10, decimal_places=2, default=Decimal("0.00"))
    shipping_address = models.TextField()
    payment_status = models.CharField(
        max_length=20,
        choices=PAYMENT_STATUS_CHOICES,
        default=PAYMENT_PENDING,
    )
    order_date = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "web_order"
        ordering = ["-order_date"]

    def __str__(self):
        return f"Order #{self.pk} - {self.user.username} - {self.get_payment_status_display()}"

    def recalculate_total(self, save=True):
        """Sum the order lines into `total_amount`."""
        self.total_amount = sum((item.line_total for item in self.items.all()), Decimal("0.00"))
        if save:
            self.save(update_fields=["total_amount"])
        return self.total_amount


class OrderItem(models.Model):
    """Immutable snapshot of a product at the moment the order was placed."""

    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name="items")
    product = models.ForeignKey(Product, on_delete=models.SET_NULL, null=True, related_name="order_items")
    # Name/price are copied so historic orders survive product edits/deletion.
    product_name = models.CharField(max_length=200)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    quantity = models.PositiveIntegerField(default=1)

    class Meta:
        db_table = "web_order_item"

    def __str__(self):
        return f"{self.quantity} x {self.product_name}"

    @property
    def line_total(self):
        return self.unit_price * self.quantity
