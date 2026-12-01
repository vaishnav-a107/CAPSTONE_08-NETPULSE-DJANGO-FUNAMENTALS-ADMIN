from django.core.management.base import BaseCommand

from devices.models import Device


DEVICES = (
	("RTR-001", "Chennai Core Router", Device.Type.ROUTER, "10.10.1.1", Device.Status.ONLINE, "Chennai"),
	("RTR-002", "Bengaluru Edge Router", Device.Type.ROUTER, "10.20.1.1", Device.Status.ONLINE, "Bengaluru"),
	("RTR-003", "Hyderabad Branch Router", Device.Type.ROUTER, "10.30.1.1", Device.Status.ONLINE, "Hyderabad"),
	("RTR-004", "Coimbatore Edge Router", Device.Type.ROUTER, "10.40.1.1", Device.Status.ONLINE, "Coimbatore"),
	("RTR-005", "Mumbai WAN Router", Device.Type.ROUTER, "10.50.1.1", Device.Status.OFFLINE, "Mumbai"),
	("SWT-001", "Chennai Distribution Switch", Device.Type.SWITCH, "10.10.2.1", Device.Status.ONLINE, "Chennai"),
	("SWT-002", "Bengaluru Access Switch", Device.Type.SWITCH, "10.20.2.1", Device.Status.ONLINE, "Bengaluru"),
	("SWT-003", "Hyderabad Floor Switch", Device.Type.SWITCH, "10.30.2.1", Device.Status.OFFLINE, "Hyderabad"),
	("SWT-004", "Coimbatore Access Switch", Device.Type.SWITCH, "10.40.2.1", Device.Status.ONLINE, "Coimbatore"),
	("SWT-005", "Mumbai Core Switch", Device.Type.SWITCH, "10.50.2.1", Device.Status.OFFLINE, "Mumbai"),
	("SRV-001", "Chennai Monitoring Server", Device.Type.SERVER, "10.10.3.1", Device.Status.ONLINE, "Chennai"),
	("SRV-002", "Bengaluru Application Server", Device.Type.SERVER, "10.20.3.1", Device.Status.ONLINE, "Bengaluru"),
	("SRV-003", "Hyderabad Database Server", Device.Type.SERVER, "10.30.3.1", Device.Status.ONLINE, "Hyderabad"),
	("SRV-004", "Coimbatore Backup Server", Device.Type.SERVER, "10.40.3.1", Device.Status.OFFLINE, "Coimbatore"),
	("SRV-005", "Mumbai File Server", Device.Type.SERVER, "10.50.3.1", Device.Status.ONLINE, "Mumbai"),
)


class Command(BaseCommand):
	help = "Create the NetPulse demo devices without changing existing records."

	def handle(self, *args, **options):
		created_count = 0
		for device_id, device_name, device_type, ip_address, status, location in DEVICES:
			_, created = Device.objects.get_or_create(
				device_id=device_id,
				defaults={
					"device_name": device_name,
					"device_type": device_type,
					"ip_address": ip_address,
					"status": status,
					"location": location,
				},
			)
			created_count += int(created)

		self.stdout.write(self.style.SUCCESS(
			f"Created: {created_count}; existing: {len(DEVICES) - created_count}; "
			f"current total: {Device.objects.count()}"
		))