from django.db import models
from django.contrib.auth.models import User
import random
from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import timedelta


class Route(models.Model):
    route_number = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    color = models.CharField(max_length=7, default='#F5A623')  # hex color
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.route_number} - {self.name}"

    class Meta:
        ordering = ['route_number']


class Stop(models.Model):
    name = models.CharField(max_length=200)
    latitude = models.DecimalField(max_digits=10, decimal_places=7)
    longitude = models.DecimalField(max_digits=10, decimal_places=7)
    address = models.CharField(max_length=300, blank=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.name


class RouteStop(models.Model):
    route = models.ForeignKey(Route, on_delete=models.CASCADE, related_name='route_stops')
    stop = models.ForeignKey(Stop, on_delete=models.CASCADE)
    order = models.PositiveIntegerField()
    estimated_minutes_from_start = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ['order']
        unique_together = ['route', 'stop', 'order']

    def __str__(self):
        return f"{self.route.route_number} → {self.stop.name} (Stop #{self.order})"


class Bus(models.Model):
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('idle', 'Idle'),
        ('maintenance', 'Under Maintenance'),
        ('offline', 'Offline'),
    ]
    bus_number = models.CharField(max_length=20, unique=True)
    route = models.ForeignKey(Route, on_delete=models.SET_NULL, null=True, blank=True, related_name='buses')
    latitude = models.DecimalField(max_digits=10, decimal_places=7, null=True, blank=True)
    longitude = models.DecimalField(max_digits=10, decimal_places=7, null=True, blank=True)
    speed = models.FloatField(default=0)
    heading = models.FloatField(default=0)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='idle')
    last_updated = models.DateTimeField(auto_now=True)
    capacity = models.PositiveIntegerField(default=40)
    current_passengers = models.PositiveIntegerField(default=0)
    has_ac = models.BooleanField(default=False)
    has_wifi = models.BooleanField(default=False)

    def __str__(self):
        return f"Bus {self.bus_number}"

    @property
    def occupancy_percent(self):
        if self.capacity > 0:
            return int((self.current_passengers / self.capacity) * 100)
        return 0


class AppUser(models.Model):
    username     = models.CharField(max_length=50, unique=True)
    phone_number = models.CharField(max_length=20, unique=True)
    is_verified  = models.BooleanField(default=False)
    created_at   = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.username} — {self.phone_number}"


class OTPCode(models.Model):
    phone_number = models.CharField(max_length=20)
    code         = models.CharField(max_length=6)
    is_used      = models.BooleanField(default=False)
    created_at   = models.DateTimeField(auto_now_add=True)
    expires_at   = models.DateTimeField()

    def save(self, *args, **kwargs):
        if not self.pk:
            self.expires_at = timezone.now() + timedelta(minutes=10)
        super().save(*args, **kwargs)

    def is_valid(self):
        return not self.is_used and timezone.now() < self.expires_at

    @staticmethod
    def generate():
        return str(random.randint(100000, 999999))

class Ticket(models.Model):
    TYPE_CHOICES = [
        ('single', 'Single Journey'),
        ('day_pass', 'Day Pass'),
        ('week_pass', 'Weekly Pass'),
        ('month_pass', 'Monthly Pass'),
        ('super_saver', 'Super Saver Plan'),
        ('senior_saver', 'Senior Citizen Super Saver'),
        ('unlimited', 'Unlimited Rides Pass'),
        ('student', 'Student Pass'),
        ('concession', 'Special Concession Pass'),
    ]
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('used', 'Used'),
        ('expired', 'Expired'),
        ('cancelled', 'Cancelled'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='tickets')
    ticket_type = models.CharField(max_length=20, choices=TYPE_CHOICES)
    route = models.ForeignKey(Route, on_delete=models.SET_NULL, null=True, blank=True)
    from_stop = models.ForeignKey(Stop, on_delete=models.SET_NULL, null=True, blank=True, related_name='tickets_from')
    to_stop = models.ForeignKey(Stop, on_delete=models.SET_NULL, null=True, blank=True, related_name='tickets_to')
    price = models.DecimalField(max_digits=8, decimal_places=2)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active')
    qr_code = models.CharField(max_length=100, unique=True, blank=True)
    purchased_at = models.DateTimeField(auto_now_add=True)
    valid_from = models.DateTimeField()
    valid_until = models.DateTimeField()
    adults = models.PositiveIntegerField(default=1)
    children = models.PositiveIntegerField(default=0)

    def __str__(self):
        return f"{self.user.username} - {self.get_ticket_type_display()} - {self.status}"

    class Meta:
        ordering = ['-purchased_at']


class NFCCard(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='nfc_card')
    card_number = models.CharField(max_length=50, unique=True)
    balance = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    is_active = models.BooleanField(default=True)
    issued_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"NFC Card {self.card_number} - {self.user.username}"


class BusArrival(models.Model):
    bus = models.ForeignKey(Bus, on_delete=models.CASCADE)
    stop = models.ForeignKey(Stop, on_delete=models.CASCADE)
    route = models.ForeignKey(Route, on_delete=models.CASCADE)
    estimated_arrival = models.DateTimeField()
    actual_arrival = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['estimated_arrival']

    def __str__(self):
        return f"{self.bus} at {self.stop} - {self.estimated_arrival}"


class UserProfile(models.Model):
    """Extends Django User with phone number."""
    user         = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    phone_number = models.CharField(max_length=20, unique=True)
    is_verified  = models.BooleanField(default=False)
    created_at   = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user.username} — {self.phone_number}"


class PhoneVerification(models.Model):
    """Stores OTP codes sent via Twilio."""
    phone_number = models.CharField(max_length=20)
    otp_code     = models.CharField(max_length=6)
    is_used      = models.BooleanField(default=False)
    created_at   = models.DateTimeField(auto_now_add=True)
    expires_at   = models.DateTimeField()

    def save(self, *args, **kwargs):
        if not self.pk:
            self.expires_at = timezone.now() + timedelta(minutes=10)
        super().save(*args, **kwargs)

    def is_valid(self):
        return not self.is_used and timezone.now() < self.expires_at

    @staticmethod
    def generate_otp():
        return str(random.randint(100000, 999999))

    def __str__(self):
        return f"{self.phone_number} — {self.otp_code}"
