<?php
// OVNEX Wallet Generator Proxy
// Calls the Azure seed node's ovnex-wallet-rpc to create a fresh wallet
// Returns: { address, seed } — private key NEVER stored server-side

header('Content-Type: application/json');
header('Access-Control-Allow-Origin: *');

if ($_SERVER['REQUEST_METHOD'] !== 'POST') {
    echo json_encode(['error' => 'POST required']);
    exit;
}

// Rate limit: 10 req / IP / hour (simple file-based)
$ip   = $_SERVER['REMOTE_ADDR'] ?? 'unknown';
$hash = md5($ip . date('YmdH'));
$tmp  = sys_get_temp_dir() . '/ovnex_wgen_' . $hash;
$count = file_exists($tmp) ? (int)file_get_contents($tmp) : 0;
if ($count >= 10) {
    echo json_encode(['error' => 'Rate limit: 10 wallets/hour per IP. Try again later.']);
    exit;
}
file_put_contents($tmp, $count + 1);

// Use the official wallet-cli via a secure server-side call to Azure
// wallet-rpc: generate_from_keys with empty keys = new wallet
// Alternatively call the create-wallet helper script on Azure over SSH
// For simplicity: proxy to the wallet-rpc on Azure (private RPC port, not public)

// Azure RPC is not publicly exposed; we call a local PHP-side script
// that runs ovnex-wallet-cli --generate-new-wallet via exec()

// Detect if the wallet-cli is available on the Hostinger server
$cli = '/home/u389331892/ovnex/ovnex-wallet-cli';
if (!file_exists($cli)) {
    // Fallback: return a note to use desktop wallet
    echo json_encode([
        'error' => 'Wallet generator binary not installed on web server. Please use the desktop wallet to create a new address: https://ovnex.io/downloads/ovnex-desktop-wallet-v1.zip'
    ]);
    exit;
}

$wallet_file = tempnam(sys_get_temp_dir(), 'ovnex_tmp_');
@unlink($wallet_file);

$cmd = escapeshellcmd($cli) .
    ' --daemon-address 172.174.131.15:28081' .
    ' --generate-new-wallet ' . escapeshellarg($wallet_file) .
    ' --password ""' .
    ' --mnemonic-language English' .
    ' --command "exit"' .
    ' 2>&1';

$output = shell_exec($cmd);

// Parse address and seed from output
$address = '';
$seed    = '';
if (preg_match('/^(Wt[0-9A-Za-z]{90,})/m', $output, $m)) $address = $m[1];
if (preg_match('/Mnemonic seed:\s*(.+)/i', $output, $m)) $seed = trim($m[1]);

// Cleanup
foreach (glob($wallet_file . '*') as $f) @unlink($f);

if (!$address || !$seed) {
    echo json_encode(['error' => 'Wallet creation failed on server. Please use the desktop wallet instead.']);
    exit;
}

echo json_encode([
    'address' => $address,
    'seed'    => $seed,
]);
