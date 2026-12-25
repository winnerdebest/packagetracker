import math
import random
import string
from datetime import timedelta
from decimal import Decimal
from django.utils import timezone
from .models import Package, DeliveryHistory, DeliveryStatus


# Curated 1-click international corridors for Continental Private Delivery
ROUTE_PRESETS = {
    'china_usa': {
        'label': 'China → USA (Shanghai to New York)',
        'short': 'CN → US',
        'origin': {'city': 'Shanghai, China', 'code': 'PVG', 'lat': 31.2304, 'lon': 121.4737},
        'destination': {'city': 'New York, USA', 'code': 'JFK', 'lat': 40.7128, 'lon': -74.0060},
        'hubs': [
            {'city': 'Dubai Air Cargo Hub, UAE', 'code': 'DXB', 'lat': 25.2532, 'lon': 55.3657},
            {'city': 'Frankfurt Transit Gateway, Germany', 'code': 'FRA', 'lat': 50.0379, 'lon': 8.5622},
        ],
        'default_days': 3,
    },
    'china_europe': {
        'label': 'China → Europe (Shenzhen to London)',
        'short': 'CN → UK',
        'origin': {'city': 'Shenzhen, China', 'code': 'SZX', 'lat': 22.5431, 'lon': 114.0579},
        'destination': {'city': 'London, United Kingdom', 'code': 'LHR', 'lat': 51.5074, 'lon': -0.1278},
        'hubs': [
            {'city': 'Doha Priority Hub, Qatar', 'code': 'DOH', 'lat': 25.2731, 'lon': 51.6081},
            {'city': 'Frankfurt Customs Hub, Germany', 'code': 'FRA', 'lat': 50.0379, 'lon': 8.5622},
        ],
        'default_days': 3,
    },
    'china_frankfurt': {
        'label': 'China → Germany (Guangzhou to Frankfurt)',
        'short': 'CN → DE',
        'origin': {'city': 'Guangzhou, China', 'code': 'CAN', 'lat': 23.1291, 'lon': 113.2644},
        'destination': {'city': 'Frankfurt, Germany', 'code': 'FRA', 'lat': 50.1109, 'lon': 8.6821},
        'hubs': [
            {'city': 'Almaty Air Corridor, Kazakhstan', 'code': 'ALA', 'lat': 43.3521, 'lon': 77.0405},
            {'city': 'Istanbul International Hub, Turkey', 'code': 'IST', 'lat': 41.2753, 'lon': 28.7519},
        ],
        'default_days': 3,
    },
    'uk_usa': {
        'label': 'UK → USA (London to New York)',
        'short': 'UK → US',
        'origin': {'city': 'London, United Kingdom', 'code': 'LHR', 'lat': 51.5074, 'lon': -0.1278},
        'destination': {'city': 'New York, USA', 'code': 'JFK', 'lat': 40.7128, 'lon': -74.0060},
        'hubs': [
            {'city': 'Shannon Atlantic Hub, Ireland', 'code': 'SNN', 'lat': 52.7020, 'lon': -8.9248},
            {'city': 'Boston Logan Gateway, USA', 'code': 'BOS', 'lat': 42.3656, 'lon': -71.0096},
        ],
        'default_days': 2,
    },
    'dubai_paris': {
        'label': 'UAE → France (Dubai to Paris)',
        'short': 'AE → FR',
        'origin': {'city': 'Dubai, UAE', 'code': 'DXB', 'lat': 25.2048, 'lon': 55.2708},
        'destination': {'city': 'Paris, France', 'code': 'CDG', 'lat': 48.8566, 'lon': 2.3522},
        'hubs': [
            {'city': 'Istanbul Air Hub, Turkey', 'code': 'IST', 'lat': 41.2753, 'lon': 28.7519},
            {'city': 'Zurich Private Vault, Switzerland', 'code': 'ZRH', 'lat': 47.4582, 'lon': 8.5555},
        ],
        'default_days': 2,
    },
    'europe_nigeria': {
        'label': 'UK → Nigeria (London to Lagos)',
        'short': 'UK → NG',
        'origin': {'city': 'London, United Kingdom', 'code': 'LHR', 'lat': 51.5074, 'lon': -0.1278},
        'destination': {'city': 'Lagos, Nigeria', 'code': 'LOS', 'lat': 6.5244, 'lon': 3.3792},
        'hubs': [
            {'city': 'Paris Charles de Gaulle Hub, France', 'code': 'CDG', 'lat': 49.0097, 'lon': 2.5479},
            {'city': 'Casablanca Transit Hub, Morocco', 'code': 'CMN', 'lat': 33.3675, 'lon': -7.5898},
        ],
        'default_days': 3,
    },
    'usa_europe': {
        'label': 'USA → Switzerland (New York to Zurich)',
        'short': 'US → CH',
        'origin': {'city': 'New York, USA', 'code': 'JFK', 'lat': 40.7128, 'lon': -74.0060},
        'destination': {'city': 'Zurich, Switzerland', 'code': 'ZRH', 'lat': 47.3769, 'lon': 8.5417},
        'hubs': [
            {'city': 'London Heathrow Hub, UK', 'code': 'LHR', 'lat': 51.4700, 'lon': -0.4543},
            {'city': 'Paris CDG Gateway, France', 'code': 'CDG', 'lat': 49.0097, 'lon': 2.5479},
        ],
        'default_days': 2,
    },
}

