<?php
// OVNEX Circulating Supply Endpoint
// stats.json'dan güncel dolaşımdaki arza düz metin olarak döner
header('Content-Type: text/plain; charset=utf-8');
header('Access-Control-Allow-Origin: *');
header('Cache-Control: public, max-age=60');

$stats_file = __DIR__ . '/stats.json';
if (file_exists($stats_file)) {
    $d = json_decode(file_get_contents($stats_file), true);
    // already_generated_coins atom biriminde; circulating_supply_ovnx float olarak saklanıyor
    $circ = $d['circulating_supply_ovnx'] ?? ($d['already_generated_coins'] / 1e8 ?? 0);
    // Kesirli kısmı koru (developer fee birikimi dahil)
    echo number_format((float)$circ, 2, '.', '');
} else {
    echo '3000000';
}
