#!/bin/bash
export LD_LIBRARY_PATH=/home/azureuser/ovnex/lib:$LD_LIBRARY_PATH
cd /home/azureuser/ovnex/bin

SEED="abbey abbey abbey abbey abbey abbey abbey abbey abbey abbey abbey abbey abbey abbey abbey abbey abbey abbey abbey abbey abbey abbey abbey abbey viking"
WALLET=/tmp/ovnex_testvec
rm -f $WALLET $WALLET.keys 2>/dev/null

# Use expect to drive the interactive CLI
if command -v expect >/dev/null 2>&1; then
  expect -c "
    set timeout 30
    spawn ./ovnex-wallet-cli --restore-deterministic-wallet --generate-new-wallet $WALLET --password testpass123 --daemon-address 127.0.0.1:28081 --trusted-daemon --log-level 0
    expect {
      \"electrum\" { send \"$SEED\r\" }
      \"seed\" { send \"$SEED\r\" }
    }
    expect {
      \"restore from\" { send \"0\r\" }
      \"height\" { send \"0\r\" }
      \"(optional)\" { send \"\r\" }
    }
    expect {
      \"address\" {}
      \"wallet\" {}
      timeout { puts \"TIMEOUT\" }
    }
    after 5000
    expect eof
  " 2>&1 | grep -iE "(Wt[A-Za-z0-9]{90,})" | head -3
else
  # No expect ? use python pexpect equivalent via stdin
  printf '%s\n0\n' "$SEED" | timeout 30 ./ovnex-wallet-cli \
    --restore-deterministic-wallet \
    --generate-new-wallet $WALLET \
    --password testpass123 \
    --daemon-address 127.0.0.1:28081 \
    --trusted-daemon \
    --log-level 0 2>&1 | grep -iE "(Wt[A-Za-z0-9]{90,})" | head -3
fi
rm -f $WALLET $WALLET.keys 2>/dev/null
