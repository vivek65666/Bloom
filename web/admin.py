"""Django admin configuration for the storefront models."""

from django.contrib import admin

from .models import CartItem, Category, Order, OrderItem, Product, UserProfile


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("ca_id", "ca_name", "product_count", "ca_created_at")
    search_fields = ("ca_name",)


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("ap_id", "ap_name", "category", "ap_price", "ap_stock", "ap_is_active", "ap_is_featured")
    list_filter = ("category", "ap_is_active", "ap_is_featured")
    list_editable = ("ap_price", "ap_stock", "ap_is_active", "ap_is_featured")
    search_fields = ("ap_name", "ap_description")


@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "phone", "city", "created_at")
    search_fields = ("user__username", "phone", "city")


@admin.register(CartItem)
class CartItemAdmin(admin.ModelAdmin):
    list_display = ("user", "product", "quantity", "subtotal", "created_at")
    search_fields = ("user__username", "product__ap_name")


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ("line_total",)


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "total_amount", "payment_status", "order_date")
    list_filter = ("payment_status", "order_date")
    search_fields = ("user__username", "shipping_address")
    inlines = [OrderItemInline]
