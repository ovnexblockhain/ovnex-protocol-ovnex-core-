#!/bin/bash
# Instabox setup script - run via SSH
# Sets up ovnexd node syncing from Azure + creates test wallet

set -e

AZURE_NODE="172.174.131.15:28080"
BINARY_URL="https://github.com/ovnexblockhain/ovnex-protocol-ovnex-core-/releases/download/v1.2.2/ovnex-linux-x64-v1.2.2.tar.gz"

echo "=== OVNEX v1.2.2 Instabox Kurulumu ==="
echo "Sunucu: $(uname -a)"
echo "RAM: $(free -h | grep Mem | awk '{print $2}')"
echo "Disk: $(df -h / | tail -1 | awk '{print $4}') boş"

# Create dirs
mkdir -p ~/ovnex/bin ~/ovnex/node1 ~/ovnex/logs ~/ovnex/wallet
echo "Dizinler oluşturuldu."

# Check if binary already installed
if [ ! -f ~/ovnex/bin/ovnexd ]; then
    echo ""
    echo "=== Binary indiriliyor ==="
    cd /tmp
    rm -f ovnex-v122.tar.gz
    wget -q "$BINARY_URL" -O ovnex-v122.tar.gz
    echo "İndirildi: $(ls -lh /tmp/ovnex-v122.tar.gz | awk '{print $5}')"
    
    echo "=== Binary kuruluyor ==="
    mkdir -p /tmp/ovnex-extract
    tar -xzf ovnex-v122.tar.gz -C /tmp/ovnex-extract/
    
    BINDIR=$(find /tmp/ovnex-extract -name 'ovnexd' -type f | head -1 | xargs dirname)
    echo "Binary dizini: $BINDIR"
    
    cp "$BINDIR/ovnexd" ~/ovnex/bin/
    [ -f "$BINDIR/ovnex-wallet-cli" ] && cp "$BINDIR/ovnex-wallet-cli" ~/ovnex/bin/ || true
    [ -f "$BINDIR/ovnex-wallet-rpc" ] && cp "$BINDIR/ovnex-wallet-rpc" ~/ovnex/bin/ || true
    chmod +x ~/ovnex/bin/ovnexd ~/ovnex/bin/ovnex-wallet-cli 2>/dev/null || true
    
    rm -rf /tmp/ovnex-extract /tmp/ovnex-v122.tar.gz
    echo "Binary kuruldu."
else
    echo "Binary zaten kurulu: $(~/ovnex/bin/ovnexd --version 2>/dev/null | head -1)"
fi

# Check libs
echo ""
echo "=== Library kontrolü ==="
ldd ~/ovnex/bin/ovnexd 2>&1 | grep "not found" || echo "Tüm kütüphaneler tamam."

# Install missing libs
MISSING=$(ldd ~/ovnex/bin/ovnexd 2>&1 | grep "not found" | awk '{print $1}')
if [ -n "$MISSING" ]; then
    echo "Eksik lib'ler: $MISSING"
    if echo "$MISSING" | grep -q "protobuf"; then
        sudo apt-get update -qq
        sudo apt-get install -y libprotobuf23 2>/dev/null || sudo apt-get install -y libprotobuf32 2>/dev/null || true
    fi
fi

# Kill old daemon if running
pkill -f "ovnex/bin/ovnexd" 2>/dev/null || true
sleep 2

# Start daemon (light mode - sync only, no mining)
echo ""
echo "=== ovnexd başlatılıyor (Azure: $AZURE_NODE) ==="
nohup ~/ovnex/bin/ovnexd \
  --data-dir ~/ovnex/node1 \
  --log-file ~/ovnex/logs/node1.log \
  --log-level 1 \
  --rpc-bind-ip 127.0.0.1 \
  --rpc-bind-port 28081 \
  --p2p-bind-port 28080 \
  --add-exclusive-node "$AZURE_NODE" \
  --no-igd \
  --out-peers 2 \
  --in-peers 0 \
  --disable-dns-checkpoints \
  > ~/ovnex/logs/node1.stdout 2>&1 &

DAEMON_PID=$!
echo "Daemon başlatıldı (PID: $DAEMON_PID)"
echo "15 saniye bekleniyor..."
sleep 15

# Check if running
if pgrep -f "ovnex/bin/ovnexd" > /dev/null; then
    echo "Daemon çalışıyor."
else
    echo "HATA: Daemon başlamadı! Log:"
    tail -20 ~/ovnex/logs/node1.log 2>/dev/null || tail -20 ~/ovnex/logs/node1.stdout
    exit 1
fi

# Check sync status
echo ""
echo "=== Zincir durumu ==="
HEIGHT=$(curl -s http://127.0.0.1:28081/get_height 2>/dev/null)
echo "Height: $HEIGHT"

# Create test wallet (non-interactive via expect or echo)
echo ""
echo "=== Test cüzdanı oluşturuluyor ==="
if [ ! -f ~/ovnex/wallet/test.wallet ]; then
    # Use --generate-new-wallet with --password
    timeout 30 ~/ovnex/bin/ovnex-wallet-cli \
        --generate-new-wallet ~/ovnex/wallet/test.wallet \
        --password "test_wallet_2026" \
        --daemon-address 127.0.0.1:28081 \
        --trusted-daemon \
        --command "address" \
        --non-interactive 2>/dev/null || true
    
    echo "Cüzdan dosyası: $(ls -lh ~/ovnex/wallet/test.wallet 2>/dev/null || echo 'oluşturulamadı')"
else
    echo "Test cüzdanı zaten mevcut."
fi

# Get wallet address
echo ""
echo "=== Log son satırlar ==="
tail -15 ~/ovnex/logs/node1.log 2>/dev/null | grep -v "SSL\|ssl"

echo ""
echo "=== KURULUM TAMAMLANDI ==="
echo "Daemon PID: $(pgrep -f 'ovnex/bin/ovnexd' | head -1)"
