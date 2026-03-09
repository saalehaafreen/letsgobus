#!/usr/bin/env python3
"""
LetsGo – Raspberry Pi GPS Bus Tracker
======================================
Install on each bus's Raspberry Pi.

Hardware Setup:
  - GPS Module (e.g. NEO-6M / NEO-8M) connected via UART
    TX  → GPIO 15 (RXD)  [Pin 10]
    RX  → GPIO 14 (TXD)  [Pin 8]
    VCC → 3.3V or 5V
    GND → GND

  - OR use a USB GPS dongle (appears as /dev/ttyUSB0)

Dependencies:
  pip install pyserial pynmea2 requests

Enable UART on Raspberry Pi:
  sudo raspi-config → Interface Options → Serial Port
  Disable login shell, Enable serial hardware
  Then reboot.

Usage:
  python3 tracker.py --bus CI-001 --server http://YOUR_SERVER_IP:8000
"""

import time
import math
import argparse
import logging
import serial
import pynmea2
import requests
from datetime import datetime

# ─── Config ────────────────────────────────────────────────────────────────
DEFAULT_GPS_PORT   = '/dev/ttyAMA0'   # Change to /dev/ttyUSB0 for USB dongle
DEFAULT_BAUD       = 9600
DEFAULT_SERVER     = 'http://127.0.0.1:8000'
SEND_INTERVAL      = 5                # seconds between GPS updates
RETRY_INTERVAL     = 10              # seconds to wait before retrying on error

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    datefmt='%H:%M:%S'
)
log = logging.getLogger('letsgo-tracker')


# ─── Haversine Distance ─────────────────────────────────────────────────────
def haversine(lat1, lon1, lat2, lon2):
    """Return distance in km between two GPS coordinates."""
    R = 6371
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (math.sin(dlat/2)**2 +
         math.cos(math.radians(lat1)) *
         math.cos(math.radians(lat2)) *
         math.sin(dlon/2)**2)
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


# ─── Heading Calculation ────────────────────────────────────────────────────
def calculate_heading(lat1, lon1, lat2, lon2):
    """Calculate bearing in degrees from point 1 to point 2."""
    dlon = math.radians(lon2 - lon1)
    lat1r = math.radians(lat1)
    lat2r = math.radians(lat2)
    x = math.sin(dlon) * math.cos(lat2r)
    y = (math.cos(lat1r) * math.sin(lat2r) -
         math.sin(lat1r) * math.cos(lat2r) * math.cos(dlon))
    bearing = math.degrees(math.atan2(x, y))
    return (bearing + 360) % 360


# ─── GPS Reader ─────────────────────────────────────────────────────────────
class GPSReader:
    def __init__(self, port, baud):
        self.port = port
        self.baud = baud
        self.ser = None

    def connect(self):
        try:
            self.ser = serial.Serial(self.port, self.baud, timeout=1)
            log.info(f"✅ GPS connected on {self.port} @ {self.baud} baud")
            return True
        except serial.SerialException as e:
            log.error(f"❌ Cannot open GPS port {self.port}: {e}")
            return False

    def read_position(self):
        """
        Read lines from GPS until we get a valid GPRMC or GNRMC sentence.
        Returns dict with lat, lng, speed, heading or None.
        """
        if not self.ser or not self.ser.is_open:
            return None

        timeout = time.time() + 5  # 5 second timeout per read
        while time.time() < timeout:
            try:
                raw = self.ser.readline().decode('ascii', errors='replace').strip()
                if not raw.startswith('$'):
                    continue

                # Parse NMEA sentence
                try:
                    msg = pynmea2.parse(raw)
                except pynmea2.ParseError:
                    continue

                # GPRMC / GNRMC = Recommended Minimum (has lat, lng, speed)
                if isinstance(msg, pynmea2.types.talker.RMC):
                    if msg.status == 'A':  # A = Active (valid fix)
                        return {
                            'lat':     float(msg.latitude),
                            'lng':     float(msg.longitude),
                            'speed':   float(msg.spd_over_grnd or 0) * 1.852,  # knots→km/h
                            'heading': float(msg.true_course or 0),
                            'timestamp': msg.datetime.isoformat() if msg.datetime else None,
                        }
                    else:
                        log.warning("⚠️  GPS has no fix yet (status=V). Waiting...")

            except Exception as e:
                log.debug(f"Read error: {e}")

        return None

    def close(self):
        if self.ser and self.ser.is_open:
            self.ser.close()


# ─── Server Reporter ────────────────────────────────────────────────────────
class ServerReporter:
    def __init__(self, server_url, bus_number):
        self.url = f"{server_url.rstrip('/')}/api/bus/location/"
        self.bus_number = bus_number
        self.session = requests.Session()
        self.fail_count = 0

    def send(self, position):
        payload = {
            'bus_number': self.bus_number,
            'lat':        position['lat'],
            'lng':        position['lng'],
            'speed':      round(position['speed'], 1),
            'heading':    round(position['heading'], 1),
        }
        try:
            resp = self.session.post(self.url, json=payload, timeout=5)
            if resp.status_code == 200:
                self.fail_count = 0
                log.info(f"📡 Sent → lat={payload['lat']:.6f}, "
                         f"lng={payload['lng']:.6f}, "
                         f"speed={payload['speed']}km/h")
                return True
            else:
                log.warning(f"⚠️  Server returned {resp.status_code}: {resp.text}")
        except requests.exceptions.ConnectionError:
            self.fail_count += 1
            log.warning(f"⚠️  Server unreachable (attempt {self.fail_count}) — will retry")
        except requests.exceptions.Timeout:
            log.warning("⚠️  Request timed out")
        return False


