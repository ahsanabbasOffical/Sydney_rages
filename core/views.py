# core/views.py
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import login, authenticate
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.db.models import Q, Sum, Count, F
from django.core.paginator import Paginator
from .models import *
from .forms import *
from decimal import Decimal
import json

def home(request):
    featured_products = Product.objects.filter(featured=True, is_available=True)[:8]
    new_arrivals = Product.objects.filter(is_available=True).order_by('-created_at')[:8]
    categories = Category.objects.all()[:6]
    
    context = {
        'featured_products': featured_products,
        'new_arrivals': new_arrivals,
        'categories': categories,
        'title': 'Home - Sydney Rages',
    }
    return render(request, 'core/home.html', context)

def about(request):
    context = {
        'title': 'About Us - Sydney Rages',
    }
    return render(request, 'core/about.html', context)

def contact(request):
    if request.method == 'POST':
        form = ContactForm(request.POST)
        if form.is_valid():
            name = form.cleaned_data['name']
            email = form.cleaned_data['email']
            subject = form.cleaned_data['subject']
            message = form.cleaned_data['message']
            
            # Optional: You can add email sending here
            # For now, just show a success message
            messages.success(request, 'Thank you for your message! We will get back to you soon.')
            return redirect('contact')
    else:
        form = ContactForm()
    
    context = {
        'form': form,
        'title': 'Contact Us - Sydney Rages',
    }
    return render(request, 'core/contact.html', context)

def product_list(request):
    category_slug = request.GET.get('category')
    search = request.GET.get('search')
    gender = request.GET.get('gender')
    size = request.GET.get('size')
    condition = request.GET.get('condition')
    min_price = request.GET.get('min_price')
    max_price = request.GET.get('max_price')
    sort = request.GET.get('sort', 'newest')
    
    products = Product.objects.filter(is_available=True, quantity__gt=0)
    
    # Apply filters
    if category_slug:
        category = get_object_or_404(Category, slug=category_slug)
        products = products.filter(category=category)
    
    if search:
        products = products.filter(
            Q(name__icontains=search) |
            Q(description__icontains=search) |
            Q(brand__icontains=search) |
            Q(sku__icontains=search)
        )
    
    if gender:
        products = products.filter(gender=gender)
    
    if size:
        products = products.filter(size=size)
    
    if condition:
        products = products.filter(condition=condition)
    
    if min_price:
        products = products.filter(price__gte=min_price)
    
    if max_price:
        products = products.filter(price__lte=max_price)
    
    # Apply sorting
    if sort == 'price_low':
        products = products.order_by('price')
    elif sort == 'price_high':
        products = products.order_by('-price')
    elif sort == 'name':
        products = products.order_by('name')
    else:  # newest
        products = products.order_by('-created_at')
    
    paginator = Paginator(products, 12)
    page = request.GET.get('page')
    products_page = paginator.get_page(page)
    
    context = {
        'products': products_page,
        'categories': Category.objects.all(),
        'title': 'Shop - Sydney Rages',
        'current_category': category_slug,
        'search_query': search,
        'sort_by': sort,
    }
    return render(request, 'core/product_list.html', context)

def product_detail(request, slug):
    product = get_object_or_404(Product, slug=slug)
    related_products = Product.objects.filter(
        category=product.category,
        is_available=True,
        quantity__gt=0
    ).exclude(id=product.id)[:4]
    
    context = {
        'product': product,
        'related_products': related_products,
        'title': f'{product.name} - Sydney Rages',
    }
    return render(request, 'core/product_detail.html', context)

# core/views.py - Update register view
def register(request):
    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            
            # Create or update customer profile (signals may auto-create Customer)
            customer_obj, created_cust = Customer.objects.get_or_create(user=user)
            customer_obj.phone = form.cleaned_data.get('phone', '')
            customer_obj.address = form.cleaned_data.get('address', '')
            customer_obj.save()
            
            # Auto login
            username = form.cleaned_data.get('username')
            password = form.cleaned_data.get('password1')
            user = authenticate(username=username, password=password)
            login(request, user)
            
            messages.success(request, 'Account created successfully!')
            return redirect('dashboard')
    else:
        form = UserRegistrationForm()
    
    context = {
        'form': form,
        'title': 'Register - Sydney Rages',
    }
    return render(request, 'core/register.html', context)
