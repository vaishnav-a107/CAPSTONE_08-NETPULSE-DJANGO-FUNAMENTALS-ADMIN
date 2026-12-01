# NetPulse Django

NetPulse is an independent Django practice project for a network device inventory. The Django project holds shared configuration; the `devices` app owns the device model and its admin interface. It uses its own SQLite database and does not use data from earlier NetPulse projects.

## Setup

On Windows PowerShell:

```powershell
python --version
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

On Linux or macOS:

```sh
python3 --version
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

On Linux, Python's `venv` cannot be created or activated through a path containing `:`. For this workspace, create and keep a colon-free alias, then create and activate the environment through it instead:

```sh
ln -s "$PWD" "$HOME/.netpulse-capstone-08-workspace"
python3 -m venv "$HOME/.netpulse-capstone-08-workspace/.venv"
source "$HOME/.netpulse-capstone-08-workspace/.venv/bin/activate"
python -m pip install -r requirements.txt
```

The alias must continue to point to this workspace for the environment's scripts to work. Use a different alias if that name is already in use.

## Database And Admin

With the environment activated, create the independent SQLite schema and check migrations:

```sh
python manage.py check
python manage.py makemigrations
python manage.py migrate
python manage.py makemigrations --check --dry-run
python manage.py showmigrations devices
```

Django's ORM maps the `Device` model to the `devices_device` SQLite table. Migrations describe and apply schema changes; they do not import the earlier NetPulse database.

Create your own admin account interactively. Enter a username and password when Django prompts for them; do not share or commit credentials:

```sh
python manage.py createsuperuser
python manage.py runserver 127.0.0.1:8085
```

Open http://127.0.0.1:8085/admin/ and sign in to add, change, search, or filter devices. Use a different available local port if needed. The generated settings and development server are for local learning, not production.

Set a private `DJANGO_SECRET_KEY` environment variable to keep sessions valid across server restarts. Without it, a temporary key is generated for each process, so restarting the server signs users out. Never commit the key.

## Dashboard And Inventory

- http://127.0.0.1:8085/ shows device, status, and distinct-location totals from the database.
- http://127.0.0.1:8085/devices/ lists devices and supports search by name, ID, IP address, or location, plus type and status filters.
- The Add device button opens the Django Admin add form. Sign in with your own superuser account first.

Filters use GET requests and do not change device records. Clear removes the filters. An empty database shows zero totals and an empty inventory.

### Django MTV Flow

Browser request -> project URL -> app URL -> view -> model/ORM -> SQLite -> view -> template -> browser response.

The project in `netpulse_django/` supplies settings and the root URL configuration. The `devices` app owns the `Device` model and admin, app routes and views, templates and CSS, tests, and seed command. Django templates extend `base.html` and render the view's ORM results.

## Seed Devices

After migrations, run the command twice to verify it is repeatable:

```sh
python manage.py seed_devices
python manage.py seed_devices
```

On an otherwise empty database, the output is:

```text
Created: 15; existing: 0; current total: 15
Created: 0; existing: 15; current total: 15
```

The predefined inventory has 5 routers, 5 switches, and 5 servers: 11 online, 4 offline, across Chennai, Bengaluru, Hyderabad, Coimbatore, and Mumbai. The dashboard should show **15 / 11 / 4 / 5** on a fresh database.

The command uses `get_or_create` by device ID. It never overwrites or deletes existing records, including learner records with a matching ID. Existing or additional devices can change the created count and dashboard totals or the type, status, and location distribution.

## ORM Practice

Open the Django shell with `python manage.py shell` and try:

```python
from devices.models import Device

Device.objects.all()
Device.objects.count()
Device.objects.filter(status=Device.Status.ONLINE)
Device.objects.filter(device_type=Device.Type.ROUTER)
Device.objects.filter(location="Chennai")
Device.objects.filter(device_name__icontains="router")
print(Device.objects.filter(status=Device.Status.ONLINE).query)
```

On the fresh seed, the count is 15, with 11 online devices, 5 routers, and 3 devices in Chennai. `all()` builds a query for the table; `filter()` adds SQL `WHERE` conditions, `__icontains` performs a case-insensitive substring search, and `count()` issues a SQL count. Django passes query values as parameters.

## Checks And Evidence

Run the system check, migration check, and tests:

```sh
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py showmigrations devices
python manage.py test
```

Tests use a separate test database and do not change your inventory or superuser.

For the lab submission, capture:

- Django Admin after signing in, showing Devices and its Add and Change actions.
- The dashboard showing 15 total, 11 online, 4 offline, and 5 locations on an otherwise empty database.
- Inventory search and type/status filter results, and the working Add device link.
- The first and second seed outputs and the passing test output.

Captured evidence: [dashboard](evidence/dashboard.png), [combined inventory filters](evidence/inventory-filters.png), and [seed and test output](evidence/verification.txt). Capture the admin screenshot after creating and signing in with your own superuser.