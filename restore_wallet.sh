#!/bin/bash
# OVNEX Kurucu Cüzdan Restore & Bakiye Sorgusu
# Non-interactive mod: stdin pipe ile

BIN="/home/azureuser/ovnex/bin/ovnex-wallet-cli"
WALLET_FILE="/home/azureuser/ovnex/wallet/founder"
WALLET_PASS="ovnex_founder_2026"
DAEMON="127.0.0.1:28081"

SEED="citadel cavernous sample gnaw morsel onslaught pitched pencil jeans nerves basin jobs macro cunning betting pledge leisure siren zero vessel kettle joking reduce rejoices betting"

echo "=== OVNEX Kurucu Cuzdan Restore ==="
echo "Daemon: $DAEMON"

# Eski wallet temizle
rm -f "${WALLET_FILE}" "${WALLET_FILE}.keys" "${WALLET_FILE}.address.txt" 2>/dev/null || true
mkdir -p /home/azureuser/ovnex/wallet

# Restore: pipe ile seed ve restore_height ver
# ovnex-wallet-cli --restore-deterministic-wallet sorulari:
# 1. Wallet dosya adi: (komut satirinda verildi)
# 2. Password: (pipe)
# 3. Mnemonic: (pipe)
# 4. Restore height (enter = 0): (pipe)
echo "Wallet restore ediliyor..."
printf '%s\n%s\n%s\n%s\n' \
    "$WALLET_PASS" \
    "$WALLET_PASS" \
    "$SEED" \
    "0" \
    | "$BIN" \
        --daemon-address "$DAEMON" \
        --restore-deterministic-wallet \
        --generate-new-wallet "$WALLET_FILE" \
        --non-interactive \
        --log-level 1 2>&1 | head -40

echo ""
echo "Wallet dosyasi olusturuldu mu:"
ls -la /home/azureuser/ovnex/wallet/ 2>/dev/null

echo ""
echo "=== Bakiye Sorgusu ==="
# Balance sorgusu
printf 'refresh\nbalance detail\nexit\n' \
    | "$BIN" \
        --daemon-address "$DAEMON" \
        --wallet-file "$WALLET_FILE" \
        --password "$WALLET_PASS" \
        --log-level 0 \
        --non-interactive 2>&1 | grep -E "Balance|Unlocked|refresh|height|Error|OVNX|ovnx" || true

echo ""
echo "=== Tamamlandi ==="