# Global logistics hubs for automatic intermediate routing on custom Origin -> Destination pairs
GLOBAL_HUBS = [
    {'city': 'Dubai International Cargo Hub, UAE', 'lat': 25.2532, 'lon': 55.3657},
    {'city': 'Frankfurt Air Cargo Hub, Germany', 'lat': 50.0379, 'lon': 8.5622},
    {'city': 'Istanbul Global Hub, Turkey', 'lat': 41.2753, 'lon': 28.7519},
    {'city': 'Doha Priority Hub, Qatar', 'lat': 25.2731, 'lon': 51.6081},
    {'city': 'London Heathrow Hub, UK', 'lat': 51.4700, 'lon': -0.4543},
    {'city': 'Paris CDG Logistics Hub, France', 'lat': 49.0097, 'lon': 2.5479},
    {'city': 'Amsterdam Schiphol Hub, Netherlands', 'lat': 52.3105, 'lon': 4.7683},
    {'city': 'Zurich Private Transit Hub, Switzerland', 'lat': 47.4582, 'lon': 8.5555},
    {'city': 'Singapore Changi Cargo Hub, Singapore', 'lat': 1.3644, 'lon': 103.9915},
    {'city': 'Hong Kong International Hub, China', 'lat': 22.3080, 'lon': 113.9185},
    {'city': 'Tokyo Narita Cargo Hub, Japan', 'lat': 35.7720, 'lon': 140.3929},
    {'city': 'Almaty Air Corridor Hub, Kazakhstan', 'lat': 43.3521, 'lon': 77.0405},
    {'city': 'Casablanca Atlantic Hub, Morocco', 'lat': 33.3675, 'lon': -7.5898},
    {'city': 'Cairo Air Gateway, Egypt', 'lat': 30.1219, 'lon': 31.4056},
    {'city': 'New York JFK Gateway, USA', 'lat': 40.6413, 'lon': -73.7781},
    {'city': 'Chicago O\'Hare Cargo Hub, USA', 'lat': 41.9742, 'lon': -87.9073},
    {'city': 'Miami Americas Hub, USA', 'lat': 25.7959, 'lon': -80.2870},
    {'city': 'Toronto Pearson Hub, Canada', 'lat': 43.6777, 'lon': -79.6248},
    {'city': 'Sao Paulo Guarulhos Hub, Brazil', 'lat': -23.4356, 'lon': -46.4731},
    {'city': 'Johannesburg OR Tambo Hub, South Africa', 'lat': -26.1367, 'lon': 28.2411},
]

HOLD_REASON_TEMPLATES = [
    "Held at customs inspection pending commercial invoice verification.",
    "Temporary clearance hold — import duties and documentation under review.",
    "Security screening verification required at international transit hub.",
    "Air corridor rescheduled due to severe weather at destination hub.",
    "Awaiting consignee confirmation before private vault release.",
]


def generate_tracking_number(prefix='CPD'):
    """Generate a unique branded tracking number such as CPD-849201."""
    for _ in range(50):
        digits = ''.join(random.choices(string.digits, k=6))
        candidate = f"{prefix}-{digits}"
        if not Package.objects.filter(tracking_number=candidate).exists():
            return candidate
    suffix = ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))
    return f"{prefix}-{suffix}"


def short_city_name(full_name):
    if not full_name:
        return ''
    parts = [p.strip() for p in full_name.split(',') if p.strip()]
    if len(parts) >= 2:
        return f"{parts[0]}, {parts[-1]}"
    return parts[0] if parts else full_name


def city_code(city_name):
    if not city_name:
        return 'CPD'
    primary = city_name.split(',')[0].strip()
    known = {
        'shanghai': 'PVG', 'shenzhen': 'SZX', 'guangzhou': 'CAN', 'beijing': 'PEK',
        'hong kong': 'HKG', 'new york': 'JFK', 'los angeles': 'LAX', 'chicago': 'ORD',
        'miami': 'MIA', 'london': 'LHR', 'frankfurt': 'FRA', 'paris': 'CDG',
        'zurich': 'ZRH', 'amsterdam': 'AMS', 'dubai': 'DXB', 'doha': 'DOH',
        'istanbul': 'IST', 'lagos': 'LOS', 'abuja': 'ABV', 'singapore': 'SIN',
        'tokyo': 'NRT', 'toronto': 'YYZ', 'berlin': 'BER', 'madrid': 'MAD',
        'rome': 'FCO', 'johannesburg': 'JNB', 'nairobi': 'NBO', 'accra': 'ACC',
    }
    lower = primary.lower()
    for key, code in known.items():
        if key in lower:
            return code
    letters = ''.join(ch for ch in primary.upper() if ch.isalpha())
    return (letters[:3] or 'CPD').ljust(3, 'X')


