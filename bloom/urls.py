"""Project-level URL configuration for BLOOM."""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

# The Django admin branding shown to staff users.
admin.site.site_header = "BLOOM Administration"
admin.site.site_title = "BLOOM Admin"
admin.site.index_title = "Flower store management"

urlpatterns = [
    path("admin/", admin.site.urls),
    # The storefront owns the site root ("" -> home page).
    path("", include("web.urls")),
]

# During development Django serves uploaded product images itself; in
# production this is handled by the web server instead.
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
