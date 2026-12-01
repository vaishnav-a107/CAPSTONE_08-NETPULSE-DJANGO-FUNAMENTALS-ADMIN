from io import StringIO
from ipaddress import ip_address

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import TestCase
from django.urls import reverse

from .admin import DeviceAdmin
from .models import Device


class DeviceModelTests(TestCase):
	def setUp(self):
		self.device = Device.objects.create(
			device_id="RTR-001",
			device_name="Core Router",
			device_type=Device.Type.ROUTER,
			ip_address="10.0.0.1",
			location="Chennai",
		)

	def test_status_defaults_to_online(self):
		self.assertEqual(self.device.status, Device.Status.ONLINE)

	def test_device_id_is_unique(self):
		with self.assertRaises(IntegrityError), transaction.atomic():
			Device.objects.create(
				device_id=self.device.device_id,
				device_name="Duplicate Router",
				device_type=Device.Type.ROUTER,
				ip_address="10.0.0.2",
				location="Mumbai",
			)

	def test_string_representation_is_readable(self):
		self.assertEqual(str(self.device), "RTR-001 - Core Router")

	def test_invalid_ip_is_rejected_by_model_validation(self):
		self.device.ip_address = "not-an-ip"
		with self.assertRaises(ValidationError):
			self.device.full_clean()


class DeviceAdminTests(TestCase):
	def test_device_is_registered_with_inventory_controls(self):
		device_admin = admin.site._registry.get(Device)
		self.assertIsInstance(device_admin, DeviceAdmin)
		self.assertEqual(
			device_admin.list_display,
			("device_id", "device_name", "device_type", "ip_address", "status", "location"),
		)
		self.assertEqual(device_admin.search_fields, ("device_id", "device_name", "ip_address"))
		self.assertEqual(device_admin.list_filter, ("device_type", "status"))
		self.assertEqual(device_admin.ordering, ("device_id",))


class AdminWorkflowTests(TestCase):
	@classmethod
	def setUpTestData(cls):
		cls.staff_user = get_user_model().objects.create_user(
			username="test-admin", is_staff=True, is_superuser=True,
		)
		cls.router = Device.objects.create(
			device_id="RTR-ADMIN", device_name="Admin Core Router", device_type=Device.Type.ROUTER,
			ip_address="10.8.0.1", status=Device.Status.ONLINE, location="Chennai",
		)
		cls.switch = Device.objects.create(
			device_id="SWT-ADMIN", device_name="Admin Floor Switch", device_type=Device.Type.SWITCH,
			ip_address="10.8.0.2", status=Device.Status.OFFLINE, location="Mumbai",
		)

	def setUp(self):
		self.client.force_login(self.staff_user)

	def test_admin_index_shows_device_add_and_change_links(self):
		response = self.client.get(reverse("admin:index"))
		self.assertContains(response, reverse("admin:devices_device_add"))
		self.assertContains(response, reverse("admin:devices_device_changelist"))

	def test_admin_search_matches_id_name_and_ip(self):
		for query in ("swt-admin", "floor switch", "10.8.0.2"):
			with self.subTest(query=query):
				response = self.client.get(reverse("admin:devices_device_changelist"), {"q": query})
				self.assertEqual(response.status_code, 200)
				self.assertEqual(list(response.context["cl"].queryset), [self.switch])

	def test_admin_type_and_status_filters_combine(self):
		response = self.client.get(reverse("admin:devices_device_changelist"), {
			"device_type__exact": Device.Type.SWITCH, "status__exact": Device.Status.OFFLINE,
		})
		self.assertEqual(response.status_code, 200)
		self.assertEqual(list(response.context["cl"].queryset), [self.switch])

	def test_add_device_link_opens_a_working_admin_form(self):
		response = self.client.get(reverse("devices:dashboard"))
		self.assertContains(response, reverse("admin:devices_device_add"))
		response = self.client.get(reverse("admin:devices_device_add"))
		self.assertEqual(response.status_code, 200)
		response = self.client.post(reverse("admin:devices_device_add"), {
			"device_id": "SRV-ADMIN", "device_name": "Test Server", "device_type": Device.Type.SERVER,
			"ip_address": "10.8.0.3", "status": Device.Status.ONLINE, "location": "Hyderabad",
		})
		self.assertRedirects(response, reverse("admin:devices_device_changelist"))
		self.assertTrue(Device.objects.filter(device_id="SRV-ADMIN").exists())

	def test_admin_can_change_and_delete_a_device(self):
		response = self.client.post(reverse("admin:devices_device_change", args=[self.router.pk]), {
			"device_id": self.router.device_id, "device_name": self.router.device_name,
			"device_type": self.router.device_type, "ip_address": self.router.ip_address,
			"status": Device.Status.OFFLINE, "location": self.router.location,
		})
		self.assertRedirects(response, reverse("admin:devices_device_changelist"))
		self.router.refresh_from_db()
		self.assertEqual(self.router.status, Device.Status.OFFLINE)
		response = self.client.post(reverse("admin:devices_device_delete", args=[self.router.pk]), {"post": "yes"})
		self.assertRedirects(response, reverse("admin:devices_device_changelist"))
		self.assertFalse(Device.objects.filter(pk=self.router.pk).exists())