def haversine_km(lat1, lon1, lat2, lon2):
    r = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2.0) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2.0) ** 2
    return r * 2.0 * math.atan2(math.sqrt(a), math.sqrt(max(0.0, 1.0 - a)))


def interpolate_great_circle(lat1, lon1, lat2, lon2, t):
    """Spherical linear interpolation between two lat/lon points for t in [0, 1]."""
    t = max(0.0, min(1.0, float(t)))
    if t == 0.0:
        return float(lat1), float(lon1)
    if t == 1.0:
        return float(lat2), float(lon2)

    phi1, lam1 = math.radians(lat1), math.radians(lon1)
    phi2, lam2 = math.radians(lat2), math.radians(lon2)

    x1 = math.cos(phi1) * math.cos(lam1)
    y1 = math.cos(phi1) * math.sin(lam1)
    z1 = math.sin(phi1)

    x2 = math.cos(phi2) * math.cos(lam2)
    y2 = math.cos(phi2) * math.sin(lam2)
    z2 = math.sin(phi2)

    dot = max(-1.0, min(1.0, x1 * x2 + y1 * y2 + z1 * z2))
    omega = math.acos(dot)
    if omega < 1e-6:
        return float(lat1 + (lat2 - lat1) * t), float(lon1 + (lon2 - lon1) * t)

    sin_omega = math.sin(omega)
    a = math.sin((1.0 - t) * omega) / sin_omega
    b = math.sin(t * omega) / sin_omega

    x = a * x1 + b * x2
    y = a * y1 + b * y2
    z = a * z1 + b * z2

    lat = math.degrees(math.atan2(z, math.sqrt(x * x + y * y)))
    lon = math.degrees(math.atan2(y, x))
    return round(lat, 6), round(lon, 6)


def generate_arc_points(lat1, lon1, lat2, lon2, steps=24):
    """Generate smooth curved geodesic points between two coordinates."""
    dist = haversine_km(lat1, lon1, lat2, lon2)
    if dist < 5:
        return [[round(float(lat1), 6), round(float(lon1), 6)], [round(float(lat2), 6), round(float(lon2), 6)]]

    points = []
    # Slight visual lift for continental/short legs so curves stay graceful on Mercator maps
    for i in range(steps + 1):
        t = i / steps
        lat, lon = interpolate_great_circle(lat1, lon1, lat2, lon2, t)
        points.append([lat, lon])
    return points


def unwrap_longitudes(coords):
    """Prevent horizontal map-wrap streaks when a route crosses the antimeridian."""
    if not coords:
        return []
    result = [[coords[0][0], coords[0][1]]]
    for lat, lon in coords[1:]:
        prev_lon = result[-1][1]
        adj_lon = lon
        while adj_lon - prev_lon > 180.0:
            adj_lon -= 360.0
        while adj_lon - prev_lon < -180.0:
            adj_lon += 360.0
        result.append([lat, adj_lon])
    return result


def pick_intermediate_hubs(origin_lat, origin_lon, dest_lat, dest_lon):
    """Select 1-2 realistic aviation transit hubs near the corridor between origin and destination."""
    direct_km = haversine_km(origin_lat, origin_lon, dest_lat, dest_lon)
    if direct_km < 600:
        return []

    if direct_km < 2400:
        mid_lat, mid_lon = interpolate_great_circle(origin_lat, origin_lon, dest_lat, dest_lon, 0.5)
        best = None
        best_score = 10**9
        for hub in GLOBAL_HUBS:
            d1 = haversine_km(origin_lat, origin_lon, hub['lat'], hub['lon'])
            d2 = haversine_km(hub['lat'], hub['lon'], dest_lat, dest_lon)
            if d1 < 200 or d2 < 200:
                continue
            detour = (d1 + d2) / max(direct_km, 1.0)
            if detour < 1.25:
                score = detour + haversine_km(mid_lat, mid_lon, hub['lat'], hub['lon']) / 5000.0
                if score < best_score:
                    best_score = score
                    best = hub
        if best:
            return [best]
        return [{'city': 'Regional Transit Sorting Hub', 'lat': mid_lat, 'lon': mid_lon}]

    # Long-haul: choose up to 2 well-spaced hubs along 1/3 and 2/3 of the corridor
    chosen = []
    for target_t in (0.35, 0.68):
        t_lat, t_lon = interpolate_great_circle(origin_lat, origin_lon, dest_lat, dest_lon, target_t)
        best = None
        best_dist = 10**9
        for hub in GLOBAL_HUBS:
            if any(c['city'] == hub['city'] for c in chosen):
                continue
            d_orig = haversine_km(origin_lat, origin_lon, hub['lat'], hub['lon'])
            d_dest = haversine_km(hub['lat'], hub['lon'], dest_lat, dest_lon)
            if d_orig < 350 or d_dest < 350:
                continue
            if (d_orig + d_dest) / direct_km > 1.38:
                continue
            dist_to_target = haversine_km(t_lat, t_lon, hub['lat'], hub['lon'])
            if dist_to_target < best_dist:
                best_dist = dist_to_target
                best = hub
        if best and best_dist < 2600:
            chosen.append(best)

    # Sort hubs by distance from origin so movement never zig-zags backwards
    chosen.sort(key=lambda h: haversine_km(origin_lat, origin_lon, h['lat'], h['lon']))
    if not chosen:
        m_lat, m_lon = interpolate_great_circle(origin_lat, origin_lon, dest_lat, dest_lon, 0.5)
        chosen.append({'city': 'International Air Corridor Hub', 'lat': m_lat, 'lon': m_lon})
    return chosen


