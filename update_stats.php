<?php
/**
 * OVNEX Live Telemetry Receiver v2
 * Endpoint: https://ovnex.io/api/update_stats.php
 *
 * Node'lardan gelen POST verisini dogrular ve stats.json'a yazar.
 * v2: last_block_age_sec, server_timestamp, miners_online, pool_hashrate,
 *     top_block_hash alanlari eklendi (server-side yas hesabi icin).
 */

// --- Ayarlar ---
// API anahtari kodda tutulmaz (B-01b). private/ovnex_api_key.php veya OVNEX_TELEMETRY_KEY.
$ovnx_key_file = __DIR__ . '/../private/ovnex_api_key.php';
$ovnx_api_key  = '';
if (is_file($ovnx_key_file)) {
    $ovnx_cfg = include $ovnx_key_file;
    if (is_array($ovnx_cfg) && !empty($ovnx_cfg['api_key'])) $ovnx_api_key = $ovnx_cfg['api_key'];
}
if ($ovnx_api_key === '') { $ovnx_api_key = (string)getenv('OVNEX_TELEMETRY_KEY'); }
if ($ovnx_api_key === '') {
    http_response_code(503);
    echo json_encode(['error' => 'telemetry_not_configured']);
    exit;
}
define('API_KEY',        $ovnx_api_key);
define('STATS_FILE',     __DIR__ . '/stats.json');
define('HISTORY_FILE',   __DIR__ . '/block_history.json');
define('MAX_BLOCKS',     50);
define('MAX_LOG_LINES',  200);
define('LOG_FILE',       __DIR__ . '/update_log.txt');

header('Content-Type: application/json');
header('Access-Control-Allow-Origin: *');
header('Access-Control-Allow-Methods: POST, OPTIONS');
header('Access-Control-Allow-Headers: Content-Type, Authorization, X-API-Key');

// OPTIONS preflight
if ($_SERVER['REQUEST_METHOD'] === 'OPTIONS') {
    http_response_code(200);
    echo '{"ok":true}';
    exit;
}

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
if (!empty($data['api_key'])) {
    $provided_key = $data['api_key'];
}
if (empty($provided_key)) {
    $provided_key = $_SERVER['HTTP_X_API_KEY'] ?? '';
}
if (empty($provided_key)) {
    $hdr = $_SERVER['HTTP_AUTHORIZATION'] ?? '';
    if (preg_match('/^Bearer\s+(.+)$/i', $hdr, $m)) {
        $provided_key = $m[1];
    }
}

if (!hash_equals(API_KEY, $provided_key)) {
    http_response_code(403);
    echo json_encode(['error' => 'Unauthorized']);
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

// v2 alanlari (server-side yas hesabi)
$server_ts         = intval($data['server_timestamp'] ?? time());
$last_block_ts     = intval($data['last_block_timestamp'] ?? 0);
$last_block_age    = intval($data['last_block_age_sec'] ?? 0);
$last_block_height = intval($data['last_block_height'] ?? max(0, $height - 1));
$top_block_hash    = substr(preg_replace('/[^a-f0-9]/', '', $data['top_block_hash'] ?? ''), 0, 64);
$miners_online     = intval($data['miners_online'] ?? 0);
$pool_hashrate     = intval($data['pool_hashrate'] ?? 0);
$adjusted_time     = intval($data['adjusted_time'] ?? 0);

// Eger istemci last_block_age_sec gondermediyse PHP tarafinda hesapla
if ($last_block_age <= 0 && $last_block_ts > 0) {
    $last_block_age = max(0, time() - $last_block_ts);
}

// --- Blok gecmisi guncelle ---
$history = [];
if (file_exists(HISTORY_FILE)) {
    $history = json_decode(file_get_contents(HISTORY_FILE), true) ?: [];
}
$indexed = [];
foreach ($history as $b) {
    if (isset($b['height'])) $indexed[$b['height']] = $b;
}
foreach ($new_blocks as $bh => $b) {
    if (is_array($b) && isset($b['height'])) {
        $indexed[$b['height']] = [
            'height'     => $bh,
            'hash'       => substr(preg_replace('/[^a-f0-9]/', '', $b['hash'] ?? ''), 0, 64),
            'reward'     => intval($b['reward'] ?? 0),
            'difficulty' => intval($b['difficulty'] ?? 0),
            'timestamp'  => intval($b['timestamp'] ?? 0),
            'source'     => $source,
        ];
    }
}
krsort($indexed);
$history = array_values(array_slice($indexed, 0, MAX_BLOCKS, true));

// stats.json yaz
$premine_atomic   = 300000000000000;
$mined_atomic     = max(0, $height - 1) * 9250640869;  // v1.2.1 blok odulu (atomic)
$circulating      = $premine_atomic + $mined_atomic;

$stats = [
    'status'             => $status === '' ? 'LIVE' : strtoupper($status),
    'height'             => $height,
    'difficulty'         => $difficulty,
    'hashrate'           => $hashrate,
    'tx_pool_size'       => intval($data['tx_pool_size'] ?? 0),
    'circulating_supply' => $circulating,
    'last_updated'       => gmdate('Y-m-d\TH:i:s\Z'),
    'last_source'        => $source,
    'network_type'       => 'mainnet',
    'version'            => '1.2.1',
    'blocks'             => array_slice($history, 0, 10),
    'p2p_port'           => 28080,
    'rpc_port'           => 28081,
    // v2: server-side zaman verisi (istemci Date.now() HATASINI onler)
    'server_timestamp'   => $server_ts > 0 ? $server_ts : time(),
    'last_block_timestamp'  => $last_block_ts,
    'last_block_age_sec'    => $last_block_age,
    'last_block_height'     => $last_block_height,
    'top_block_hash'        => $top_block_hash,
    'miners_online'         => $miners_online,
    'pool_hashrate'         => $pool_hashrate,
];

// Atomik yaz
$tmp_stats   = STATS_FILE   . '.tmp.' . getmypid();
$tmp_history = HISTORY_FILE . '.tmp.' . getmypid();

$ok_stats   = file_put_contents($tmp_stats,   json_encode($stats,   JSON_PRETTY_PRINT | JSON_UNESCAPED_SLASHES)) !== false;
$ok_history = file_put_contents($tmp_history, json_encode($history, JSON_PRETTY_PRINT | JSON_UNESCAPED_SLASHES)) !== false;

if ($ok_stats)   rename($tmp_stats,   STATS_FILE);
if ($ok_history) rename($tmp_history, HISTORY_FILE);

// Log
$log_line = sprintf(
    "%s | src=%-20s | h=%-6d | diff=%-10d | hr=%-8d | blks=%d | age=%ds\n",
    date('Y-m-d H:i:s'), $source, $height, $difficulty, $hashrate, count($new_blocks), $last_block_age
);
if (file_exists(LOG_FILE)) {
    $lines = file(LOG_FILE, FILE_IGNORE_NEW_LINES | FILE_SKIP_EMPTY_LINES);
    if (count($lines) >= MAX_LOG_LINES) $lines = array_slice($lines, -MAX_LOG_LINES + 10);
    $lines[] = $log_line;
    file_put_contents(LOG_FILE, implode("\n", $lines) . "\n", LOCK_EX);
} else {
    file_put_contents(LOG_FILE, $log_line . "\n", FILE_APPEND | LOCK_EX);
}

echo json_encode(['ok' => true, 'height' => $height, 'age' => $last_block_age]);
