from decimal import Decimal
from functools import wraps
from urllib.parse import urlencode, urlsplit

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.core.exceptions import ValidationError
from django.core.mail import send_mail
from django.core.validators import validate_email
from django.db.models import Avg, Count, F, Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST

from .context_processors import get_cart_summary, get_wishlist_ids
from .models import (
    ActivityLog, Contact, ContactInfo, Order, OrderItem,
    Product, Profile, Review, Subscriber, Wishlist,
)


MIN_PASSWORD_LENGTH = 4
CITIES = ["Toshkent", "Samarqand", "Buxoro", "Andijon", "Farg'ona", "Namangan"]


def _format_uzs(amount):
    return f"{int(amount):,}".replace(",", " ")


def _is_ajax(request):
    return request.headers.get('X-Requested-With') == 'XMLHttpRequest'


def _safe_next(request):
    url = request.POST.get('next') or request.GET.get('next') or ''
    if url_has_allowed_host_and_scheme(
        url, allowed_hosts={request.get_host()}, require_https=request.is_secure()
    ):
        return url
    return ''


def _with_next(name, next_url):
    return f"{reverse(name)}?{urlencode({'next': next_url})}" if next_url else reverse(name)


def customer_required(view):
    """Cart changes need an account: visitors are asked to register or sign in first."""
    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if request.user.is_authenticated:
            return view(request, *args, **kwargs)
        message = _("Savatga qo'shish uchun avval ro'yxatdan o'ting yoki hisobingizga kiring.")
        if _is_ajax(request):
            return JsonResponse({'ok': False, 'login_required': True, 'message': message}, status=401)
        messages.error(request, message)
        back = urlsplit(request.META.get('HTTP_REFERER', ''))
        same_site = back.netloc == request.get_host()
        path = f"{back.path}?{back.query}" if back.query else back.path
        return redirect(_with_next('login', path if same_site else ''))
    return wrapper


def home(request):
    if request.method == 'POST':
        email = request.POST.get('email', '').strip().lower()[:254]
        if email:
            subscriber, created = Subscriber.objects.get_or_create(email=email)
            if created:
                ActivityLog.objects.create(action=f"New subscriber: {email}", category='subscriber')
            if settings.EMAIL_HOST_USER and settings.EMAIL_HOST_PASSWORD:
                try:
                    send_mail(
                        subject="ShopFlow — Obuna tasdiqlandi!",
                        message=(
                            "Salom!\n\n"
                            "ShopFlow yangiliklariga muvaffaqiyatli obuna bo'ldingiz. "
                            "Yangi chegirmalar va mahsulotlar haqida birinchi bo'lib xabar beramiz!"
                        ),
                        from_email=settings.EMAIL_HOST_USER,
                        recipient_list=[email],
                        fail_silently=True,
                    )
                except Exception:
                    pass
            messages.success(request, _("%(email)s yangiliklarga muvaffaqiyatli obuna bo'ldi!") % {'email': email})
        return redirect(request.META.get('HTTP_REFERER') or 'home')

    popular_products = Product.objects.filter(is_popular=True)[:8]
    if not popular_products:
        popular_products = Product.objects.all()[:8]

    deal_products = Product.objects.filter(old_price__gt=F('price')).order_by('-created_at')[:4]
    hero_product = Product.objects.filter(is_popular=True).first() or Product.objects.first()
    side_products = []
    if hero_product:
        side_products = (
            Product.objects.filter(is_popular=True, category__in=['phone', 'laptop'])
            .exclude(pk=hero_product.pk)
            .order_by('category', 'id')
        )
        side_products = list({p.category: p for p in reversed(side_products)}.values())

    category_counts = dict(
        Product.objects.order_by().values_list('category').annotate(total=Count('id'))
    )
    category_images = {
        p.category: p.image for p in Product.objects.exclude(image='').order_by('-id') if p.image
    }
    categories_data = [
        {
            'slug': slug,
            'label': label,
            'count': category_counts.get(slug, 0),
            'image': category_images.get(slug),
        }
        for slug, label in Product.CATEGORY_CHOICES
    ]

    return render(request, 'index.html', {
        'products': popular_products,
        'deal_products': deal_products,
        'hero_product': hero_product,
        'side_products': side_products,
        'categories_data': categories_data,
    })


