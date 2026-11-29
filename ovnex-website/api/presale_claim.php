<?php
// OVNEX Presale Claim Processor
// Receives buyer's TXID + OVNEX wallet address, stores claim, returns reference code.
// No on-chain verification here (manual review by admin); TXID is logged for audit.

header('Content-Type: application/json');
header('Access-Control-Allow-Origin: *');
header('Cache-Control: no-store');

if ($_SERVER['REQUEST_METHOD'] !== 'POST') {
    echo json_encode(['error' => 'POST required']);
    exit;
}

// ── Rate limit ────────────────────────────────────────────────────────
$ip    = preg_replace('/[^0-9a-f.:]/i', '', $_SERVER['REMOTE_ADDR'] ?? 'x');
$rkey  = sys_get_temp_dir() . '/ovnex_claim_' . md5($ip . date('YmdH'));
$hits  = file_exists($rkey) ? (int)file_get_contents($rkey) : 0;
if ($hits >= 5) {
    echo json_encode(['error' => 'Rate limit: 5 claims/hour per IP.']);
    exit;
}
file_put_contents($rkey, $hits + 1);

// ── Input validation ──────────────────────────────────────────────────
$body = json_decode(file_get_contents('php://input'), true);
if (!$body) {
    // Also accept form POST
    $body = $_POST;
}

$network     = trim($body['network']     ?? '');
$txid        = trim($body['txid']        ?? '');
$ovnex_addr  = trim($body['ovnex_addr']  ?? '');
$amount_sent = trim($body['amount_sent'] ?? '');
$email       = trim($body['email']       ?? '');

// Validate required fields
if (!$txid || strlen($txid) < 10) {
    echo json_encode(['error' => 'TXID is required and must be at least 10 characters.']);
    exit;
}
if (!$ovnex_addr || !preg_match('/^Wt[0-9A-Za-z]{85,}$/', $ovnex_addr)) {
    echo json_encode(['error' => 'Invalid OVNEX address. Must start with "Wt" and be ~95 characters.']);
    exit;
}
$valid_networks = ['BSC', 'TRC20', 'ERC20', 'SOL'];
if (!in_array($network, $valid_networks)) {
    echo json_encode(['error' => 'Network must be one of: ' . implode(', ', $valid_networks)]);
    exit;
}
if ($txid !== preg_replace('/[^0-9a-zA-Z]/', '', $txid)) {
    echo json_encode(['error' => 'TXID contains invalid characters.']);
    exit;
}

// ── Generate reference code ───────────────────────────────────────────
$ref_code = 'OVNX-' . strtoupper(substr(md5($txid . $ovnex_addr . time()), 0, 8));

// ── Store claim ───────────────────────────────────────────────────────
$claims_dir = __DIR__ . '/../../data/presale_claims';
if (!is_dir($claims_dir)) {
    @mkdir($claims_dir, 0750, true);
    // Protect directory from web access
    file_put_contents($claims_dir . '/.htaccess', "Deny from all\n");
}

$claim = [
    'ref'          => $ref_code,
    'timestamp'    => date('c'),
    'ip_hash'      => md5($ip),  // hashed for privacy
    'network'      => $network,
    'txid'         => $txid,
    'ovnex_addr'   => $ovnex_addr,
    'amount_sent'  => $amount_sent,
    'email_hash'   => $email ? md5($email) : '',
    'status'       => 'PENDING_REVIEW',
];

$fname = $claims_dir . '/' . $ref_code . '.json';
file_put_contents($fname, json_encode($claim, JSON_PRETTY_PRINT));

// ── Log to main claims file (append) ──────────────────────────────────
$log_file = $claims_dir . '/claims_log.jsonl';
file_put_contents($log_file, json_encode($claim) . "\n", FILE_APPEND | LOCK_EX);

// ── Success response ──────────────────────────────────────────────────
echo json_encode([
    'success'    => true,
    'ref_code'   => $ref_code,
    'message'    => 'Your presale claim has been received! Reference: ' . $ref_code . '. OVNX will be sent to your address within 24 hours after on-chain verification. For support: info@ovnex.io',
    'ovnex_addr' => $ovnex_addr,
    'network'    => $network,
    'status'     => 'PENDING_REVIEW',
    'next_step'  => 'Save your reference code: ' . $ref_code . '. Check your OVNEX address balance at https://ovnex.io/wallet.html after delivery.',
]);
