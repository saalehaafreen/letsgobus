# 🚌 LetsGo – Smart Bus Travel Cayman Islands

A Django-based real-time bus tracking and ticketing app for the Cayman Islands,
inspired by the Chalo app (images provided).

---

## 🚀 Quick Setup

```bash
# 1. Create virtual environment
python -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run migrations
python manage.py migrate

# 4. Seed sample Cayman routes & data
python manage.py seed_data

# 5. Create admin user
python manage.py createsuperuser

# 6. Start the server
python manage.py runserver
```

Then open: **http://127.0.0.1:8000/**

Admin panel: **http://127.0.0.1:8000/admin/**

---

## 📱 Pages

| URL | Description |
|-----|-------------|
| `/` | Home dashboard — recent tickets, popular routes |
| `/map/` | Live bus tracking map (Leaflet + OpenStreetMap) |
| `/map/<route_id>/` | Track a specific route live |
| `/routes/` | All routes listing |
| `/routes/<number>/` | Route detail with stops & active buses |
| `/tickets/` | Buy ticket / pass (Select Product Type) |
| `/my-tickets/` | User ticket wallet |

---

## 🔌 REST API Endpoints

| Method | URL | Description |
|--------|-----|-------------|
| GET | `/api/buses/` | All active bus locations (JSON) |
| GET | `/api/buses/?route_id=1` | Buses for a specific route |
| GET | `/api/stops/<id>/arrivals/` | Next arrivals at a stop |
| GET | `/api/routes/<id>/stops/` | All stops for a route |
| POST | `/api/bus/location/` | Update bus GPS position (from Raspberry Pi) |

### GPS Tracker Payload (POST /api/bus/location/)
```json
{
  "bus_number": "CI-001",
  "lat": 19.2869,
  "lng": -81.3797,
  "speed": 35.5,
  "heading": 180
}
```

---

## 🗺️ Features

- **Real-time GPS tracking** — map auto-refreshes every 10 seconds
- **Live bus markers** on Leaflet/OpenStreetMap
- **Route stop timeline** with ETA
- **Ticket types**: Single, Day Pass, Weekly, Monthly, Super Saver, Student, Senior, Concession, Unlimited
- **NFC Card support** (model ready, UI shown)
- **Raspberry Pi GPS integration** via REST API
- **Django Admin** for managing all data
- **Mobile-responsive** with bottom navigation

---

## 🍓 Raspberry Pi GPS Tracker

Install on each bus:

```python
# tracker.py – runs on Raspberry Pi with GPS module
import requests, serial, time

GPS_PORT = '/dev/ttyAMA0'
SERVER = 'https://yourdomain.com'
BUS_NUMBER = 'CI-001'

ser = serial.Serial(GPS_PORT, 9600, timeout=1)

while True:
    line = ser.readline().decode('ascii', errors='replace')
    if line.startswith('$GPRMC'):
        # Parse NMEA and send to server
        requests.post(f'{SERVER}/api/bus/location/', json={
            'bus_number': BUS_NUMBER,
            'lat': parsed_lat,
            'lng': parsed_lng,
            'speed': parsed_speed,
            'heading': parsed_heading,
        })
    time.sleep(5)
```

---

## 🏗️ Project Structure

```
letsgo/
├── letsgo/
│   ├── settings.py
│   └── urls.py
├── transit/
│   ├── models.py        # Route, Stop, Bus, Ticket, NFCCard
│   ├── views.py         # All page + API views
│   ├── urls.py
│   ├── admin.py
│   ├── templates/transit/
│   │   ├── base.html
│   │   ├── home.html
│   │   ├── map.html
│   │   ├── routes.html
│   │   ├── route_detail.html
│   │   ├── buy_ticket.html
│   │   └── my_tickets.html
│   └── management/commands/
│       └── seed_data.py
├── manage.py
└── requirements.txt
```
