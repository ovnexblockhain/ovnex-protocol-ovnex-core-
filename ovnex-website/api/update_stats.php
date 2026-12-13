<?php
/**
 * OVNEX Live Telemetry Receiver
 * Endpoint: https://ovnex.io/api/update_stats.php
 *
 * Node'lardan gelen POST verisini dogrular ve stats.json'a yazar.
 * Guvenligi: gizli API key (Authorization header veya JSON field).
 */

// --- Ayarlar ---
define('API_KEY',        'ovnex_telemetry_7x9k2m4p');
define('STATS_FILE',     __DIR__ . '/stats.json');
define('HISTORY_FILE',   __DIR__ . '/block_history.json');
define('MAX_BLOCKS',     50);   // saklanacak max blok sayisi
define('MAX_LOG_LINES',  200);
define('LOG_FILE',       __DIR__ . '/update_log.txt');

header('Content-Type: application/json');


// ── File Deploy (FAZ29) ───────────────────────────────────────────────────────
// Sadece bilinen token ile, sadece whitelist dosyalara
if (isset(\['deploy_file']) && isset(\['file_path']) && isset(\['file_b64'])) {
    \ = 'ovnex_deploy_faz29_xK9mP2';
    if ((\['deploy_file'] ?? '') !== \) {
        http_response_code(403);
        echo json_encode(['error' => 'deploy_forbidden']);
        exit;
    }
    \ = [
        'quantum.html', 'index.html', 'pool.html', 'wallet.html',
        'presale.html', 'bridge.html', 'whitepaper.html', 'explorer.html',
        'assets/js/ovnex-fx.js', 'assets/js/nav-inject.js', 'assets/css/ovnex-theme.css',
        'api/stats.json', 'api/security.json',
    ];
    \ = ltrim(\['file_path'], '/');
    if (!in_array(\, \)) {
        http_response_code(400);
        echo json_encode(['error' => 'file_not_in_whitelist', 'file' => \]);
        exit;
    }
    \ = base64_decode(\['file_b64']);
    if (\ === false || strlen(\) > 5*1024*1024) {
        http_response_code(400);
        echo json_encode(['error' => 'invalid_content']);
        exit;
    }
    \ = __DIR__ . '/../' . \;  // /api/../quantum.html = /quantum.html
    \ = dirname(\);
    if (!is_dir(\)) mkdir(\, 0755, true);
    \ = file_put_contents(\, \);
    echo json_encode(['ok' => true, 'file' => \, 'bytes' => \, 'ts' => gmdate('Y-m-d\\TH:i:s\\Z')]);
    exit;
}

header('Access-Control-Allow-Origin: *');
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

if (!hash_equals(API_KEY, $provided_key)) {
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

// stats.json yaz
$premine_atomic   = 300000000000000;
$mined_atomic     = $height * 120 * 100000000;  // yaklasik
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
    'version'            => '1.0.0',
    'blocks'             => array_slice($history, 0, 10),
    'p2p_port'           => 28080,
    'rpc_port'           => 28081,
];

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
