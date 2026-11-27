from django.urls import path
from . import views

urlpatterns = [
    # Web Routes
    path('', views.item_list, name='item_list'),
    path('item/<str:item_name>/', views.item_detail, name='item_detail'),
    path('login/', views.user_login, name='login'),
    path('logout/', views.user_logout, name='logout'),

    # Headless API Endpoints (for Tkinter)
    path('api/items/', views.api_items, name='api_items'),
    path('api/items/delete/<int:item_id>/',
         views.api_delete_item, name='api_delete_item'),
]
