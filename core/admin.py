# core/admin.py
from django.contrib import admin
from .models import *

class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 1

class OrderItemInline(admin.TabularInline):
    model = OrderItem
    readonly_fields = ['product_name', 'product_sku', 'price', 'total']
    extra = 0

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ['name', 'slug', 'product_count']
    prepopulated_fields = {'slug': ('name',)}
    search_fields = ['name']

@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ['name', 'sku', 'category', 'price', 'quantity', 'is_available', 'created_at']
    list_filter = ['category', 'is_available', 'gender', 'condition', 'featured']
    search_fields = ['name', 'sku', 'brand', 'description']
    prepopulated_fields = {'slug': ('name',)}
    readonly_fields = ['created_at', 'updated_at']
    inlines = [ProductImageInline]
    
    fieldsets = (
        ('Basic Information', {
            'fields': ('name', 'slug', 'description', 'category', 'sku')
        }),
        ('Product Details', {
            'fields': ('brand', 'size', 'gender', 'condition')
        }),
        ('Pricing & Inventory', {
            'fields': ('price', 'original_price', 'quantity', 'is_available', 'featured')
        }),
        ('Dates', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )

@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ['user', 'phone', 'city', 'created_at']
    search_fields = ['user__username', 'user__email', 'user__first_name', 'user__last_name', 'phone']
    readonly_fields = ['created_at']

@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ['order_number', 'customer_name', 'total', 'status', 'payment_method', 'payment_status', 'created_at']
    list_filter = ['status', 'payment_status', 'payment_method']
    search_fields = ['order_number', 'customer_name', 'customer_email', 'customer_phone']
    readonly_fields = ['order_number', 'created_at', 'updated_at']
    inlines = [OrderItemInline]
    
    fieldsets = (
        ('Order Information', {
            'fields': ('order_number', 'status', 'created_at', 'updated_at')
        }),
        ('Customer Information', {
            'fields': ('customer', 'customer_name', 'customer_email', 'customer_phone', 'customer_address')
        }),
        ('Payment & Shipping', {
            'fields': ('payment_method', 'payment_status', 'subtotal', 'tax', 'shipping_fee', 'total')
        }),
        ('Notes', {
            'fields': ('notes', 'admin_notes')
        }),
    )

@admin.register(POSSession)
class POSSessionAdmin(admin.ModelAdmin):
    list_display = ['user', 'start_time', 'end_time', 'total_sales', 'is_active']
    list_filter = ['is_active', 'user']
    readonly_fields = ['start_time', 'end_time']

@admin.register(StockAlert)
class StockAlertAdmin(admin.ModelAdmin):
    list_display = ['product', 'alert_type', 'threshold', 'notified', 'created_at']
    list_filter = ['alert_type', 'notified']
    search_fields = ['product__name', 'product__sku']