class EmptyPageTests(TestCase):
	def test_dashboard_shows_zero_counts_and_empty_state(self):
		response = self.client.get(reverse("devices:dashboard"))
		self.assertEqual(response.status_code, 200)
		self.assertEqual(response.context["stats"], {"total": 0, "online": 0, "offline": 0, "locations": 0})
		self.assertContains(response, "No devices yet")
		self.assertContains(response, reverse("admin:devices_device_add"))

	def test_inventory_shows_empty_state(self):
		response = self.client.get(reverse("devices:device_list"))
		self.assertContains(response, "No devices found")
		self.assertContains(response, "Your inventory is empty.")


class DashboardAndInventoryTests(TestCase):
	def setUp(self):
		self.router = Device.objects.create(
			device_id="RTR-101", device_name="Core Router", device_type=Device.Type.ROUTER,
			ip_address="10.1.0.1", status=Device.Status.ONLINE, location="Chennai",
		)
		self.switch = Device.objects.create(
			device_id="SWT-201", device_name="Office Switch", device_type=Device.Type.SWITCH,
			ip_address="10.2.0.1", status=Device.Status.OFFLINE, location="Mumbai",
		)
		self.server = Device.objects.create(
			device_id="SRV-301", device_name="Backup Server", device_type=Device.Type.SERVER,
			ip_address="10.1.0.3", status=Device.Status.ONLINE, location="Chennai",
		)

	def test_dashboard_counts_distinct_locations_and_statuses(self):
		response = self.client.get(reverse("devices:dashboard"))
		self.assertEqual(response.context["stats"], {"total": 3, "online": 2, "offline": 1, "locations": 2})
		self.assertContains(response, self.router.device_name)

	def test_inventory_displays_device_fields(self):
		response = self.client.get(reverse("devices:device_list"))
		self.assertEqual(list(response.context["devices"]), [self.router, self.server, self.switch])
		for value in (self.router.device_id, self.router.device_name, self.router.device_type,
					  self.router.ip_address, self.router.status, self.router.location):
			self.assertContains(response, value)
		self.assertContains(response, self.router.created_at.strftime("%b %d, %Y"))

	def test_search_matches_name_id_ip_and_location(self):
		for query in ("office", "swt-201", "10.2.0.1", "mumbai"):
			with self.subTest(query=query):
				response = self.client.get(reverse("devices:device_list"), {"q": query})
				self.assertEqual(list(response.context["devices"]), [self.switch])
				self.assertEqual(response.context["filters"]["q"], query)

	def test_type_status_and_search_filters_combine(self):
		response = self.client.get(reverse("devices:device_list"), {
			"q": "office", "device_type": "Switch", "status": "Offline",
		})
		self.assertEqual(list(response.context["devices"]), [self.switch])
		self.assertEqual(response.context["filters"], {"q": "office", "device_type": "Switch", "status": "Offline"})
		response = self.client.get(reverse("devices:device_list"), {"device_type": "Router", "status": "Offline"})
		self.assertEqual(list(response.context["devices"]), [])
		self.assertContains(response, "No devices match these filters.")
		self.assertEqual(Device.objects.count(), 3)

	def test_invalid_choices_are_ignored_and_search_is_escaped(self):
		response = self.client.get(reverse("devices:device_list"), {"device_type": "Unknown", "status": "Unknown"})
		self.assertEqual(len(response.context["devices"]), 3)
		self.assertEqual(response.context["filters"]["device_type"], "")
		self.assertEqual(response.context["filters"]["status"], "")
		response = self.client.get(reverse("devices:device_list"), {"q": '<script>alert("x")</script>'})
		self.assertNotContains(response, '<script>alert("x")</script>')
		self.assertContains(response, "&lt;script&gt;")


