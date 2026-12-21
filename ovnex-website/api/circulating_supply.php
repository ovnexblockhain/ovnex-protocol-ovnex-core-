<?php
// OVNEX — Emitted Supply Endpoint v3
//
// ÖNEMLİ TERİM NOTU:
//   Bu uç nokta "dolaşımdaki arz" DEĞİL, zincirin TOPLAM BASILMIŞ (emitted)
//   miktarını döndürür. RingCT nedeniyle gerçek dolaşım (cüzdanlarda gezinen
//   miktar) zincirden ölçülemez. Geriye dönük uyumluluk için dosya adı ve
//   yanıt biçimi korunmuştur; doğru etiket `total_emitted_supply`'dır.
//   Bkz. METRICS_DEFINITIONS.md §2.
//
// Kaynak önceliği:
//   1) stats.json -> already_generated_coins  (ovnexd get_info, atomik birim)
//   2) stats.json -> circulating_supply_ovnx  (OVNX cinsinden float)
//   3) stats.json -> circulating_supply       (eski şema, atomik birim)
//   4) hiçbiri yoksa genesis premine (3,000,000.00)
//
// v3 değişikliği: eskiden `height * 4.75 OVNX` gibi UYDURMA bir tahminle blok
// ödülü ekleniyordu; bu hem yanlış ödülü (gerçek ilk blok ≈ 92.5064 OVNX) hem de
// çift sayımı (already_generated zaten madencilik dahil) beraberinde getiriyordu.
// Artık uydurma hesap yok: yalnızca zincirin bildirdiği değer döner.

header('Content-Type: text/plain; charset=utf-8');
header('Access-Control-Allow-Origin: *');
header('Cache-Control: public, max-age=60');
header('X-OVNEX-Supply-Metric: total_emitted_supply');

const OVNX_PREMINE_OVNX = 3000000.0;

$stats_file = __DIR__ . '/stats.json';
if (!file_exists($stats_file)) {
    echo number_format(OVNX_PREMINE_OVNX, 2, '.', '');
    exit;
}

$d = json_decode(file_get_contents($stats_file), true);
if (!is_array($d)) {
    echo number_format(OVNX_PREMINE_OVNX, 2, '.', '');
    exit;
}

// 1) Atomik birimden (tercih edilen, ovnexd'in kendi değeri)
if (isset($d['already_generated_coins']) && (float)$d['already_generated_coins'] > 0) {
    $ovnx = (float)$d['already_generated_coins'] / 1e8;
    if ($ovnx >= OVNX_PREMINE_OVNX && $ovnx <= 100000000.0) {
        echo number_format($ovnx, 2, '.', '');
        exit;
    }
}

// 2) OVNX cinsinden hazır alan
if (isset($d['circulating_supply_ovnx']) && (float)$d['circulating_supply_ovnx'] > 0) {
    $ovnx = (float)$d['circulating_supply_ovnx'];
    if ($ovnx >= OVNX_PREMINE_OVNX && $ovnx <= 100000000.0) {
        echo number_format($ovnx, 2, '.', '');
        exit;
    }
}

// 3) Eski şema: atomik birim
if (isset($d['circulating_supply']) && (float)$d['circulating_supply'] > 0) {
    $ovnx = (float)$d['circulating_supply'] / 1e8;
    if ($ovnx >= OVNX_PREMINE_OVNX && $ovnx <= 100000000.0) {
        echo number_format($ovnx, 2, '.', '');
        exit;
    }
}

// 4) Hiçbir veri yok: yalnızca genesis premine
echo number_format(OVNX_PREMINE_OVNX, 2, '.', '');
