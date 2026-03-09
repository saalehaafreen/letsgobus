from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.http import require_http_methods
import json
# 1. Add these imports at the top of your views.py:

from django.contrib.auth.models import User
from django.views.decorators.csrf import csrf_exempt
from twilio.rest import Client as TwilioClient
from .models import UserProfile, PhoneVerification
import os
import os
import json
from django.views.decorators.csrf import csrf_exempt
from .models import AppUser, OTPCode

from .models import Route, Stop, Bus, Ticket, BusArrival, RouteStop


def home(request):
    """Main dashboard view - similar to Chalo app home screen."""
    recent_tickets = []
    if request.user.is_authenticated:
        recent_tickets = Ticket.objects.filter(
            user=request.user, status='active'
        ).select_related('route', 'from_stop', 'to_stop')[:3]

    popular_routes = Route.objects.filter(is_active=True)[:6]
    active_buses = Bus.objects.filter(status='active').count()

    context = {
        'recent_tickets': recent_tickets,
        'popular_routes': popular_routes,
        'active_buses': active_buses,
    }
    return render(request, 'transit/home.html', context)


def route_map(request, route_id=None):
    """Live bus tracking map view."""
    routes = Route.objects.filter(is_active=True)
    selected_route = None
    stops = []

    if route_id:
        selected_route = get_object_or_404(Route, id=route_id)
        stops = RouteStop.objects.filter(
            route=selected_route
        ).select_related('stop').order_by('order')

    context = {
        'routes': routes,
        'selected_route': selected_route,
        'stops': stops,
    }
    return render(request, 'transit/map.html', context)


def route_list(request):
    """All routes listing."""
    routes = Route.objects.filter(is_active=True).prefetch_related('buses')
    context = {'routes': routes}
    return render(request, 'transit/routes.html', context)


def route_detail(request, route_number):
    """Single route detail with stops and live buses."""
    route = get_object_or_404(Route, route_number=route_number, is_active=True)
    stops = RouteStop.objects.filter(route=route).select_related('stop').order_by('order')
    active_buses = Bus.objects.filter(route=route, status='active')

    context = {
        'route': route,
        'stops': stops,
        'active_buses': active_buses,
    }
    return render(request, 'transit/route_detail.html', context)


def buy_ticket(request):
    """Ticket purchase page - product selection."""
    routes = Route.objects.filter(is_active=True)
    ticket_products = [
        {
            'type': 'single',
            'name': 'Mobile Ticket',
            'description': 'Forget cash and travel hassle free with mobile ticket.',
            'price': 2.50,
            'is_new': False,
        },
        {
            'type': 'super_saver',
            'name': 'Super Saver Plan',
            'description': 'Cheapest way to travel in the city.',
            'price': 35.00,
            'is_new': True,
        },
        {
            'type': 'senior_saver',
            'name': 'Senior Citizen Super Saver Plan',
            'description': 'Discounted Super Saver plans for Senior Citizens.',
            'price': 20.00,
            'is_new': True,
        },
        {
            'type': 'unlimited',
            'name': 'Unlimited Rides Pass',
            'description': 'Enjoy unlimited trips across the city.',
            'price': 65.00,
            'is_new': False,
        },
        {
            'type': 'student',
            'name': 'Student Pass',
            'description': 'Discounted passes for students.',
            'price': 25.00,
            'is_new': False,
        },
        {
            'type': 'concession',
            'name': 'Special Concession Pass',
            'description': 'Passes with concessions for specially abled, reporters etc.',
            'price': 15.00,
            'is_new': False,
        },
    ]

    recent_purchases = []
    if request.user.is_authenticated:
        recent_purchases = Ticket.objects.filter(
            user=request.user
        ).select_related('route', 'from_stop', 'to_stop').order_by('-purchased_at')[:3]

    context = {
        'ticket_products': ticket_products,
        'routes': routes,
        'recent_purchases': recent_purchases,
    }
    return render(request, 'transit/buy_ticket.html', context)


