from django.contrib import admin
from .models import Package, DeliveryHistory


class DeliveryHistoryInline(admin.TabularInline):
    model = DeliveryHistory
    extra = 0
    fields = ['sequence', 'city', 'status', 'title', 'scheduled_at', 'is_hold_event', 'is_manual', 'notes']


@admin.register(Package)
class PackageAdmin(admin.ModelAdmin):
    list_display = [
        'tracking_number',
        'status',
        'is_paused',
        'origin_city',
        'current_city',
        'destination_city',
        'estimated_delivery',
        'updated_at',
    ]
    list_filter = ['status', 'is_paused', 'service_type', 'auto_simulate']
    search_fields = ['tracking_number', 'origin_city', 'current_city', 'destination_city', 'recipient_name', 'sender_name']
    inlines = [DeliveryHistoryInline]


@admin.register(DeliveryHistory)
class DeliveryHistoryAdmin(admin.ModelAdmin):
    list_display = ['package', 'city', 'status', 'scheduled_at', 'is_hold_event', 'is_manual', 'timestamp']
    list_filter = ['status', 'is_hold_event', 'is_manual']
    search_fields = ['package__tracking_number', 'city', 'title', 'notes']
