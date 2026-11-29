<?php
// OVNEX Explorer Search API
// Sorgu: ?q=<blok_height|tx_hash|Wt...adres>
// Kaynak: /api/stats.json (lokal) + Azure RPC proxy
// Önceki oturumda oluşturulmuştu — Faz 8B deploy edildi

header('Content-Type: application/json');
header('Access-Control-Allow-Origin: *');
header('Cache-Control: no-store');

$q = trim($_GET['q'] ?? $_POST['q'] ?? '');
if (!$q) {
    echo json_encode(['error' => 'Query parameter "q" required']); exit;
}

$stats_file = __DIR__ . '/stats.json';
$stats = file_exists($stats_file) ? json_decode(file_get_contents($stats_file), true) : [];
$blocks = $stats['blocks'] ?? [];

// ── Blok yüksekliği sorgusu ────────────────────────────────────────────────
if (ctype_digit($q)) {
    $h = (int)$q;
    foreach ($blocks as $b) {
        if ((int)$b['height'] === $h) {
            echo json_encode(['type' => 'block', 'found' => true, 'data' => $b]); exit;
        }
    }
    // Azure RPC üzerinden sorgula
    $rpc = @file_get_contents("http://172.174.131.15:28081/json_rpc", false, stream_context_create([
        'http' => [
            'method'  => 'POST',
            'header'  => "Content-Type: application/json\r\n",
            'content' => json_encode(['jsonrpc'=>'2.0','id'=>'0','method'=>'get_block_header_by_height','params'=>['height'=>$h]]),
            'timeout' => 10, 'ignore_errors' => true
        ]
    ]));
    if ($rpc) {
        $r = json_decode($rpc, true);
        if (isset($r['result']['block_header'])) {
            $bh = $r['result']['block_header'];
            echo json_encode(['type' => 'block', 'found' => true, 'data' => [
                'height'     => $bh['height'],
                'hash'       => $bh['hash'],
                'timestamp'  => $bh['timestamp'],
                'reward'     => round(($bh['reward'] ?? 0) / 1e8, 8),
                'difficulty' => $bh['difficulty'],
                'txs'        => $bh['num_txes'] ?? 0,
            ]]);
            exit;
        }
    }
    echo json_encode(['type' => 'block', 'found' => false, 'height' => $h, 'network_height' => $stats['height'] ?? 0]);
    exit;
}

// ── TX hash sorgusu (64 hex karakter) ─────────────────────────────────────
if (preg_match('/^[0-9a-f]{64}$/i', $q)) {
    // stats.json blocks içinde ara
    foreach ($blocks as $b) {
        if (strtolower($b['hash'] ?? '') === strtolower($q)) {
            echo json_encode(['type' => 'block', 'found' => true, 'data' => $b]); exit;
        }
    }
    // Azure RPC get_transactions
    $rpc = @file_get_contents("http://172.174.131.15:28081/get_transactions", false, stream_context_create([
        'http' => [
            'method'  => 'POST',
            'header'  => "Content-Type: application/json\r\n",
            'content' => json_encode(['txs_hashes' => [$q], 'decode_as_json' => true]),
            'timeout' => 10, 'ignore_errors' => true
        ]
    ]));
    if ($rpc) {
        $r = json_decode($rpc, true);
        if (!empty($r['txs'])) {
            $tx = $r['txs'][0];
            echo json_encode(['type' => 'tx', 'found' => true, 'data' => [
                'hash'            => $q,
                'block_height'    => $tx['block_height'] ?? 0,
                'block_timestamp' => $tx['block_timestamp'] ?? 0,
                'in_pool'         => $tx['in_pool'] ?? false,
            ]]);
            exit;
        }
    }
    echo json_encode(['type' => 'tx', 'found' => false, 'hash' => $q]);
    exit;
}

// ── Wt... adres sorgusu ────────────────────────────────────────────────────
if (strpos($q, 'Wt') === 0 && strlen($q) >= 95) {
    $pool_file = __DIR__ . '/pool_stats.json';
    $pool = file_exists($pool_file) ? json_decode(file_get_contents($pool_file), true) : [];
    $worker_data = null;
    foreach ($pool['workers'] ?? [] as $w) {
        $waddr = $w['worker'] ?? '';
        if (strpos($waddr, $q) !== false || strpos($q, substr($waddr, 0, 97)) !== false) {
            $worker_data = $w; break;
        }
    }
    $is_founder = ($q === 'WtTSWhEYRkhMtke2ZgvYEn6HuDDPy33C1NCs3R9xxjx2KyNP2HNsk8w4T1AvV2AGbvRbmEUdFaoSvBvGsehieLA821Qd2KsEHn');
    echo json_encode(['type' => 'address', 'found' => true, 'data' => [
        'address'    => $q,
        'hashrate'   => $worker_data['hashrate'] ?? 0,
        'shares'     => $worker_data['shares'] ?? 0,
        'last_share' => $worker_data['last_share'] ?? 0,
        'total_paid' => 0,
        'is_founder' => $is_founder,
    ]]);
    exit;
}

echo json_encode(['error' => 'Unrecognized query format. Use block height, 64-char tx hash, or Wt... address.']);
