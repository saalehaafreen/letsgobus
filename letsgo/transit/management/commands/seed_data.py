"""
Management command to seed REAL Cayman Islands bus routes and stops.
Data extracted from official Cayman Islands Government Public Transport Unit map.
Run with: python manage.py seed_data
"""
from django.core.management.base import BaseCommand
from transit.models import Route, Stop, RouteStop, Bus


CAYMAN_ROUTES = [
    # ── West Bay Routes ─────────────────────────────────────────────────────
    {
        'route_number': 'WB1',
        'name': 'Seven Mile Beach – Northwest Point – Turtle Centre',
        'color': '#F5C518',
        'frequency': 'Every 2–5 minutes',
        'description': 'Seven Mile Beach (SMB) • Northwest Point • Cayman Turtle Centre • Ed Bush Stadium',
        'stops': [
            ('George Town Depot',           19.2869, -81.3797),
            ('George Town Harbour',         19.2900, -81.3850),
            ('Seven Mile Beach South',      19.3044, -81.3939),
            ('Camana Bay',                  19.3175, -81.3982),
            ('Seven Mile Beach North',      19.3340, -81.3894),
            ('Governors Square',            19.3480, -81.3870),
            ('Ed Bush Stadium',             19.3560, -81.3820),
            ('Cayman Turtle Centre',        19.3712, -81.3789),
            ('Northwest Point',             19.3800, -81.3900),
            ('Hell',                        19.3744, -81.4028),
            ('West Bay Square',             19.3680, -81.3950),
        ]
    },
    {
        'route_number': 'WB2',
        'name': 'Seven Mile Beach – Watercourse Road – Hell',
        'color': '#4CAF50',
        'frequency': 'Every 2–5 minutes',
        'description': 'Seven Mile Beach (SMB) • Watercourse Road • Cayman Turtle Centre • Hell',
        'stops': [
            ('George Town Depot',           19.2869, -81.3797),
            ('George Town Harbour',         19.2900, -81.3850),
            ('Seven Mile Beach South',      19.3044, -81.3939),
            ('Camana Bay',                  19.3175, -81.3982),
            ('Seven Mile Beach North',      19.3340, -81.3894),
            ('Watercourse Road',            19.3550, -81.4050),
            ('Cayman Turtle Centre',        19.3712, -81.3789),
            ('Hell',                        19.3744, -81.4028),
        ]
    },
    {
        'route_number': 'WB3',
        'name': 'Owen Roberts Drive – Industrial Park – SMB – Barkers',
        'color': '#9C27B0',
        'frequency': 'Every 15 minutes',
        'description': 'Owen Roberts Drive • Industrial Park • Seven Mile Beach (SMB) • Esterley Tibbetts Hwy • Cayman Turtle Centre • Mount Pleasant • Barkers',
        'stops': [
            ('George Town Depot',           19.2869, -81.3797),
            ('Owen Roberts Drive',          19.2930, -81.3720),
            ('Industrial Park',             19.2980, -81.3680),
            ('Seven Mile Beach South',      19.3044, -81.3939),
            ('Camana Bay',                  19.3175, -81.3982),
            ('Esterley Tibbetts Hwy',       19.3400, -81.4000),
            ('Mount Pleasant',              19.3550, -81.4100),
            ('Cayman Turtle Centre',        19.3712, -81.3789),
            ('Barkers',                     19.3820, -81.4150),
        ]
    },

    # ── North / Interior Routes ──────────────────────────────────────────────
    {
        'route_number': '4A',
        'name': 'Walkers Road – Fairbanks Road – Hospitals',
        'color': '#00BCD4',
        'frequency': 'Every 30 minutes',
        'description': 'Walkers Road • Fairbanks Road • Hospitals • Schools',
        'stops': [
            ('George Town Depot',           19.2869, -81.3797),
            ('Walkers Road',                19.2800, -81.3650),
            ('Fairbanks Road',              19.2750, -81.3500),
            ('Health City / Hospitals',     19.2900, -81.3300),
            ('Schools Complex',             19.2950, -81.3200),
        ]
    },

    # ── East End Routes ──────────────────────────────────────────────────────
    {
        'route_number': '7A',
        'name': 'Wreck of the Ten Sails – Queens Hwy – East End',
        'color': '#FF5722',
        'frequency': 'Every 5–10 minutes',
        'description': 'Wreck of the Ten Sails • Queens High Way • East End • Lovers Wall • The Blow Holes',
        'stops': [
            ('George Town Depot',           19.2869, -81.3797),
            ('George Town Harbour',         19.2900, -81.3850),
            ('Red Bay',                     19.2920, -81.3400),
            ('Prospect',                    19.2936, -81.3339),
            ('Savannah',                    19.2897, -81.2800),
            ('Newlands',                    19.2850, -81.2500),
            ('Bodden Town',                 19.2842, -81.2528),
            ('Lookout Gardens',             19.2900, -81.2000),
            ('Breakers',                    19.2819, -81.1747),
            ('Frank Sound',                 19.3100, -81.1500),
            ('Botanic Park',                19.3200, -81.1300),
            ('East End',                    19.3036, -81.0914),
            ('Lovers Wall',                 19.3000, -81.0700),
            ('The Blow Holes',              19.2950, -81.0600),
            ('Wreck of the Ten Sails',      19.2880, -81.0500),
            ('Gun Bay',                     19.2950, -81.0800),
        ]
    },
    {
        'route_number': '7B',
        'name': 'Walkers Rd – Smith Cove – South Sound – East End',
        'color': '#FF9800',
        'frequency': 'Every 30 minutes',
        'description': 'Walkers Rd • Smith Cove • South Sound Dock • Rex Crighton Hwy • Oleander Drive • East End • Queens Hwy',
        'stops': [
            ('George Town Depot',           19.2869, -81.3797),
            ('Walkers Road',                19.2800, -81.3650),
            ('Smith Cove',                  19.2750, -81.3850),
            ('South Sound',                 19.2700, -81.3700),
            ('South Sound Dock',            19.2650, -81.3600),
            ('Rex Crighton Hwy',            19.2700, -81.3300),
            ('Oleander Drive',              19.2800, -81.3000),
            ('Newlands',                    19.2850, -81.2500),
            ('Bodden Town',                 19.2842, -81.2528),
            ('East End',                    19.3036, -81.0914),
            ('Queens Highway',              19.3000, -81.1000),
        ]
    },

    # ── North Side Routes ────────────────────────────────────────────────────
    {
        'route_number': '8A',
        'name': 'Cayman Kai – Starfish Point – North Side – Hutland – Rum Point',
        'color': '#E91E63',
        'frequency': 'Every 30 minutes',
        'description': 'Cayman Kai • Star Fish Point • North Side • Hutland • Rum Point',
        'stops': [
            ('George Town Depot',           19.2869, -81.3797),
            ('Frank Sound Road',            19.3289, -81.1444),
            ('North Side',                  19.3669, -81.1533),
            ('Hutland',                     19.3800, -81.1800),
            ('Old Man Bay',                 19.3900, -81.2200),
            ('Rum Point',                   19.4100, -81.2500),
            ('Starfish Point',              19.3950, -81.2600),
            ('Cayman Kai',                  19.3850, -81.2700),
        ]
    },
    {
        'route_number': '8B',
        'name': 'Walkers Rd – Smith Cove – South Sound – Frank Sound – Cayman Kai',
        'color': '#3F51B5',
        'frequency': 'Every 30 minutes',
        'description': 'Walkers Rd • Smith Cove • South Sound Dock • Cleander Drive • Frank Sound • Cayman Kai',
        'stops': [
            ('George Town Depot',           19.2869, -81.3797),
            ('Walkers Road',                19.2800, -81.3650),
            ('Smith Cove',                  19.2750, -81.3850),
            ('South Sound',                 19.2700, -81.3700),
            ('South Sound Dock',            19.2650, -81.3600),
            ('Cleander Drive',              19.2800, -81.3000),
            ('Frank Sound',                 19.3100, -81.1500),
            ('Cayman Kai',                  19.3850, -81.2700),
        ]
    },

    # ── Queens Highway / Far East ────────────────────────────────────────────
    {
        'route_number': '9A',
        'name': 'Queens Highway – Gun Bay – Frank Sound – Botanic Park',
        'color': '#009688',
        'frequency': 'Every 5–10 minutes',
        'description': 'Queens Highway • Gun Bay • Frank Sound • Botanic Park • Mastic Trail',
        'stops': [
            ('George Town Depot',           19.2869, -81.3797),
            ('Red Bay',                     19.2920, -81.3400),
            ('Prospect',                    19.2936, -81.3339),
            ('Savannah',                    19.2897, -81.2800),
            ('Bodden Town',                 19.2842, -81.2528),
            ('Breakers',                    19.2819, -81.1747),
            ('East End',                    19.3036, -81.0914),
            ('Gun Bay',                     19.2950, -81.0800),
            ('Frank Sound',                 19.3100, -81.1500),
            ('Botanic Park',                19.3200, -81.1300),
            ('Mastic Trail',                19.3300, -81.1600),
        ]
    },
]


