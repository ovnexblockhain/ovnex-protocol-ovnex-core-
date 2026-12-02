#!/bin/bash
pkill -f ovnex-wallet-rpc 2>/dev/null || true
sleep 3

# Lock dosyasını temizle
rm -f /home/azureuser/ovnex/wallet/founder_restored.wallet.keys.lock 2>/dev/null || true

# expect ile refresh
nohup expect /tmp/close_refresh.exp > /tmp/refresh_out.txt 2>&1 &
echo "PID: $!"
sleep 10
cat /tmp/refresh_out.txt