def populate_simulated_history(package, preset_key=None, start_time=None):
    """Build scheduled transit checkpoints along origin -> hubs -> destination."""
    now = start_time or package.started_at or timezone.now()
    package.started_at = now
    duration_min = max(1, int(package.duration_minutes or 4320))
    total_delta = timedelta(minutes=duration_min)
    package.estimated_delivery = now + total_delta

    orig_lat = float(package.origin_latitude if package.origin_latitude is not None else package.latitude)
    orig_lon = float(package.origin_longitude if package.origin_longitude is not None else package.longitude)
    dest_lat = float(package.destination_latitude if package.destination_latitude is not None else orig_lat)
    dest_lon = float(package.destination_longitude if package.destination_longitude is not None else orig_lon)
    orig_city = package.origin_city or package.current_city
    dest_city = package.destination_city or orig_city

    hubs = []
    if preset_key and preset_key in ROUTE_PRESETS:
        hubs = ROUTE_PRESETS[preset_key]['hubs']
    else:
        hubs = pick_intermediate_hubs(orig_lat, orig_lon, dest_lat, dest_lon)

    # Clear existing non-manual scheduled checkpoints if rebuilding
    package.history.filter(is_manual=False).delete()

    # Construct 6 realistic milestones
    if len(hubs) >= 2:
        hub1, hub2 = hubs[0], hubs[1]
        stages = [
            (0.00, DeliveryStatus.PICKED_UP, orig_city, orig_lat, orig_lon,
             "Consignment Picked Up & Sealed",
             f"Collected by Continental Private Delivery courier in {short_city_name(orig_city)}. Security seal verified."),
            (0.14, DeliveryStatus.IN_TRANSIT, orig_city, orig_lat, orig_lon,
             "Cleared Export Customs & Departed",
             f"Export documentation cleared. Consignment departed {short_city_name(orig_city)} cargo terminal."),
            (0.42, DeliveryStatus.IN_TRANSIT, hub1['city'], hub1['lat'], hub1['lon'],
             "Arrived at International Transit Hub",
             f"Scanned at {hub1['city']}. Transferred to priority onward corridor."),
            (0.68, DeliveryStatus.CUSTOMS_CLEARANCE, hub2['city'], hub2['lat'], hub2['lon'],
             "Transit Gateway & Pre-Clearance",
             f"Processed through {hub2['city']}. Forward customs dossier transmitted to destination."),
            (0.86, DeliveryStatus.OUT_FOR_DELIVERY, dest_city, dest_lat, dest_lon,
             "Customs Cleared — Out for Private Handover",
             f"Arrived in {short_city_name(dest_city)} and cleared destination customs. Assigned to dedicated courier."),
            (1.00, DeliveryStatus.DELIVERED, dest_city, dest_lat, dest_lon,
             "Delivered & Signed",
             f"Private handover completed in {short_city_name(dest_city)}. Proof of custody logged."),
        ]
    elif len(hubs) == 1:
        hub1 = hubs[0]
        stages = [
            (0.00, DeliveryStatus.PICKED_UP, orig_city, orig_lat, orig_lon,
             "Consignment Picked Up & Sealed",
             f"Collected by Continental Private Delivery courier in {short_city_name(orig_city)}. Security seal verified."),
            (0.16, DeliveryStatus.IN_TRANSIT, orig_city, orig_lat, orig_lon,
             "Departed Origin Cargo Terminal",
             f"Export checks cleared. Departed {short_city_name(orig_city)} toward regional transit hub."),
            (0.48, DeliveryStatus.IN_TRANSIT, hub1['city'], hub1['lat'], hub1['lon'],
             "Processed at Transit Hub",
             f"Consignment inspected and routed onward via {hub1['city']}."),
            (0.74, DeliveryStatus.CUSTOMS_CLEARANCE, dest_city, dest_lat, dest_lon,
             "Arrived at Destination Customs",
             f"Reached {short_city_name(dest_city)} gateway. Customs inspection in progress."),
            (0.89, DeliveryStatus.OUT_FOR_DELIVERY, dest_city, dest_lat, dest_lon,
             "Out for Private Delivery",
             f"Released by customs in {short_city_name(dest_city)}. Dispatched with private courier."),
            (1.00, DeliveryStatus.DELIVERED, dest_city, dest_lat, dest_lon,
             "Delivered & Signed",
             f"Consignment safely delivered in {short_city_name(dest_city)}."),
        ]
    else:
        stages = [
            (0.00, DeliveryStatus.PICKED_UP, orig_city, orig_lat, orig_lon,
             "Consignment Picked Up & Sealed",
             f"Collected in {short_city_name(orig_city)} by dedicated Continental courier."),
            (0.30, DeliveryStatus.IN_TRANSIT, orig_city, orig_lat, orig_lon,
             "In Direct Private Transit",
             f"Direct dedicated dispatch en route to {short_city_name(dest_city)}."),
            (0.78, DeliveryStatus.OUT_FOR_DELIVERY, dest_city, dest_lat, dest_lon,
             "Arrived — Out for Final Handover",
             f"Courier has entered {short_city_name(dest_city)} delivery zone."),
            (1.00, DeliveryStatus.DELIVERED, dest_city, dest_lat, dest_lon,
             "Delivered & Signed",
             f"Private delivery completed in {short_city_name(dest_city)}."),
        ]

    created = []
    for idx, (frac, st, city, lat, lon, title, notes) in enumerate(stages, start=1):
        sched = now + timedelta(seconds=int(total_delta.total_seconds() * frac))
        created.append(
            DeliveryHistory.objects.create(
                package=package,
                city=city,
                latitude=Decimal(f"{lat:.6f}"),
                longitude=Decimal(f"{lon:.6f}"),
                scheduled_at=sched,
                status=st,
                title=title,
                notes=notes,
                is_manual=False,
                is_hold_event=False,
                sequence=idx,
            )
        )

    package.origin_city = orig_city
    package.origin_latitude = Decimal(f"{orig_lat:.6f}")
    package.origin_longitude = Decimal(f"{orig_lon:.6f}")
    package.current_city = orig_city
    package.latitude = Decimal(f"{orig_lat:.6f}")
    package.longitude = Decimal(f"{orig_lon:.6f}")
    package.status = DeliveryStatus.PICKED_UP
    package.save()
    return created


