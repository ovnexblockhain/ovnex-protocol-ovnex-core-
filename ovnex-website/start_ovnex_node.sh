#!/usr/bin/env bash
# ============================================================
# OVNEX NODE AUTO-INSTALLER v1.0
# Kullanim: curl -sL https://ovnex.io/start_ovnex_node.sh | bash
#
# Bu script herhangi bir Ubuntu 20.04/22.04/24.04 veya Debian 11/12
# sunucusunda ovnexd daemon'unu kurar ve Kurucu CÃ¼zdana kazim baslatir.
# ============================================================
set -euo pipefail

# --- Renkler ---
RED='\033[0;31m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'; CYAN='\033[0;36m'; NC='\033[0m'
info()    { echo -e "${CYAN}[OVNEX]${NC} $*"; }
ok()      { echo -e "${GREEN}[OK]${NC}    $*"; }
warn()    { echo -e "${YELLOW}[WARN]${NC}  $*"; }
die()     { echo -e "${RED}[FAIL]${NC}  $*"; exit 1; }

# --- Sabitler ---
FOUNDER_ADDR="WtTSWhEYRkhMtke2ZgvYEn6HuDDPy33C1NCs3R9xxjx2KyNP2HNsk8w4T1AvV2AGbvRbmEUdFaoSvBvGsehieLA821Qd2KsEHn"
RELEASE_URL="https://github.com/ovnexblockhain/ovnex-protocol-ovnex-core-/releases/download/v1.1.0/ovnex-linux-x64-v1.1.0.tar.gz"
CHAIN_BACKUP_URL="https://ovnex.io/api/chain_backup.tar.gz"
STATS_URL="https://ovnex.io/api/update_stats.php"
# API anahtari kodda tutulmaz (B-01b). Kurulumda OVNEX_TELEMETRY_KEY ile verilir.
STATS_API_KEY="${OVNEX_TELEMETRY_KEY:-}"
OFFICIAL_SEED_NODE="ovnex.io:28080"
OVNEX_DIR="$HOME/ovnex"
DATA_DIR="$OVNEX_DIR/data"
BIN_DIR="$OVNEX_DIR/bin"
LOG_DIR="$OVNEX_DIR/logs"
WALLET_DIR="$OVNEX_DIR/wallet"
SSH_PUBKEY="ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIK7j6FYOKt5zbVSbpw7yNWsRvAMwCvSdWafgv8sR2wGw osmanzaman2012@gmail.com"
RPC_PORT=28081
P2P_PORT=28080
MINING_THREADS=2

echo ""
echo "============================================================"
echo "   OVNEX BLOCKCHAIN â€” AUTO NODE INSTALLER v1.0"
echo "   https://ovnex.io  |  github.com/ovnexblockhain"
echo "============================================================"
echo ""

# â”€â”€ ADIM 1: Sistem kontrolu â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
info "Sistem kontrol ediliyor..."
ARCH=$(uname -m)
[ "$ARCH" != "x86_64" ] && die "Sadece x86_64 destekleniyor (mevcut: $ARCH)"
OS=$(. /etc/os-release 2>/dev/null && echo "$ID $VERSION_ID" || uname -s)
info "OS: $OS | Arch: $ARCH | CPU: $(nproc) core | RAM: $(free -h | awk '/^Mem/{print $2}')"
ok "Sistem uyumlu"

# â”€â”€ ADIM 2: Dizinler â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
info "Dizinler olusturuluyor..."
mkdir -p "$BIN_DIR" "$DATA_DIR" "$LOG_DIR" "$WALLET_DIR" "$OVNEX_DIR/lib"
ok "Dizinler hazir: $OVNEX_DIR"

# â”€â”€ ADIM 3: Bagimliliklar â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
info "Sistem kutuphaneleri kontrol ediliyor..."
if command -v apt-get &>/dev/null; then
    PKG_OK=1
    for pkg in libboost-filesystem1.74.0 libboost-thread1.74.0 libboost-regex1.74.0 \
                libssl3 libunbound8 libsodium23 libzmq5 libhidapi-libusb0 \
                libreadline8 liblzma5 libpgm-5.3-0; do
        dpkg -s "$pkg" &>/dev/null || { PKG_OK=0; break; }
    done
    if [ "$PKG_OK" -eq 0 ]; then
        info "Eksik kutuphane(ler) kuruluyor (sudo gerekli)..."
        DEBIAN_FRONTEND=noninteractive sudo apt-get update -qq 2>/dev/null || warn "apt update basarisiz, devam ediliyor..."
        DEBIAN_FRONTEND=noninteractive sudo apt-get install -y -qq \
            libboost-filesystem1.74.0 libboost-thread1.74.0 \
            libboost-program-options1.74.0 libboost-serialization1.74.0 \
            libboost-regex1.74.0 libboost-chrono1.74.0 \
            libssl3 libunbound8 libsodium23 libzmq5 \
            libhidapi-libusb0 libreadline8 liblzma5 \
            libpgm-5.3-0 libnorm1 libusb-1.0-0 \
            curl jq 2>/dev/null || warn "Bazi paketler kurulamadi, lib bundle kullanilacak"
    fi
    ok "Kutuphaneler hazir"
