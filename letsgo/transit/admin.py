from django.contrib import admin
from .models import Route, Stop, RouteStop, Bus, Ticket, NFCCard, BusArrival


@admin.register(Route)
class RouteAdmin(admin.ModelAdmin):
    list_display = ['route_number', 'name', 'is_active']
    list_filter = ['is_active']
    search_fields = ['route_number', 'name']


@admin.register(Stop)
class StopAdmin(admin.ModelAdmin):
    list_display = ['name', 'latitude', 'longitude', 'is_active']
    search_fields = ['name']


@admin.register(RouteStop)
class RouteStopAdmin(admin.ModelAdmin):
    list_display = ['route', 'stop', 'order']
    list_filter = ['route']


@admin.register(Bus)
class BusAdmin(admin.ModelAdmin):
    list_display = ['bus_number', 'route', 'status', 'latitude', 'longitude', 'last_updated']
    list_filter = ['status', 'route']
    readonly_fields = ['last_updated']


@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = ['user', 'ticket_type', 'route', 'status', 'price', 'purchased_at']
    list_filter = ['ticket_type', 'status']
    search_fields = ['user__username', 'qr_code']


@admin.register(NFCCard)
class NFCCardAdmin(admin.ModelAdmin):
    list_display = ['card_number', 'user', 'balance', 'is_active']


@admin.register(BusArrival)
class BusArrivalAdmin(admin.ModelAdmin):
    list_display = ['bus', 'stop', 'route', 'estimated_arrival', 'actual_arrival']
    list_filter = ['route']
