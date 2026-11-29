#!/bin/bash
# =========================================
#  OVNEX (OVNX) CPU Miner - Linux x64
#  Pool: 172.174.131.15:3333 | Algo: RandomX
#  Usage: ./start_mining.sh [wallet_address] [threads]
# =========================================

WALLET="${1:-}"
THREADS="${2:-}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
XMRIG_VER="6.22.2"
XMRIG_URL="https://github.com/xmrig/xmrig/releases/download/v${XMRIG_VER}/xmrig-${XMRIG_VER}-linux-x64.tar.gz"

echo ""
echo "  OVNEX (OVNX) CPU Miner - Linux x64"
echo "  Pool: 172.174.131.15:3333"
echo "  Algorithm: RandomX (CPU-only)"
echo ""

# ── Wallet address ──────────────────────────────────────────────────────
if [ -z "$WALLET" ]; then
    echo -n "Enter your OVNEX wallet address (starts with Wt): "
    read -r WALLET
fi
if [ -z "$WALLET" ]; then
    echo "ERROR: Wallet address cannot be empty."
    echo "Visit https://ovnex.io/wallet.html to create a free wallet."
    exit 1
fi

# ── Auto-download xmrig if missing ─────────────────────────────────────
XMRIG="${SCRIPT_DIR}/xmrig"
if [ ! -x "$XMRIG" ]; then
    # check system xmrig
    SYS_XMRIG="$(command -v xmrig 2>/dev/null)"
    if [ -n "$SYS_XMRIG" ]; then
        XMRIG="$SYS_XMRIG"
    else
        echo "[*] xmrig not found. Auto-downloading XMRig ${XMRIG_VER}..."
        echo "    This is a one-time download (~3 MB)."
        echo ""
        TMP_TAR="${SCRIPT_DIR}/xmrig_tmp.tar.gz"
        # Try wget, then curl
        if command -v wget &>/dev/null; then
            wget -q --show-progress "$XMRIG_URL" -O "$TMP_TAR"
        elif command -v curl &>/dev/null; then
            curl -L --progress-bar "$XMRIG_URL" -o "$TMP_TAR"
        else
            echo "ERROR: wget or curl required. Install one and retry."
            echo "  sudo apt install wget   OR   sudo apt install curl"
            exit 1
        fi
        if [ ! -f "$TMP_TAR" ]; then
            echo "ERROR: Download failed. Please manually download:"
            echo "  $XMRIG_URL"
            exit 1
        fi
        echo "[*] Extracting..."
        tar -xzf "$TMP_TAR" -C "$SCRIPT_DIR" --strip-components=1 \
            "xmrig-${XMRIG_VER}/xmrig" 2>/dev/null || \
        tar -xzf "$TMP_TAR" -C "$SCRIPT_DIR" 2>/dev/null
        rm -f "$TMP_TAR"
        # Try to find xmrig in extracted location
        if [ ! -x "${SCRIPT_DIR}/xmrig" ]; then
            FOUND="$(find "${SCRIPT_DIR}" -name "xmrig" -type f 2>/dev/null | head -1)"
            if [ -n "$FOUND" ]; then
                mv "$FOUND" "${SCRIPT_DIR}/xmrig"
            fi
        fi
        chmod +x "${SCRIPT_DIR}/xmrig" 2>/dev/null
        if [ ! -x "${SCRIPT_DIR}/xmrig" ]; then
            echo "ERROR: Could not extract xmrig binary."
            exit 1
        fi
        echo "[OK] XMRig downloaded and ready."
        XMRIG="${SCRIPT_DIR}/xmrig"
    fi
fi

# ── Thread count ────────────────────────────────────────────────────────
CPUS=$(nproc 2>/dev/null || echo 1)
if [ -z "$THREADS" ]; then
    echo -n "CPU threads to use [default=1, max=${CPUS}]: "
    read -r THREADS
    THREADS="${THREADS:-1}"
fi

echo ""
echo "  [START] Mining OVNX..."
echo "   Wallet : $WALLET"
echo "   Pool   : 172.174.131.15:3333"
echo "   Threads: $THREADS"
echo "   Press CTRL+C to stop."
echo ""

exec "$XMRIG" \
    -o 172.174.131.15:3333 \
    -u "$WALLET" \
    -p "OVNEX-Linux" \
    -a rx/0 \
    --threads "$THREADS" \
    --donate-level 0 \
    --http-host 127.0.0.1 \
    --http-port 3334 \
    --keepalive \
    --retry-pause 10 \
    --no-color
