# core/context_processors.py
from .models import Category, Cart, Customer

def categories(request):
    return {
        'categories': Category.objects.all()
    }

def cart_count(request):
    count = 0
    if request.user.is_authenticated:
        try:
            customer = Customer.objects.get(user=request.user)
            cart = Cart.objects.filter(customer=customer).first()
            if cart:
                count = cart.total_items
        except (Customer.DoesNotExist, Cart.DoesNotExist):
            pass
    else:
        session_key = request.session.session_key
        if session_key:
            cart = Cart.objects.filter(session_key=session_key).first()
            if cart:
                count = cart.total_items
    
    return {'cart_count': count}