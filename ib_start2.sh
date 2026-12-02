export LD_LIBRARY_PATH=~/ovnex/lib:$LD_LIBRARY_PATH
echo "=== Version test ==="
~/ovnex/bin/ovnexd --version 2>&1 || echo "version failed: $?"

echo "=== ldd ==="
LD_LIBRARY_PATH=~/ovnex/lib ldd ~/ovnex/bin/ovnexd 2>&1 | grep -E "not found|=> /" | head -20

echo "=== Daemon baslat ==="
pkill -f "ovnex/bin/ovnexd" 2>/dev/null; sleep 2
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
  --no-igd --out-peers 2 --in-peers 0 \
  > ~/ovnex/logs/node1.stdout 2>&1 &
echo "PID: $!"
sleep 20
pgrep -f "ovnex/bin/ovnexd" && echo "RUNNING" || echo "NOT RUNNING"
curl -s http://127.0.0.1:28081/get_height 2>/dev/null || echo "RPC not ready"
tail -10 ~/ovnex/logs/node1.stdout | head -15