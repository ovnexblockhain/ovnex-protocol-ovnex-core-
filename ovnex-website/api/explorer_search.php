<?php
// OVNEX Explorer Search API v2
// Sorgu: ?q=<blok_height|tx_hash|Wt...adres>
// Kaynaklar: stats.json (blocks), txs_archive.json, pool_stats.json
// Azure RPC'ye DOĞRUDAN BAĞLANMAZ — tüm veri yerel JSON arşivlerinden

header('Content-Type: application/json');
header('Access-Control-Allow-Origin: *');
header('Cache-Control: no-store');

$q = trim($_GET['q'] ?? $_POST['q'] ?? '');
if (!$q) {
    echo json_encode(['error' => 'Query parameter "q" required']); exit;
}

$base = __DIR__;

// Dosyaları yükle
$stats  = json_decode(file_get_contents("$base/stats.json") ?: '{}', true) ?? [];
$blocks = $stats['blocks'] ?? [];

$txs_data = [];
$txs_file = "$base/txs_archive.json";
if (file_exists($txs_file)) {
    $td = json_decode(file_get_contents($txs_file) ?: '{}', true);
    $txs_data = $td['txs'] ?? [];
}

$pool = [];
$pool_file = "$base/pool_stats.json";
if (file_exists($pool_file)) {
    $pool = json_decode(file_get_contents($pool_file) ?: '{}', true) ?? [];
}

// ── Blok yüksekliği sorgusu ───────────────────────────────────────────────
if (ctype_digit($q)) {
    $h = (int)$q;
    foreach ($blocks as $b) {
        if ((int)($b['height'] ?? -1) === $h) {
            echo json_encode(['type' => 'block', 'found' => true, 'data' => $b]); exit;
        }
    }
    // txs_archive içinde blok yüksekliğiyle eşleşen TX'e bak
    $matched_txs = [];
    foreach ($txs_data as $tx) {
        if ((int)($tx['block_height'] ?? -1) === $h) {
            $matched_txs[] = $tx;
        }
    }
    if (!empty($matched_txs)) {
        echo json_encode([
            'type'     => 'block',
            'found'    => true,
            'source'   => 'txs_archive',
            'data'     => [
                'height'    => $h,
                'txs_found' => count($matched_txs),
                'timestamp' => $matched_txs[0]['timestamp'] ?? 0,
                'reward'    => $matched_txs[0]['amount'] ?? 0,
            ],
            'transactions' => $matched_txs,
        ]);
        exit;
    }
    echo json_encode([
        'type'           => 'block',
        'found'          => false,
        'height'         => $h,
        'network_height' => $stats['height'] ?? 0,
        'note'           => 'Block not in local archive (last 20 blocks cached). Try a recent block height.',
    ]);
    exit;
}

// ── TX hash sorgusu (64 hex karakter) ─────────────────────────────────────
if (preg_match('/^[0-9a-f]{64}$/i', $q)) {
    $ql = strtolower($q);

    // 1) blocks_archive (blok hash mi?)
    foreach ($blocks as $b) {
        if (strtolower($b['hash'] ?? '') === $ql) {
            echo json_encode(['type' => 'block', 'found' => true, 'source' => 'blocks_archive', 'data' => $b]); exit;
        }
    }

    // 2) txs_archive (TX hash)
    foreach ($txs_data as $tx) {
        if (strtolower($tx['hash'] ?? '') === $ql) {
            echo json_encode([
                'type'   => 'tx',
                'found'  => true,
                'source' => 'txs_archive',
                'data'   => [
                    'hash'            => $tx['hash'],
                    'type'            => $tx['type'] ?? 'transfer',
                    'block_height'    => $tx['block_height'] ?? 0,
                    'block_hash'      => $tx['block_hash'] ?? '',
                    'block_timestamp' => $tx['timestamp'] ?? 0,
                    'amount'          => $tx['amount'] ?? 0,
                    'fee'             => $tx['fee'] ?? 0,
                    'miner_reward'    => $tx['miner_reward'] ?? null,
                    'dev_fee'         => $tx['dev_fee'] ?? null,
                    'in_pool'         => false,
                ],
            ]);
            exit;
        }
    }

    echo json_encode([
        'type'  => 'tx',
        'found' => false,
        'hash'  => $q,
        'note'  => 'TX not in local archive (last 20 blocks). Hash may be older or not yet synced.',
    ]);
    exit;
}

// ── Wt... adres sorgusu ───────────────────────────────────────────────────
if (strpos($q, 'Wt') === 0 && strlen($q) >= 96) {
    $worker_data = null;
    foreach ($pool['miners'] ?? [] as $w) {
        $waddr = $w['worker'] ?? '';
        if (strpos($waddr, $q) !== false || strpos($q, substr($waddr, 0, 97)) !== false) {
            $worker_data = $w; break;
        }
    }
    $is_founder = ($q === 'WtTSWhEYRkhMtke2ZgvYEn6HuDDPy33C1NCs3R9xxjx2KyNP2HNsk8w4T1AvV2AGbvRbmEUdFaoSvBvGsehieLA821Qd2KsEHn');
    echo json_encode([
        'type'  => 'address',
        'found' => true,
        'data'  => [
            'address'    => $q,
            'hashrate'   => $worker_data['hashrate'] ?? 0,
            'shares'     => $worker_data['shares'] ?? 0,
            'last_share' => $worker_data['last_share'] ?? 0,
            'total_paid' => 0,
            'is_founder' => $is_founder,
            'note'       => 'Balance requires local wallet-cli (RingCT — amounts are private)',
        ],
    ]);
    exit;
}

echo json_encode(['error' => 'Unrecognized query format. Use block height, 64-char tx hash, or Wt... address.']);
