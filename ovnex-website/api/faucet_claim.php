<?php
// OVNEX Faucet Claim API
// POST: { "address": "Wt..." }
// Rate limit: 1 claim / address / 24h + 1 claim / IP / 24h
// Talep data/faucet_claims/ altına JSON olarak kaydedilir
// Miktarı manuel veya otomatik işlenir (Azure wallet-rpc kuyruğu)

header('Content-Type: application/json');
header('Access-Control-Allow-Origin: *');
header('Cache-Control: no-store');

if ($_SERVER['REQUEST_METHOD'] === 'OPTIONS') { http_response_code(200); exit; }
if ($_SERVER['REQUEST_METHOD'] !== 'POST') {
    echo json_encode(['success' => false, 'error' => 'POST required']); exit;
}

$body    = json_decode(file_get_contents('php://input'), true) ?? [];
$address = trim($body['address'] ?? '');

// ── Adres doğrulama ───────────────────────────────────────────────────────
if (empty($address)) {
    echo json_encode(['success' => false, 'error' => 'Address required']); exit;
}
if (!preg_match('/^Wt[0-9A-Za-z]{95,105}$/', $address)) {
    echo json_encode(['success' => false, 'error' => 'Invalid OVNEX address. Must start with Wt and be 97 characters.']); exit;
}

// ── Rate limit — IP (24h) ──────────────────────────────────────────────────
$ip  = preg_replace('/[^0-9a-f.:]/i', '', $_SERVER['REMOTE_ADDR'] ?? 'x');
$day = date('Y-m-d');
$ip_key   = sys_get_temp_dir() . '/ovnex_faucet_ip_'   . md5($ip . $day);
$addr_key = sys_get_temp_dir() . '/ovnex_faucet_addr_' . md5($address . $day);

if (file_exists($ip_key)) {
    echo json_encode(['success' => false, 'error' => 'Your IP already claimed today. Come back in 24 hours.']); exit;
}
if (file_exists($addr_key)) {
    echo json_encode(['success' => false, 'error' => 'This address already claimed today. Come back in 24 hours.']); exit;
}

// ── Kayıt dizini ──────────────────────────────────────────────────────────
$claims_dir = __DIR__ . '/../data/faucet_claims/';
if (!is_dir($claims_dir)) { mkdir($claims_dir, 0755, true); }

// .htaccess koru
$htaccess = $claims_dir . '.htaccess';
if (!file_exists($htaccess)) { file_put_contents($htaccess, "Deny from all\n"); }

// ── Referans kodu üret ────────────────────────────────────────────────────
$ref_code = 'FCT-' . strtoupper(substr(md5($address . time() . $ip), 0, 8));

// ── Talebi kaydet ─────────────────────────────────────────────────────────
$claim = [
    'timestamp'  => time(),
    'date'       => date('Y-m-d H:i:s T'),
    'address'    => $address,
    'amount_ovnx'=> 0.5,
    'ip_hash'    => md5($ip),    // IP'nin kendisini saklamıyoruz
    'ref_code'   => $ref_code,
    'status'     => 'queued',
];
$fname = $claims_dir . $ref_code . '.json';
file_put_contents($fname, json_encode($claim, JSON_PRETTY_PRINT));

// Rate limit işaretle
file_put_contents($ip_key,   '1');
file_put_contents($addr_key, '1');

// ── Başarı yanıtı ─────────────────────────────────────────────────────────
echo json_encode([
    'success'   => true,
    'ref_code'  => $ref_code,
    'amount'    => '0.5 OVNX',
    'address'   => substr($address, 0, 20) . '...',
    'message'   => 'Claim queued. Processing within 24h.',
    'next_steps' => [
        'mining' => 'https://ovnex.io/pool.html',
        'buy'    => 'https://ovnex.io/presale.html',
    ],
]);
