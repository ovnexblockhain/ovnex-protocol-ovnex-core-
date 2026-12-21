<?php
// OVNEX Summary API — Borsa ve listeleme botları için standart endpoint
// MiningPoolStats, CoinGecko, CMC formatına uygun
header('Content-Type: application/json; charset=utf-8');
header('Access-Control-Allow-Origin: *');
header('Cache-Control: public, max-age=60');
// Statik dosya olarak da sunulabilir; bu PHP versiyonu stats.json'dan canlı okur

$stats_file = __DIR__ . '/stats.json';
$d = file_exists($stats_file) ? (json_decode(file_get_contents($stats_file), true) ?? []) : [];

$height     = (int)($d['height'] ?? 0);
$difficulty = (int)($d['difficulty'] ?? 0);
$hashrate   = (int)($d['hashrate'] ?? 0);

// Toplam basılmış (emitted) arz. RingCT nedeniyle gerçek dolaşım ölçülemez;
// bu değer zincirin bildirdiği toplam emisyondur (bkz. METRICS_DEFINITIONS.md §2).
if (isset($d['already_generated_coins']) && (float)$d['already_generated_coins'] > 0) {
    $circ = (float)$d['already_generated_coins'] / 1e8;
} elseif (isset($d['circulating_supply_ovnx'])) {
    $circ = (float)$d['circulating_supply_ovnx'];
} elseif (isset($d['circulating_supply'])) {
    $circ = (float)$d['circulating_supply'] / 1e8;   // eski şema (atomik)
} else {
    $circ = 3000000.0;
}

// Blok ödülü: `get_block_reward()` ile aynı formül (target_minutes = 1 → shift 20)
if (isset($d['block_reward_ovnx'])) {
    $reward = (float)$d['block_reward_ovnx'];
} elseif ($circ > 0) {
    $base   = max((10000000000000000 - (int)($circ * 1e8)) >> 20, 1000000);
    $reward = round($base / 1e8, 8);
} else {
    $reward = 92.50640869;   // genesis sonrası ilk blok ödülü
}

echo json_encode([
    'ticker'              => 'OVNX',
    'name'                => 'OVNEX',
    'algorithm'           => 'RandomX',
    'proof_of_work'       => 'RandomX',
    'block_time'          => 60,
    'block_reward'        => $reward,
    'height'              => $height,
    'difficulty'          => $difficulty,
    'hashrate'            => $hashrate,
    'hashrate_unit'       => 'H/s',
    'max_supply'             => 100000000,
    'total_emitted_supply'   => round($circ, 2),
    'circulating_supply'     => round($circ, 2),   // eski istemciler için korunuyor
    'supply_metric_note'     => 'circulating_supply = total emitted; real circulation is not measurable under RingCT',
    'premine_percent'     => 3,
    'dev_fee_percent'     => 5,
    'mainnet'             => true,
    'testnet'             => false,
    'pool_url'            => 'https://ovnex.io/pool.html',
    'pool_host'           => 'pool.ovnex.io:3333',
    'explorer_url'        => 'https://ovnex.io/explorer.html',
    'website'             => 'https://ovnex.io/',
    'whitepaper'          => 'https://ovnex.io/whitepaper.html',
    'github'              => 'https://github.com/ovnexblockhain/ovnex-protocol-ovnex-core-',
    'seed_node'           => 'ovnex.io:28080',
    'rpc_port'            => 28081,
    'stratum_port'        => 3333,
    'genesis_time'        => 1764547200,
    'last_updated'        => $d['_updated'] ?? '',
], JSON_PRETTY_PRINT | JSON_UNESCAPED_SLASHES);
