#!/bin/bash
# OVNEX v1.2.0 Remote Deploy Script
# Sunucuda dogrudan calistirilir
set -e

REMOTE_TMP="/tmp/ovnex-v1.2.0"
BIN_DIR="/home/azureuser/ovnex/bin"
LIB_DIR="/home/azureuser/ovnex/lib"

echo "=== OVNEX v1.2.0 Chain Reset & Deploy ==="
echo "Tarih: $(date)"

# 1. Extract
echo "[1] Binary extract ediliyor..."
cd "$REMOTE_TMP"
# Eski extract'i temizle (sadece binary'ler, tar'i koru)
rm -f ovnexd ovnex-wallet-cli ovnex-wallet-rpc run_ovnexd.sh
rm -rf lib_old 2>/dev/null || true
tar xzf ovnex-linux-x64-v1.2.0.tar.gz
echo "Extract edilen:"
ls -la "$REMOTE_TMP/"

# 2. Version kontrol
echo "[2] Binary version kontrol..."
chmod +x ovnexd 2>/dev/null || true
./ovnexd --version 2>&1 || echo "(version bilgisi alinamiyor)"

# 3. Servisleri durdur
echo "[3] Servisler durduruluyor..."
sudo systemctl stop ovnex-node1 2>/dev/null && echo "ovnex-node1: stopped" || echo "ovnex-node1: zaten durdu"
sudo systemctl stop ovnex-node2 2>/dev/null && echo "ovnex-node2: stopped" || echo "ovnex-node2: zaten durdu"
sudo systemctl stop ovnex-telemetry 2>/dev/null || true
# pkill ile de dene
pkill -9 -f "ovnexd" 2>/dev/null && echo "pkill: ovnexd sonlandirildi" || echo "pkill: zaten durmus"
sleep 3

# 4. Binary'leri kur
echo "[4] Binary'ler kuruluyor..."
mkdir -p "$BIN_DIR" "$LIB_DIR"
for b in ovnexd ovnex-wallet-cli ovnex-wallet-rpc ovnex-miner; do
    if [ -f "$REMOTE_TMP/$b" ]; then
        cp -f "$REMOTE_TMP/$b" "$BIN_DIR/$b"
        chmod +x "$BIN_DIR/$b"
        echo "Kuruldu: $b ($(stat -c%s "$BIN_DIR/$b") bytes)"
    fi
done
# Lib dosyalari
if [ -d "$REMOTE_TMP/lib" ]; then
    cp -rf "$REMOTE_TMP/lib/"* "$LIB_DIR/" 2>/dev/null || true
    echo "Kutuphaneler kopyalandi."
fi

# Version dogrula
echo "--- Kurulan version ---"
"$BIN_DIR/ovnexd" --version 2>&1 || echo "(version alinamiyor)"

# 5. Eski chain data sil
echo "[5] Eski chain data siliniyor..."
rm -rf /home/azureuser/node1/lmdb
rm -rf /home/azureuser/node2/lmdb
mkdir -p /home/azureuser/node1/lmdb
mkdir -p /home/azureuser/node2/lmdb
rm -f /home/azureuser/node1/p2pstate.bin
rm -f /home/azureuser/node2/p2pstate.bin
echo "Chain data temizlendi."

# 6. Servisleri baslat
echo "[6] Servisler v1.2.0 ile baslatiliyor..."
sudo systemctl start ovnex-node1
sleep 5
sudo systemctl start ovnex-node2
sleep 2
sudo systemctl start ovnex-telemetry || true
sleep 3

echo "--- Servis durumlari ---"
sudo systemctl is-active ovnex-node1 && echo "ovnex-node1: ACTIVE" || echo "ovnex-node1: BASLATMA HATASI"
sudo systemctl is-active ovnex-node2 && echo "ovnex-node2: ACTIVE" || echo "ovnex-node2: BASLATMA HATASI"
sudo systemctl is-active ovnex-telemetry && echo "ovnex-telemetry: ACTIVE" || echo "ovnex-telemetry: HATALI/YOKTU"

# 7. Log
echo "[7] Son 20 log satiri (node1)..."
sudo journalctl -u ovnex-node1 -n 20 --no-pager 2>/dev/null || true

echo "=== Deploy tamamlandi! ==="
echo "Node1: 172.174.131.15:28080 | RPC: :28081"
echo "Node2: 172.174.131.15:38080 | RPC: :38081"
