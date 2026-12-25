from datetime import timedelta
from decimal import Decimal

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import DeliveryStatus, Package, ServiceType
from .simulation import (
    advance_to_next_stop,
    evaluate_package_state,
    pause_package,
    populate_simulated_history,
    resume_package,
)


class ContinentalSimulationTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='dispatcher',
            email='dispatch@continentalprivatedelivery.com',
            password='StrongPassword123!',
        )
        self.start = timezone.now() - timedelta(hours=24)
        self.pkg = Package.objects.create(
            tracking_number='CPD-100200',
            status=DeliveryStatus.PICKED_UP,
            origin_city='Shanghai, China',
            origin_latitude=Decimal('31.230400'),
            origin_longitude=Decimal('121.473700'),
            current_city='Shanghai, China',
            latitude=Decimal('31.230400'),
            longitude=Decimal('121.473700'),
            destination_city='New York, USA',
            destination_latitude=Decimal('40.712800'),
            destination_longitude=Decimal('-74.006000'),
            sender_name='Pacific Holdings Shanghai',
            recipient_name='Meridian Private Office NYC',
            package_description='Sealed Diplomatic Dossier',
            weight_kg=Decimal('4.80'),
            service_type=ServiceType.PRIVATE_AIR,
            route_preset='china_usa',
            auto_simulate=True,
            started_at=self.start,
            duration_minutes=4320,  # 3 days
            estimated_delivery=self.start + timedelta(days=3),
        )
        populate_simulated_history(self.pkg, preset_key='china_usa', start_time=self.start)

    def test_auto_simulation_progresses_over_time(self):
        # 24h into a 72h journey should be ~33% complete and in transit
        state = evaluate_package_state(self.pkg, now=self.start + timedelta(hours=24))
        self.assertGreaterEqual(state['progress_percent'], 30)
        self.assertLessEqual(state['progress_percent'], 36)
        self.assertEqual(state['effective_status'], DeliveryStatus.IN_TRANSIT)
        self.assertGreater(len(state['completed_arc']), 2)
        self.assertGreater(len(state['remaining_arc']), 2)
        self.assertFalse(state['is_paused'])

        # After 73h -> Delivered at 100%
        done_state = evaluate_package_state(self.pkg, now=self.start + timedelta(hours=73))
        self.assertEqual(done_state['progress_percent'], 100)
        self.assertEqual(done_state['effective_status'], DeliveryStatus.DELIVERED)

    def test_admin_hold_freezes_progress_and_resume_shifts_eta(self):
        pause_time = self.start + timedelta(hours=24)
        original_eta = self.pkg.estimated_delivery
        reason = 'Held at Frankfurt Customs for inspection and clearance documentation.'

        pause_package(self.pkg, reason=reason, now=pause_time)
        self.pkg.refresh_from_db()
        self.assertTrue(self.pkg.is_paused)
        self.assertEqual(self.pkg.pause_reason, reason)

        # Even 10 hours later while paused, progress stays frozen at 24h point
        frozen_state = evaluate_package_state(self.pkg, now=pause_time + timedelta(hours=10))
        self.assertEqual(frozen_state['effective_status'], DeliveryStatus.ON_HOLD)
        self.assertEqual(frozen_state['pause_reason'], reason)
        self.assertGreaterEqual(frozen_state['progress_percent'], 30)
        self.assertLessEqual(frozen_state['progress_percent'], 36)

        # Resume 10 hours later -> ETA shifts forward by 10 hours
        resume_time = pause_time + timedelta(hours=10)
        resume_package(self.pkg, now=resume_time)
        self.pkg.refresh_from_db()
        self.assertFalse(self.pkg.is_paused)
        self.assertEqual(self.pkg.pause_reason, '')
        self.assertAlmostEqual(
            (self.pkg.estimated_delivery - original_eta).total_seconds(),
            timedelta(hours=10).total_seconds(),
            delta=5,
        )

    def test_advance_to_next_stop(self):
        before = evaluate_package_state(self.pkg)
        ok, msg = advance_to_next_stop(self.pkg)
        self.assertTrue(ok)
        after = evaluate_package_state(self.pkg)
        self.assertGreater(after['progress_percent'], before['progress_percent'])

    def test_public_tracking_case_insensitive_and_live_api(self):
        resp = self.client.get(reverse('package_results'), {'tracking_number': '  cpd-100200  '})
        self.assertRedirects(resp, reverse('track_detail', args=['CPD-100200']))

        detail = self.client.get(reverse('track_detail', args=['CPD-100200']))
        self.assertEqual(detail.status_code, 200)
        self.assertContains(detail, 'Continental')
        self.assertContains(detail, 'CPD-100200')

        api = self.client.get(reverse('api_package_live', args=['CPD-100200']))
        self.assertEqual(api.status_code, 200)
        data = api.json()
        self.assertEqual(data['tracking_number'], 'CPD-100200')
        self.assertIn('completed_arc', data)

        waybill = self.client.get(reverse('package_waybill', args=['CPD-100200']))
        self.assertEqual(waybill.status_code, 200)
        self.assertContains(waybill, 'Official Consignment Air Waybill')

    def test_admin_auth_redirect_and_hold_resume_views(self):
        # Unauthenticated redirects cleanly to /login/ (not 404 /accounts/login/)
        unauth = self.client.get(reverse('list_packages'))
        self.assertEqual(unauth.status_code, 302)
        self.assertTrue(unauth.url.startswith('/login/'))

        # Login with email
        login_resp = self.client.post(
            reverse('login'),
            {'email': 'dispatch@continentalprivatedelivery.com', 'password': 'StrongPassword123!'},
        )
        self.assertRedirects(login_resp, reverse('list_packages'))

        # Hold via POST view
        hold_resp = self.client.post(
            reverse('hold_package', args=[self.pkg.id]),
            {'reason': 'Customs inspection hold at transit hub.'},
        )
        self.assertEqual(hold_resp.status_code, 302)
        self.pkg.refresh_from_db()
        self.assertTrue(self.pkg.is_paused)
        self.assertEqual(self.pkg.pause_reason, 'Customs inspection hold at transit hub.')

        # Public detail page renders the custom hold reason
        detail = self.client.get(reverse('track_detail', args=['CPD-100200']))
        self.assertContains(detail, 'Customs inspection hold at transit hub.')

        # Resume via POST view
        resume_resp = self.client.post(reverse('resume_package', args=[self.pkg.id]))
        self.assertEqual(resume_resp.status_code, 302)
        self.pkg.refresh_from_db()
        self.assertFalse(self.pkg.is_paused)

    def test_health_check_endpoint(self):
        resp = self.client.get('/health/')
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data['status'], 'ok')
        self.assertEqual(data['database'], 'ok')

        head_resp = self.client.head('/health')
        self.assertEqual(head_resp.status_code, 200)