def products(request):
    qs = Product.objects.all()

    query = request.GET.get('q', '').strip()
    category = request.GET.get('category', '').strip()
    brand = request.GET.get('brand', '').strip()
    min_price = request.GET.get('min_price', '').strip()
    max_price = request.GET.get('max_price', '').strip()
    in_stock = request.GET.get('in_stock', '')
    sort = request.GET.get('sort', 'popular')

    if query:
        qs = qs.filter(
            Q(name__icontains=query)
            | Q(name_uz__icontains=query)
            | Q(name_ru__icontains=query)
            | Q(name_en__icontains=query)
            | Q(brand__icontains=query)
            | Q(description__icontains=query)
        )
    if category:
        qs = qs.filter(category=category)
    if brand:
        qs = qs.filter(brand__iexact=brand)
    if min_price.isdigit():
        qs = qs.filter(price__gte=int(min_price))
    if max_price.isdigit():
        qs = qs.filter(price__lte=int(max_price))
    if in_stock == '1':
        qs = qs.filter(stock__gt=0)

    sort_map = {
        'popular': ('-is_popular', '-rating', '-id'),
        'newest': ('-created_at', '-id'),
        'price_asc': ('price',),
        'price_desc': ('-price',),
        'rating': ('-rating', '-id'),
    }
    qs = qs.order_by(*sort_map.get(sort, ('-is_popular', '-id')))

    brands = (
        Product.objects.exclude(brand='')
        .values_list('brand', flat=True)
        .distinct()
        .order_by('brand')
    )

    return render(request, 'products.html', {
        'products': qs,
        'brands': brands,
        'selected_category': category,
        'selected_brand': brand,
        'selected_sort': sort,
        'query': query,
        'min_price': min_price,
        'max_price': max_price,
        'in_stock': in_stock,
        'results_count': qs.count(),
    })


def product_detail(request, pk):
    product = get_object_or_404(Product, pk=pk)

    if request.method == 'POST' and request.POST.get('action') == 'review':
        author_name = request.POST.get('author_name', '').strip()[:120]
        if not author_name and request.user.is_authenticated:
            author_name = request.user.get_full_name() or request.user.username
        comment = request.POST.get('comment', '').strip()
        try:
            rating = max(1, min(5, int(request.POST.get('rating', 5))))
        except ValueError:
            rating = 5

        if author_name and comment:
            Review.objects.create(
                product=product,
                user=request.user if request.user.is_authenticated else None,
                author_name=author_name,
                rating=rating,
                comment=comment,
            )
            avg = product.reviews.aggregate(avg=Avg('rating'))['avg']
            if avg:
                product.rating = Decimal(str(round(float(avg), 1)))
                product.save(update_fields=['rating'])
            messages.success(request, _("Sharhingiz muvaffaqiyatli qo'shildi!"))
        else:
            messages.error(request, _("Ismingiz va sharh matnini kiriting."))
        return redirect('product_detail', pk=pk)

    Product.objects.filter(pk=pk).update(views_count=F('views_count') + 1)
    product.refresh_from_db()

    related_products = Product.objects.filter(category=product.category).exclude(pk=pk)[:4]
    reviews = product.reviews.all()[:20]

    return render(request, 'product_detail.html', {
        'product': product,
        'related_products': related_products,
        'reviews': reviews,
    })


def api_search(request):
    q = request.GET.get('q', '').strip()
    if len(q) < 2:
        return JsonResponse({'results': []})

    matches = Product.objects.filter(
        Q(name__icontains=q)
        | Q(name_uz__icontains=q)
        | Q(name_ru__icontains=q)
        | Q(name_en__icontains=q)
        | Q(brand__icontains=q)
    )[:6]

    data = [{
        'id': p.id,
        'name': p.name,
        'brand': p.brand,
        'category': str(p.get_category_display()),
        'price': p.formatted_price(),
        'image': p.image.url if p.image else '',
        'url': f'/products/{p.id}/',
    } for p in matches]
    return JsonResponse({'results': data})