@login_required
def my_tickets(request):
    """User's ticket wallet."""
    active_tickets = Ticket.objects.filter(
        user=request.user, status='active'
    ).select_related('route', 'from_stop', 'to_stop')
    past_tickets = Ticket.objects.filter(
        user=request.user, status__in=['used', 'expired']
    ).select_related('route', 'from_stop', 'to_stop')[:10]

    context = {
        'active_tickets': active_tickets,
        'past_tickets': past_tickets,
    }
    return render(request, 'transit/my_tickets.html', context)


# ─── API Endpoints ────────────────────────────────────────────────

def api_buses(request):
    """Return live bus locations as JSON for map updates."""
    route_id = request.GET.get('route_id')
    buses = Bus.objects.filter(status='active').select_related('route')
    if route_id:
        buses = buses.filter(route_id=route_id)

    data = []
    for bus in buses:
        if bus.latitude and bus.longitude:
            data.append({
                'id': bus.id,
                'bus_number': bus.bus_number,
                'route': bus.route.route_number if bus.route else None,
                'route_name': bus.route.name if bus.route else None,
                'lat': float(bus.latitude),
                'lng': float(bus.longitude),
                'speed': bus.speed,
                'heading': bus.heading,
                'occupancy': bus.occupancy_percent,
                'has_ac': bus.has_ac,
                'last_updated': bus.last_updated.isoformat(),
            })
    return JsonResponse({'buses': data})


def api_arrivals(request, stop_id):
    """Return upcoming bus arrivals for a stop."""
    stop = get_object_or_404(Stop, id=stop_id)
    arrivals = BusArrival.objects.filter(
        stop=stop,
        estimated_arrival__gte=timezone.now()
    ).select_related('bus', 'route').order_by('estimated_arrival')[:5]

    data = []
    for arrival in arrivals:
        minutes_away = int((arrival.estimated_arrival - timezone.now()).total_seconds() / 60)
        data.append({
            'bus_number': arrival.bus.bus_number,
            'route': arrival.route.route_number,
            'route_name': arrival.route.name,
            'minutes_away': max(0, minutes_away),
            'estimated_arrival': arrival.estimated_arrival.isoformat(),
        })
    return JsonResponse({'stop': stop.name, 'arrivals': data})


def api_route_stops(request, route_id):
    """Return stops for a route as JSON."""
    route = get_object_or_404(Route, id=route_id)
    route_stops = RouteStop.objects.filter(route=route).select_related('stop').order_by('order')

    data = {
        'route_number': route.route_number,
        'route_name': route.name,
        'color': route.color,
        'stops': [
            {
                'id': rs.stop.id,
                'name': rs.stop.name,
                'lat': float(rs.stop.latitude),
                'lng': float(rs.stop.longitude),
                'order': rs.order,
                'eta_minutes': rs.estimated_minutes_from_start,
            }
            for rs in route_stops
        ]
    }
    return JsonResponse(data)


@require_http_methods(['POST'])
def api_update_bus_location(request):
    """GPS device endpoint to update bus location (used by Raspberry Pi trackers)."""
    try:
        payload = json.loads(request.body)
        bus_number = payload.get('bus_number')
        lat = payload.get('lat')
        lng = payload.get('lng')
        speed = payload.get('speed', 0)
        heading = payload.get('heading', 0)

        bus = get_object_or_404(Bus, bus_number=bus_number)
        bus.latitude = lat
        bus.longitude = lng
        bus.speed = speed
        bus.heading = heading
        bus.status = 'active'
        bus.save(update_fields=['latitude', 'longitude', 'speed', 'heading', 'status', 'last_updated'])

        return JsonResponse({'status': 'ok', 'bus': bus_number})
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)}, status=400)


