<?php
// OVNEX Circulating Supply Endpoint v2
// Genesis 3,000,000 + tüm kazılmış coinbase ödülleri toplamını döndürür.
// Kaynak: stats.json -> already_generated_coins (atomic units, 1 OVNX = 1e8)
// Fallback: stats.json -> circulating_supply_ovnx float alanı
header('Content-Type: text/plain; charset=utf-8');
header('Access-Control-Allow-Origin: *');
header('Cache-Control: public, max-age=60');

$stats_file = __DIR__ . '/stats.json';
if (!file_exists($stats_file)) {
    // Son resort: static premine değeri (henüz senkronize olmadı)
    echo '3000000.00';
    exit;
}

$d = json_decode(file_get_contents($stats_file), true);
if (!$d) {
    echo '3000000.00';
    exit;
}

// Öncelik 1: already_generated_coins (atomik birim, 1e8'e böl)
// Bu değer ovnexd get_info'dan gelir: toplam basılmış coin = genesis + mined
// NOT: Zephyr fork'unda bu değer genesis premine ile başlar (3M = 300000000000000 atomic)
// ve blok ödülleri ayrı hesaplanır. Genesis değerinin üstünde ise gerçek minted.
if (isset($d['already_generated_coins']) && (float)$d['already_generated_coins'] > 0) {
    $atomic = (float)$d['already_generated_coins'];
    $ovnx   = $atomic / 1e8;
    // Makul aralık kontrolü: 3M (genesis) ile 100M (max supply) arasında olmalı
    if ($ovnx >= 3000000.0 && $ovnx <= 100000000.0) {
        // Eğer genesis değerinden fazlaysa (mined blocks var)
        // ya da height bilgisi varsa blok ödülü ekle
        $height = (int)($d['height'] ?? 0);
        if ($ovnx == 3000000.0 && $height > 0) {
            // Zephyr fork: already_generated_coins genesis sabiti;
            // gerçek toplam = genesis + height * block_reward_per_block
            // block_reward_ovnx stats.json'da var
            $blk_reward = (float)($d['block_reward_ovnx'] ?? 4.75);
            $total = $ovnx + ($height * $blk_reward);
            echo number_format(min($total, 100000000.0), 2, '.', '');
        } else {
            echo number_format($ovnx, 2, '.', '');
        }
        exit;
    }
}

// Öncelik 2: circulating_supply_ovnx float (sync_live_explorer tarafından hesaplanmış)
if (isset($d['circulating_supply_ovnx']) && (float)$d['circulating_supply_ovnx'] >= 3000000.0) {
    echo number_format((float)$d['circulating_supply_ovnx'], 2, '.', '');
    exit;
}

// Öncelik 3: Blok yüksekliğinden tahmini hesapla
// OVNEX emisyon eğrisi: yaklaşık 4.75 OVNX/blok (devfee sonrası 4.5125)
// Bu sadece stats.json tamamen eksikse kullanılır
$height = (int)($d['height'] ?? 0);
if ($height > 0) {
    // Genesis 3M + miner blok ödülü tahmini (blok başı ~4.75 OVNX)
    $mined = $height * 4.75;
    $total = 3000000.0 + $mined;
    echo number_format(min($total, 100000000.0), 2, '.', '');
    exit;
}

// Hiçbir şey yoksa genesis değeri
echo '3000000.00';
