set -e
echo "=== Libs kurulumu ==="
mkdir -p ~/ovnex/lib
cd /tmp
tar -xzf ovnex-libs.tar.gz
cp lib/*.so* ~/ovnex/lib/ 2>/dev/null || cp lib/* ~/ovnex/lib/ 2>/dev/null || true
echo "Lib sayisi: $(ls ~/ovnex/lib/ | wc -l)"

echo "=== System paketler ==="
export DEBIAN_FRONTEND=noninteractive
sudo apt-get install -y libzmq5 libsodium23 libunbound8 libhidapi-libusb0 2>&1 | tail -5 || true

echo "=== ldd kontrol ==="
export LD_LIBRARY_PATH=~/ovnex/lib:$LD_LIBRARY_PATH
ldd ~/ovnex/bin/ovnexd 2>&1 | grep "not found" || echo "Tum liblar OK"

echo "=== Daemon baslat ==="
pkill -f "ovnex/bin/ovnexd" 2>/dev/null || true
sleep 2
mkdir -p ~/ovnex/node1 ~/ovnex/logs
export LD_LIBRARY_PATH=~/ovnex/lib:$LD_LIBRARY_PATH
nohup ~/ovnex/bin/ovnexd \
  --data-dir ~/ovnex/node1 \
  --log-file ~/ovnex/logs/node1.log \
  --log-level 1 \
  --rpc-bind-ip 127.0.0.1 \
  --rpc-bind-port 28081 \
  --p2p-bind-port 28080 \
  --add-exclusive-node 172.174.131.15:28080 \
  --no-igd \
  --out-peers 2 \
  --in-peers 0 \
  > ~/ovnex/logs/node1.stdout 2>&1 &
echo "Daemon PID: $!"
sleep 20
pgrep -f "ovnex/bin/ovnexd" && echo "RUNNING" || echo "STOPPED"
curl -s http://127.0.0.1:28081/get_height 2>/dev/null || echo "RPC not ready yet"
tail -10 ~/ovnex/logs/node1.stdout 2>/dev/null | grep -v "^$"