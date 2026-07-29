"""Smoke tests covering the storefront pages, JSON endpoints and checkout."""

from decimal import Decimal

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from .models import CartItem, Category, Order, Product


class StorefrontTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.category = Category.objects.create(ca_name="Roses")
        cls.product = Product.objects.create(
            ap_name="Rose Romance",
            ap_price=Decimal("48.00"),
            ap_description="Twelve long-stem roses.",
            ap_stock=5,
            ap_is_featured=True,
            category=cls.category,
        )
        cls.user = User.objects.create_user("demo", "demo@bloom.example", "bloomdemo123")


class PageTests(StorefrontTestCase):
    def test_public_pages_render(self):
        for name in ("web:index", "web:shop", "web:login", "web:admin_login"):
            with self.subTest(view=name):
                self.assertEqual(self.client.get(reverse(name)).status_code, 200)

    def test_product_single_accepts_query_string_and_path(self):
        by_query = self.client.get(f"{reverse('web:product_single')}?id={self.product.ap_id}")
        by_path = self.client.get(reverse("web:product_single_by_id", args=[self.product.ap_id]))
        self.assertEqual(by_query.status_code, 200)
        self.assertEqual(by_path.status_code, 200)
        self.assertContains(by_query, "Rose Romance")

    def test_product_single_without_id_redirects_to_shop(self):
        self.assertRedirects(self.client.get(reverse("web:product_single")), reverse("web:shop"))

    def test_shop_filters_by_category_and_search(self):
        other = Category.objects.create(ca_name="Plants")
        Product.objects.create(
            ap_name="Succulent Trio", ap_price=Decimal("26.00"), ap_stock=3, category=other
        )
        response = self.client.get(reverse("web:shop"), {"category": self.category.ca_id})
        self.assertContains(response, "Rose Romance")
        self.assertNotContains(response, "Succulent Trio")

        response = self.client.get(reverse("web:shop"), {"q": "succulent"})
        self.assertContains(response, "Succulent Trio")
        self.assertNotContains(response, "Rose Romance")

    def test_cart_and_profile_require_login(self):
        for name in ("web:cart", "web:web_profile"):
            with self.subTest(view=name):
                response = self.client.get(reverse(name))
                self.assertEqual(response.status_code, 302)
                self.assertIn(reverse("web:login"), response["Location"])


class JsonEndpointTests(StorefrontTestCase):
    def test_get_product_details_returns_products(self):
        response = self.client.get(reverse("web:get_product_details"))
        payload = response.json()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(payload["status"], "success")
        self.assertEqual(payload["count"], 1)
        row = payload["products"][0]
        self.assertEqual(row["id"], self.product.ap_id)
        self.assertEqual(row["name"], "Rose Romance")
        self.assertEqual(row["price"], "48.00")
        self.assertIn("image", row)

    def test_get_product_details_accepts_post_and_filters(self):
        response = self.client.post(reverse("web:get_product_details"), {"category": self.category.ca_id})
        self.assertEqual(response.json()["count"], 1)

        response = self.client.get(reverse("web:get_product_details"), {"min_price": "100"})
        self.assertEqual(response.json()["count"], 0)

        response = self.client.get(reverse("web:get_product_details"), {"min_price": "abc"})
        self.assertEqual(response.status_code, 400)

    def test_web_get_categories(self):
        payload = self.client.get(reverse("web:web_get_categories")).json()
        self.assertEqual(payload["status"], "success")
        self.assertEqual(payload["categories"][0]["name"], "Roses")
        self.assertEqual(payload["categories"][0]["product_count"], 1)


class CartAndCheckoutTests(StorefrontTestCase):
    def setUp(self):
        self.client.force_login(self.user)

    def test_add_to_cart_over_ajax_returns_json_count(self):
        response = self.client.post(
            reverse("web:add_to_cart"),
            {"product_id": self.product.ap_id, "quantity": 2},
            HTTP_X_REQUESTED_WITH="XMLHttpRequest",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["cart_count"], 2)
        self.assertEqual(CartItem.objects.get(user=self.user).quantity, 2)

    def test_adding_same_product_twice_increments_quantity(self):
        for _ in range(2):
            self.client.post(reverse("web:add_to_cart"), {"product_id": self.product.ap_id, "quantity": 1})
        self.assertEqual(CartItem.objects.filter(user=self.user).count(), 1)
        self.assertEqual(CartItem.objects.get(user=self.user).quantity, 2)

    def test_update_to_zero_removes_line(self):
        self.client.post(reverse("web:add_to_cart"), {"product_id": self.product.ap_id})
        item = CartItem.objects.get(user=self.user)
        self.client.post(reverse("web:update_cart"), {"item_id": item.pk, "quantity": 0})
        self.assertFalse(CartItem.objects.filter(pk=item.pk).exists())

    def test_checkout_creates_order_and_clears_cart(self):
        self.client.post(reverse("web:add_to_cart"), {"product_id": self.product.ap_id, "quantity": 3})
        response = self.client.post(
            reverse("web:checkout"), {"shipping_address": "18 Orchard Lane, Springfield"}
        )
        self.assertRedirects(response, reverse("web:web_profile"))

        order = Order.objects.get(user=self.user)
        self.assertEqual(order.total_amount, Decimal("144.00"))
        self.assertEqual(order.items.count(), 1)
        self.assertEqual(order.items.first().product_name, "Rose Romance")
        self.assertFalse(CartItem.objects.filter(user=self.user).exists())

    def test_checkout_with_empty_cart_redirects_back(self):
        response = self.client.post(reverse("web:checkout"), {"shipping_address": "somewhere"})
        self.assertRedirects(response, reverse("web:cart"))
        self.assertFalse(Order.objects.exists())


class AuthTests(StorefrontTestCase):
    def test_login_and_logout(self):
        response = self.client.post(
            reverse("web:login"), {"action": "login", "username": "demo", "password": "bloomdemo123"}
        )
        self.assertRedirects(response, reverse("web:index"))
        self.assertIn("_auth_user_id", self.client.session)

        self.client.get(reverse("web:user_logout"))
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_registration_creates_user_and_profile(self):
        response = self.client.post(
            reverse("web:login"),
            {
                "action": "register",
                "username": "newbie",
                "email": "newbie@bloom.example",
                "first_name": "New",
                "last_name": "Bie",
                "password": "petals-and-stems",
                "confirm_password": "petals-and-stems",
                "phone": "+1 555 0199",
            },
        )
        self.assertRedirects(response, reverse("web:index"))
        user = User.objects.get(username="newbie")
        self.assertEqual(user.profile.phone, "+1 555 0199")

    def test_admin_login_rejects_non_staff(self):
        response = self.client.post(
            reverse("web:admin_login"), {"username": "demo", "password": "bloomdemo123"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_admin_login_redirects_staff_to_dashboard(self):
        User.objects.create_user("boss", password="bloomadmin123", is_staff=True)
        response = self.client.post(
            reverse("web:admin_login"), {"username": "boss", "password": "bloomadmin123"}
        )
        self.assertRedirects(response, "/admin/", fetch_redirect_response=False)