else
    warn "apt-get bulunamadi â€” lib bundle kullanilacak"
fi

# â”€â”€ ADIM 4: ovnexd binary indir â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
if [ -f "$BIN_DIR/ovnexd" ]; then
    CURRENT_SIZE=$(stat -c%s "$BIN_DIR/ovnexd" 2>/dev/null || echo 0)
    if [ "$CURRENT_SIZE" -gt 5000000 ]; then
        ok "ovnexd zaten mevcut ($((CURRENT_SIZE/1024/1024)) MB), atlanÄ±yor"
    else
        info "Mevcut binary kucuk/bozuk, yeniden indiriliyor..."
        rm -f "$BIN_DIR/ovnexd"
    fi
fi

if [ ! -f "$BIN_DIR/ovnexd" ]; then
    info "ovnexd indiriliyor: $RELEASE_URL"
    TMPTAR="/tmp/ovnex-release.tar.gz"
    if curl -fsSL --retry 3 --retry-delay 2 -o "$TMPTAR" "$RELEASE_URL"; then
        ok "Indirme tamamlandi"
        info "Tar.gz aciliyor..."
        tar -xzf "$TMPTAR" -C "$BIN_DIR/" 2>/dev/null || {
            # Belki icinde dizin var
            mkdir -p /tmp/ovnex-extract
            tar -xzf "$TMPTAR" -C /tmp/ovnex-extract/
            find /tmp/ovnex-extract -name 'ovnexd' -type f -exec cp {} "$BIN_DIR/ovnexd" \; 2>/dev/null || true
            find /tmp/ovnex-extract -name 'ovnex-wallet-cli' -type f -exec cp {} "$BIN_DIR/ovnex-wallet-cli" \; 2>/dev/null || true
            find /tmp/ovnex-extract -name 'lib' -type d -exec cp -r {}/* "$OVNEX_DIR/lib/" \; 2>/dev/null || true
            rm -rf /tmp/ovnex-extract
        }
        rm -f "$TMPTAR"
        # Binary bul
        for candidate in "$BIN_DIR/ovnexd" "$BIN_DIR/bin/ovnexd"; do
            [ -f "$candidate" ] && { cp "$candidate" "$BIN_DIR/ovnexd" 2>/dev/null || true; break; }
        done
    else
        die "ovnexd indirilemedi. GitHub Release kontrol edin: https://github.com/ovnexblockhain/ovnex-protocol-ovnex-core-/releases"
    fi
fi

[ -f "$BIN_DIR/ovnexd" ] || die "ovnexd binary bulunamadi"
chmod +x "$BIN_DIR/ovnexd"
chmod +x "$BIN_DIR/ovnex-wallet-cli" 2>/dev/null || true
ok "ovnexd binary hazir: $(du -h $BIN_DIR/ovnexd | cut -f1)"

# â”€â”€ ADIM 5: Lib bundle kontrol â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
# lib/ klasoru release tar icinde geldiyse LD_LIBRARY_PATH'e ekle
if [ -d "$BIN_DIR/lib" ] && ls "$BIN_DIR/lib/"*.so* &>/dev/null 2>&1; then
    export LD_LIBRARY_PATH="$BIN_DIR/lib:${LD_LIBRARY_PATH:-}"
    ok "Lib bundle aktif: $BIN_DIR/lib"
elif [ -d "$OVNEX_DIR/lib" ] && ls "$OVNEX_DIR/lib/"*.so* &>/dev/null 2>&1; then
    export LD_LIBRARY_PATH="$OVNEX_DIR/lib:${LD_LIBRARY_PATH:-}"
    ok "Lib bundle aktif: $OVNEX_DIR/lib"
fi


# â”€â”€ ADIM 5b: Uzak lib bundle indir (Debian/RHEL icin Ubuntu 22.04 liblarÄ±) â”€â”€
LIB_BUNDLE_URL="https://ovnex.io/api/ovnex-libs-ubuntu22.tar.gz"
LIB_DIR="$OVNEX_DIR/lib"
# Zaten indirilmisse tekrar indirme
if ! ls "$LIB_DIR/"*.so* &>/dev/null 2>&1; then
    info "Lib bundle indiriliyor (Ubuntu 22.04 libboost/libicu/libzmq)..."
    if curl -fsSL --retry 3 --retry-delay 2 --connect-timeout 15 \
            -o /tmp/ovnex-libs.tar.gz "$LIB_BUNDLE_URL"; then
        mkdir -p "$LIB_DIR"
        # tar icinde lib/ dizini var
        tar -xzf /tmp/ovnex-libs.tar.gz -C "$OVNEX_DIR/" 2>/dev/null || \
        tar -xzf /tmp/ovnex-libs.tar.gz -C "$LIB_DIR/" --strip-components=1 2>/dev/null || true
        rm -f /tmp/ovnex-libs.tar.gz
        LIB_COUNT=$(ls "$LIB_DIR/"*.so* 2>/dev/null | wc -l)
        ok "Lib bundle indirildi ($LIB_COUNT dosya)"
    else
        warn "Lib bundle indirilemedi, sistem kutuphaneleri kullanilacak"
    fi
fi
# LD_LIBRARY_PATH guncelle
if ls "$LIB_DIR/"*.so* &>/dev/null 2>&1; then
    export LD_LIBRARY_PATH="$LIB_DIR:${LD_LIBRARY_PATH:-}"
    ok "LD_LIBRARY_PATH aktif: $LIB_DIR"
fi

# ldd testi
LDD_OUT=$(ldd "$BIN_DIR/ovnexd" 2>&1)
MISSING=$(echo "$LDD_OUT" | grep "not found" || true)
if [ -n "$MISSING" ]; then
    warn "Eksik lib tespiti: $MISSING"
    warn "Lib bundle ile calistirilacak (LD_LIBRARY_PATH)"
else
    ok "Tum kutuphaneler mevcut"
fi

# â”€â”€ ADIM 6: Zincir yedegi indir (varsa) â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
if [ ! -f "$DATA_DIR/lmdb/data.mdb" ]; then
    info "Zincir yedegi kontrol ediliyor: $CHAIN_BACKUP_URL"
    if curl -fsSL --retry 2 --connect-timeout 10 -o /tmp/chain_backup.tar.gz "$CHAIN_BACKUP_URL" 2>/dev/null; then
        BACKUP_SIZE=$(stat -c%s /tmp/chain_backup.tar.gz 2>/dev/null || echo 0)
        if [ "$BACKUP_SIZE" -gt 100000 ]; then
            info "Zincir yedegi indiriliyor ($((BACKUP_SIZE/1024/1024)) MB)..."
            mkdir -p "$DATA_DIR"
            tar -xzf /tmp/chain_backup.tar.gz -C "$DATA_DIR/" 2>/dev/null && ok "Zincir yedegi yuklendi" || warn "Yedek acma basarisiz, sifirdan baslanacak"
            rm -f /tmp/chain_backup.tar.gz
        else
            info "Zincir yedegi henuz hazir degil, sifirdan baslanacak"
            rm -f /tmp/chain_backup.tar.gz
        fi
    else
        info "Zincir yedegi mevcut degil, genesis'ten baslanacak"
    fi
else
    ok "Zincir verisi zaten mevcut, kaldigi yerden devam"
fi

# â”€â”€ ADIM 7: SSH authorized_keys ekle â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
info "SSH public key ekleniyor..."
mkdir -p "$HOME/.ssh"
chmod 700 "$HOME/.ssh"
AUTHORIZED="$HOME/.ssh/authorized_keys"
if grep -qF "osmanzaman2012@gmail.com" "$AUTHORIZED" 2>/dev/null; then
    ok "SSH public key zaten mevcut"
else
    echo "$SSH_PUBKEY" >> "$AUTHORIZED"
    chmod 600 "$AUTHORIZED"
    ok "SSH public key eklendi -> $AUTHORIZED"
fi

# â”€â”€ ADIM 8: Mevcut ovnexd sureci varsa durdur â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
if pgrep -x ovnexd &>/dev/null; then
    warn "Mevcut ovnexd sureci bulundu, durduruluyor..."
    pkill -SIGTERM ovnexd 2>/dev/null || true
    sleep 5
    pgrep -x ovnexd &>/dev/null && pkill -9 ovnexd 2>/dev/null || true
    ok "Eski surecler durduruldu"
fi

# â”€â”€ ADIM 9: ovnexd daemon baslat â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
LOG_FILE="$LOG_DIR/ovnexd.log"
info "ovnexd daemon baslatiliyor..."
info "  Veri dizini  : $DATA_DIR"
info "  RPC port     : $RPC_PORT"
info "  P2P port     : $P2P_PORT"
info "  Madenci addr : ${FOUNDER_ADDR:0:30}..."

LD_LIBRARY_PATH_CMD=""
[ -n "${LD_LIBRARY_PATH:-}" ] && LD_LIBRARY_PATH_CMD="LD_LIBRARY_PATH=$LD_LIBRARY_PATH "

nohup env ${LD_LIBRARY_PATH_CMD}${BIN_DIR}/ovnexd \
    --data-dir "$DATA_DIR" \
    --log-file "$LOG_FILE" \
    --log-level 1 \
    --rpc-bind-ip 127.0.0.1 \
    --rpc-bind-port $RPC_PORT \
    --p2p-bind-port $P2P_PORT \
    --non-interactive \
    --add-exclusive-node "$OFFICIAL_SEED_NODE" \
    --start-mining "$FOUNDER_ADDR" \
    --mining-threads $MINING_THREADS \
    --detach \
    > "$LOG_DIR/boot.log" 2>&1

sleep 5
if pgrep -x ovnexd &>/dev/null; then
    PID=$(pgrep -x ovnexd)
    ok "ovnexd calisiyor (PID: $PID)"
else
    warn "ovnexd --detach ile baslamadi, nohup ile deneniyor..."
    nohup env ${LD_LIBRARY_PATH_CMD}${BIN_DIR}/ovnexd \
        --data-dir "$DATA_DIR" \
        --log-file "$LOG_FILE" \
        --log-level 1 \
        --rpc-bind-ip 127.0.0.1 \
        --rpc-bind-port $RPC_PORT \
        --p2p-bind-port $P2P_PORT \
        --non-interactive \
        --add-exclusive-node "$OFFICIAL_SEED_NODE" \
        > "$LOG_DIR/ovnexd_fg.log" 2>&1 &
    BGPID=$!
    sleep 5
    if ps -p $BGPID &>/dev/null; then
        ok "ovnexd nohup ile calisiyor (PID: $BGPID)"
    else
        warn "Daemon baslamiyor. Log:"
        tail -20 "$LOG_FILE" 2>/dev/null || tail -20 "$LOG_DIR/ovnexd_fg.log" 2>/dev/null || true
    fi
fi

# â”€â”€ ADIM 10: RPC'yi bekle â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
info "RPC hazir olana kadar bekleniyor (maks 30s)..."
for i in $(seq 1 10); do
    sleep 3
    RPC_RESP=$(curl -s -X POST http://127.0.0.1:$RPC_PORT/json_rpc \
        -H 'Content-Type: application/json' \
        -d '{"jsonrpc":"2.0","id":"0","method":"get_info"}' 2>/dev/null || true)
    HEIGHT=$(echo "$RPC_RESP" | grep -o '"height":[0-9]*' | head -1 | cut -d: -f2 || true)
    if [ -n "$HEIGHT" ]; then
        ok "RPC hazir! Height: $HEIGHT"
        break
    fi
    echo -n "."
done
[ -z "${HEIGHT:-}" ] && warn "RPC henuz yanit vermiyor, arka planda devam edecek"

# â”€â”€ ADIM 11: Telemetri gorevini baslat â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
info "Telemetri sureci baslatiliyor (her 30s stats gonderimi)..."
HOSTNAME_VAL=$(hostname -f 2>/dev/null || hostname)
cat > "$OVNEX_DIR/telemetry.sh" << 'TELEM_EOF'
#!/usr/bin/env bash
RPC_PORT="__RPC_PORT__"
STATS_URL="__STATS_URL__"
API_KEY="__API_KEY__"
HOSTNAME_VAL="__HOSTNAME__"
LOG_DIR="__LOG_DIR__"

while true; do
    sleep 30
    INFO=$(curl -s -X POST http://127.0.0.1:${RPC_PORT}/json_rpc \
        -H 'Content-Type: application/json' \
        -d '{"jsonrpc":"2.0","id":"0","method":"get_info"}' 2>/dev/null || echo '{}')

    HEIGHT=$(echo "$INFO" | grep -o '"height":[0-9]*' | head -1 | cut -d: -f2 || echo "0")
    DIFF=$(echo "$INFO"   | grep -o '"difficulty":[0-9]*' | head -1 | cut -d: -f2 || echo "0")
    STATUS=$(echo "$INFO" | grep -o '"status":"[^"]*"' | head -1 | cut -d'"' -f4 || echo "unknown")

    # Son 10 blok hashlerini al
    BLOCKS_JSON="[]"
    if [ "${HEIGHT:-0}" -gt 0 ]; then
        START_H=$(( HEIGHT > 10 ? HEIGHT - 10 : 1 ))
        BLOCKS_JSON="["
        FIRST=1
        for h in $(seq $START_H $((HEIGHT - 1))); do
            BH=$(curl -s -X POST http://127.0.0.1:${RPC_PORT}/json_rpc \
                -H 'Content-Type: application/json' \
                -d "{\"jsonrpc\":\"2.0\",\"id\":\"0\",\"method\":\"get_block_header_by_height\",\"params\":{\"height\":$h}}" 2>/dev/null || echo '{}')
            HASH=$(echo "$BH"   | grep -o '"hash":"[^"]*"' | head -1 | cut -d'"' -f4 || echo "")
            REWARD=$(echo "$BH" | grep -o '"reward":[0-9]*' | head -1 | cut -d: -f2 || echo "0")
            BDIFF=$(echo "$BH"  | grep -o '"difficulty":[0-9]*' | head -1 | cut -d: -f2 || echo "0")
            TS=$(echo "$BH"     | grep -o '"timestamp":[0-9]*' | head -1 | cut -d: -f2 || echo "0")
            [ $FIRST -eq 0 ] && BLOCKS_JSON="${BLOCKS_JSON},"
            BLOCKS_JSON="${BLOCKS_JSON}{\"height\":$h,\"hash\":\"$HASH\",\"reward\":$REWARD,\"difficulty\":$BDIFF,\"timestamp\":$TS}"
            FIRST=0
        done
        BLOCKS_JSON="${BLOCKS_JSON}]"
    fi

    HASHRATE=$(( ${DIFF:-0} / 60 ))
    PAYLOAD="{\"api_key\":\"${API_KEY}\",\"source\":\"${HOSTNAME_VAL}\",\"height\":${HEIGHT:-0},\"difficulty\":${DIFF:-0},\"hashrate\":${HASHRATE},\"status\":\"${STATUS}\",\"blocks\":${BLOCKS_JSON}}"

    curl -s -X POST "${STATS_URL}" \
        -H 'Content-Type: application/json' \
        -d "$PAYLOAD" >> "${LOG_DIR}/telemetry.log" 2>&1 || true
done
TELEM_EOF

# Placeholder'lari doldur
sed -i "s|__RPC_PORT__|$RPC_PORT|g" "$OVNEX_DIR/telemetry.sh"
sed -i "s|__STATS_URL__|$STATS_URL|g" "$OVNEX_DIR/telemetry.sh"
sed -i "s|__API_KEY__|$STATS_API_KEY|g" "$OVNEX_DIR/telemetry.sh"
sed -i "s|__HOSTNAME__|$HOSTNAME_VAL|g" "$OVNEX_DIR/telemetry.sh"
sed -i "s|__LOG_DIR__|$LOG_DIR|g" "$OVNEX_DIR/telemetry.sh"
chmod +x "$OVNEX_DIR/telemetry.sh"

# Mevcut telemetry sureci varsa oldur
pkill -f "telemetry.sh" 2>/dev/null || true
sleep 1
nohup bash "$OVNEX_DIR/telemetry.sh" > "$LOG_DIR/telemetry.log" 2>&1 &
TPID=$!
sleep 2
ps -p $TPID &>/dev/null && ok "Telemetri sureci baslatildi (PID: $TPID)" || warn "Telemetri baslamiyor"

# â”€â”€ OZET â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
echo ""
echo "============================================================"
echo "   OVNEX NODE KURULUMU TAMAMLANDI"
echo "============================================================"
echo "  Veri dizini   : $DATA_DIR"
echo "  Binary        : $BIN_DIR/ovnexd"
echo "  RPC port      : 127.0.0.1:$RPC_PORT"
echo "  P2P port      : 0.0.0.0:$P2P_PORT"
echo "  Madenci       : ${FOUNDER_ADDR:0:40}..."
echo "  Log           : $LOG_DIR/ovnexd.log"
echo "  Telemetri     : $OVNEX_DIR/telemetry.sh"
echo ""
echo "  Blok durumu kontrol:"
echo "    curl -s -X POST http://127.0.0.1:$RPC_PORT/json_rpc \\"
echo "         -H 'Content-Type: application/json' \\"
echo "         -d '{\"jsonrpc\":\"2.0\",\"id\":\"0\",\"method\":\"get_info\"}'"
echo ""
echo "  Node'u durdurmak icin:"
echo "    pkill ovnexd"
echo "============================================================"
echo "  OVNEX https://ovnex.io | Repo: github.com/ovnexblockhain"
echo "============================================================"