def _milestone_stage_for_status(status, progress):
    if status == DeliveryStatus.DELIVERED:
        return 5
    if status == DeliveryStatus.OUT_FOR_DELIVERY:
        return 4
    if status == DeliveryStatus.CUSTOMS_CLEARANCE:
        return 3
    if status in (DeliveryStatus.IN_TRANSIT, DeliveryStatus.ON_HOLD, DeliveryStatus.DELAYED):
        if progress >= 65:
            return 3
        return 2
    if status == DeliveryStatus.PICKED_UP:
        return 1
    return 0


def evaluate_package_state(package, now=None, sync_db=False):
    """
    Compute live simulated position, progress, unlocked checkpoints, curved arcs,
    and active status for a package without mutating future schedules.
    """
    real_now = now or timezone.now()
    effective_now = package.paused_at if (package.is_paused and package.paused_at) else real_now

    all_events = list(package.history.all())
    scheduled_events = sorted(
        [e for e in all_events if not e.is_manual and e.scheduled_at is not None],
        key=lambda e: (e.scheduled_at, e.sequence, e.id),
    )
    manual_events = [e for e in all_events if e.is_manual or e.scheduled_at is None]

    # Separate unlocked vs upcoming scheduled events
    unlocked_scheduled = [e for e in scheduled_events if e.scheduled_at <= effective_now]
    upcoming_scheduled = [e for e in scheduled_events if e.scheduled_at > effective_now]

    # Timeline visible to public: all unlocked scheduled + all manual events (hold/resume/manual)
    visible_events = sorted(
        unlocked_scheduled + manual_events,
        key=lambda e: (e.effective_time, e.id),
    )

    orig_lat = float(package.origin_latitude if package.origin_latitude is not None else package.latitude)
    orig_lon = float(package.origin_longitude if package.origin_longitude is not None else package.longitude)
    dest_lat = float(package.destination_latitude if package.destination_latitude is not None else package.latitude)
    dest_lon = float(package.destination_longitude if package.destination_longitude is not None else package.longitude)

    origin_city = package.origin_city or (scheduled_events[0].city if scheduled_events else package.current_city)
    destination_city = package.destination_city or package.current_city

    # Build distinct geographical waypoints along the planned corridor
    raw_waypoints = []
    if scheduled_events:
        for ev in scheduled_events:
            ev_lat, ev_lon = float(ev.latitude), float(ev.longitude)
            if not raw_waypoints or haversine_km(raw_waypoints[-1]['lat'], raw_waypoints[-1]['lon'], ev_lat, ev_lon) > 15:
                raw_waypoints.append({
                    'city': ev.city,
                    'short_city': short_city_name(ev.city),
                    'lat': ev_lat,
                    'lon': ev_lon,
                    'scheduled_at': ev.scheduled_at,
                    'passed': ev.scheduled_at <= effective_now,
                    'title': ev.title or ev.get_status_display(),
                    'status': ev.status,
                })
            else:
                # Same hub (e.g. pickup + export departure, or out for delivery + delivered)
                # Keep the latest scheduled_at/status info for arrival state
                raw_waypoints[-1]['passed'] = raw_waypoints[-1]['passed'] or (ev.scheduled_at <= effective_now)
                raw_waypoints[-1]['scheduled_at'] = ev.scheduled_at
                raw_waypoints[-1]['title'] = ev.title or raw_waypoints[-1]['title']
    else:
        # Legacy package without auto-scheduled stops
        raw_waypoints.append({
            'city': origin_city,
            'short_city': short_city_name(origin_city),
            'lat': orig_lat,
            'lon': orig_lon,
            'scheduled_at': package.created_at,
            'passed': True,
            'title': 'Origin / Last Scan',
            'status': package.status,
        })
        for ev in manual_events:
            ev_lat, ev_lon = float(ev.latitude), float(ev.longitude)
            if haversine_km(raw_waypoints[-1]['lat'], raw_waypoints[-1]['lon'], ev_lat, ev_lon) > 15:
                raw_waypoints.append({
                    'city': ev.city,
                    'short_city': short_city_name(ev.city),
                    'lat': ev_lat,
                    'lon': ev_lon,
                    'scheduled_at': ev.effective_time,
                    'passed': True,
                    'title': ev.title or 'Checkpoint',
                    'status': ev.status,
                })
        if package.destination_latitude is not None and package.destination_longitude is not None:
            if haversine_km(raw_waypoints[-1]['lat'], raw_waypoints[-1]['lon'], dest_lat, dest_lon) > 15:
                raw_waypoints.append({
                    'city': destination_city,
                    'short_city': short_city_name(destination_city),
                    'lat': dest_lat,
                    'lon': dest_lon,
                    'scheduled_at': package.estimated_delivery,
                    'passed': package.status == DeliveryStatus.DELIVERED,
                    'title': 'Destination',
                    'status': DeliveryStatus.DELIVERED,
                })

    # Determine live interpolated coordinates, progress, status, and current leg
    live_lat = float(package.latitude)
    live_lon = float(package.longitude)
    current_city = package.current_city
    active_leg_label = short_city_name(current_city)
    next_stop_city = None
    next_stop_at = None

    if scheduled_events and package.auto_simulate:
        first_time = scheduled_events[0].scheduled_at
        last_time = scheduled_events[-1].scheduled_at
        total_secs = max(1.0, (last_time - first_time).total_seconds())
        elapsed_secs = max(0.0, min(total_secs, (effective_now - first_time).total_seconds()))
        progress_percent = int(round((elapsed_secs / total_secs) * 100))

        if not unlocked_scheduled:
            # Before first scheduled stop
            first = scheduled_events[0]
            live_lat, live_lon = float(first.latitude), float(first.longitude)
            current_city = first.city
            effective_status = DeliveryStatus.PENDING
            next_stop_city = first.city
            next_stop_at = first.scheduled_at
            active_leg_label = f"Awaiting dispatch from {short_city_name(first.city)}"
        elif not upcoming_scheduled:
            # All scheduled stops passed -> Delivered!
            last = scheduled_events[-1]
            live_lat, live_lon = float(last.latitude), float(last.longitude)
            current_city = last.city
            effective_status = DeliveryStatus.DELIVERED
            progress_percent = 100
            active_leg_label = f"Delivered in {short_city_name(last.city)}"
        else:
            prev_ev = unlocked_scheduled[-1]
            next_ev = upcoming_scheduled[0]
            next_stop_city = next_ev.city
            next_stop_at = next_ev.scheduled_at
            seg_total = max(1.0, (next_ev.scheduled_at - prev_ev.scheduled_at).total_seconds())
            seg_elapsed = max(0.0, min(seg_total, (effective_now - prev_ev.scheduled_at).total_seconds()))
            seg_t = seg_elapsed / seg_total

            live_lat, live_lon = interpolate_great_circle(
                float(prev_ev.latitude), float(prev_ev.longitude),
                float(next_ev.latitude), float(next_ev.longitude),
                seg_t,
            )
            current_city = prev_ev.city
            effective_status = prev_ev.status
            if haversine_km(float(prev_ev.latitude), float(prev_ev.longitude), float(next_ev.latitude), float(next_ev.longitude)) > 30:
                active_leg_label = f"En route: {short_city_name(prev_ev.city)} → {short_city_name(next_ev.city)}"
            else:
                active_leg_label = f"In {short_city_name(prev_ev.city)}"
    else:
        effective_status = package.status
        progress_map = {
            DeliveryStatus.PENDING: 10,
            DeliveryStatus.PICKED_UP: 22,
            DeliveryStatus.IN_TRANSIT: 55,
            DeliveryStatus.CUSTOMS_CLEARANCE: 74,
            DeliveryStatus.OUT_FOR_DELIVERY: 88,
            DeliveryStatus.ON_HOLD: 50,
            DeliveryStatus.DELAYED: 50,
            DeliveryStatus.DELIVERED: 100,
        }
        progress_percent = progress_map.get(effective_status, 35)
        active_leg_label = short_city_name(current_city)

    # Override status and display hub if admin has paused/stopped the package
    if package.is_paused:
        effective_status = DeliveryStatus.ON_HOLD
        if package.current_city:
            current_city = package.current_city
        active_leg_label = f"Hold at {short_city_name(current_city)}"

    # Build completed vs remaining curved geodesic polylines
    completed_arc = []
    remaining_arc = []

    if scheduled_events and package.auto_simulate:
        # Walk through distinct spatial stops in unlocked_scheduled up to live point
        passed_geo = []
        for ev in unlocked_scheduled:
            pt = (float(ev.latitude), float(ev.longitude))
            if not passed_geo or haversine_km(passed_geo[-1][0], passed_geo[-1][1], pt[0], pt[1]) > 15:
                passed_geo.append(pt)
        if not passed_geo:
            passed_geo.append((orig_lat, orig_lon))

        # Add live interpolated point at the end of completed path
        if haversine_km(passed_geo[-1][0], passed_geo[-1][1], live_lat, live_lon) > 5:
            passed_geo.append((live_lat, live_lon))

        for i in range(len(passed_geo) - 1):
            seg = generate_arc_points(passed_geo[i][0], passed_geo[i][1], passed_geo[i + 1][0], passed_geo[i + 1][1], steps=22)
            completed_arc.extend(seg if not completed_arc else seg[1:])

        # Remaining path from live point through upcoming hubs
        rem_geo = [(live_lat, live_lon)]
        for ev in upcoming_scheduled:
            pt = (float(ev.latitude), float(ev.longitude))
            if haversine_km(rem_geo[-1][0], rem_geo[-1][1], pt[0], pt[1]) > 15:
                rem_geo.append(pt)
        for i in range(len(rem_geo) - 1):
            seg = generate_arc_points(rem_geo[i][0], rem_geo[i][1], rem_geo[i + 1][0], rem_geo[i + 1][1], steps=22)
            remaining_arc.extend(seg if not remaining_arc else seg[1:])
    else:
        # Legacy fallback curves
        if len(raw_waypoints) >= 2:
            for i in range(len(raw_waypoints) - 1):
                w1, w2 = raw_waypoints[i], raw_waypoints[i + 1]
                seg = generate_arc_points(w1['lat'], w1['lon'], w2['lat'], w2['lon'], steps=20)
                if w2['passed']:
                    completed_arc.extend(seg if not completed_arc else seg[1:])
                else:
                    remaining_arc.extend(seg if not remaining_arc else seg[1:])

    # Unwrap longitudes seamlessly across the full combined route
    combined_len = len(completed_arc)
    if completed_arc and remaining_arc:
        unwrapped_all = unwrap_longitudes(completed_arc + remaining_arc[1:])
        completed_arc = unwrapped_all[:combined_len]
        remaining_arc = [completed_arc[-1]] + unwrapped_all[combined_len:]
    elif completed_arc:
        completed_arc = unwrap_longitudes(completed_arc)
    elif remaining_arc:
        remaining_arc = unwrap_longitudes(remaining_arc)

    # Calculate total & remaining corridor distance in km
    def path_km(pts):
        total = 0.0
        for i in range(len(pts) - 1):
            total += haversine_km(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1])
        return total

    completed_km = path_km(completed_arc)
    remaining_km = path_km(remaining_arc)
    total_km = completed_km + remaining_km
    if total_km < 1.0:
        total_km = haversine_km(orig_lat, orig_lon, dest_lat, dest_lon)
        remaining_km = 0.0 if effective_status == DeliveryStatus.DELIVERED else total_km * (1.0 - progress_percent / 100.0)

    # Sync database fields if requested and not paused
    if sync_db and not package.is_paused and scheduled_events and package.auto_simulate:
        changed = False
        new_lat = Decimal(f"{live_lat:.6f}")
        new_lon = Decimal(f"{live_lon:.6f}")
        if package.status != effective_status:
            package.status = effective_status
            changed = True
        if package.current_city != current_city:
            package.current_city = current_city
            changed = True
        if abs(float(package.latitude) - live_lat) > 0.01 or abs(float(package.longitude) - live_lon) > 0.01:
            package.latitude = new_lat
            package.longitude = new_lon
            changed = True
        if changed:
            package.save(update_fields=['status', 'current_city', 'latitude', 'longitude', 'updated_at'])

    status_label = dict(DeliveryStatus.choices).get(effective_status, effective_status)
    milestone_stage = _milestone_stage_for_status(effective_status, progress_percent)

    return {
        'effective_status': effective_status,
        'effective_status_display': status_label,
        'is_paused': package.is_paused,
        'paused_at': package.paused_at,
        'pause_reason': package.pause_reason,
        'origin_city': origin_city,
        'origin_short': short_city_name(origin_city),
        'origin_code': city_code(origin_city),
        'destination_city': destination_city,
        'destination_short': short_city_name(destination_city),
        'destination_code': city_code(destination_city),
        'current_city': current_city,
        'current_short': short_city_name(current_city),
        'active_leg_label': active_leg_label,
        'next_stop_city': short_city_name(next_stop_city) if next_stop_city else None,
        'next_stop_at': next_stop_at,
        'live_lat': live_lat,
        'live_lon': live_lon,
        'progress_percent': progress_percent,
        'milestone_stage': milestone_stage,
        'total_km': int(round(total_km)),
        'total_km_display': f"{int(round(total_km)):,}",
        'remaining_km': int(round(remaining_km)),
        'remaining_km_display': f"{int(round(remaining_km)):,}",
        'completed_arc': completed_arc,
        'remaining_arc': remaining_arc,
        'waypoints': raw_waypoints,
        'visible_events': list(reversed(visible_events)),
        'upcoming_count': len(upcoming_scheduled),
        'estimated_delivery': package.estimated_delivery,
    }