def send_otp_via_twilio(phone_number, otp_code):
    """Send OTP SMS using Twilio. Configure credentials in settings.py or env vars."""
    import os
    from twilio.rest import Client as TwilioClient

    account_sid = os.environ.get('TWILIO_ACCOUNT_SID')
    auth_token  = os.environ.get('TWILIO_AUTH_TOKEN')
    from_number = os.environ.get('TWILIO_PHONE_NUMBER')  # e.g. +12345678900

    client = TwilioClient(account_sid, auth_token)
    client.messages.create(
        body=f"Your LetsGo verification code is: {otp_code}. Valid for 10 minutes.",
        from_=from_number,
        to=phone_number,
    )


# ─── API: Register (username + phone) ────────────────────────────

@csrf_exempt
@require_http_methods(['POST'])
def api_register(request):
    try:
        payload      = json.loads(request.body)
        username     = payload.get('username', '').strip()
        phone_number = payload.get('phone_number', '').strip()

        if not username or not phone_number:
            return JsonResponse({'error': 'Username and phone number are required'}, status=400)

        # Try to find existing user by phone number
        existing = AppUser.objects.filter(phone_number=phone_number).first()
        if existing:
            # Phone already registered — just log them in
            existing.username = username
            existing.save()
            return JsonResponse({
                'success': True,
                'user': {
                    'id':           existing.id,
                    'username':     existing.username,
                    'phone_number': existing.phone_number,
                }
            })

        # Check if username is taken by a different phone
        if AppUser.objects.filter(username=username).exists():
            return JsonResponse({'error': 'Username already taken, please choose another'}, status=409)

        # Create new user
        user = AppUser.objects.create(username=username, phone_number=phone_number)
        return JsonResponse({
            'success': True,
            'user': {
                'id':           user.id,
                'username':     user.username,
                'phone_number': user.phone_number,
            }
        })

    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)
# ─── API: Verify OTP ──────────────────────────────────────────────

@csrf_exempt
@require_http_methods(['POST'])
def api_verify_otp(request):
    """
    Step 2 — Verify the OTP code sent via Twilio.

    POST /api/verify-otp/
    Body: { "phone_number": "+13451234567", "otp_code": "123456" }
    """
    try:
        payload      = json.loads(request.body)
        phone_number = payload.get('phone_number', '').strip()
        otp_code     = payload.get('otp_code', '').strip()

        if not phone_number or not otp_code:
            return JsonResponse({'error': 'Phone number and OTP code are required'}, status=400)

        # Find the latest unused OTP for this phone
        verification = PhoneVerification.objects.filter(
            phone_number=phone_number,
            otp_code=otp_code,
            is_used=False,
        ).order_by('-created_at').first()

        if not verification:
            return JsonResponse({'error': 'Invalid verification code'}, status=401)

        if not verification.is_valid():
            return JsonResponse({'error': 'Verification code has expired. Please request a new one.'}, status=401)

        # Mark OTP as used
        verification.is_used = True
        verification.save()

        # Mark user as verified
        try:
            profile = UserProfile.objects.get(phone_number=phone_number)
            profile.is_verified = True
            profile.save()

            return JsonResponse({
                'success': True,
                'message': 'Phone verified successfully',
                'user': {
                    'id':           profile.user.id,
                    'username':     profile.user.username,
                    'phone_number': profile.phone_number,
                    'is_verified':  True,
                }
            })
        except UserProfile.DoesNotExist:
            return JsonResponse({'error': 'User not found'}, status=404)

    except Exception as e:
        return JsonResponse({'error': str(e)}, status=400)


# ─── API: Resend OTP ──────────────────────────────────────────────

@csrf_exempt
@require_http_methods(['POST'])
def api_resend_otp(request):
    """
    Resend OTP to a phone number.

    POST /api/resend-otp/
    Body: { "phone_number": "+13451234567" }
    """
    try:
        payload      = json.loads(request.body)
        phone_number = payload.get('phone_number', '').strip()

        if not phone_number:
            return JsonResponse({'error': 'Phone number is required'}, status=400)

        if not UserProfile.objects.filter(phone_number=phone_number).exists():
            return JsonResponse({'error': 'Phone number not registered'}, status=404)

        otp = PhoneVerification.generate_otp()
        PhoneVerification.objects.create(phone_number=phone_number, otp_code=otp)

        send_otp_via_twilio(phone_number, otp)

        return JsonResponse({'success': True, 'message': 'New code sent'})

    except Exception as e:
        return JsonResponse({'error': str(e)}, status=400)


