import json
from datetime import datetime, timedelta
from decimal import Decimal, InvalidOperation

import requests
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.models import User
from django.db import IntegrityError, connection
from django.db.models import Q
from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_http_methods, require_POST

from .models import DeliveryHistory, DeliveryStatus, Package, ServiceType
from .simulation import (
    HOLD_REASON_TEMPLATES,
    ROUTE_PRESETS,
    advance_to_next_stop,
    evaluate_package_state,
    generate_tracking_number,
    pause_package,
    populate_simulated_history,
    resume_package,
)


def _serialize_state_for_client(package, state):
    """Build JSON-safe telemetry dictionary for the live Leaflet map & polling API."""
    waypoints = []
    for wp in state['waypoints']:
        waypoints.append({
            'city': wp['city'],
            'short_city': wp['short_city'],
            'lat': wp['lat'],
            'lon': wp['lon'],
            'passed': wp['passed'],
            'title': wp['title'],
            'status': wp['status'],
            'scheduled_at': wp['scheduled_at'].strftime('%b %d, %H:%M UTC') if wp.get('scheduled_at') else '',
        })

    events = []
    for ev in state['visible_events']:
        events.append({
            'id': ev.id,
            'city': ev.city,
            'title': ev.title or ev.get_status_display(),
            'status': ev.status,
            'status_display': ev.get_status_display(),
            'notes': ev.notes,
            'is_hold_event': ev.is_hold_event,
            'is_manual': ev.is_manual,
            'timestamp_display': ev.effective_time.strftime('%b %d, %Y · %H:%M UTC') if ev.effective_time else '',
        })

    return {
        'tracking_number': package.tracking_number,
        'effective_status': state['effective_status'],
        'effective_status_display': state['effective_status_display'],
        'is_paused': state['is_paused'],
        'pause_reason': state['pause_reason'],
        'paused_at_display': state['paused_at'].strftime('%b %d, %Y · %H:%M UTC') if state['paused_at'] else '',
        'origin_city': state['origin_city'],
        'origin_short': state['origin_short'],
        'origin_code': state['origin_code'],
        'destination_city': state['destination_city'],
        'destination_short': state['destination_short'],
        'destination_code': state['destination_code'],
        'current_city': state['current_city'],
        'current_short': state['current_short'],
        'active_leg_label': state['active_leg_label'],
        'next_stop_city': state['next_stop_city'],
        'next_stop_display': state['next_stop_at'].strftime('%b %d, %H:%M UTC') if state['next_stop_at'] else '',
        'live_lat': state['live_lat'],
        'live_lon': state['live_lon'],
        'progress_percent': state['progress_percent'],
        'milestone_stage': state['milestone_stage'],
        'total_km': state['total_km'],
        'remaining_km': state['remaining_km'],
        'estimated_delivery_display': package.estimated_delivery.strftime('%b %d, %Y · %H:%M UTC') if package.estimated_delivery else '',
        'estimated_delivery_short': package.estimated_delivery.strftime('%b %d, %Y') if package.estimated_delivery else '',
        'completed_arc': state['completed_arc'],
        'remaining_arc': state['remaining_arc'],
        'waypoints': waypoints,
        'events': events,
    }


def geocode_city(city):
    """Use Nominatim API with compliant User-Agent to resolve city -> (lat, lon)."""
    if not city:
        return None, None
    url = 'https://nominatim.openstreetmap.org/search'
    params = {'q': city, 'format': 'json', 'limit': 1}
    headers = {'User-Agent': 'ContinentalPrivateDelivery/1.0 (dispatch@continentalprivatedelivery.com)'}
    try:
        response = requests.get(url, params=params, headers=headers, timeout=8)
        if response.status_code == 200 and response.json():
            data = response.json()[0]
            return float(data['lat']), float(data['lon'])
    except requests.RequestException:
        pass
    return None, None


def login_view(request):
    if request.user.is_authenticated:
        return redirect('list_packages')

    if request.method == 'POST':
        identifier = (request.POST.get('email') or '').strip()
        password = request.POST.get('password') or ''

        user_obj = User.objects.filter(email__iexact=identifier).first()
        if not user_obj:
            user_obj = User.objects.filter(username__iexact=identifier).first()

        user = authenticate(request, username=user_obj.username, password=password) if user_obj else None
        if user is not None:
            login(request, user)
            next_url = request.GET.get('next')
            if next_url and next_url.startswith('/'):
                return redirect(next_url)
            return redirect('list_packages')
        messages.error(request, "Invalid credentials. Check your email or username and password.")

    return render(request, 'login.html')