def _cart_json(request, message=''):
    items, count, total = get_cart_summary(request)
    return JsonResponse({
        'ok': True,
        'message': message,
        'cart_count': count,
        'cart_total': total,
        'formatted_total': _format_uzs(total),
        'items': [{
            'id': it['product'].id,
            'name': it['product'].name,
            'price': it['product'].formatted_price(),
            'quantity': it['quantity'],
            'stock': it['product'].stock,
            'subtotal': it['formatted_subtotal'],
            'image': it['product'].image.url if it['product'].image else '',
            'url': f"/products/{it['product'].id}/",
        } for it in items],
    })


@login_required
def cart_view(request):
    return render(request, 'cart.html')


@require_POST
@customer_required
def cart_add(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if product.stock <= 0:
        if _is_ajax(request):
            return JsonResponse({'ok': False, 'message': _("Mahsulot omborda tugagan")}, status=400)
        messages.error(request, _("Mahsulot omborda tugagan"))
        return redirect(request.META.get('HTTP_REFERER') or 'products')

    try:
        qty = max(1, int(request.POST.get('quantity', 1)))
    except ValueError:
        qty = 1

    cart = request.session.get('cart', {})
    current = int(cart.get(str(pk), 0))
    buy_now = request.POST.get('buy_now') == '1'
    if not (buy_now and current):
        cart[str(pk)] = min(product.stock, current + qty)
    request.session['cart'] = cart
    request.session.modified = True

    if buy_now:
        return redirect('checkout')

    msg = _("%(name)s savatga qo'shildi") % {'name': product.name}
    if _is_ajax(request):
        return _cart_json(request, msg)

    messages.success(request, msg)
    return redirect(request.META.get('HTTP_REFERER') or 'cart')


@require_POST
@customer_required
def cart_update(request, pk):
    product = get_object_or_404(Product, pk=pk)
    cart = request.session.get('cart', {})
    action = request.POST.get('action', '')

    current = int(cart.get(str(pk), 0))
    if action == 'inc':
        new_qty = min(product.stock, current + 1)
    elif action == 'dec':
        new_qty = current - 1
    else:
        try:
            new_qty = int(request.POST.get('quantity', 1))
        except ValueError:
            new_qty = 1

    if new_qty <= 0:
        cart.pop(str(pk), None)
    else:
        cart[str(pk)] = min(product.stock, new_qty)

    request.session['cart'] = cart
    request.session.modified = True

    if _is_ajax(request):
        return _cart_json(request, _("Savat yangilandi"))
    return redirect('cart')


@require_POST
@customer_required
def cart_remove(request, pk):
    cart = request.session.get('cart', {})
    cart.pop(str(pk), None)
    request.session['cart'] = cart
    request.session.modified = True

    if _is_ajax(request):
        return _cart_json(request, _("Mahsulot savatdan o'chirildi"))
    return redirect('cart')


@require_POST
@customer_required
def cart_clear(request):
    request.session['cart'] = {}
    request.session.modified = True
    if _is_ajax(request):
        return _cart_json(request, _("Savat tozalandi"))
    return redirect('cart')


@login_required
def checkout_view(request):
    items, count, total = get_cart_summary(request)
    if not items:
        messages.error(request, _("Buyurtma berish uchun avval savatga mahsulot qo'shing."))
        return redirect('products')

    if request.method == 'POST':
        full_name = request.POST.get('full_name', '').strip()[:150]
        phone = request.POST.get('phone', '').strip()[:40]
        email = request.POST.get('email', '').strip()[:254]
        city = request.POST.get('city', 'Toshkent').strip()[:80]
        address = request.POST.get('address', '').strip()[:255]
        payment_method = request.POST.get('payment_method', 'card').strip()[:20]
        comment = request.POST.get('comment', '').strip()

        if not (full_name and phone and address):
            messages.error(request, _("Iltimos, ism, telefon va manzilni to'ldiring."))
            return redirect('checkout')

        order = Order.objects.create(
            user=request.user,
            full_name=full_name,
            phone=phone,
            email=email,
            city=city,
            address=address,
            payment_method=payment_method,
            comment=comment,
            total_price=total,
        )

        for it in items:
            prod = it['product']
            qty = it['quantity']
            OrderItem.objects.create(
                order=order,
                product=prod,
                product_name=prod.name,
                price=prod.price,
                quantity=qty,
            )
            prod.stock = max(0, prod.stock - qty)
            prod.save(update_fields=['stock'])

        ActivityLog.objects.create(
            user=request.user,
            action=f"New order #{order.id} ({order.formatted_total()} so'm) — {full_name}",
            category='order',
        )

        profile, _created = Profile.objects.get_or_create(user=request.user)
        if not profile.address:
            profile.phone, profile.city, profile.address = phone, city, address
            profile.save()

        request.session['cart'] = {}
        request.session.modified = True

        messages.success(
            request,
            _("Buyurtmangiz #%(id)s qabul qilindi! Tez orada operatorimiz bog'lanadi.") % {'id': order.id},
        )
        return redirect('orders')

    return render(request, 'checkout.html', {
        'profile': Profile.objects.filter(user=request.user).first(),
        'cities': CITIES,
    })


def orders_view(request):
    guest_ids = request.session.get('my_orders', [])
    if request.user.is_authenticated:
        user_orders = Order.objects.filter(
            Q(user=request.user) | Q(id__in=guest_ids)
        ).prefetch_related('items__product').distinct()
    else:
        user_orders = Order.objects.filter(id__in=guest_ids).prefetch_related('items__product')
    return render(request, 'orders.html', {'orders': user_orders})


def wishlist_view(request):
    ids = get_wishlist_ids(request)
    fav_products = Product.objects.filter(id__in=ids)
    return render(request, 'wishlist.html', {'products': fav_products})


@require_POST
def wishlist_toggle(request, pk):
    product = get_object_or_404(Product, pk=pk)

    if request.user.is_authenticated:
        obj, created = Wishlist.objects.get_or_create(user=request.user, product=product)
        if not created:
            obj.delete()
            in_wishlist = False
        else:
            in_wishlist = True
    else:
        w = [int(x) for x in request.session.get('wishlist', []) if str(x).isdigit()]
        if pk in w:
            w.remove(pk)
            in_wishlist = False
        else:
            w.append(pk)
            in_wishlist = True
        request.session['wishlist'] = w
        request.session.modified = True

    count = len(get_wishlist_ids(request))
    if _is_ajax(request):
        return JsonResponse({
            'ok': True,
            'in_wishlist': in_wishlist,
            'wishlist_count': count,
            'message': _("Saralanganlarga qo'shildi") if in_wishlist else _("Saralanganlardan olib tashlandi"),
        })
    return redirect(request.META.get('HTTP_REFERER') or 'wishlist')


def about(request):
    return render(request, 'about.html', {
        'total_products': Product.objects.count(),
        'total_brands': Product.objects.exclude(brand='').order_by().values('brand').distinct().count(),
    })


def contact_view(request):
    info = ContactInfo.objects.first()

    if request.method == 'POST':
        name = request.POST.get('name', '').strip()[:120]
        email = request.POST.get('email', '').strip()[:254]
        subject = request.POST.get('subject', '').strip()[:200]
        message_text = request.POST.get('message', '').strip()

        if name and email and message_text:
            Contact.objects.create(
                name=name,
                email=email,
                subject=subject,
                message=message_text,
            )
            ActivityLog.objects.create(
                action=f"New message from {name}: {subject or 'No subject'}",
                category='message',
            )
            messages.success(request, _("Xabaringiz yuborildi! Tez orada javob beramiz."))
        else:
            messages.error(request, _("Iltimos, barcha majburiy maydonlarni to'ldiring."))
        return redirect('contact')

    return render(request, 'contact.html', {'info': info})


def login_view(request):
    if request.user.is_authenticated:
        return redirect('home')

    next_url = _safe_next(request)

    if request.method == 'POST':
        identifier = (request.POST.get('username') or request.POST.get('email') or '').strip()
        password = request.POST.get('password', '')

        user = authenticate(request, username=identifier, password=password)
        if user is None and '@' in identifier:
            matched = User.objects.filter(email__iexact=identifier).first()
            if matched:
                user = authenticate(request, username=matched.username, password=password)

        if user is not None:
            login(request, user)
            ActivityLog.objects.create(user=user, action=f"User login: {user.username}", category='auth')
            messages.success(request, _("Xush kelibsiz, %(name)s!") % {'name': user.get_full_name() or user.username})
            if next_url:
                return redirect(next_url)
            return redirect('dashboard_home' if user.is_staff else 'home')

        messages.error(request, _("Login/Email yoki parol noto'g'ri!"))
        return redirect(_with_next('login', next_url))

    return render(request, 'login.html', {'next': next_url})


def register_view(request):
    if request.user.is_authenticated:
        return redirect('home')

    next_url = _safe_next(request)

    if request.method == 'POST':
        name = request.POST.get('name', '').strip()
        email = request.POST.get('email', '').strip().lower()[:150]
        password = request.POST.get('password', '')
        confirm_password = request.POST.get('confirm_password', '')

        if password != confirm_password:
            messages.error(request, _("Parollar bir xil emas!"))
            return redirect(_with_next('register', next_url))
        if len(password) < MIN_PASSWORD_LENGTH:
            messages.error(request, _("Parol kamida 4 ta belgidan iborat bo'lishi kerak!"))
            return redirect(_with_next('register', next_url))
        if User.objects.filter(Q(username__iexact=email) | Q(email__iexact=email)).exists():
            messages.error(request, _("Bu email allaqachon ro'yxatdan o'tgan!"))
            return redirect(_with_next('register', next_url))

        parts = name.split(' ', 1)
        first_name = parts[0] if parts else ''
        last_name = parts[1] if len(parts) > 1 else ''

        user = User.objects.create_user(
            username=email,
            email=email,
            first_name=first_name[:150],
            last_name=last_name[:150],
            password=password,
        )
        login(request, user, backend='django.contrib.auth.backends.ModelBackend')
        ActivityLog.objects.create(user=user, action=f"New user registered: {email}", category='auth')
        messages.success(request, _("Ro'yxatdan muvaffaqiyatli o'tdingiz!"))
        return redirect(next_url or 'home')

    return render(request, 'register.html', {'next': next_url})


def _save_profile(request, profile):
    user = request.user
    first_name = request.POST.get('first_name', '').strip()
    email = request.POST.get('email', '').strip().lower()[:150]
    # A Google account signs in with its own address, so that one stays as it is.
    if user.socialaccount_set.exists():
        email = user.email

    if not first_name:
        messages.error(request, _("Ismingizni kiriting."))
        return
    if email != user.email.lower():
        try:
            validate_email(email)
        except ValidationError:
            messages.error(request, _("Email manzil noto'g'ri."))
            return
        if User.objects.filter(Q(username__iexact=email) | Q(email__iexact=email)).exclude(pk=user.pk).exists():
            messages.error(request, _("Bu email allaqachon ro'yxatdan o'tgan!"))
            return
        # Accounts made on the site use the email as the login name.
        if user.username.lower() == user.email.lower():
            user.username = email
        user.email = email

    user.first_name = first_name[:150]
    user.last_name = request.POST.get('last_name', '').strip()[:150]
    user.save()

    city = request.POST.get('city', '').strip()
    profile.phone = request.POST.get('phone', '').strip()[:40]
    profile.city = city if city in CITIES else ''
    profile.address = request.POST.get('address', '').strip()[:255]
    profile.save()
    messages.success(request, _("Ma'lumotlaringiz saqlandi."))


def _change_password(request):
    user = request.user
    password = request.POST.get('new_password', '')
    if user.has_usable_password() and not user.check_password(request.POST.get('current_password', '')):
        messages.error(request, _("Joriy parol noto'g'ri."))
    elif password != request.POST.get('confirm_password', ''):
        messages.error(request, _("Parollar bir xil emas!"))
    elif len(password) < MIN_PASSWORD_LENGTH:
        messages.error(request, _("Parol kamida 4 ta belgidan iborat bo'lishi kerak!"))
    else:
        user.set_password(password)
        user.save()
        update_session_auth_hash(request, user)
        messages.success(request, _("Parol yangilandi."))


@login_required
def profile_view(request):
    profile, _created = Profile.objects.get_or_create(user=request.user)
    if request.method == 'POST':
        if request.POST.get('action') == 'password':
            _change_password(request)
        else:
            _save_profile(request, profile)
        return redirect('profile')

    return render(request, 'profile.html', {
        'profile': profile,
        'cities': CITIES,
        'orders_count': Order.objects.filter(user=request.user).count(),
        'has_google': request.user.socialaccount_set.exists(),
        'has_password': request.user.has_usable_password(),
    })


def logout_view(request):
    logout(request)
    messages.success(request, _("Hisobdan chiqdingiz."))
    return redirect('home')