# ─── API: Login (returning user) ──────────────────────────────────

@csrf_exempt
@require_http_methods(['POST'])
def api_login(request):
    """
    Login for already-verified users.
    Sends a fresh OTP to confirm identity.

    POST /api/login/
    Body: { "username": "john", "phone_number": "+13451234567" }
    """
    try:
        payload      = json.loads(request.body)
        username     = payload.get('username', '').strip()
        phone_number = payload.get('phone_number', '').strip()

        if not username or not phone_number:
            return JsonResponse({'error': 'Username and phone number are required'}, status=400)

        try:
            user    = User.objects.get(username=username)
            profile = UserProfile.objects.get(user=user, phone_number=phone_number)
        except (User.DoesNotExist, UserProfile.DoesNotExist):
            return JsonResponse({'error': 'Invalid username or phone number'}, status=401)

        if not profile.is_verified:
            return JsonResponse({'error': 'Account not verified. Please complete verification.'}, status=403)

        # Send OTP for login confirmation
        otp = PhoneVerification.generate_otp()
        PhoneVerification.objects.create(phone_number=phone_number, otp_code=otp)
        send_otp_via_twilio(phone_number, otp)

        return JsonResponse({
            'success': True,
            'message': f'Verification code sent to {phone_number}',
            'phone_number': phone_number,
        })

    except Exception as e:
        return JsonResponse({'error': str(e)}, status=400)


def _send_sms(phone_number, code):
    from twilio.rest import Client as TwilioClient
    client = TwilioClient(
        os.environ['TWILIO_ACCOUNT_SID'],
        os.environ['TWILIO_AUTH_TOKEN'],
    )
    client.messages.create(
        body=f"Your verification code is: {code}. Valid for 10 minutes.",
        from_=os.environ['TWILIO_PHONE_NUMBER'],
        to=phone_number,
    )


@csrf_exempt
@require_http_methods(['POST'])
def api_send_otp(request):
    try:
        payload      = json.loads(request.body)
        username     = payload.get('username', '').strip()
        phone_number = payload.get('phone_number', '').strip()

        if not username or not phone_number:
            return JsonResponse({'error': 'username and phone_number are required'}, status=400)

        user, created = AppUser.objects.get_or_create(
            phone_number=phone_number,
            defaults={'username': username}
        )
        if not created:
            user.username = username
            user.save()

        code = OTPCode.generate()
        OTPCode.objects.create(phone_number=phone_number, code=code)
        _send_sms(phone_number, code)

        return JsonResponse({'success': True, 'message': 'Code sent'})

    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)


@csrf_exempt
@require_http_methods(['POST'])
def api_verify_otp(request):
    try:
        payload      = json.loads(request.body)
        phone_number = payload.get('phone_number', '').strip()
        otp_code     = payload.get('otp_code', '').strip()

        if not phone_number or not otp_code:
            return JsonResponse({'error': 'phone_number and otp_code are required'}, status=400)

        record = OTPCode.objects.filter(
            phone_number=phone_number,
            code=otp_code,
            is_used=False,
        ).order_by('-created_at').first()

        if not record or not record.is_valid():
            return JsonResponse({'error': 'Invalid or expired code'}, status=401)

        record.is_used = True
        record.save()

        AppUser.objects.filter(phone_number=phone_number).update(is_verified=True)
        user = AppUser.objects.get(phone_number=phone_number)

        return JsonResponse({
            'success': True,
            'user': {
                'id':           user.id,
                'username':     user.username,
                'phone_number': user.phone_number,
            }
        })

    except Exception as e:
        return JsonResponse({'error': str(e)}, status=500)
