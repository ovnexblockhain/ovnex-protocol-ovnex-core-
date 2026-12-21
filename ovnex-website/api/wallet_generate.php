<?php
// OVNEX Wallet Generator
// SECURITY NOTE (2026-11-30):
// Server-side seed generation has been DISABLED.
// CryptoNote/RandomX wallets require the seed to be generated entirely
// on the user's device so that the server never sees or stores it.
// Users must use the official desktop wallet to generate a new address.
//
// This endpoint now returns a clear notice instead of a server-generated seed.

header('Content-Type: application/json');
header('Access-Control-Allow-Origin: *');
header('Cache-Control: no-store, no-cache, must-revalidate');

if ($_SERVER['REQUEST_METHOD'] === 'OPTIONS') { http_response_code(200); exit; }

echo json_encode([
    'error'       => 'web_wallet_disabled',
    'message'     => 'For your security, wallet generation has moved to the desktop app. '
                   . 'The seed phrase must be created on your device only — never on a server.',
    'action'      => 'download_desktop_wallet',
    'download_url'=> 'https://ovnex.io/downloads/OVNEX-Desktop-Wallet-Setup-v1.2.0.exe',
    'docs_url'    => 'https://ovnex.io/wallet.html',
    'reason'      => 'CryptoNote privacy requires the wallet seed to remain exclusively '
                   . 'on the user device. Server-generated seeds compromise spend key security.',
], JSON_UNESCAPED_SLASHES);
