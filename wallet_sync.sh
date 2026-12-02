#!/bin/bash
# OVNEX Kurucu Cüzdan Sync ve Bakiye Kontrolü
# Seed: 25 kelime (GIZLI_KURUCU_CUZDAN_SEED.txt'den)
set -e

BIN="/home/azureuser/ovnex/bin/ovnex-wallet-cli"
WALLET_FILE="/home/azureuser/ovnex/wallet/founder"
WALLET_PASS="ovnex_founder_2026"
DAEMON="127.0.0.1:28081"
SEED_WORDS="citadel cavernous sample gnaw morsel onslaught pitched pencil jeans nerves basin jobs macro cunning betting pledge leisure siren zero vessel kettle joking reduce rejoices betting"

echo "=== OVNEX Kurucu Cuzdan Sync ==="
echo "Daemon: $DAEMON"
echo "Wallet: $WALLET_FILE"
echo ""

# Önce eski wallet varsa kaldır
rm -f "${WALLET_FILE}.keys" "${WALLET_FILE}.address.txt" 2>/dev/null || true

# Expect benzeri otomatik cevap ile wallet restore
# --restore-deterministic-wallet noninteractive modu
"$BIN" \
  --daemon-address "$DAEMON" \
  --restore-deterministic-wallet \
  --generate-new-wallet "$WALLET_FILE" \
  --password "$WALLET_PASS" \
  --non-interactive \
  --log-level 1 \
  <<EOF
$SEED_WORDS
0
exit
EOF

echo ""
echo "=== Wallet dosyasi olusturuldu ==="
ls -la /home/azureuser/ovnex/wallet/
echo ""
echo "=== Bakiye sorgusu ==="
"$BIN" \
  --daemon-address "$DAEMON" \
  --wallet-file "$WALLET_FILE" \
  --password "$WALLET_PASS" \
  --log-level 0 \
  --non-interactive \
  <<EOF
refresh
balance
exit
EOF
