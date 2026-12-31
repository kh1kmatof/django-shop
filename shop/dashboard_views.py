import csv
from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.db.models import Sum
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.translation import gettext as _
from django.views.decorators.http import require_POST

from .forms import DashboardProductForm
from .models import ActivityLog, Contact, Order, Product, Review, Subscriber


@staff_member_required(login_url='/login/')
def dashboard_home(request):
    total_products = Product.objects.count()
    total_orders = Order.objects.count()
    new_orders = Order.objects.filter(status='new').count()
    total_subscribers = Subscriber.objects.count()
    unread_messages = Contact.objects.filter(is_read=False).count()
    revenue = (
        Order.objects.exclude(status='cancelled').aggregate(total=Sum('total_price'))['total'] or 0
    )

    recent_orders = Order.objects.prefetch_related('items').all()[:6]
    low_stock_products = Product.objects.filter(stock__lte=8).order_by('stock')[:5]
    activities = ActivityLog.objects.select_related('user').all()[:8]

    return render(request, 'dashboard/overview.html', {
        'active_tab': 'overview',
        'total_products': total_products,
        'total_orders': total_orders,
        'new_orders': new_orders,
        'total_subscribers': total_subscribers,
        'unread_messages': unread_messages,
        'revenue': f"{revenue:,}".replace(",", " "),
        'recent_orders': recent_orders,
        'low_stock_products': low_stock_products,
        'activities': activities,
    })


@staff_member_required(login_url='/login/')
def dashboard_products(request):
    q = request.GET.get('q', '').strip()
    cat = request.GET.get('category', '').strip()
    qs = Product.objects.all()
    if q:
        qs = qs.filter(name__icontains=q)
    if cat:
        qs = qs.filter(category=cat)

    return render(request, 'dashboard/products.html', {
        'active_tab': 'products',
        'products': qs,
        'q': q,
        'selected_cat': cat,
        'categories': Product.CATEGORY_CHOICES,
    })


@staff_member_required(login_url='/login/')
def dashboard_product_create(request):
    if request.method == 'POST':
        form = DashboardProductForm(request.POST, request.FILES)
        if form.is_valid():
            product = form.save(commit=False)
            if not product.name:
                product.name = product.name_uz or product.name_en or product.name_ru or 'Mahsulot'
            if not product.description:
                product.description = product.description_uz or product.description_en or product.description_ru or ''
            product.save()
            ActivityLog.objects.create(
                user=request.user,
                action=f"Added product: {product.name}",
                category='product',
            )
            messages.success(request, _("Yangi mahsulot qo'shildi!"))
            return redirect('dashboard_products')
    else:
        form = DashboardProductForm()

    return render(request, 'dashboard/product_form.html', {
        'active_tab': 'products',
        'form': form,
        'is_edit': False,
    })


@staff_member_required(login_url='/login/')
def dashboard_product_edit(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == 'POST':
        form = DashboardProductForm(request.POST, request.FILES, instance=product)
        if form.is_valid():
            updated = form.save()
            ActivityLog.objects.create(
                user=request.user,
                action=f"Updated product: {updated.name}",
                category='product',
            )
            messages.success(request, _("Mahsulot ma'lumotlari yangilandi!"))
            return redirect('dashboard_products')
    else:
        form = DashboardProductForm(instance=product)

    return render(request, 'dashboard/product_form.html', {
        'active_tab': 'products',
        'form': form,
        'product': product,
        'is_edit': True,
    })


@staff_member_required(login_url='/login/')
@require_POST
def dashboard_product_delete(request, pk):
    product = get_object_or_404(Product, pk=pk)
    name = product.name
    product.delete()
    ActivityLog.objects.create(
        user=request.user,
        action=f"Deleted product: {name}",
        category='product',
    )
    messages.success(request, _("%(name)s o'chirildi.") % {'name': name})
    return redirect('dashboard_products')


@staff_member_required(login_url='/login/')
def dashboard_orders(request):
    status_filter = request.GET.get('status', '').strip()
    qs = Order.objects.prefetch_related('items').all()
    if status_filter:
        qs = qs.filter(status=status_filter)

    return render(request, 'dashboard/orders.html', {
        'active_tab': 'orders',
        'orders': qs,
        'status_choices': Order.STATUS_CHOICES,
        'selected_status': status_filter,
    })


@staff_member_required(login_url='/login/')
@require_POST
def dashboard_order_status(request, pk):
    order = get_object_or_404(Order, pk=pk)
    new_status = request.POST.get('status', '').strip()
    valid = {code for code, _ in Order.STATUS_CHOICES}
    if new_status in valid:
        order.status = new_status
        order.save(update_fields=['status'])
        ActivityLog.objects.create(
            user=request.user,
            action=f"Order #{order.id} status -> {new_status}",
            category='order',
        )
        messages.success(request, _("Buyurtma #%(id)s holati yangilandi.") % {'id': order.id})
    return redirect('dashboard_orders')


@staff_member_required(login_url='/login/')
def dashboard_messages(request):
    all_messages = Contact.objects.all()
    return render(request, 'dashboard/messages.html', {
        'active_tab': 'messages',
        'contact_messages': all_messages,
    })


@staff_member_required(login_url='/login/')
@require_POST
def dashboard_message_toggle(request, pk):
    msg = get_object_or_404(Contact, pk=pk)
    msg.is_read = not msg.is_read
    msg.save(update_fields=['is_read'])
    return redirect('dashboard_messages')


@staff_member_required(login_url='/login/')
@require_POST
def dashboard_message_delete(request, pk):
    msg = get_object_or_404(Contact, pk=pk)
    msg.delete()
    messages.success(request, _("Xabar o'chirildi."))
    return redirect('dashboard_messages')


@staff_member_required(login_url='/login/')
def dashboard_subscribers(request):
    subs = Subscriber.objects.all()
    if request.GET.get('export') == 'csv':
        response = HttpResponse(content_type='text/csv')
        response['Content-Disposition'] = 'attachment; filename="shopflow_subscribers.csv"'
        writer = csv.writer(response)
        writer.writerow(['ID', 'Email', 'Subscribed At'])
        for s in subs:
            writer.writerow([s.id, s.email, s.created_at.strftime('%Y-%m-%d %H:%M')])
        return response

    return render(request, 'dashboard/subscribers.html', {
        'active_tab': 'subscribers',
        'subscribers': subs,
    })


@staff_member_required(login_url='/login/')
def dashboard_reviews(request):
    reviews = Review.objects.select_related('product').all()
    return render(request, 'dashboard/reviews.html', {
        'active_tab': 'reviews',
        'reviews': reviews,
    })


@staff_member_required(login_url='/login/')
@require_POST
def dashboard_review_delete(request, pk):
    review = get_object_or_404(Review, pk=pk)
    review.delete()
    messages.success(request, _("Sharh o'chirildi."))
    return redirect('dashboard_reviews')
