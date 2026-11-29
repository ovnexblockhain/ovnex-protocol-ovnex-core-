<?php
// OVNEX Wallet Generator Proxy
// Calls the Azure seed node's HTTP wallet generator API (port 8099).
// Returns: { address, seed, spend_key, view_key }
// Private keys are NEVER stored server-side.

header('Content-Type: application/json');
header('Access-Control-Allow-Origin: *');
header('Cache-Control: no-store');

if ($_SERVER['REQUEST_METHOD'] === 'OPTIONS') {
    http_response_code(200);
    exit;
}
if ($_SERVER['REQUEST_METHOD'] !== 'POST') {
    echo json_encode(['error' => 'POST required']);
    exit;
}

// ── Rate limit: 10 req/IP/hour ────────────────────────────────────────
$ip    = preg_replace('/[^0-9a-f.:]/i', '', $_SERVER['REMOTE_ADDR'] ?? 'x');
$rkey  = sys_get_temp_dir() . '/ovnex_wgen_' . md5($ip . date('YmdH'));
$hits  = file_exists($rkey) ? (int)file_get_contents($rkey) : 0;
if ($hits >= 10) {
    echo json_encode(['error' => 'Rate limit: 10 wallets/hour per IP. Try again later.']);
    exit;
}
file_put_contents($rkey, $hits + 1);

// ── Call Azure Wallet API ────────────────────────────────────────────
$azure_api = 'http://172.174.131.15:8099/wallet/new';

$ctx = stream_context_create([
    'http' => [
        'method'  => 'POST',
        'header'  => "Content-Type: application/json\r\nConnection: close\r\n",
        'content' => '{}',
        'timeout' => 45,
        'ignore_errors' => true,
    ]
]);

$raw = @file_get_contents($azure_api, false, $ctx);

if ($raw === false || $raw === '') {
    // Try with curl as fallback
    if (function_exists('curl_init')) {
        $ch = curl_init($azure_api);
        curl_setopt_array($ch, [
            CURLOPT_RETURNTRANSFER => true,
            CURLOPT_POST           => true,
            CURLOPT_POSTFIELDS     => '{}',
            CURLOPT_HTTPHEADER     => ['Content-Type: application/json'],
            CURLOPT_TIMEOUT        => 45,
            CURLOPT_CONNECTTIMEOUT => 10,
        ]);
        $raw = curl_exec($ch);
        $err = curl_error($ch);
        curl_close($ch);
        if (!$raw) {
            echo json_encode([
                'error' => 'Wallet generator backend unreachable. Please use the desktop wallet: https://ovnex.io/downloads/ovnex-desktop-wallet-v1.zip',
                'fallback_url' => 'https://ovnex.io/downloads/ovnex-desktop-wallet-v1.zip',
                'debug' => $err,
            ]);
            exit;
        }
    } else {
        echo json_encode([
            'error' => 'Wallet generator unavailable. Please use the desktop wallet.',
            'fallback_url' => 'https://ovnex.io/downloads/ovnex-desktop-wallet-v1.zip',
        ]);
        exit;
    }
}

$data = json_decode(trim($raw), true);
if (!$data || isset($data['error'])) {
    echo json_encode([
        'error' => $data['error'] ?? 'Invalid response from wallet backend.',
        'fallback_url' => 'https://ovnex.io/downloads/ovnex-desktop-wallet-v1.zip',
    ]);
    exit;
}

// Return wallet data (never log or store)
echo json_encode($data);