# ─── Simulated GPS (for testing without hardware) ───────────────────────────
class SimulatedGPS:
    """
    Simulates a bus moving along a route in Cayman Islands.
    Use this when testing without a real GPS module.
    Run with: python3 tracker.py --simulate
    """
    # George Town → West Bay route waypoints
    WAYPOINTS = [
        (19.2869, -81.3797),
        (19.2950, -81.3850),
        (19.3044, -81.3939),
        (19.3175, -81.3982),
        (19.3340, -81.3894),
        (19.3568, -81.3833),
        (19.3712, -81.3789),
        # Return
        (19.3568, -81.3833),
        (19.3340, -81.3894),
        (19.3175, -81.3982),
        (19.3044, -81.3939),
        (19.2950, -81.3850),
        (19.2869, -81.3797),
    ]

    def __init__(self):
        self.index = 0
        self.progress = 0.0

    def read_position(self):
        wp1 = self.WAYPOINTS[self.index % len(self.WAYPOINTS)]
        wp2 = self.WAYPOINTS[(self.index + 1) % len(self.WAYPOINTS)]

        # Interpolate between waypoints
        lat = wp1[0] + (wp2[0] - wp1[0]) * self.progress
        lng = wp1[1] + (wp2[1] - wp1[1]) * self.progress
        heading = calculate_heading(wp1[0], wp1[1], wp2[0], wp2[1])

        self.progress += 0.15
        if self.progress >= 1.0:
            self.progress = 0.0
            self.index = (self.index + 1) % len(self.WAYPOINTS)

        return {
            'lat':     lat,
            'lng':     lng,
            'speed':   35.0 + (hash(str(lat)) % 20),  # 35-55 km/h
            'heading': heading,
            'timestamp': datetime.now().isoformat(),
        }

    def connect(self):
        log.info("🎮 Simulated GPS active — moving along George Town → West Bay route")
        return True

    def close(self):
        pass


# ─── Main Loop ───────────────────────────────────────────────────────────────
def main():
    parser = argparse.ArgumentParser(description='LetsGo GPS Bus Tracker')
    parser.add_argument('--bus',      default='CI-001',              help='Bus number (e.g. CI-001)')
    parser.add_argument('--server',   default=DEFAULT_SERVER,         help='Django server URL')
    parser.add_argument('--port',     default=DEFAULT_GPS_PORT,       help='GPS serial port')
    parser.add_argument('--baud',     default=DEFAULT_BAUD, type=int, help='GPS baud rate')
    parser.add_argument('--interval', default=SEND_INTERVAL, type=int,help='Update interval (seconds)')
    parser.add_argument('--simulate', action='store_true',            help='Use simulated GPS (no hardware)')
    args = parser.parse_args()

    print(f"""
╔═══════════════════════════════════════╗
║   🚌  LetsGo GPS Bus Tracker          ║
║   Bus: {args.bus:<30}║
║   Server: {args.server:<27}║
║   Mode: {'SIMULATE' if args.simulate else 'LIVE GPS':<30}║
╚═══════════════════════════════════════╝
    """)

    # Choose GPS source
    gps = SimulatedGPS() if args.simulate else GPSReader(args.port, args.baud)
    reporter = ServerReporter(args.server, args.bus)

    # Connect GPS
    while not gps.connect():
        log.error(f"Retrying GPS connection in {RETRY_INTERVAL}s...")
        time.sleep(RETRY_INTERVAL)

    last_pos = None
    last_send = 0

    log.info("🟢 Tracker running. Press Ctrl+C to stop.\n")

    try:
        while True:
            now = time.time()

            # Read GPS position
            pos = gps.read_position()

            if pos:
                # Calculate distance from last point
                if last_pos:
                    dist = haversine(
                        last_pos['lat'], last_pos['lng'],
                        pos['lat'], pos['lng']
                    )
                    log.info(f"📍 Position: {pos['lat']:.6f}, {pos['lng']:.6f} "
                             f"| Speed: {pos['speed']:.1f} km/h "
                             f"| Moved: {dist*1000:.0f}m")
                else:
                    log.info(f"📍 First fix: {pos['lat']:.6f}, {pos['lng']:.6f}")

                # Send to server at defined interval
                if now - last_send >= args.interval:
                    reporter.send(pos)
                    last_send = now
                    last_pos = pos
            else:
                log.warning("No GPS fix. Waiting...")

            time.sleep(1)

    except KeyboardInterrupt:
        log.info("\n🛑 Tracker stopped.")
        gps.close()


if __name__ == '__main__':
    main()
