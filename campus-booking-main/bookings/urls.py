from django.contrib.auth import views as auth_views
from django.urls import path

from . import api, views

urlpatterns = [
    # website
    path('', views.room_list, name='room_list'),
    path('register/', views.register, name='register'),
    path('login/', auth_views.LoginView.as_view(), name='login'),
    path('logout/', auth_views.LogoutView.as_view(), name='logout'),
    path('rooms/<int:room_id>/calendar/', views.room_calendar, name='room_calendar'),
    path('book/', views.booking_create, name='booking_create'),
    path('my-bookings/', views.my_bookings, name='my_bookings'),
    path('my-bookings/<int:pk>/cancel/', views.booking_cancel, name='booking_cancel'),
    path('clearance/', views.clearance_list, name='clearance_list'),
    path('clearance/<int:pk>/<str:action>/', views.clearance_action, name='clearance_action'),

    # API for the Tkinter dashboard
    path('api/login/', api.api_login, name='api_login'),
    path('api/bookings/', api.api_bookings, name='api_bookings'),
    path('api/bookings/<int:pk>/<str:action>/', api.api_booking_action, name='api_booking_action'),
    path('api/heatmap/', api.api_heatmap, name='api_heatmap'),
    path('api/utilization/', api.api_utilization, name='api_utilization'),
]