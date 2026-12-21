<?php
/**
 * OVNEX Live Telemetry Receiver
 * Endpoint: https://ovnex.io/api/update_stats.php
 *
 * Node'lardan gelen POST verisini dogrular ve stats.json'a yazar.
 * Guvenligi: gizli API key (Authorization header veya JSON field).
 */

// --- Ayarlar ---
// API key artik KODA GOMULU DEGIL (2026-12-21, B-01b).
// Anahtar sadece su iki kaynaktan okunur:
//   1) Web kokunun DISINDAKI ozel dosya:
//        /home/<user>/domains/ovnex.io/private/ovnex_api_key.php
//        icerik: <?php return ['api_key' => 'YENI_ANAHTAR'];
//   2) OVNEX_TELEMETRY_KEY ortam degiskeni (PHP-FPM/FastCGI env)
// Hicbiri yoksa endpoint 503 doner; boylece sizmis eski anahtar gecersiz kalir.
$ovnx_key_file = __DIR__ . '/../../private/ovnex_api_key.php';
$ovnx_api_key  = '';

if (is_file($ovnx_key_file)) {
    $ovnx_cfg = include $ovnx_key_file;
    if (is_array($ovnx_cfg) && !empty($ovnx_cfg['api_key'])) {
        $ovnx_api_key = (string)$ovnx_cfg['api_key'];
    }
}
if ($ovnx_api_key === '') {
    $env_key = getenv('OVNEX_TELEMETRY_KEY');
    if (is_string($env_key) && $env_key !== '') {
        $ovnx_api_key = $env_key;
    }
}
if ($ovnx_api_key === '' || strlen($ovnx_api_key) < 16) {
    http_response_code(503);
    echo json_encode([
        'error'   => 'telemetry_not_configured',
        'message' => 'Sunucuda private/ovnex_api_key.php yok veya anahtar 16 karakterden kisa. '
                   . 'Telemetri kapali; stats.json degistirilmedi.',
    ]);
    exit;
}
define('API_KEY',        $ovnx_api_key);
define('STATS_FILE',     __DIR__ . '/stats.json');
define('HISTORY_FILE',   __DIR__ . '/block_history.json');
define('MAX_BLOCKS',     50);   // saklanacak max blok sayisi
define('MAX_LOG_LINES',  200);
define('LOG_FILE',       __DIR__ . '/update_log.txt');

header('Content-Type: application/json');
header('Access-Control-Allow-Origin: https://ovnex.io');
header('Access-Control-Allow-Methods: POST, OPTIONS');
header('Access-Control-Allow-Headers: Content-Type, Authorization, X-API-Key');

// OPTIONS preflight
if ($_SERVER['REQUEST_METHOD'] === 'OPTIONS') {
    http_response_code(200);
    echo '{"ok":true}';
    exit;
}

// Sadece POST kabul et
if ($_SERVER['REQUEST_METHOD'] !== 'POST') {
    http_response_code(405);
    echo json_encode(['error' => 'POST required']);
    exit;
}

// --- Girdi oku ---
$raw  = file_get_contents('php://input');
$data = json_decode($raw, true);

if (json_last_error() !== JSON_ERROR_NONE || !is_array($data)) {
    http_response_code(400);
    echo json_encode(['error' => 'Invalid JSON']);
    exit;
}

// --- API key dogrula ---
$provided_key = '';
// 1) JSON icinde
if (!empty($data['api_key'])) {
    $provided_key = $data['api_key'];
}
// 2) Header icinde
if (empty($provided_key)) {
    $provided_key = $_SERVER['HTTP_X_API_KEY']        ?? '';
}
if (empty($provided_key)) {
    $hdr = $_SERVER['HTTP_AUTHORIZATION'] ?? '';
    if (preg_match('/^Bearer\s+(.+)$/i', $hdr, $m)) {
        $provided_key = $m[1];
    }
}

if ($provided_key === '' || !hash_equals(API_KEY, $provided_key)) {
    http_response_code(403);
    echo json_encode(['error' => 'Unauthorized']);
    // Basarisiz denemeyi logla
    @file_put_contents(LOG_FILE,
        date('Y-m-d H:i:s') . " AUTH_FAIL ip=" . ($_SERVER['REMOTE_ADDR'] ?? '?') . "\n",
        FILE_APPEND | LOCK_EX);
    exit;
}