class SeedDevicesTests(TestCase):
	def run_seed(self):
		output = StringIO()
		call_command("seed_devices", stdout=output, no_color=True)
		return output.getvalue()

	def test_seed_counts_choices_locations_and_private_ips(self):
		self.assertIn("Created: 15; existing: 0; current total: 15", self.run_seed())
		self.assertEqual(Device.objects.count(), 15)
		for device_type in Device.Type.values:
			self.assertEqual(Device.objects.filter(device_type=device_type).count(), 5)
		self.assertEqual(Device.objects.filter(status=Device.Status.ONLINE).count(), 11)
		self.assertEqual(Device.objects.filter(status=Device.Status.OFFLINE).count(), 4)
		self.assertEqual(
			set(Device.objects.values_list("location", flat=True)),
			{"Chennai", "Bengaluru", "Hyderabad", "Coimbatore", "Mumbai"},
		)
		for device in Device.objects.all():
			with self.subTest(device_id=device.device_id):
				device.full_clean()
				self.assertTrue(ip_address(device.ip_address).is_private)

	def test_seeded_dashboard_and_inventory_filters(self):
		self.run_seed()
		response = self.client.get(reverse("devices:dashboard"))
		self.assertEqual(response.context["stats"], {"total": 15, "online": 11, "offline": 4, "locations": 5})
		for filters, expected_ids in (
			({"q": "Hyderabad"}, {"RTR-003", "SWT-003", "SRV-003"}),
			({"q": "10.10.1.1"}, {"RTR-001"}),
			({"device_type": "Switch", "status": "Offline"}, {"SWT-003", "SWT-005"}),
			({"q": "mumbai", "device_type": "Switch", "status": "Offline"}, {"SWT-005"}),
		):
			with self.subTest(filters=filters):
				response = self.client.get(reverse("devices:device_list"), filters)
				self.assertEqual({device.device_id for device in response.context["devices"]}, expected_ids)
		self.assertEqual(Device.objects.count(), 15)

	def test_second_seed_is_idempotent(self):
		self.run_seed()
		before = list(Device.objects.order_by("device_id").values())
		self.assertIn("Created: 0; existing: 15; current total: 15", self.run_seed())
		self.assertEqual(list(Device.objects.order_by("device_id").values()), before)

	def test_seed_preserves_matching_and_unrelated_learner_records(self):
		matching = Device.objects.create(
			device_id="RTR-001", device_name="Learner Router", device_type=Device.Type.SWITCH,
			ip_address="192.168.10.1", status=Device.Status.OFFLINE, location="Pune",
		)
		unrelated = Device.objects.create(
			device_id="CUSTOM-001", device_name="Learner Server", device_type=Device.Type.SERVER,
			ip_address="192.168.10.2", location="Pune",
		)
		before = list(Device.objects.filter(pk__in=[matching.pk, unrelated.pk]).order_by("pk").values())
		self.assertIn("Created: 14; existing: 1; current total: 16", self.run_seed())
		self.assertEqual(
			list(Device.objects.filter(pk__in=[matching.pk, unrelated.pk]).order_by("pk").values()), before,
		)
