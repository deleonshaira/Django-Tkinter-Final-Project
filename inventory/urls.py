from django.urls import path
from . import views

urlpatterns = [
    # Web Routes
    path('', views.product_list, name='product_list'),
    path('search/<str:product_name>/', views.product_search, name='product_search'),
    path('delete/<int:product_id>/', views.product_delete, name='product_delete'),
    path('login/', views.user_login, name='login'),
    path('logout/', views.user_logout, name='logout'),

    # Headless API Endpoints (for Tkinter)
    path('api/products/', views.api_products, name='api_products'),
    path('api/products/delete/<int:product_id>/',
         views.api_delete_product, name='api_delete_product'),
]
