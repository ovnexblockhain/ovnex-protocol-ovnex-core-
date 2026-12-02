export LD_LIBRARY_PATH=~/ovnex/lib:$LD_LIBRARY_PATH
echo "=== readelf ile lib kontrolu ==="
objdump -p ~/ovnex/bin/ovnexd 2>/dev/null | grep NEEDED || true

echo "=== Test run ==="
~/ovnex/bin/ovnexd --version 2>&1 || echo "version test failed"

echo "=== Daemon baslat ==="
pkill -f "ovnex/bin/ovnexd" 2>/dev/null || true
sleep 2
mkdir -p ~/ovnex/node1 ~/ovnex/logs
nohup bash -c "export LD_LIBRARY_PATH=~/ovnex/lib:/usr/lib:$LD_LIBRARY_PATH; ~/ovnex/bin/ovnexd --data-dir ~/ovnex/node1 --log-file ~/ovnex/logs/node1.log --log-level 1 --rpc-bind-ip 127.0.0.1 --rpc-bind-port 28081 --p2p-bind-port 28080 --add-exclusive-node 172.174.131.15:28080 --no-igd --out-peers 2 --in-peers 0" > ~/ovnex/logs/node1.stdout 2>&1 &
echo "PID: $!"
sleep 25
echo "--- Running processes ---"
ps aux | grep ovnex | grep -v grep || echo "No ovnex processes"
echo "--- Height ---"
curl -s http://127.0.0.1:28081/get_height 2>/dev/null || echo "RPC not ready"
echo "--- Log ---"
tail -15 ~/ovnex/logs/node1.log 2>/dev/null || tail -15 ~/ovnex/logs/node1.stdout 2>/dev/null || echo "No log"