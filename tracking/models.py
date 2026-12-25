from django.db import models


class DeliveryStatus(models.TextChoices):
    PENDING = 'PENDING', 'Order Registered'
    PICKED_UP = 'PICKED_UP', 'Picked Up'
    IN_TRANSIT = 'IN_TRANSIT', 'In Transit'
    CUSTOMS_CLEARANCE = 'CUSTOMS_CLEARANCE', 'Customs Clearance'
    OUT_FOR_DELIVERY = 'OUT_FOR_DELIVERY', 'Out for Delivery'
    ON_HOLD = 'ON_HOLD', 'On Hold / Delayed'
    DELAYED = 'DELAYED', 'Delayed'
    DELIVERED = 'DELIVERED', 'Delivered'


class ServiceType(models.TextChoices):
    PRIVATE_AIR = 'PRIVATE_AIR', 'Private Air Freight'
    DIPLOMATIC = 'DIPLOMATIC', 'Diplomatic Courier'
    PRIORITY_EXPRESS = 'PRIORITY_EXPRESS', 'Priority Express'
    SEA_CARGO = 'SEA_CARGO', 'Maritime Freight'
    GROUND_VAULT = 'GROUND_VAULT', 'Armored Ground'


class Package(models.Model):
    tracking_number = models.CharField(max_length=50, unique=True)
    status = models.CharField(
        max_length=25,
        choices=DeliveryStatus.choices,
        default=DeliveryStatus.PENDING,
    )

    # Origin
    origin_city = models.CharField(max_length=120, blank=True, default='')
    origin_latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    origin_longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)

    # Current position
    current_city = models.CharField(max_length=120)
    latitude = models.DecimalField(max_digits=9, decimal_places=6)
    longitude = models.DecimalField(max_digits=9, decimal_places=6)

    # Destination
    destination_city = models.CharField(max_length=120, null=True, blank=True)
    destination_latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    destination_longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)

    # Consignment details
    sender_name = models.CharField(max_length=120, blank=True, default='')
    recipient_name = models.CharField(max_length=120, blank=True, default='')
    recipient_contact = models.CharField(max_length=120, blank=True, default='')
    package_description = models.CharField(max_length=255, blank=True, default='')
    weight_kg = models.DecimalField(max_digits=8, decimal_places=2, null=True, blank=True)
    pieces = models.PositiveIntegerField(default=1)
    service_type = models.CharField(
        max_length=25,
        choices=ServiceType.choices,
        default=ServiceType.PRIVATE_AIR,
    )
    route_preset = models.CharField(max_length=50, blank=True, default='')

    # Auto-simulation & admin stop/hold controls
    auto_simulate = models.BooleanField(default=True)
    started_at = models.DateTimeField(null=True, blank=True)
    duration_minutes = models.PositiveIntegerField(default=4320)
    is_paused = models.BooleanField(default=False)
    paused_at = models.DateTimeField(null=True, blank=True)
    pause_reason = models.TextField(blank=True, default='')
    total_paused_seconds = models.PositiveIntegerField(default=0)

    estimated_delivery = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.tracking_number} ({self.get_status_display()})"


class DeliveryHistory(models.Model):
    package = models.ForeignKey(Package, on_delete=models.CASCADE, related_name='history')
    city = models.CharField(max_length=120)
    latitude = models.DecimalField(max_digits=9, decimal_places=6)
    longitude = models.DecimalField(max_digits=9, decimal_places=6)
    timestamp = models.DateTimeField(auto_now_add=True)
    scheduled_at = models.DateTimeField(null=True, blank=True)
    status = models.CharField(
        max_length=25,
        choices=DeliveryStatus.choices,
        default=DeliveryStatus.IN_TRANSIT,
    )
    title = models.CharField(max_length=160, blank=True, default='')
    notes = models.TextField(blank=True)
    is_hold_event = models.BooleanField(default=False)
    is_manual = models.BooleanField(default=False)
    sequence = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['timestamp']
        verbose_name_plural = "Delivery Histories"

    @property
    def effective_time(self):
        return self.scheduled_at or self.timestamp

    def __str__(self):
        return f"{self.package.tracking_number} - {self.city}"
