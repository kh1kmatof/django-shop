from .models import Contact, ContactInfo, Product, Wishlist


def get_cart_summary(request):
    # Only signed-in customers have a cart.
    if not request.user.is_authenticated:
        return [], 0, 0

    cart = request.session.get('cart', {})
    if not cart:
        return [], 0, 0

    product_ids = [int(pid) for pid in cart.keys() if str(pid).isdigit()]
    products_map = Product.objects.in_bulk(product_ids)

    items = []
    total_qty = 0
    total_price = 0

    cleaned_cart = {}
    for pid_str, qty in cart.items():
        if not str(pid_str).isdigit():
            continue
        pid = int(pid_str)
        product = products_map.get(pid)
        if not product or product.stock <= 0:
            continue
        qty = max(1, min(int(qty), product.stock))
        cleaned_cart[str(pid)] = qty
        subtotal = product.price * qty
        total_qty += qty
        total_price += subtotal
        items.append({
            'product': product,
            'quantity': qty,
            'subtotal': subtotal,
            'formatted_subtotal': f"{subtotal:,}".replace(",", " "),
        })

    if cleaned_cart != cart:
        request.session['cart'] = cleaned_cart
        request.session.modified = True

    return items, total_qty, total_price


def get_wishlist_ids(request):
    if request.user.is_authenticated:
        return list(
            Wishlist.objects.filter(user=request.user).values_list('product_id', flat=True)
        )
    raw = request.session.get('wishlist', [])
    return [int(x) for x in raw if str(x).isdigit()]


def shop_context(request):
    cart_items, cart_count, cart_total = get_cart_summary(request)
    wishlist_ids = get_wishlist_ids(request)

    unread_messages = 0
    if request.user.is_authenticated and request.user.is_staff:
        unread_messages = Contact.objects.filter(is_read=False).count()

    return {
        'cart_items': cart_items,
        'cart_count': cart_count,
        'cart_quantities': {it['product'].id: it['quantity'] for it in cart_items},
        'cart_total': cart_total,
        'formatted_cart_total': f"{cart_total:,}".replace(",", " "),
        'wishlist_ids': wishlist_ids,
        'wishlist_count': len(wishlist_ids),
        'nav_categories': Product.CATEGORY_CHOICES,
        'site_contact': ContactInfo.objects.first(),
        'unread_messages_count': unread_messages,
    }