# core/views.py - Update dashboard view
@login_required
def dashboard(request):
    # Get or create customer profile
    customer, created = Customer.objects.get_or_create(
        user=request.user,
        defaults={
            'phone': '',
            'address': '',
            'city': '',
            'state': '',
            'zip_code': ''
        }
    )
    
    orders = Order.objects.filter(customer=customer).order_by('-created_at')[:5]
    
    # Calculate counts in the view
    total_orders = Order.objects.filter(customer=customer).count()
    pending_orders = Order.objects.filter(customer=customer, status='pending').count()
    delivered_orders = Order.objects.filter(customer=customer, status='delivered').count()
    
    context = {
        'customer': customer,
        'orders': orders,
        'total_orders': total_orders,
        'pending_orders': pending_orders,
        'delivered_orders': delivered_orders,
        'title': 'Dashboard - Sydney Rages',
    }
    return render(request, 'core/dashboard.html', context
    )
@login_required
def profile(request):
    # Get or create customer profile
    customer, created = Customer.objects.get_or_create(
        user=request.user,
        defaults={
            'phone': '',
            'address': '',
            'city': '',
            'state': '',
            'zip_code': ''
        }
    )
    
    if request.method == 'POST':
        form = CustomerForm(request.POST, instance=customer)
        if form.is_valid():
            form.save()
            messages.success(request, 'Profile updated successfully!')
            return redirect('profile')
    else:
        form = CustomerForm(instance=customer)
    
    context = {
        'form': form,
        'customer': customer,
        'title': 'Profile - Sydney Rages',
    }
    return render(request, 'core/profile.html', context)
# core/views.py - Update order_history view
@login_required
def order_history(request):
    # Get or create customer profile
    customer, created = Customer.objects.get_or_create(
        user=request.user,
        defaults={
            'phone': '',
            'address': '',
            'city': '',
            'state': '',
            'zip_code': ''
        }
    )
    
    orders = Order.objects.filter(customer=customer).order_by('-created_at')
    
    context = {
        'orders': orders,
        'title': 'Order History - Sydney Rages',
    }
    return render(request, 'core/order_history.html', context)
@login_required
def order_detail(request, order_number):
    order = get_object_or_404(Order, order_number=order_number)
    
    # Check if user owns this order
    if request.user != order.customer.user and not request.user.is_staff:
        messages.error(request, 'You do not have permission to view this order.')
        return redirect('order_history')
    
    context = {
        'order': order,
        'title': f'Order {order_number} - Sydney Rages',
    }
    return render(request, 'core/order_detail.html', context)

# Cart Views
# core/views.py - Update cart-related functions
def get_or_create_cart(request):
    if request.user.is_authenticated:
        # Get or create customer profile
        customer, created = Customer.objects.get_or_create(
            user=request.user,
            defaults={
                'phone': '',
                'address': '',
                'city': '',
                'state': '',
                'zip_code': ''
            }
        )
        cart, created = Cart.objects.get_or_create(customer=customer)
    else:
        session_key = request.session.session_key
        if not session_key:
            request.session.create()
            session_key = request.session.session_key
        cart, created = Cart.objects.get_or_create(session_key=session_key)
    
    return cart

def cart(request):
    cart = get_or_create_cart(request)
    
    if request.method == 'POST':
        if 'update' in request.POST:
            for item in cart.items.all():
                quantity = request.POST.get(f'quantity_{item.id}')
                if quantity and int(quantity) > 0:
                    item.quantity = int(quantity)
                    item.save()
                elif quantity and int(quantity) == 0:
                    item.delete()
            messages.success(request, 'Cart updated successfully!')
        
        elif 'remove' in request.POST:
            item_id = request.POST.get('remove')
            try:
                item = CartItem.objects.get(id=item_id, cart=cart)
                item.delete()
                messages.success(request, 'Item removed from cart!')
            except CartItem.DoesNotExist:
                messages.error(request, 'Item not found in cart.')
        
        elif 'clear' in request.POST:
            cart.items.all().delete()
            messages.success(request, 'Cart cleared!')
        
        return redirect('cart')
    
    context = {
        'cart': cart,
        'title': 'Shopping Cart - Sydney Rages',
    }
    return render(request, 'core/cart.html', context)