// --- Veriyi isle ---
$height     = intval($data['height']     ?? 0);
$difficulty = intval($data['difficulty'] ?? 0);
$hashrate   = intval($data['hashrate']   ?? ($difficulty > 0 ? intval($difficulty / 60) : 0));
$status     = preg_replace('/[^a-zA-Z_]/', '', $data['status'] ?? 'LIVE');
$source     = substr(preg_replace('/[^a-zA-Z0-9._-]/', '', $data['source'] ?? 'unknown'), 0, 64);
$new_blocks = $data['blocks'] ?? [];

// ——— YÜKSEKLİK DÜŞÜŞ KORUMASI ———
// Mevcut stats.json'daki h'den daha düşük bir değer gelirse reddet.
// Bu, eski Instabox-2'nin h=3937 loopunu yeni kaynaği geri ezmesini önler.
$current_h = 0;
if (file_exists(STATS_FILE)) {
    $cur = json_decode(file_get_contents(STATS_FILE), true);
    $current_h = intval($cur['height'] ?? 0);
}
if ($height > 0 && $height < $current_h) {
    http_response_code(409);
    echo json_encode([
        'error'     => 'height_regression',
        'message'   => "Incoming h=$height < current h=$current_h. Rejecting stale update.",
        'current_h' => $current_h,
        'incoming_h'=> $height,
        'source'    => $source,
    ]);
    @file_put_contents(LOG_FILE,
        date('Y-m-d H:i:s') . " REGRESSION_REJECTED src=$source incoming_h=$height current_h=$current_h\n",
        FILE_APPEND | LOCK_EX);
    exit;
}


// Block history guncelle
$history = [];
if (file_exists(HISTORY_FILE)) {
    $hist_raw = file_get_contents(HISTORY_FILE);
    $history  = json_decode($hist_raw, true) ?? [];
}

// Yeni bloklari ekle, duplicate'leri cikart (height'e gore)
$indexed = [];
foreach ($history as $b) {
    if (isset($b['height'])) $indexed[intval($b['height'])] = $b;
}
foreach ($new_blocks as $b) {
    if (isset($b['height']) && intval($b['height']) > 0) {
        $bh = intval($b['height']);
        $indexed[$bh] = [
            'height'     => $bh,
            'hash'       => substr(preg_replace('/[^a-f0-9]/', '', $b['hash'] ?? ''), 0, 64),
            'reward'     => intval($b['reward'] ?? 0),
            'difficulty' => intval($b['difficulty'] ?? 0),
            'timestamp'  => intval($b['timestamp'] ?? 0),
            'source'     => $source,
        ];
    }
}
krsort($indexed);  // en yuksek height once
$history = array_values(array_slice($indexed, 0, MAX_BLOCKS, true));

// --- Emisyon: zincirin gercek toplam basimi -------------------------------
// Eski kod blok basina 120 OVNX varsayiyordu; gercek taban odul ilk blokta
// ~17.592 OVNX ve egrinin azalan kolu ile devam ediyor. 120 OVNX varsayimi
// arzi h=3937 icin ~3.47M gosteriyordu (dogrusu ~3.07M).
//
// Oncelik 1: pusher'in gonderdigi already_generated_coins (ovnexd get_info)
// Oncelik 2: get_block_reward() formulu birebir hesaplanir
//            base = (MONEY_SUPPLY - generated) >> (EMISSION_SPEED_FACTOR_PER_MINUTE - 1)
//            base < FINAL_SUBSIDY_PER_MINUTE ise taban odul = FINAL_SUBSIDY_PER_MINUTE
$OVNX_PREMINE_ATOMIC  = 300000000000000;      // 3,000,000 OVNX
$OVNX_MONEY_SUPPLY    = 10000000000000000;    // 100,000,000 OVNX
$OVNX_FINAL_SUBSIDY   = 1000000;              // 0.01 OVNX/dk
$OVNX_EMISSION_SHIFT  = 20;                   // target_minutes=1 -> 20 - (1-1) = 20

function ovnex_emitted_atomic(int $height): int
{
    $supply   = 10000000000000000;
    $generated = 300000000000000;
    $final    = 1000000;
    $shift    = 20;
    $limit    = min($height, 500000);   // guvenlik siniri (~1 yil blok)
    for ($i = 1; $i <= $limit; $i++) {
        $base = ($supply - $generated) >> $shift;
        if ($base < $final) $base = $final;
        $generated += $base;
    }
    return $generated;
}

