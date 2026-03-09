#!/bin/bash
# LetsGo – Raspberry Pi Setup Script
# Run with: bash install.sh

echo "================================================"
echo "  🚌  LetsGo GPS Tracker – Raspberry Pi Setup  "
echo "================================================"

# Update system
sudo apt-get update -y

# Install Python deps
pip3 install pyserial pynmea2 requests

# Enable UART (disable Bluetooth to free up the UART)
echo "Configuring UART for GPS module..."
sudo sed -i 's/console=serial0,115200 //' /boot/cmdline.txt 2>/dev/null || true

# For Pi 3/4/Zero 2: disable BT to get full UART
if ! grep -q "dtoverlay=disable-bt" /boot/config.txt; then
  echo -e "\n# Disable Bluetooth to free UART for GPS\ndtoverlay=disable-bt" | sudo tee -a /boot/config.txt
fi

# Create systemd service so tracker starts on boot
sudo tee /etc/systemd/system/letsgo-tracker.service > /dev/null << 'EOF'
[Unit]
Description=LetsGo GPS Bus Tracker
After=network.target

[Service]
Type=simple
User=pi
WorkingDirectory=/home/pi/letsgo
ExecStart=/usr/bin/python3 /home/pi/letsgo/tracker.py --bus CI-001 --server http://YOUR_SERVER_IP:8000
Restart=always
RestartSec=10
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
EOF

echo ""
echo "✅ Setup complete!"
echo ""
echo "Next steps:"
echo "  1. Edit the server IP in: /etc/systemd/system/letsgo-tracker.service"
echo "  2. sudo systemctl daemon-reload"
echo "  3. sudo systemctl enable letsgo-tracker"
echo "  4. sudo systemctl start letsgo-tracker"
echo "  5. sudo reboot"
echo ""
echo "To check logs: journalctl -u letsgo-tracker -f"