def pause_package(package, reason, hold_city=None, now=None):
    """Freeze automatic simulation and record a visible Hold/Delay event with admin's reason."""
    current_time = now or timezone.now()
    reason_text = (reason or '').strip() or "Shipment temporarily held for administrative verification."

    state = evaluate_package_state(package, now=current_time, sync_db=False)
    pin_city = (hold_city or '').strip() or state['current_city'] or package.current_city
    pin_lat = Decimal(f"{state['live_lat']:.6f}")
    pin_lon = Decimal(f"{state['live_lon']:.6f}")

    # Only overwrite paused_at if it wasn't already paused (preserves original freeze point if updating reason)
    was_paused = package.is_paused
    package.is_paused = True
    if not was_paused or not package.paused_at:
        package.paused_at = current_time
    package.pause_reason = reason_text
    package.status = DeliveryStatus.ON_HOLD
    package.current_city = pin_city
    package.latitude = pin_lat
    package.longitude = pin_lon
    package.save()

    DeliveryHistory.objects.create(
        package=package,
        city=pin_city,
        latitude=pin_lat,
        longitude=pin_lon,
        scheduled_at=current_time,
        status=DeliveryStatus.ON_HOLD,
        title="Shipment Placed on Hold" if not was_paused else "Hold Reason Updated",
        notes=reason_text,
        is_hold_event=True,
        is_manual=True,
    )
    return package


