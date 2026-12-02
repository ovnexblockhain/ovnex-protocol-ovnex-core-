#!/bin/bash
# OVNEX Stratum Pool Kurulum Scripti
set -e

POOL_DIR="/home/azureuser/ovnex/pool"
POOL_SCRIPT="/home/azureuser/ovnex/pool/ovnex_stratum_pool.py"
SERVICE_FILE="/etc/systemd/system/ovnex-stratum-pool.service"

echo "=== OVNEX Stratum Pool Kurulumu ==="

# 1. Dizin olustur
mkdir -p "$POOL_DIR"
cp /tmp/ovnex_stratum_pool.py "$POOL_SCRIPT"
chmod +x "$POOL_SCRIPT"

# 2. aiohttp kur (asyncio HTTP client icin)
echo "[1] Python bagimliliklar kuruluyor..."
pip3 install aiohttp --quiet --break-system-packages 2>/dev/null || pip3 install aiohttp --quiet 2>/dev/null || true
python3 -c "import aiohttp; print('aiohttp OK: ' + aiohttp.__version__)"

# 3. systemd service olustur
echo "[2] systemd servisi olusturuluyor..."
sudo bash -c "cat > $SERVICE_FILE" <<'SYSTEMD_EOF'
[Unit]
Description=OVNEX RandomX Stratum Mining Pool
After=ovnex-node1.service network-online.target
Wants=ovnex-node1.service

[Service]
Type=simple
User=azureuser
WorkingDirectory=/home/azureuser/ovnex/pool
ExecStart=/usr/bin/python3 /home/azureuser/ovnex/pool/ovnex_stratum_pool.py
Restart=always
RestartSec=10
StandardOutput=journal
StandardError=journal
Environment=PYTHONUNBUFFERED=1

[Install]
WantedBy=multi-user.target
SYSTEMD_EOF

# 4. Servisi baslat
sudo systemctl daemon-reload
sudo systemctl enable ovnex-stratum-pool
sudo systemctl start ovnex-stratum-pool
sleep 3

# 5. Durum kontrol
echo "[3] Servis durumu:"
sudo systemctl is-active ovnex-stratum-pool && echo "ovnex-stratum-pool: ACTIVE" || echo "ovnex-stratum-pool: BASLATMA HATASI"
echo ""
echo "[4] Port 3333 dinliyor mu:"
ss -tlnp | grep 3333 && echo "PORT 3333: ACIK" || echo "PORT 3333: HENUZ ACILMADI (5 saniye bekle)"
sleep 5
ss -tlnp | grep 3333 || echo "(henuz acilmadi)"
echo ""
echo "[5] Son log satirlari:"
sudo journalctl -u ovnex-stratum-pool -n 15 --no-pager

echo ""
echo "=== Stratum Pool Kurulumu Tamamlandi ==="
echo "Madenciler: stratum+tcp://172.174.131.15:3333"
echo "XMRig config: pool url=172.174.131.15:3333, algo=rx/0"
