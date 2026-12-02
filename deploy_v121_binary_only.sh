#!/bin/bash
set -e
echo "=== OVNEX v1.2.1 Binary Deploy (sadece binary guncelle, chain SILME) ==="
REMOTE_TMP="/tmp/ovnex-v1.2.1"
mkdir -p "$REMOTE_TMP"
echo "Waiting for tar extraction..."
# Extract
cd "$REMOTE_TMP"
tar xzf ovnex-linux-x64-v1.2.1.tar.gz 2>/dev/null || tar xzf /tmp/ovnex-v1.2.1/ovnex-linux-x64-v1.2.1.tar.gz
ls -la
echo "[1] Version kontrol (before install)..."
./ovnexd --version 2>&1 || echo "(version alinamiyo)"
echo "[2] Servisler durduruluyor..."
sudo systemctl stop ovnex-node1 ovnex-node2 2>/dev/null || true
pkill -9 -f ovnexd 2>/dev/null || true
sleep 3
echo "[3] Binary yükleniyor..."
BIN_DIR="/home/azureuser/ovnex/bin"
for b in ovnexd ovnex-wallet-cli ovnex-wallet-rpc ovnex-miner; do
    if [ -f "$REMOTE_TMP/$b" ]; then
        cp -f "$REMOTE_TMP/$b" "$BIN_DIR/$b"
        chmod +x "$BIN_DIR/$b"
        echo "Kuruldu: $b ($(stat -c%s "$BIN_DIR/$b") bytes)"
    fi
done
if [ -d "$REMOTE_TMP/lib" ]; then
    cp -rf "$REMOTE_TMP/lib/"* /home/azureuser/ovnex/lib/ 2>/dev/null || true
fi
echo "[4] Version dogrulama..."
"$BIN_DIR/ovnexd" --version 2>&1 || echo "(version)"
echo "[5] Zincir data KORUNUYOR (sadece binary degistiriliyor)..."
echo "node1/lmdb var mi: $(ls /home/azureuser/ovnex/node1/ 2>/dev/null | wc -l) dosya"
echo "node2/lmdb var mi: $(ls /home/azureuser/ovnex/node2/ 2>/dev/null | wc -l) dosya"
echo "[6] Servisler yeniden baslatiliyor..."
sudo systemctl start ovnex-node1
sleep 5
sudo systemctl start ovnex-node2
sleep 2
sudo systemctl start ovnex-telemetry || true
sleep 5
sudo systemctl is-active ovnex-node1 && echo "node1: ACTIVE" || echo "node1: HATA"
sudo systemctl is-active ovnex-node2 && echo "node2: ACTIVE" || echo "node2: HATA"
echo "[7] Log kontrol..."
sudo journalctl -u ovnex-node1 -n 20 --no-pager
echo "=== v1.2.1 deploy tamamlandi ==="