$provided_generated = intval($data['already_generated_coins'] ?? 0);
if ($provided_generated > 0) {
    $generated_atomic = $provided_generated;
    $generated_source = 'node_rpc';
} else {
    $generated_atomic = ovnex_emitted_atomic($height);
    $generated_source = 'curve_calc';
}

// Iki sema birlikte yazilir: eski (circulating_supply, atomik) ve yeni
// (already_generated_coins + circulating_supply_ovnx + block_reward_ovnx).
// Boylece /api/circulating_supply.php ve /api/summary.json.php ayni kaynagi okur.
$next_base = (($OVNX_MONEY_SUPPLY - $generated_atomic) >> $OVNX_EMISSION_SHIFT);
if ($next_base < $OVNX_FINAL_SUBSIDY) $next_base = $OVNX_FINAL_SUBSIDY;
$circulating_ovnx = round($generated_atomic / 1e8, 8);

$stats = [
    'status'                  => $status === '' ? 'LIVE' : strtoupper($status),
    'network'                 => 'mainnet',
    'height'                  => $height,
    'difficulty'              => $difficulty,
    'hashrate'                => $hashrate,
    'tx_pool_size'            => intval($data['tx_pool_size'] ?? 0),
    'already_generated_coins' => $generated_atomic,
    'circulating_supply'      => $generated_atomic,       // eski sema (atomik)
    'circulating_supply_ovnx' => $circulating_ovnx,       // yeni sema (OVNX)
    'block_reward_ovnx'       => round($next_base / 1e8, 8),
    'supply_source'           => $generated_source,
    'dev_fee_percent'         => 5,
    'miner_percent'           => 95,
    'target'                  => 60,
    'max_supply_ovnx'         => 100000000,
    'premine_ovnx'            => 3000000,
    '_updated'                => gmdate('Y-m-d\TH:i:s\Z'),
    'last_updated'            => gmdate('Y-m-d\TH:i:s\Z'),   // eski sema uyumu
    'last_source'             => $source,
    'network_type'            => 'mainnet',
    'version'                 => '1.0.0',
    'blocks'                  => array_slice($history, 0, 10),
    'p2p_port'                => 28080,
    'rpc_port'                => 28081,
];

// Optional founder telemetry: only stored when the authenticated pusher sends
// it. Lets the wallet balance-check page show the public founder balance.
if (isset($data['founder_address']) && preg_match('/^Wt[0-9A-Za-z]{85,105}$/', (string)$data['founder_address'])) {
    $stats['founder_address'] = (string)$data['founder_address'];
}
if (isset($data['founder_balance_ovnx']))  $stats['founder_balance_ovnx']  = (float)$data['founder_balance_ovnx'];
if (isset($data['founder_unlocked_ovnx'])) $stats['founder_unlocked_ovnx'] = (float)$data['founder_unlocked_ovnx'];

// Atomik yaz (tmpfile + rename)
$tmp_stats   = STATS_FILE   . '.tmp.' . getmypid();
$tmp_history = HISTORY_FILE . '.tmp.' . getmypid();

$ok_stats   = file_put_contents($tmp_stats,   json_encode($stats,   JSON_PRETTY_PRINT | JSON_UNESCAPED_SLASHES)) !== false;
$ok_history = file_put_contents($tmp_history, json_encode($history, JSON_PRETTY_PRINT | JSON_UNESCAPED_SLASHES)) !== false;

if ($ok_stats)   rename($tmp_stats,   STATS_FILE);
if ($ok_history) rename($tmp_history, HISTORY_FILE);

// Log yaz
$log_line = sprintf(
    "%s | src=%-20s | h=%-6d | diff=%-10d | hr=%-8d | blks=%d\n",
    date('Y-m-d H:i:s'), $source, $height, $difficulty, $hashrate, count($new_blocks)
);
// Log dosyasini max satir sayisinda tut
if (file_exists(LOG_FILE)) {
    $lines = file(LOG_FILE);
    if (count($lines) >= MAX_LOG_LINES) {
        $lines = array_slice($lines, -intval(MAX_LOG_LINES * 0.8));
        file_put_contents(LOG_FILE, implode('', $lines), LOCK_EX);
    }
}
@file_put_contents(LOG_FILE, $log_line, FILE_APPEND | LOCK_EX);

// Basarili yanit
http_response_code(200);
echo json_encode([
    'ok'          => true,
    'height'      => $height,
    'blocks_stored' => count($history),
    'ts'          => gmdate('Y-m-d\TH:i:s\Z'),
]);
