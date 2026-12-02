#!/bin/bash
export LD_LIBRARY_PATH=/home/azureuser/ovnex/lib:$LD_LIBRARY_PATH
cd /home/azureuser/ovnex/bin

SEED="abbey abbey abbey abbey abbey abbey abbey abbey abbey abbey abbey abbey abbey abbey abbey abbey abbey abbey abbey abbey abbey abbey abbey abbey viking"
WALLET=/tmp/ovnex_testvec

rm -f $WALLET $WALLET.keys 2>/dev/null

# Non-interactive restore: seed via stdin
printf '%s\n0\n' "$SEED" | timeout 30 ./ovnex-wallet-cli \
  --restore-deterministic-wallet \
  --generate-new-wallet $WALLET \
  --password "testpass123" \
  --daemon-address 127.0.0.1:28081 \
  --trusted-daemon \
  --log-level 0 \
  --non-interactive 2>&1 | tee /tmp/wallet_gen_output.txt

echo "--- OUTPUT GREP ---"
grep -iE "(address|wallet|wt[A-Za-z0-9]{90,})" /tmp/wallet_gen_output.txt || cat /tmp/wallet_gen_output.txt | head -30
rm -f $WALLET $WALLET.keys /tmp/wallet_gen_output.txt