@login_required
def admin_logout_view(request):
    logout(request)
    return redirect('login')


@never_cache
@require_http_methods(['GET', 'HEAD'])
def health_check_view(request):
    """Lightweight health & keep-alive endpoint supporting GET and HEAD."""
    db_ok = True
    try:
        with connection.cursor() as cursor:
            cursor.execute('SELECT 1')
            cursor.fetchone()
    except Exception:
        db_ok = False

    status_code = 200 if db_ok else 503
    if request.method == 'HEAD':
        return HttpResponse(status=status_code)

    return JsonResponse(
        {
            'status': 'ok' if db_ok else 'degraded',
            'service': 'continental-private-delivery',
            'database': 'ok' if db_ok else 'error',
            'timestamp': timezone.now().isoformat(),
        },
        status=status_code,
    )


def track_package_view(request):
    corridors = [
        {
            'key': key,
            'short': data['short'],
            'label': data['label'],
            'origin': data['origin']['city'],
            'destination': data['destination']['city'],
            'origin_code': data['origin']['code'],
            'dest_code': data['destination']['code'],
            'days': data['default_days'],
        }
        for key, data in list(ROUTE_PRESETS.items())[:5]
    ]
    return render(
        request,
        'tracking/track_package.html',
        {'corridors': corridors},
    )


def package_results_view(request):
    tracking_number = (request.GET.get('tracking_number') or '').strip()
    if not tracking_number:
        return render(
            request,
            'tracking/track_package.html',
            {'error': 'Enter a tracking number or scan a waybill QR code to locate your consignment.'},
        )

    package = Package.objects.filter(tracking_number__iexact=tracking_number).first()
    if package:
        return redirect('track_detail', tracking_number=package.tracking_number)

    return render(
        request,
        'tracking/track_package.html',
        {
            'error': f'No consignment matched "{tracking_number}". Verify the waybill number and try again.',
            'tracking_number': tracking_number,
        },
    )


def track_detail_view(request, tracking_number):
    cleaned = tracking_number.strip()
    package = Package.objects.prefetch_related('history').filter(tracking_number__iexact=cleaned).first()
    if not package:
        return render(
            request,
            'tracking/track_package.html',
            {
                'error': f'No consignment matched "{cleaned}". Verify the waybill number and try again.',
                'tracking_number': cleaned,
            },
            status=404,
        )

    state = evaluate_package_state(package, sync_db=True)
    payload = _serialize_state_for_client(package, state)
    share_url = request.build_absolute_uri(reverse('track_detail', args=[package.tracking_number]))
    api_url = reverse('api_package_live', args=[package.tracking_number])

    return render(
        request,
        'tracking/package_details.html',
        {
            'package': package,
            'state': state,
            'telemetry_json': json.dumps(payload),
            'share_url': share_url,
            'api_url': api_url,
            'hold_templates': HOLD_REASON_TEMPLATES,
        },
    )


def package_waybill_view(request, tracking_number):
    package = get_object_or_404(Package.objects.prefetch_related('history'), tracking_number__iexact=tracking_number.strip())
    state = evaluate_package_state(package, sync_db=True)
    track_url = request.build_absolute_uri(reverse('track_detail', args=[package.tracking_number]))
    return render(
        request,
        'tracking/waybill.html',
        {
            'package': package,
            'state': state,
            'track_url': track_url,
        },
    )


def api_package_live(request, tracking_number):
    package = Package.objects.prefetch_related('history').filter(tracking_number__iexact=tracking_number.strip()).first()
    if not package:
        return JsonResponse({'error': 'Not found'}, status=404)
    state = evaluate_package_state(package, sync_db=True)
    return JsonResponse(_serialize_state_for_client(package, state))


