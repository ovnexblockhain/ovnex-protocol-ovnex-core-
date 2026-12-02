#!/bin/bash
# Önce mevcut wallet-cli süreçlerini öldür
pkill -f "ovnex-wallet-cli" 2>/dev/null || true
sleep 2

# Expect ile restore et - arka planda
expect /tmp/restore_wallet.exp > /tmp/wallet_restore_output.txt 2>&1 &
echo "PID: $!"
sleep 5
echo "İlk 5 saniye çıktı:"
cat /tmp/wallet_restore_output.txt