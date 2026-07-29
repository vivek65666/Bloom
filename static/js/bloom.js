/*
 * BLOOM storefront behaviour (jQuery).
 *
 * Talks to two JSON endpoints exposed by web/views.py:
 *   GET/POST /web_get_categories/  -> category dropdowns
 *   GET/POST /get_product_details/ -> product grid
 * URLs and the CSRF token arrive from the template through `window.BLOOM`.
 */
(function ($) {
    "use strict";

    var config = window.BLOOM || {};
    var urls = config.urls || {};

    /* Send the CSRF token on every same-origin, state-changing AJAX call. */
    $.ajaxSetup({
        beforeSend: function (xhr, settings) {
            if (!/^(GET|HEAD|OPTIONS|TRACE)$/.test(settings.type) && !this.crossDomain) {
                xhr.setRequestHeader("X-CSRFToken", config.csrfToken);
            }
            xhr.setRequestHeader("X-Requested-With", "XMLHttpRequest");
        }
    });

    /* ------------------------------------------------------------------ */
    /* Small toast helper                                                  */
    /* ------------------------------------------------------------------ */
    function toast(message, isError) {
        var $toast = $("#bloomToast");
        if (!$toast.length) {
            $toast = $('<div id="bloomToast" class="bloom-toast" role="status"></div>').appendTo("body");
        }
        $toast.text(message).toggleClass("is-error", !!isError).fadeIn(150);
        clearTimeout($toast.data("timer"));
        $toast.data("timer", setTimeout(function () { $toast.fadeOut(300); }, 2600));
    }

    function escapeHtml(value) {
        return $("<div>").text(value == null ? "" : value).html();
    }

    /* ------------------------------------------------------------------ */
    /* Categories - navbar menu + home page filter                         */
    /* ------------------------------------------------------------------ */
    function loadCategories() {
        var $navMenu = $("#categoryDropdownMenu");
        var $filterMenu = $("#homeCategoryFilterMenu");
        if (!$navMenu.length && !$filterMenu.length) {
            return;
        }

        $.getJSON(urls.categories)
            .done(function (data) {
                var categories = (data && data.categories) || [];

                if ($navMenu.length) {
                    if (!categories.length) {
                        $navMenu.html('<span class="dropdown-item-text text-muted small">No categories yet</span>');
                    } else {
                        $navMenu.empty().append(
                            $('<a class="dropdown-item" href="' + urls.shop + '">All products</a>'),
                            $('<div class="dropdown-divider"></div>')
                        );
                        $.each(categories, function (_, category) {
                            $navMenu.append(
                                '<a class="dropdown-item" href="' + urls.shop + "?category=" + category.id + '">' +
                                escapeHtml(category.name) +
                                ' <span class="text-muted small">(' + category.product_count + ")</span></a>"
                            );
                        });
                    }
                }

                if ($filterMenu.length) {
                    $.each(categories, function (_, category) {
                        $filterMenu.append(
                            '<a class="dropdown-item" href="#" data-category-id="' + category.id + '">' +
                            escapeHtml(category.name) + "</a>"
                        );
                    });
                }
            })
            .fail(function () {
                $navMenu.html('<span class="dropdown-item-text text-danger small">Could not load categories</span>');
            });
    }

    /* ------------------------------------------------------------------ */
    /* Products - re-render the home page grid for a category              */
    /* ------------------------------------------------------------------ */
    function productCard(product) {
        var href = urls.productSingle + "?id=" + product.id;
        return (
            '<div class="col-6 col-md-4 col-lg-3 mb-4">' +
            '  <div class="card product-card h-100">' +
            '    <a href="' + href + '"><img src="' + escapeHtml(product.image) + '" class="card-img-top" alt="' +
            escapeHtml(product.name) + '"></a>' +
            '    <div class="card-body d-flex flex-column">' +
            '      <h6 class="card-title mb-1"><a href="' + href + '">' + escapeHtml(product.name) + "</a></h6>" +
            '      <small class="text-muted mb-2">' + escapeHtml(product.category) + "</small>" +
            '      <div class="mt-auto d-flex align-items-center justify-content-between">' +
            '        <span class="price">$' + escapeHtml(product.price) + "</span>" +
            '        <button class="btn btn-sm btn-pink js-add-to-cart" data-product-id="' + product.id + '">' +
            '          <i class="fas fa-cart-plus"></i></button>' +
            "      </div>" +
            "    </div>" +
            "  </div>" +
            "</div>"
        );
    }

    function loadProducts(categoryId) {
        var $grid = $("#productGrid");
        if (!$grid.length) {
            return;
        }
        $grid.css("opacity", 0.45);

        $.getJSON(urls.products, { category: categoryId || "", limit: 8 })
            .done(function (data) {
                var products = (data && data.products) || [];
                if (!products.length) {
                    $grid.html('<div class="col-12"><p class="text-muted">No products in this category yet.</p></div>');
                    return;
                }
                $grid.html($.map(products, productCard).join(""));
            })
            .fail(function () {
                toast("Could not load products. Please try again.", true);
            })
            .always(function () {
                $grid.css("opacity", 1);
            });
    }

    /* ------------------------------------------------------------------ */
    /* Add to cart                                                         */
    /* ------------------------------------------------------------------ */
    function addToCart(productId, quantity) {
        if (!config.isAuthenticated) {
            window.location.href = urls.login + "?next=" + encodeURIComponent(window.location.pathname);
            return;
        }
        $.post(urls.addToCart, { product_id: productId, quantity: quantity || 1 })
            .done(function (data) {
                $("#cartCount").text(data.cart_count);
                toast(data.message);
            })
            .fail(function () {
                toast("Sorry, that item could not be added.", true);
            });
    }

    /* ------------------------------------------------------------------ */
    /* Wiring                                                              */
    /* ------------------------------------------------------------------ */
    $(function () {
        loadCategories();

        // Home page category filter.
        $(document).on("click", "#homeCategoryFilterMenu .dropdown-item", function (event) {
            event.preventDefault();
            var $link = $(this);
            $("#homeCategoryFilterMenu .dropdown-item").removeClass("active");
            $link.addClass("active");
            $("#homeCategoryFilter").text($link.text());
            loadProducts($link.data("category-id"));
        });

        // Grid "add to cart" buttons (delegated: the grid is re-rendered).
        $(document).on("click", ".js-add-to-cart", function (event) {
            event.preventDefault();
            addToCart($(this).data("product-id"), 1);
        });

        // Product detail form - submit over AJAX when signed in.
        $("#addToCartForm").on("submit", function (event) {
            if (!config.isAuthenticated) {
                return; // let the server redirect to the login page
            }
            event.preventDefault();
            var $form = $(this);
            addToCart($form.find("[name=product_id]").val(), $form.find("[name=quantity]").val());
        });

        // Cart quantity inputs submit themselves on change.
        $(".js-update-cart input[name=quantity]").on("change", function () {
            $(this).closest("form").trigger("submit");
        });

        // Newsletter box (front-end only demo).
        $("#newsletterForm").on("submit", function (event) {
            event.preventDefault();
            var email = $("#newsletterEmail").val().trim();
            var valid = /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email);
            $("#newsletterFeedback").text(
                valid ? "Thanks! " + email + " is on the list." : "Please enter a valid email address."
            );
            if (valid) {
                $("#newsletterEmail").val("");
            }
        });
    });
})(jQuery);