@login_required
def list_packages_view(request):
    query = (request.GET.get('q') or '').strip()
    status_filter = (request.GET.get('status') or 'ALL').upper()

    all_packages = list(Package.objects.prefetch_related('history').order_by('-created_at', '-id'))
    enriched = []
    counts = {'total': 0, 'active': 0, 'on_hold': 0, 'delivered': 0}

    for pkg in all_packages:
        state = evaluate_package_state(pkg, sync_db=True)
        counts['total'] += 1
        eff = state['effective_status']
        if pkg.is_paused or eff in (DeliveryStatus.ON_HOLD, DeliveryStatus.DELAYED):
            counts['on_hold'] += 1
            bucket = 'ON_HOLD'
        elif eff == DeliveryStatus.DELIVERED:
            counts['delivered'] += 1
            bucket = 'DELIVERED'
        else:
            counts['active'] += 1
            bucket = 'ACTIVE'

        if query:
            haystack = ' '.join([
                pkg.tracking_number,
                state['origin_city'],
                state['destination_city'],
                state['current_city'],
                pkg.sender_name,
                pkg.recipient_name,
                pkg.package_description,
            ]).lower()
            if query.lower() not in haystack:
                continue

        if status_filter in ('ACTIVE', 'ON_HOLD', 'DELIVERED') and bucket != status_filter:
            continue

        pkg.live = state
        pkg.view_url = request.build_absolute_uri(reverse('track_detail', args=[pkg.tracking_number]))
        pkg.waybill_url = reverse('package_waybill', args=[pkg.tracking_number])
        enriched.append(pkg)

    return render(
        request,
        'tracking/list_packages.html',
        {
            'packages': enriched,
            'counts': counts,
            'query': query,
            'status_filter': status_filter,
            'hold_templates': HOLD_REASON_TEMPLATES,
        },
    )


def _parse_float(value):
    if value is None or str(value).strip() == '':
        return None
    try:
        return float(value)
    except (ValueError, TypeError):
        return None


def _parse_decimal(value):
    if value is None or str(value).strip() == '':
        return None
    try:
        return Decimal(str(value).strip())
    except InvalidOperation:
        return None


