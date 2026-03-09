from django.urls import path
from . import views

urlpatterns = [
    # Pages
    path('', views.home, name='home'),
    path('api/register/', views.api_register, name='api_register'),
    path('api/login/',      views.api_login,       name='api_login'),
    path('api/send-otp/',   views.api_send_otp,   name='api_send_otp'),
    path('api/verify-otp/', views.api_verify_otp,  name='api_verify_otp'),
    path('api/resend-otp/', views.api_resend_otp,  name='api_resend_otp'),
    path('map/', views.route_map, name='map'),
    path('map/<int:route_id>/', views.route_map, name='map_route'),
    path('routes/', views.route_list, name='routes'),
    path('routes/<str:route_number>/', views.route_detail, name='route_detail'),
    path('tickets/', views.buy_ticket, name='buy_ticket'),
    path('my-tickets/', views.my_tickets, name='my_tickets'),

    # API
    path('api/buses/', views.api_buses, name='api_buses'),
    path('api/stops/<int:stop_id>/arrivals/', views.api_arrivals, name='api_arrivals'),
    path('api/routes/<int:route_id>/stops/', views.api_route_stops, name='api_route_stops'),
    path('api/bus/location/', views.api_update_bus_location, name='api_update_location'),
]