def resume_package(package, resume_note='', now=None):
    """Unfreeze simulation, shift future checkpoints & ETA by paused duration, and log clearance."""
    if not package.is_paused:
        return package

    current_time = now or timezone.now()
    paused_at = package.paused_at or current_time
    paused_delta = max(timedelta(0), current_time - paused_at)

    # Shift all future scheduled checkpoints forward so the shipment continues smoothly
    future_cps = list(
        package.history.filter(is_manual=False, scheduled_at__isnull=False, scheduled_at__gt=paused_at)
    )
    for cp in future_cps:
        cp.scheduled_at = cp.scheduled_at + paused_delta
        cp.save(update_fields=['scheduled_at'])

    if package.estimated_delivery:
        package.estimated_delivery = package.estimated_delivery + paused_delta

    package.total_paused_seconds = int(package.total_paused_seconds or 0) + int(paused_delta.total_seconds())
    package.is_paused = False
    package.paused_at = None
    package.pause_reason = ''
    package.status = DeliveryStatus.IN_TRANSIT
    package.save()

    note_text = (resume_note or '').strip() or "Clearance completed. Consignment has resumed transit along its corridor."
    DeliveryHistory.objects.create(
        package=package,
        city=package.current_city,
        latitude=package.latitude,
        longitude=package.longitude,
        scheduled_at=current_time,
        status=DeliveryStatus.IN_TRANSIT,
        title="Hold Cleared — Transit Resumed",
        notes=note_text,
        is_hold_event=False,
        is_manual=True,
    )

    evaluate_package_state(package, now=current_time, sync_db=True)
    return package