@login_required
def create_package(request):
    presets_json = json.dumps(ROUTE_PRESETS)

    if request.method == 'POST':
        tracking_number = (request.POST.get('tracking_number') or '').strip().upper() or generate_tracking_number()
        preset_key = (request.POST.get('route_preset') or '').strip()

        origin_city = (request.POST.get('origin_city') or '').strip()
        destination_city = (request.POST.get('destination_city') or '').strip()

        orig_lat = _parse_float(request.POST.get('origin_latitude'))
        orig_lon = _parse_float(request.POST.get('origin_longitude'))
        dest_lat = _parse_float(request.POST.get('destination_latitude'))
        dest_lon = _parse_float(request.POST.get('destination_longitude'))

        # Fallback geocode if coordinates weren't picked from dropdown
        if origin_city and (orig_lat is None or orig_lon is None):
            orig_lat, orig_lon = geocode_city(origin_city)
        if destination_city and (dest_lat is None or dest_lon is None):
            dest_lat, dest_lon = geocode_city(destination_city)

        # Duration calculation (supports days, hours, or fast-test minutes)
        try:
            duration_value = max(1, int(request.POST.get('duration_value') or 3))
        except ValueError:
            duration_value = 3
        duration_unit = request.POST.get('duration_unit') or 'days'
        unit_multipliers = {'minutes': 1, 'hours': 60, 'days': 1440}
        duration_minutes = duration_value * unit_multipliers.get(duration_unit, 1440)

        auto_simulate = request.POST.get('auto_simulate', 'on') == 'on'
        service_type = request.POST.get('service_type') or ServiceType.PRIVATE_AIR
        sender_name = (request.POST.get('sender_name') or '').strip()
        recipient_name = (request.POST.get('recipient_name') or '').strip()
        recipient_contact = (request.POST.get('recipient_contact') or '').strip()
        package_description = (request.POST.get('package_description') or '').strip()
        weight_kg = _parse_decimal(request.POST.get('weight_kg'))
        try:
            pieces = max(1, int(request.POST.get('pieces') or 1))
        except ValueError:
            pieces = 1

        if Package.objects.filter(tracking_number__iexact=tracking_number).exists():
            error = f'Tracking number "{tracking_number}" already exists. Choose another or regenerate.'
        elif not origin_city or not destination_city:
            error = 'Provide both an origin city and a destination city (or select a corridor preset).'
        elif orig_lat is None or orig_lon is None:
            error = f'Could not resolve coordinates for origin "{origin_city}". Pick a suggestion from the dropdown.'
        elif dest_lat is None or dest_lon is None:
            error = f'Could not resolve coordinates for destination "{destination_city}". Pick a suggestion from the dropdown.'
        else:
            now = timezone.now()
            try:
                package = Package.objects.create(
                    tracking_number=tracking_number,
                    status=DeliveryStatus.PICKED_UP if auto_simulate else DeliveryStatus.PENDING,
                    origin_city=origin_city,
                    origin_latitude=Decimal(f"{orig_lat:.6f}"),
                    origin_longitude=Decimal(f"{orig_lon:.6f}"),
                    current_city=origin_city,
                    latitude=Decimal(f"{orig_lat:.6f}"),
                    longitude=Decimal(f"{orig_lon:.6f}"),
                    destination_city=destination_city,
                    destination_latitude=Decimal(f"{dest_lat:.6f}"),
                    destination_longitude=Decimal(f"{dest_lon:.6f}"),
                    sender_name=sender_name,
                    recipient_name=recipient_name,
                    recipient_contact=recipient_contact,
                    package_description=package_description,
                    weight_kg=weight_kg,
                    pieces=pieces,
                    service_type=service_type,
                    route_preset=preset_key,
                    auto_simulate=auto_simulate,
                    started_at=now,
                    duration_minutes=duration_minutes,
                    estimated_delivery=now + timedelta(minutes=duration_minutes),
                )
            except IntegrityError:
                error = f'Tracking number "{tracking_number}" is already taken.'
            else:
                if auto_simulate:
                    populate_simulated_history(package, preset_key=preset_key, start_time=now)
                    messages.success(
                        request,
                        f'Consignment {package.tracking_number} launched ({duration_value} {duration_unit} live corridor).',
                    )
                    return redirect('track_detail', tracking_number=package.tracking_number)
                else:
                    messages.success(request, f'Consignment {package.tracking_number} created. Add its first checkpoint.')
                    return redirect('add_delivery_history', package_id=package.id)

        return render(
            request,
            'tracking/create_package.html',
            {
                'error': error,
                'suggested_tracking': tracking_number,
                'presets': ROUTE_PRESETS,
                'presets_json': presets_json,
                'service_choices': ServiceType.choices,
                'form_data': request.POST,
            },
        )

    return render(
        request,
        'tracking/create_package.html',
        {
            'suggested_tracking': generate_tracking_number(),
            'presets': ROUTE_PRESETS,
            'presets_json': presets_json,
            'service_choices': ServiceType.choices,
            'form_data': {},
        },
    )


@login_required
def edit_package(request, package_id):
    package = get_object_or_404(Package, id=package_id)

    if request.method == 'POST':
        package.sender_name = (request.POST.get('sender_name') or '').strip()
        package.recipient_name = (request.POST.get('recipient_name') or '').strip()
        package.recipient_contact = (request.POST.get('recipient_contact') or '').strip()
        package.package_description = (request.POST.get('package_description') or '').strip()
        package.weight_kg = _parse_decimal(request.POST.get('weight_kg'))
        try:
            package.pieces = max(1, int(request.POST.get('pieces') or package.pieces or 1))
        except ValueError:
            pass

        service_type = request.POST.get('service_type')
        if service_type in dict(ServiceType.choices):
            package.service_type = service_type

        est_str = (request.POST.get('estimated_delivery') or '').strip()
        if est_str:
            try:
                parsed = datetime.strptime(est_str, '%Y-%m-%dT%H:%M')
                package.estimated_delivery = timezone.make_aware(parsed, timezone.get_current_timezone())
            except ValueError:
                pass

        if package.is_paused and request.POST.get('pause_reason') is not None:
            package.pause_reason = (request.POST.get('pause_reason') or '').strip()

        package.save()
        messages.success(request, f'Updated consignment {package.tracking_number}.')
        return redirect('list_packages')

    return render(
        request,
        'tracking/edit_package.html',
        {
            'package': package,
            'service_choices': ServiceType.choices,
            'status_choices': DeliveryStatus.choices,
        },
    )


