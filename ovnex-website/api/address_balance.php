<?php
// OVNEX Address Balance Proxy
// Reads from stats.json (live) + miner_stats_api (pool data)
// No private info, public balance lookup only.

header('Content-Type: application/json');
header('Access-Control-Allow-Origin: *');
header('Cache-Control: no-cache');

$addr = isset($_GET['address']) ? trim($_GET['address']) : '';
// Basic address validation: Wt prefix, 95+ chars
if (!preg_match('/^W[a-zA-Z0-9]{90,}$/', $addr)) {
    echo json_encode(['error' => 'Invalid OVNEX address']);
    exit;
}

// Read live stats
$stats_url = 'https://ovnex.io/api/stats.json';
$stats_raw = @file_get_contents($stats_url);
$stats = $stats_raw ? json_decode($stats_raw, true) : [];

// Pool stats
$pool_url = 'https://ovnex.io/api/pool_stats.json';
$pool_raw = @file_get_contents($pool_url);
$pool = $pool_raw ? json_decode($pool_raw, true) : [];

// Individual miner lookup
$miner_url = 'https://ovnex.io/api/miner_stats_api.py';
// (miner_stats_api.py on Azure serves via port or nginx proxy; adjust as needed)
// For now read from pool_stats if address matches
$pool_paid = 0;
if (!empty($pool['miners'])) {
    foreach ($pool['miners'] as $m) {
        if (isset($m['address']) && $m['address'] === $addr) {
            $pool_paid = $m['total_paid'] ?? 0;
            break;
        }
    }
}

// Network info from stats
$height     = $stats['height'] ?? $stats['h'] ?? 0;
$hashrate   = $stats['hashrate'] ?? $stats['pool_hashrate'] ?? 0;
$difficulty = $stats['difficulty'] ?? 0;

// Balance: We cannot look up arbitrary address balance without full wallet RPC
// (Cryptonote addresses are stealth — balance is view-key gated).
// For non-founder addresses we return network data + pool payout data.
// The founder address is special-cased in stats.json.
$balance_total    = 0;
$balance_unlocked = 0;

if (!empty($stats['founder_address']) && $stats['founder_address'] === $addr) {
    $balance_total    = $stats['founder_balance_ovnx'] ?? 0;
    $balance_unlocked = $stats['founder_unlocked_ovnx'] ?? 0;
}

// Format hashrate
function fmt_hash($h) {
    if ($h >= 1e9) return round($h/1e9, 2).' GH/s';
    if ($h >= 1e6) return round($h/1e6, 2).' MH/s';
    if ($h >= 1e3) return round($h/1e3, 2).' KH/s';
    return $h.' H/s';
}

echo json_encode([
    'address'          => $addr,
    'balance_total'    => $balance_total,
    'balance_unlocked' => $balance_unlocked,
    'pool_paid'        => $pool_paid,
    'height'           => $height,
    'hashrate'         => fmt_hash((int)$hashrate),
    'difficulty'       => number_format((int)$difficulty),
    'note'             => 'Cryptonote address balances require your view key. Founder address is special-cased.',
]);
