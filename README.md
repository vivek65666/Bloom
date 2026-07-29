# BLOOM - Online Flower Store

A Django e-commerce storefront for a flower shop: dynamic home page, product
catalogue with filters, cart, checkout, customer accounts and a staff admin.

**Stack:** Python 3 / Django 4.2 · MySQL · HTML5 · CSS3 · JavaScript (jQuery 3) · Bootstrap 4

## Project layout

```
bloom/                  project package (settings.py, urls.py, wsgi.py)
web/                    storefront app
  models.py             Category, Product, UserProfile, CartItem, Order, OrderItem
  views.py              page views, cart/checkout actions, JSON endpoints
  urls.py               app routing table (namespace: "web")
  forms.py              login / register / profile / checkout forms
  context_processors.py category menu + cart badge for every template
  management/commands/seed_demo_data.py
templates/web/          base, index, shop, product_single, cart, login, admin_login, profile
static/css|js|images/   theme, jQuery behaviour and generated artwork
media/products/         product images (served from MEDIA_ROOT in DEBUG)
tools/generate_assets.py  regenerates the placeholder artwork
```

## Setup

```bash
# 1. MySQL
sudo mysql -e "CREATE DATABASE bloom_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
sudo mysql -e "CREATE USER 'bloom'@'localhost' IDENTIFIED BY 'bloom_pass';"
sudo mysql -e "GRANT ALL PRIVILEGES ON bloom_db.* TO 'bloom'@'localhost';"
# for `manage.py test` only:
sudo mysql -e "GRANT ALL PRIVILEGES ON \`test_bloom_db\`.* TO 'bloom'@'localhost';"

# 2. Python environment (mysqlclient needs the MySQL client headers:
#    sudo apt-get install libmysqlclient-dev python3-dev build-essential pkg-config)
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt

# 3. Configuration
cp .env.example .env        # then edit the MySQL credentials

# 4. Database + demo content
python manage.py migrate
python manage.py seed_demo_data

# 5. Run
python manage.py runserver
```

Open http://127.0.0.1:8000/.

### Demo accounts (created by `seed_demo_data`)

| Role     | Username | Password        |
|----------|----------|-----------------|
| Customer | `demo`   | `bloomdemo123`  |
| Admin    | `admin`  | `bloomadmin123` |

Passwords can be overridden: `python manage.py seed_demo_data --admin-password ...`.

## Routes

| Route | Purpose |
|-------|---------|
| `/`, `/index/` | Home: hero carousel, service tiles, AJAX product grid + category filter, gallery |
| `/shop/` | Catalogue with category, search and price-sort filters |
| `/product-single/?id=<id>` (also `/product-single/<id>/`) | Product detail + add to cart |
| `/cart/` | Cart lines, quantity updates, totals, checkout form |
| `/login/` | Customer sign in and registration |
| `/admin_login/` | Staff sign in, redirects to `/admin/` |
| `/user_logout/` | Sign out |
| `/web_profile/` | Profile details and order history |
| `/cart/add/`, `/cart/update/`, `/cart/remove/`, `/cart/checkout/` | Cart actions (POST) |
| `/get_product_details/` | JSON product list (GET or POST) |
| `/web_get_categories/` | JSON category list (GET or POST) |

### JSON endpoints

`GET|POST /get_product_details/` - filters: `id`, `category`, `q`, `min_price`,
`max_price`, `limit` (default 24, max 100).

```json
{
  "status": "success",
  "count": 1,
  "products": [
    {
      "id": 1, "name": "Rose Romance", "price": "48.00",
      "image": "http://127.0.0.1:8000/media/products/rose-romance.png",
      "description": "...", "category_id": 2, "category": "Roses",
      "in_stock": true, "url": "/product-single/?id=1"
    }
  ]
}
```

`GET|POST /web_get_categories/`

```json
{"status": "success", "count": 4,
 "categories": [{"id": 1, "name": "Bouquets", "description": "...", "product_count": 5}]}
```

State-changing AJAX calls (`/cart/add/`) send the CSRF token in the
`X-CSRFToken` header; `static/js/bloom.js` wires this up globally through
`$.ajaxSetup`, reading the token from `window.BLOOM.csrfToken`.

## Tests

```bash
python manage.py test
```

17 tests cover page rendering, both JSON endpoints, cart maths, checkout and auth.

## Notes

- Configuration is environment-driven (`.env` / real env vars); nothing
  machine-specific is committed.
- Artwork is generated locally rather than licensed stock photography:
  `python tools/generate_assets.py` rewrites the hero, gallery and product images.
- `DEBUG=False` deployments must run `collectstatic` and serve `STATIC_ROOT`
  and `MEDIA_ROOT` from the web server.