# core/views.py - Update the add_to_cart view
def add_to_cart(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    cart = get_or_create_cart(request)
    
    # Check if product is in stock
    if not product.is_in_stock:
        if request.headers.get('x-requested-with') == 'XMLHttpRequest':
            return JsonResponse({
                'success': False,
                'message': 'Sorry, this product is out of stock.'
            })
        messages.error(request, 'Sorry, this product is out of stock.')
        return redirect('product_detail', slug=product.slug)
    
    # Check if already in cart
    cart_item, created = CartItem.objects.get_or_create(
        cart=cart,
        product=product,
        defaults={'quantity': 1}
    )
    
    if not created:
        # Increase quantity if not exceeding stock
        if cart_item.quantity < product.quantity:
            cart_item.quantity += 1
            cart_item.save()
        else:
            if request.headers.get('x-requested-with') == 'XMLHttpRequest':
                return JsonResponse({
                    'success': False,
                    'message': f'Maximum available quantity for {product.name} is {product.quantity}.'
                })
            messages.warning(request, f'Maximum available quantity for {product.name} is {product.quantity}.')
    
    if request.headers.get('x-requested-with') == 'XMLHttpRequest':
        return JsonResponse({
            'success': True,
            'cart_count': cart.total_items,
            'message': f'{product.name} added to cart!'
        })
    
    messages.success(request, f'{product.name} added to cart!')
    return redirect('cart')

# core/views.py - Update checkout view
@login_required
def checkout(request):
    cart = get_or_create_cart(request)
    
    if cart.total_items == 0:
        messages.warning(request, 'Your cart is empty!')
        return redirect('product_list')
    
    # Get or create customer profile
    customer, created = Customer.objects.get_or_create(
        user=request.user,
        defaults={
            'phone': '',
            'address': '',
            'city': '',
            'state': '',
            'zip_code': ''
        }
    )
    
    if request.method == 'POST':
        form = CheckoutForm(request.POST)
        if form.is_valid():
            # Create order (convert amounts to Decimal to match model fields)
            try:
                subtotal = Decimal(str(cart.subtotal))
                tax = Decimal(str(cart.tax))
                total = Decimal(str(cart.total + cart.tax))

                order = Order.objects.create(
                    customer=customer,
                    customer_name=form.cleaned_data['customer_name'],
                    customer_email=form.cleaned_data['customer_email'],
                    customer_phone=form.cleaned_data['customer_phone'],
                    customer_address=form.cleaned_data['customer_address'],
                    payment_method=form.cleaned_data['payment_method'],
                    notes=form.cleaned_data.get('notes', ''),
                    subtotal=subtotal,
                    tax=tax,
                    shipping_fee=Decimal('0.00'),  # Free shipping for now
                    total=total,
                )
            except Exception as e:
                # Surface the error to the user and log it for debugging
                messages.error(request, f'Order creation failed: {e}')
                print('Order creation error:', e)
                # keep the form displayed with errors
                context = {
                    'form': form,
                    'cart': cart,
                    'title': 'Checkout - Sydney Rages',
                }
                return render(request, 'core/checkout.html', context)
            
            # Create order items
            for cart_item in cart.items.all():
                OrderItem.objects.create(
                    order=order,
                    product=cart_item.product,
                    product_name=cart_item.product.name,
                    product_sku=cart_item.product.sku,
                    quantity=cart_item.quantity,
                    price=cart_item.product.price,
                    total=cart_item.total_price
                )
                
                # Update product quantity
                product = cart_item.product
                product.quantity -= cart_item.quantity
                if product.quantity <= 0:
                    product.is_available = False
                product.save()
            
            # Clear cart
            cart.items.all().delete()
            
            messages.success(request, f'Order #{order.order_number} placed successfully!')
            return redirect('order_detail', order_number=order.order_number)
        else:
            # Display form errors
            for field, errors in form.errors.items():
                for error in errors:
                    messages.error(request, f'{field}: {error}')
    else:
        # Pre-fill form with customer data
        initial_data = {
            'customer_name': customer.full_name or customer.user.username,
            'customer_email': customer.email,
            'customer_phone': customer.phone,
            'customer_address': customer.address,
        }
        form = CheckoutForm(initial=initial_data)
    
    context = {
        'form': form,
        'cart': cart,
        'title': 'Checkout - Sydney Rages',
    }
    return render(request, 'core/checkout.html', context)
# Admin Views
@login_required
def admin_dashboard(request):
    if not request.user.is_staff:
        messages.error(request, 'Access denied. Admin only.')
        return redirect('dashboard')
    
    # Stats
    total_products = Product.objects.count()
    total_orders = Order.objects.count()
    total_sales = Order.objects.filter(payment_status=True).aggregate(total=Sum('total'))['total'] or 0
    pending_orders = Order.objects.filter(status='pending').count()
    
    # Recent orders
    recent_orders = Order.objects.all().order_by('-created_at')[:10]
    
    # Low stock products
    low_stock = Product.objects.filter(quantity__lt=5, quantity__gt=0)
    out_of_stock = Product.objects.filter(quantity=0, is_available=True)
    
    context = {
        'total_products': total_products,
        'total_orders': total_orders,
        'total_sales': total_sales,
        'pending_orders': pending_orders,
        'recent_orders': recent_orders,
        'low_stock': low_stock,
        'out_of_stock': out_of_stock,
        'title': 'Admin Dashboard - Sydney Rages',
    }
    return render(request, 'core/admin_dashboard.html', context)

@login_required
def admin_products(request):
    if not request.user.is_staff:
        messages.error(request, 'Access denied. Admin only.')
        return redirect('dashboard')
    
    products = Product.objects.all().order_by('-created_at')
    
    if request.method == 'POST':
        if 'delete' in request.POST:
            product_id = request.POST.get('product_id')
            try:
                product = Product.objects.get(id=product_id)
                product.delete()
                messages.success(request, 'Product deleted successfully!')
            except Product.DoesNotExist:
                messages.error(request, 'Product not found.')
        return redirect('admin_products')
    
    context = {
        'products': products,
        'title': 'Manage Products - Sydney Rages',
    }
    return render(request, 'core/admin_products.html', context)

@login_required
def admin_add_product(request):
    if not request.user.is_staff:
        messages.error(request, 'Access denied. Admin only.')
        return redirect('dashboard')
    
    if request.method == 'POST':
        form = ProductForm(request.POST, request.FILES)
        if form.is_valid():
            product = form.save()
            
            # Handle primary image upload
            if 'primary_image' in request.FILES:
                primary_image_file = request.FILES['primary_image']
                from .models import ProductImage
                ProductImage.objects.create(
                    product=product,
                    image=primary_image_file,
                    is_primary=True
                )
            
            messages.success(request, f'Product "{product.name}" added successfully!')
            return redirect('admin_products')
    else:
        form = ProductForm()
    
    context = {
        'form': form,
        'title': 'Add Product - Sydney Rages',
    }
    return render(request, 'core/admin_add_product.html', context)

@login_required
def admin_edit_product(request, product_id):
    if not request.user.is_staff:
        messages.error(request, 'Access denied. Admin only.')
        return redirect('dashboard')
    
    product = get_object_or_404(Product, id=product_id)
    
    if request.method == 'POST':
        form = ProductForm(request.POST, request.FILES, instance=product)
        if form.is_valid():
            product = form.save()
            
            # Handle new primary image upload
            if 'primary_image' in request.FILES:
                from .models import ProductImage
                # Remove existing primary images
                ProductImage.objects.filter(product=product, is_primary=True).delete()
                # Add new primary image
                primary_image_file = request.FILES['primary_image']
                ProductImage.objects.create(
                    product=product,
                    image=primary_image_file,
                    is_primary=True
                )
            
            messages.success(request, f'Product "{product.name}" updated successfully!')
            return redirect('admin_products')
    else:
        form = ProductForm(instance=product)
    
    context = {
        'form': form,
        'product': product,
        'title': f'Edit {product.name} - Sydney Rages',
    }
    return render(request, 'core/admin_edit_product.html', context)

@login_required
def admin_orders(request):
    if not request.user.is_staff:
        messages.error(request, 'Access denied. Admin only.')
        return redirect('dashboard')
    
    status_filter = request.GET.get('status', '')
    orders = Order.objects.all().order_by('-created_at')
    
    if status_filter:
        orders = orders.filter(status=status_filter)
    
    context = {
        'orders': orders,
        'status_filter': status_filter,
        'title': 'Manage Orders - Sydney Rages',
    }
    return render(request, 'core/admin_orders.html', context)

@login_required
def admin_order_detail(request, order_number):
    if not request.user.is_staff:
        messages.error(request, 'Access denied. Admin only.')
        return redirect('dashboard')
    
    order = get_object_or_404(Order, order_number=order_number)
    
    if request.method == 'POST':
        form = OrderForm(request.POST, instance=order)
        if form.is_valid():
            form.save()
            messages.success(request, f'Order #{order_number} updated successfully!')
            return redirect('admin_order_detail', order_number=order_number)
    else:
        form = OrderForm(instance=order)
    
    context = {
        'order': order,
        'form': form,
        'title': f'Order {order_number} - Sydney Rages',
    }
    return render(request, 'core/admin_order_detail.html', context)


@login_required
def admin_update_order_status(request, order_number):
    if not request.user.is_staff:
        messages.error(request, 'Access denied. Admin only.')
        return redirect('dashboard')

    order = get_object_or_404(Order, order_number=order_number)

    if request.method == 'POST':
        new_status = request.POST.get('status')
        valid_statuses = [c[0] for c in Order.STATUS_CHOICES]
        if new_status in valid_statuses:
            order.status = new_status
            order.save()
            messages.success(request, f'Order #{order.order_number} status updated to {order.get_status_display()}')
        else:
            messages.error(request, 'Invalid status selected.')

    return redirect('admin_orders')

@login_required
def pos(request):
    if not request.user.is_staff:
        messages.error(request, 'Access denied. Admin only.')
        return redirect('dashboard')
    
    # Get or create active POS session
    pos_session, created = POSSession.objects.get_or_create(
        user=request.user,
        is_active=True
    )
    
    # Create a cart for this POS session
    cart, created = Cart.objects.get_or_create(session_key=f"pos_{pos_session.id}")
    
    if request.method == 'POST':
        if 'add_product' in request.POST:
            form = POSAddProductForm(request.POST)
            if form.is_valid():
                sku = form.cleaned_data['sku']
                quantity = form.cleaned_data['quantity']
                
                try:
                    product = Product.objects.get(sku=sku, is_available=True)
                    
                    # Check stock
                    if product.quantity >= quantity:
                        cart_item, created = CartItem.objects.get_or_create(
                            cart=cart,
                            product=product,
                            defaults={'quantity': quantity}
                        )
                        if not created:
                            cart_item.quantity += quantity
                            if cart_item.quantity > product.quantity:
                                cart_item.quantity = product.quantity
                            cart_item.save()
                        
                        messages.success(request, f'{quantity} x {product.name} added to POS cart')
                    else:
                        messages.error(request, f'Insufficient stock. Only {product.quantity} available.')
                
                except Product.DoesNotExist:
                    messages.error(request, 'Product not found or unavailable.')
        
        elif 'remove_item' in request.POST:
            item_id = request.POST.get('item_id')
            try:
                item = CartItem.objects.get(id=item_id, cart=cart)
                item.delete()
                messages.success(request, 'Item removed')
            except CartItem.DoesNotExist:
                messages.error(request, 'Item not found')
        
        elif 'update_item' in request.POST:
            item_id = request.POST.get('item_id')
            quantity = request.POST.get('quantity')
            if item_id and quantity:
                try:
                    item = CartItem.objects.get(id=item_id, cart=cart)
                    if int(quantity) > 0:
                        item.quantity = int(quantity)
                        item.save()
                    else:
                        item.delete()
                except (CartItem.DoesNotExist, ValueError):
                    pass
        
        elif 'complete_sale' in request.POST:
            # Create order from POS cart
            if cart.total_items > 0:
                order = Order.objects.create(
                    customer_name='POS Customer',
                    customer_email='pos@sydneyrages.com',
                    customer_phone='N/A',
                    customer_address='POS Sale',
                    payment_method='cash',
                    payment_status=True,
                    subtotal=cart.subtotal,
                    tax=cart.tax,
                    shipping_fee=0,
                    total=cart.total + cart.tax,
                    status='confirmed'
                )
                
                # Add order items
                for cart_item in cart.items.all():
                    OrderItem.objects.create(
                        order=order,
                        product=cart_item.product,
                        product_name=cart_item.product.name,
                        product_sku=cart_item.product.sku,
                        quantity=cart_item.quantity,
                        price=cart_item.product.price,
                        total=cart_item.total_price
                    )
                    
                    # Update inventory
                    product = cart_item.product
                    product.quantity -= cart_item.quantity
                    if product.quantity <= 0:
                        product.is_available = False
                    product.save()
                
                # Update POS session stats
                pos_session.add_sale(order.total)
                
                # Clear POS cart
                cart.items.all().delete()
                
                messages.success(request, f'Sale completed! Order #{order.order_number}')
                return redirect('pos_receipt', order_number=order.order_number)
        
        elif 'close_session' in request.POST:
            pos_session.close_session()
            messages.success(request, 'POS session closed.')
            return redirect('admin_dashboard')
        
        return redirect('pos')
    
    else:
        form = POSAddProductForm()
    
    context = {
        'pos_session': pos_session,
        'cart': cart,
        'form': form,
        'title': 'POS System - Sydney Rages',
    }
    return render(request, 'core/pos.html', context)

@login_required
def pos_receipt(request, order_number):
    if not request.user.is_staff:
        messages.error(request, 'Access denied. Admin only.')
        return redirect('dashboard')
    
    order = get_object_or_404(Order, order_number=order_number)
    
    context = {
        'order': order,
        'title': f'Receipt #{order_number}',
    }
    return render(request, 'core/pos_receipt.html', context)

@login_required
def inventory_management(request):
    if not request.user.is_staff:
        messages.error(request, 'Access denied. Admin only.')
        return redirect('dashboard')
    
    products = Product.objects.all().order_by('quantity', 'name')
    
    if request.method == 'POST':
        product_id = request.POST.get('product_id')
        form = InventoryUpdateForm(request.POST)
        
        if form.is_valid():
            try:
                product = Product.objects.get(id=product_id)
                quantity = form.cleaned_data['quantity']
                action = form.cleaned_data['action']
                
                if action == 'add':
                    product.quantity += quantity
                else:  # set
                    product.quantity = quantity
                
                if product.quantity > 0:
                    product.is_available = True
                else:
                    product.is_available = False
                
                product.save()
                messages.success(request, f'Inventory updated for {product.name}')
            
            except Product.DoesNotExist:
                messages.error(request, 'Product not found.')
        
        return redirect('inventory_management')
    
    context = {
        'products': products,
        'form': InventoryUpdateForm(),
        'title': 'Inventory Management - Sydney Rages',
    }
    return render(request, 'core/inventory_management.html', context)

# API Views
def api_cart_count(request):
    if request.user.is_authenticated:
        try:
            customer = Customer.objects.get(user=request.user)
            cart = Cart.objects.get(customer=customer)
            count = cart.total_items
        except (Customer.DoesNotExist, Cart.DoesNotExist):
            count = 0
    else:
        session_key = request.session.session_key
        if session_key:
            cart = Cart.objects.filter(session_key=session_key).first()
            count = cart.total_items if cart else 0
        else:
            count = 0
    
    return JsonResponse({'count': count})

def api_search_products(request):
    query = request.GET.get('q', '')
    if len(query) >= 2:
        products = Product.objects.filter(
            Q(name__icontains=query) |
            Q(sku__icontains=query) |
            Q(brand__icontains=query)
        ).filter(is_available=True, quantity__gt=0)[:10]
        
        results = []
        for product in products:
            results.append({
                'id': product.id,
                'name': product.name,
                'price': str(product.price),
                'sku': product.sku,
                'image': product.primary_image,
                'url': f'/product/{product.slug}/',
            })
        
        return JsonResponse({'results': results})
    
    return JsonResponse({'results': []})