set -e
echo "[1] Servisler durduruluyor..."
sudo systemctl stop ovnex-node1 ovnex-node2 ovnex-telemetry 2>/dev/null || true
pkill -9 -f ovnexd 2>/dev/null || true
sleep 3
echo "[2] Chain data siliniyor..."
rm -rf /home/azureuser/ovnex/node1/lmdb
rm -rf /home/azureuser/ovnex/node2/lmdb
mkdir -p /home/azureuser/ovnex/node1
mkdir -p /home/azureuser/ovnex/node2
rm -f /home/azureuser/ovnex/node1/p2pstate.bin
rm -f /home/azureuser/ovnex/node2/p2pstate.bin
echo "Chain data temizlendi."
echo "[3] Servisler baslatiliyor..."
sudo systemctl start ovnex-node1
sleep 5
sudo systemctl start ovnex-node2
sleep 2
sudo systemctl start ovnex-telemetry || true
sleep 5
sudo systemctl is-active ovnex-node1 && echo "node1: ACTIVE" || echo "node1: HATA"
sudo systemctl is-active ovnex-node2 && echo "node2: ACTIVE" || echo "node2: HATA"
echo "[4] Genesis log..."
sudo journalctl -u ovnex-node1 -n 30 --no-pager