class Command(BaseCommand):
    help = 'Seed database with REAL Cayman Islands bus routes from official PTU map'

    def handle(self, *args, **options):
        self.stdout.write('\n🇰🇾  Seeding REAL Cayman Islands bus routes...\n')

        bus_num = 1
        for route_data in CAYMAN_ROUTES:
            stops_data = route_data.pop('stops')
            frequency  = route_data.pop('frequency', '')

            route, created = Route.objects.update_or_create(
                route_number=route_data['route_number'],
                defaults=route_data
            )
            action = '✅ Created' if created else '🔄 Updated'
            self.stdout.write(f'  {action}  {route.route_number:5s}  {route.name}')
            self.stdout.write(f'         Frequency: {frequency}')

            RouteStop.objects.filter(route=route).delete()

            for order, (name, lat, lng) in enumerate(stops_data, 1):
                stop, _ = Stop.objects.get_or_create(
                    name=name,
                    defaults={'latitude': lat, 'longitude': lng}
                )
                RouteStop.objects.create(
                    route=route,
                    stop=stop,
                    order=order,
                    estimated_minutes_from_start=(order - 1) * 4
                )

            # Create a sample bus for each route
            Bus.objects.get_or_create(
                bus_number=f'CI-{bus_num:03d}',
                defaults={
                    'route':    route,
                    'latitude': stops_data[0][1],
                    'longitude':stops_data[0][2],
                    'status':   'active',
                    'has_ac':   True,
                }
            )
            bus_num += 1

        total = len(CAYMAN_ROUTES)
        self.stdout.write(self.style.SUCCESS(
            f'\n🚌 Done! Seeded {total} official Cayman Islands routes.\n'
            f'   Routes: WB1, WB2, WB3 (West Bay) | 4A (Interior)\n'
            f'           7A, 7B (East End) | 8A, 8B (North Side) | 9A (Queens Hwy)\n\n'
            f'   Run the server:  python manage.py runserver\n'
            f'   Visit:           http://127.0.0.1:8000/\n'
        ))
