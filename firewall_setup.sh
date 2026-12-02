#!/bin/bash
# OVNEX Azure Firewall & Fail2ban Hardening
# Portlar: 22 (SSH), 28080 (P2P), 3333 (Stratum), 8080 (Pool API)
# Kapalı: 28081 (RPC sadece localhost), 38080-38082 (Node2 sadece localhost)
set -e

echo "=== OVNEX Guvenlik Duvari Kurulumu ==="

# 1. fail2ban kur
echo "[1] fail2ban kuruluyor..."
sudo apt-get update -qq
sudo apt-get install -y -qq fail2ban ufw

# 2. ufw sifirla ve temel kurallar
echo "[2] UFW kurallari ayarlaniyor..."
sudo ufw --force reset

# Default: hepsini engelle, cikisa izin ver
sudo ufw default deny incoming
sudo ufw default allow outgoing

# SSH (rate-limit ile)
sudo ufw limit 22/tcp comment 'SSH rate-limited'

# OVNEX P2P Seed Node
sudo ufw allow 28080/tcp comment 'OVNEX P2P mainnet'

# Stratum Mining Pool
sudo ufw allow 3333/tcp comment 'OVNEX Stratum pool'

# Pool HTTP API (sadece gerekirse)
sudo ufw allow 8080/tcp comment 'OVNEX Pool API'

# 28081 (RPC) — Dis erisime KAPALI, localhost-only
# ufw'ye eklenmediginden otomatik kapali

# UFW'yi aktif et
sudo ufw --force enable
sudo ufw status verbose

echo ""
echo "[3] fail2ban ayarlaniyor..."
sudo bash -c 'cat > /etc/fail2ban/jail.local << "FAIL2BAN_CONF"
[DEFAULT]
bantime  = 3600
findtime = 600
maxretry = 5
backend  = systemd

[sshd]
enabled = true
port    = 22
logpath = %(sshd_log)s
maxretry = 3
bantime  = 86400

[sshd-ddos]
enabled  = true
port     = 22
logpath  = %(sshd_log)s
maxretry = 10
findtime = 60
bantime  = 3600
FAIL2BAN_CONF'

sudo systemctl enable fail2ban
sudo systemctl restart fail2ban
sleep 2
sudo fail2ban-client status
echo ""
echo "[4] Aktif portlar kontrol:"
sudo ss -tlnp | grep -E '22|28080|3333|8080|28081|38080'
echo ""
echo "=== Guvenlik Duvari Kurulumu Tamamlandi ==="
echo "Acik: 22 (SSH, rate-limited), 28080 (P2P), 3333 (Stratum), 8080 (Pool API)"
echo "Kapali: 28081 (RPC sadece localhost), 38080-38082 (Node2 sadece localhost)"
