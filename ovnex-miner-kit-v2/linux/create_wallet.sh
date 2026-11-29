#!/bin/bash
# ═══════════════════════════════════════════════════════════════════════
#  OVNEX (OVNX) — Linux Cüzdan Oluşturucu
#  Bu script OVNEX node + wallet-cli'yi indirir ve yeni bir cüzdan oluşturur.
#  Kullanım: ./create_wallet.sh [cüzdan_adı]
# ═══════════════════════════════════════════════════════════════════════

WALLET_NAME="${1:-ovnex_wallet}"
BINARY_URL="https://github.com/ovnexblockhain/ovnex-protocol-ovnex-core-/releases/download/v1.2.3/ovnex-linux-x64-v1.2.3.tar.gz"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DL_DIR="$SCRIPT_DIR/ovnex-bin"

echo ""
echo "  OVNEX (OVNX) — Cüzdan Oluşturucu (Linux)"
echo ""

# ── Binary zaten var mı? ────────────────────────────────────────────────
if [ ! -x "$DL_DIR/ovnex-wallet-cli" ]; then
    echo "OVNEX binary indiriliyor (v1.2.3, ~36 MB)..."
    mkdir -p "$DL_DIR"
    if command -v wget >/dev/null 2>&1; then
        wget -q --show-progress -O "$DL_DIR/ovnex.tar.gz" "$BINARY_URL"
    elif command -v curl >/dev/null 2>&1; then
        curl -L --progress-bar -o "$DL_DIR/ovnex.tar.gz" "$BINARY_URL"
    else
        echo "HATA: wget veya curl gerekli."
        exit 1
    fi
    echo "Çıkartılıyor..."
    tar xzf "$DL_DIR/ovnex.tar.gz" -C "$DL_DIR" 2>/dev/null
    # tar içindeki dizin yapısını bul
    if [ ! -f "$DL_DIR/ovnex-wallet-cli" ]; then
        WCLI=$(find "$DL_DIR" -name "ovnex-wallet-cli" -type f | head -1)
        if [ -n "$WCLI" ]; then
            cp "$WCLI" "$DL_DIR/ovnex-wallet-cli"
            chmod +x "$DL_DIR/ovnex-wallet-cli"
        else
            echo "HATA: ovnex-wallet-cli bulunamadı!"
            exit 1
        fi
    fi
    rm -f "$DL_DIR/ovnex.tar.gz"
    echo "Binary hazır."
fi

echo ""
echo "  Yeni cüzdan oluşturuluyor: $WALLET_NAME"
echo "  ─ Bir şifre belirleyin (girmesiniz görünmez)"
echo "  ─ 25 kelimelik seed'i KAĞIDA YAZIN — cüzdan kurtarma anahtarı!"
echo "  ─ 'W' ile başlayan adresiniz mining'de kullanılır."
echo ""

WALLET_CLI="$DL_DIR/ovnex-wallet-cli"
LIB_DIR=$(dirname "$WALLET_CLI")/lib
if [ -d "$LIB_DIR" ]; then
    export LD_LIBRARY_PATH="$LIB_DIR:$LD_LIBRARY_PATH"
fi

$WALLET_CLI --generate-new-wallet "$SCRIPT_DIR/$WALLET_NAME" --daemon-address 172.174.131.15:28081 --trusted-daemon

echo ""
echo "  Cüzdan dosyaları: $SCRIPT_DIR/$WALLET_NAME[.keys]"
echo "  Adresinizi görmek için: $WALLET_CLI --wallet-file $SCRIPT_DIR/$WALLET_NAME"
echo ""
