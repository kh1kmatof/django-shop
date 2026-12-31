from django.urls import path
from . import dashboard_views, storage, views

urlpatterns = [
    path('', views.home, name='home'),
    path('products/', views.products, name='products'),
    path('products/<int:pk>/', views.product_detail, name='product_detail'),
    path('api/search/', views.api_search, name='api_search'),
    path('uploads/<path:name>', storage.stored_file, name='stored_file'),

    path('cart/', views.cart_view, name='cart'),
    path('cart/add/<int:pk>/', views.cart_add, name='cart_add'),
    path('cart/update/<int:pk>/', views.cart_update, name='cart_update'),
    path('cart/remove/<int:pk>/', views.cart_remove, name='cart_remove'),
    path('cart/clear/', views.cart_clear, name='cart_clear'),
    path('checkout/', views.checkout_view, name='checkout'),
    path('orders/', views.orders_view, name='orders'),

    path('wishlist/', views.wishlist_view, name='wishlist'),
    path('wishlist/toggle/<int:pk>/', views.wishlist_toggle, name='wishlist_toggle'),

    path('about/', views.about, name='about'),
    path('contact/', views.contact_view, name='contact'),
    path('profile/', views.profile_view, name='profile'),
    path('login/', views.login_view, name='login'),
    path('register/', views.register_view, name='register'),
    path('logout/', views.logout_view, name='logout'),

    path('dashboard/', dashboard_views.dashboard_home, name='dashboard_home'),
    path('dashboard/products/', dashboard_views.dashboard_products, name='dashboard_products'),
    path('dashboard/products/add/', dashboard_views.dashboard_product_create, name='dashboard_product_create'),
    path('dashboard/products/<int:pk>/edit/', dashboard_views.dashboard_product_edit, name='dashboard_product_edit'),
    path('dashboard/products/<int:pk>/delete/', dashboard_views.dashboard_product_delete, name='dashboard_product_delete'),
    path('dashboard/orders/', dashboard_views.dashboard_orders, name='dashboard_orders'),
    path('dashboard/orders/<int:pk>/status/', dashboard_views.dashboard_order_status, name='dashboard_order_status'),
    path('dashboard/messages/', dashboard_views.dashboard_messages, name='dashboard_messages'),
    path('dashboard/messages/<int:pk>/toggle/', dashboard_views.dashboard_message_toggle, name='dashboard_message_toggle'),
    path('dashboard/messages/<int:pk>/delete/', dashboard_views.dashboard_message_delete, name='dashboard_message_delete'),
    path('dashboard/subscribers/', dashboard_views.dashboard_subscribers, name='dashboard_subscribers'),
    path('dashboard/reviews/', dashboard_views.dashboard_reviews, name='dashboard_reviews'),
    path('dashboard/reviews/<int:pk>/delete/', dashboard_views.dashboard_review_delete, name='dashboard_review_delete'),
]
