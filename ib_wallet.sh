export LD_LIBRARY_PATH=~/ovnex/lib:$LD_LIBRARY_PATH

# Create test wallet using wallet-cli
mkdir -p ~/ovnex/wallet

# Check if wallet already exists
if [ -f ~/ovnex/wallet/test.wallet ]; then
    echo "Test c?zdan? zaten mevcut."
else
    echo "Yeni test c?zdan? olu?turuluyor..."
    echo "test_wallet_2026" | ~/ovnex/bin/ovnex-wallet-cli \
        --generate-new-wallet ~/ovnex/wallet/test.wallet \
        --password "test_wallet_2026" \
        --daemon-address 127.0.0.1:28081 \
        --trusted-daemon \
        --non-interactive \
        --command "exit" 2>&1 | head -30 || true
fi

# Start wallet-rpc for test wallet to get address
pkill -f "wallet-rpc.*test" 2>/dev/null; sleep 2

nohup ~/ovnex/bin/ovnex-wallet-rpc \
    --rpc-bind-port 28085 \
    --rpc-bind-ip 127.0.0.1 \
    --wallet-file ~/ovnex/wallet/test.wallet \
    --password "test_wallet_2026" \
    --daemon-address 127.0.0.1:28081 \
    --trusted-daemon \
    --disable-rpc-login \
    > ~/ovnex/logs/test-wallet-rpc.log 2>&1 &
echo "wallet-rpc PID: $!"
sleep 15
pgrep -f "wallet-rpc.*test" && echo "RUNNING" || pgrep -f "wallet-rpc" && echo "RUNNING (port 28085)" || echo "NOT RUNNING"
tail -10 ~/ovnex/logs/test-wallet-rpc.log | grep -v "SSL peer"