#!/bin/bash
set -e
echo "=== OVNEX v1.2.1 Full Deploy (binary + chain reset) ==="
REMOTE_TMP="/tmp/ovnex-v1.2.1"
cd "$REMOTE_TMP"
ls -la
echo "[1] Extracted version kontrol..."
./ovnexd --version 2>&1 || echo "(version alinamiyor)"
echo "[2] Servisler durduruluyor..."
sudo systemctl stop ovnex-node1 ovnex-node2 ovnex-telemetry 2>/dev/null || true
pkill -9 -f ovnexd 2>/dev/null || true
sleep 3
echo "[3] Binary kuruluyor..."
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
echo "[4] Kurulan binary version:"
"$BIN_DIR/ovnexd" --version 2>&1 || true
echo "[5] Zincir SIFIRLANIYOR (yeni genesis ile baslatmak icin)..."
rm -rf /home/azureuser/ovnex/node1/lmdb
rm -rf /home/azureuser/ovnex/node2/lmdb
rm -f /home/azureuser/ovnex/node1/p2pstate.bin
rm -f /home/azureuser/ovnex/node2/p2pstate.bin
echo "Chain temizlendi."
echo "[6] Servisler baslatiliyor..."
sudo systemctl start ovnex-node1
sleep 5
sudo systemctl start ovnex-node2
sleep 2
sudo systemctl start ovnex-telemetry || true
sleep 5
sudo systemctl is-active ovnex-node1 && echo "node1: ACTIVE" || echo "node1: HATA"
sudo systemctl is-active ovnex-node2 && echo "node2: ACTIVE" || echo "node2: HATA"
sudo systemctl is-active ovnex-telemetry && echo "telemetry: ACTIVE" || echo "telemetry: YOK"
echo "[7] Log (genesis olusumu)..."
sudo journalctl -u ovnex-node1 -n 30 --no-pager
echo "[8] Genesis dogrulama (RPC uzerinden)..."
sleep 10
curl -s -X POST http://127.0.0.1:28081/json_rpc \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":"0","method":"get_block_header_by_height","params":{"height":0}}' | head -c 600
echo ""
echo "[9] Block 1 var mi kontrol..."
curl -s -X POST http://127.0.0.1:28081/json_rpc \
  -H "Content-Type: application/json" \
  -d '{"jsonrpc":"2.0","id":"0","method":"get_block_header_by_height","params":{"height":1}}' | head -c 600
echo ""
echo "=== v1.2.1 FULL DEPLOY TAMAMLANDI ==="
