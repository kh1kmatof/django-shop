from django.contrib import admin
from modeltranslation.admin import TranslationAdmin

from .models import (
    ActivityLog, Contact, ContactInfo, Order, OrderItem,
    Product, Profile, Review, Subscriber, Wishlist,
)


@admin.register(Product)
class ProductAdmin(TranslationAdmin):
    list_display = ('name', 'brand', 'category', 'price', 'stock', 'rating', 'is_popular', 'created_at')
    list_filter = ('category', 'brand', 'is_popular')
    search_fields = ('name', 'brand', 'description')
    list_editable = ('price', 'stock', 'is_popular')


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ('product', 'product_name', 'price', 'quantity')


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ('id', 'full_name', 'phone', 'city', 'total_price', 'status', 'created_at')
    list_filter = ('status', 'payment_method', 'city')
    search_fields = ('full_name', 'phone', 'email', 'address')
    list_editable = ('status',)
    inlines = [OrderItemInline]


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ('product', 'author_name', 'rating', 'created_at')
    list_filter = ('rating',)
    search_fields = ('author_name', 'comment', 'product__name')


@admin.register(Wishlist)
class WishlistAdmin(admin.ModelAdmin):
    list_display = ('user', 'product', 'created_at')


@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ('user', 'phone', 'city', 'address')
    search_fields = ('user__username', 'user__email', 'phone')


@admin.register(Subscriber)
class SubscriberAdmin(admin.ModelAdmin):
    list_display = ('email', 'created_at')
    search_fields = ('email',)


@admin.register(ContactInfo)
class ContactInfoAdmin(admin.ModelAdmin):
    list_display = ('email', 'phone', 'address')


@admin.register(Contact)
class ContactAdmin(admin.ModelAdmin):
    list_display = ('name', 'email', 'subject', 'is_read', 'created_at')
    list_filter = ('is_read',)
    list_editable = ('is_read',)
    search_fields = ('name', 'email', 'subject', 'message')
    readonly_fields = ('created_at',)


@admin.register(ActivityLog)
class ActivityLogAdmin(admin.ModelAdmin):
    list_display = ('action', 'user', 'category', 'created_at')
    list_filter = ('category',)
