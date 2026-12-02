export LD_LIBRARY_PATH=~/ovnex/lib:$LD_LIBRARY_PATH
pkill -f "ovnex/bin/ovnexd" 2>/dev/null; sleep 2
mkdir -p ~/ovnex/node1 ~/ovnex/logs
rm -f ~/ovnex/logs/node1.log

~/ovnex/bin/ovnexd \
  --data-dir ~/ovnex/node1 \
  --log-file ~/ovnex/logs/node1.log \
  --log-level 2 \
  --rpc-bind-ip 127.0.0.1 --rpc-bind-port 28081 \
  --p2p-bind-port 28080 \
  --add-exclusive-node 172.174.131.15:28080 \
  --no-igd --out-peers 2 --in-peers 0 \
  --detach
sleep 25
echo "--- Full log ---"
cat ~/ovnex/logs/node1.log 2>/dev/null | head -60
echo "---"
curl -s http://127.0.0.1:28081/get_height 2>/dev/null || echo "RPC down"
pgrep -f "ovnex/bin/ovnexd" && echo "RUNNING" || echo "STOPPED"