@login_required
@require_POST
def delete_package(request, package_id):
    package = get_object_or_404(Package, id=package_id)
    code = package.tracking_number
    package.delete()
    messages.success(request, f'Consignment {code} deleted permanently.')
    return redirect('list_packages')


@login_required
@require_POST
def hold_package_view(request, package_id):
    package = get_object_or_404(Package, id=package_id)
    reason = (request.POST.get('reason') or '').strip()
    hold_city = (request.POST.get('hold_city') or '').strip()

    if not reason:
        messages.error(request, 'Please provide a reason for stopping or holding the consignment.')
    else:
        pause_package(package, reason=reason, hold_city=hold_city or None)
        messages.warning(request, f'Consignment {package.tracking_number} stopped and placed on hold.')

    next_url = request.POST.get('next')
    if next_url and next_url.startswith('/'):
        return redirect(next_url)
    return redirect('list_packages')


@login_required
@require_POST
def resume_package_view(request, package_id):
    package = get_object_or_404(Package, id=package_id)
    note = (request.POST.get('resume_note') or '').strip()
    resume_package(package, resume_note=note)
    messages.success(request, f'Consignment {package.tracking_number} cleared and resumed transit.')

    next_url = request.POST.get('next')
    if next_url and next_url.startswith('/'):
        return redirect(next_url)
    return redirect('list_packages')


@login_required
@require_POST
def advance_package_view(request, package_id):
    package = get_object_or_404(Package, id=package_id)
    ok, msg = advance_to_next_stop(package)
    if ok:
        messages.success(request, f'{package.tracking_number}: {msg}')
    else:
        messages.warning(request, f'{package.tracking_number}: {msg}')

    next_url = request.POST.get('next')
    if next_url and next_url.startswith('/'):
        return redirect(next_url)
    return redirect('list_packages')


@login_required
def add_delivery_history(request, package_id):
    package = get_object_or_404(Package, id=package_id)
    delivery_status = package.status

    if request.method == 'POST':
        city = (request.POST.get('city') or '').strip()
        title = (request.POST.get('title') or '').strip()
        notes = (request.POST.get('notes') or '').strip()
        new_status = request.POST.get('delivery_status') or package.status
        is_hold = new_status in (DeliveryStatus.ON_HOLD, DeliveryStatus.DELAYED)

        lat = _parse_float(request.POST.get('latitude'))
        lon = _parse_float(request.POST.get('longitude'))
        if city and (lat is None or lon is None):
            lat, lon = geocode_city(city)

        if city and lat is not None and lon is not None:
            now = timezone.now()
            if is_hold:
                pause_package(
                    package,
                    reason=notes or title or 'Consignment held at checkpoint.',
                    hold_city=city,
                    now=now,
                )
            else:
                DeliveryHistory.objects.create(
                    package=package,
                    city=city,
                    latitude=Decimal(f"{lat:.6f}"),
                    longitude=Decimal(f"{lon:.6f}"),
                    scheduled_at=now,
                    status=new_status,
                    title=title or dict(DeliveryStatus.choices).get(new_status, 'Transit Checkpoint'),
                    notes=notes,
                    is_hold_event=False,
                    is_manual=True,
                )
                package.current_city = city
                package.latitude = Decimal(f"{lat:.6f}")
                package.longitude = Decimal(f"{lon:.6f}")
                package.status = new_status
                if new_status == DeliveryStatus.DELIVERED:
                    package.is_paused = False
                    package.pause_reason = ''
                package.save()

            messages.success(request, f'Checkpoint logged in {city} for {package.tracking_number}.')
            if 'add_more' in request.POST:
                return redirect('add_delivery_history', package_id=package.id)
            return redirect('track_detail', tracking_number=package.tracking_number)

        error = 'Enter a valid city (select from suggestions so coordinates resolve cleanly).'
        return render(
            request,
            'tracking/add_delivery_history.html',
            {
                'package': package,
                'error': error,
                'delivery_status': new_status,
                'status_choices': DeliveryStatus.choices,
                'hold_templates': HOLD_REASON_TEMPLATES,
            },
        )

    return render(
        request,
        'tracking/add_delivery_history.html',
        {
            'package': package,
            'delivery_status': delivery_status,
            'status_choices': DeliveryStatus.choices,
            'hold_templates': HOLD_REASON_TEMPLATES,
        },
    )
