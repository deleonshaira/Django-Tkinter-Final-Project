import json
from decimal import Decimal, InvalidOperation

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt

from .models import Product
from .forms import ProductForm, LoginForm

LOW_STOCK_LIMIT = 5

# --- WEB VIEWS ---


@login_required
def product_list(request):
    if request.method == 'POST':
        form = ProductForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('product_list')
    else:
        form = ProductForm()

    products = Product.objects.all().order_by('-created_at')
    category = request.GET.get('category')
    if category:
        products = products.filter(category=category)

    context = {
        'products': products,
        'form': form,
        'categories': Product.CATEGORY_CHOICES,
        'selected_category': category,
        'low_stock_limit': LOW_STOCK_LIMIT,
    }
    return render(request, 'product_list.html', context)


@login_required
def product_search(request, product_name):
    products = Product.objects.filter(name__icontains=product_name)
    context = {
        'products': products,
        'form': ProductForm(),
        'categories': Product.CATEGORY_CHOICES,
        'low_stock_limit': LOW_STOCK_LIMIT,
    }
    return render(request, 'product_list.html', context)


@login_required
def product_delete(request, product_id):
    if request.method == 'POST':
        get_object_or_404(Product, id=product_id).delete()
    return redirect('product_list')


def user_login(request):
    error = None
    if request.method == 'POST':
        form = LoginForm(request.POST)
        if form.is_valid():
            u = form.cleaned_data['username']
            p = form.cleaned_data['password']
            user = authenticate(request, username=u, password=p)
            if user is not None:
                login(request, user)
                return redirect('product_list')
            error = "Invalid credentials."
    else:
        form = LoginForm()
    return render(request, 'login.html', {'form': form, 'error': error})


def user_logout(request):
    logout(request)
    return redirect('login')

# --- HEADLESS API VIEWS (TKINTER INTEGRATION) ---


def _serialize(p):
    return {
        'id': p.id,
        'name': p.name,
        'category': p.category,
        'size': p.size,
        'color': p.color,
        'price': float(p.price),
        'quantity': p.quantity,
    }


@csrf_exempt
def api_products(request):
    if request.method == 'GET':
        products = [_serialize(p) for p in Product.objects.all()]
        return JsonResponse({'products': products})

    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            product = Product.objects.create(
                name=data['name'],
                category=data.get('category', 'tops'),
                size=data.get('size', 'M'),
                color=data.get('color', 'Black'),
                price=Decimal(str(data['price'])),
                quantity=int(data['quantity']),
            )
            return JsonResponse({'status': 'created', 'id': product.id}, status=201)
        except (KeyError, ValueError, InvalidOperation, json.JSONDecodeError) as e:
            return JsonResponse({'error': str(e)}, status=400)

    return JsonResponse({'error': 'Method not allowed'}, status=405)


@csrf_exempt
def api_delete_product(request, product_id):
    if request.method == 'DELETE':
        product = get_object_or_404(Product, id=product_id)
        product.delete()
        return JsonResponse({'status': 'deleted'})
    return JsonResponse({'error': 'Method not allowed'}, status=405)