def advance_to_next_stop(package, now=None):
    """Fast-forward scheduled checkpoints so the next upcoming stop unlocks immediately."""
    if package.is_paused:
        return False, "This shipment is currently on hold. Resume it first before advancing."

    current_time = now or timezone.now()
    upcoming = list(
        package.history.filter(is_manual=False, scheduled_at__isnull=False, scheduled_at__gt=current_time)
        .order_by('scheduled_at', 'sequence', 'id')
    )
    if not upcoming:
        evaluate_package_state(package, now=current_time, sync_db=True)
        return False, "This shipment has already reached its final destination."

    next_cp = upcoming[0]
    shift = (next_cp.scheduled_at - current_time) + timedelta(seconds=1)

    all_scheduled = list(package.history.filter(is_manual=False, scheduled_at__isnull=False))
    for cp in all_scheduled:
        cp.scheduled_at = cp.scheduled_at - shift
        cp.save(update_fields=['scheduled_at'])

    if package.started_at:
        package.started_at = package.started_at - shift
    if package.estimated_delivery:
        package.estimated_delivery = package.estimated_delivery - shift
    package.save(update_fields=['started_at', 'estimated_delivery', 'updated_at'])

    evaluate_package_state(package, now=current_time, sync_db=True)
    return True, f"Advanced to {short_city_name(next_cp.city)} — {next_cp.title or next_cp.get_status_display()}."
