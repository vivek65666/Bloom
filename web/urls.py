"""URL routing table for the `web` storefront app."""

from django.urls import path

from . import views

app_name = "web"

urlpatterns = [
    # ----- pages ---------------------------------------------------------- #
    path("", views.index, name="index"),
    path("index/", views.index, name="index_alt"),
    path("shop/", views.shop, name="shop"),
    # Both `/product-single/?id=<id>` and `/product-single/<id>/` are accepted.
    path("product-single/", views.product_single, name="product_single"),
    path("product-single/<int:product_id>/", views.product_single, name="product_single_by_id"),
    path("cart/", views.cart, name="cart"),
    path("login/", views.web_login, name="login"),
    path("admin_login/", views.admin_login, name="admin_login"),
    path("user_logout/", views.user_logout, name="user_logout"),
    path("web_profile/", views.web_profile, name="web_profile"),
    # ----- cart actions --------------------------------------------------- #
    path("cart/add/", views.add_to_cart, name="add_to_cart"),
    path("cart/update/", views.update_cart, name="update_cart"),
    path("cart/remove/", views.remove_from_cart, name="remove_from_cart"),
    path("cart/checkout/", views.checkout, name="checkout"),
    # ----- AJAX / JSON ---------------------------------------------------- #
    path("get_product_details/", views.get_product_details, name="get_product_details"),
    path("web_get_categories/", views.web_get_categories, name="web_get_categories"),
]
