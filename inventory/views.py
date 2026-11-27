import json
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from .models import Item
from .forms import ItemForm, LoginForm

# --- WEB VIEWS ---


@login_required
def item_list(request):
    if request.method == 'POST':
        form = ItemForm(request.POST)
        if form.is_valid():
            form.save()
            return redirect('item_list')
    else:
        form = ItemForm()

    items = Item.objects.all().order_by('-created_at')
    context = {'items': items, 'form': form}
    return render(request, 'item_list.html', context)


@login_required
def item_detail(request, item_name):
    items = Item.objects.filter(name__icontains=item_name)
    return render(request, 'item_list.html', {'items': items, 'form': ItemForm()})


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
                return redirect('item_list')
            error = "Invalid credentials."
    else:
        form = LoginForm()
    return render(request, 'login.html', {'form': form, 'error': error})


def user_logout(request):
    logout(request)
    return redirect('login')

# --- HEADLESS API VIEWS (TKINTER INTEGRATION) ---


@csrf_exempt
def api_items(request):
    if request.method == 'GET':
        items = list(Item.objects.values('id', 'name', 'quantity'))
        return JsonResponse({'items': items})

    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            item = Item.objects.create(
                name=data['name'],
                quantity=int(data['quantity'])
            )
            return JsonResponse({'status': 'created', 'id': item.id}, status=201)
        except (KeyError, ValueError, json.JSONDecodeError) as e:
            return JsonResponse({'error': str(e)}, status=400)


@csrf_exempt
def api_delete_item(request, item_id):
    if request.method == 'DELETE':
        item = get_object_or_404(Item, id=item_id)
        item.delete()
        return JsonResponse({'status': 'deleted'})
    return JsonResponse({'error': 'Method not allowed'}, status=405)
