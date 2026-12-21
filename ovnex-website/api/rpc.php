<?php
/**
 * OVNEX JSON-RPC HTTPS Proxy — FAZ 30
 * Önce yerel tünel (127.0.0.1:28081) üzerinden gerçek ovnexd RPC'ye ilet.
 * Tünel düşmüşse stats.json destekli güvenli fallback döndür.
 */
header("Content-Type: application/json; charset=utf-8");
header("Access-Control-Allow-Origin: *");
header("Access-Control-Allow-Methods: GET, POST, OPTIONS");
header("Access-Control-Allow-Headers: Content-Type, X-OVNEX-Data-Source");
header("Access-Control-Expose-Headers: X-OVNEX-Data-Source");

if ($_SERVER["REQUEST_METHOD"] === "OPTIONS") { http_response_code(204); exit; }

$raw  = file_get_contents("php://input");
$req  = json_decode($raw ?: '{}', true) ?? [];
$method = $req["method"] ?? "get_info";
$id     = $req["id"]     ?? "0";
$params = $req["params"] ?? null;

/* ——— İzin verilen metotlar ——— */
$allowed = [
    "get_info", "get_height", "get_block_count", "get_last_block_header",
    "get_block_header_by_height", "get_block_header_by_hash",
    "get_block_headers_range", "get_block",
    "get_transactions", "get_outs",
    "get_fee_estimate", "get_transaction_pool",
    "send_raw_transaction",
];
if (!in_array($method, $allowed, true)) {
    http_response_code(403);
    echo json_encode(["jsonrpc" => "2.0", "id" => $id,
        "error" => ["code" => -32601, "message" => "method_not_allowed"]]);
    exit;
}

/* ——— Gerçek RPC proxy fonksiyonu ——— */
function proxy_rpc(string $node, array $req, int $timeout = 5): ?array {
    $payload = json_encode($req);
    $ctx = stream_context_create(["http" => [
        "method"  => "POST",
        "header"  => "Content-Type: application/json\r\n",
        "content" => $payload,
        "timeout" => $timeout,
        "ignore_errors" => true,
    ]]);
    $resp = @file_get_contents("$node/json_rpc", false, $ctx);
    if ($resp === false) return null;
    $data = json_decode($resp, true);
    return (is_array($data) && (isset($data["result"]) || isset($data["error"]))) ? $data : null;
}

/* ——— 1) Yerel tünel (Reverse SSH: EnvSh-1 → Hostinger 127.0.0.1:28081) ——— */
$result = proxy_rpc("http://127.0.0.1:28081", $req, 4);
if ($result !== null) {
    $result["_proxy"] = "tunnel_live";
    header("X-OVNEX-Data-Source: live");
    echo json_encode($result);
    exit;
}

/* ——— 2) Fallback: stats.json önbelleğinden SALT-OKUNUR yanıt ——— */
// UYARI: Bu yanıtlar canlı node değil, stats.json önbelleğidir. Yazma/iletme
// gerektiren metotlar fallback'te ASLA sahte başarı döndürmemelidir.
header("X-OVNEX-Data-Source: cache");
header("X-OVNEX-Warning: node tunnel unavailable; cached snapshot");

// Ağ durumunu değiştiren metotlar önbellekten yanıtlanamaz.
$write_methods = ["send_raw_transaction", "submit_block"];
if (in_array($method, $write_methods, true)) {
    http_response_code(503);
    echo json_encode([
        "jsonrpc" => "2.0", "id" => $id,
        "error"   => [
            "code"    => -32603,
            "message" => "node_tunnel_unavailable",
            "data"    => "'$method' yazma islemi gerektirir ve canli node olmadan calistirilamaz. "
                       . "Yanit stats.json onbelleginden uretilmez.",
        ],
        "_proxy" => "stats_fallback",
    ]);
    exit;
}

$stats_path = __DIR__ . "/stats.json";
$stats = file_exists($stats_path) ? json_decode(file_get_contents($stats_path), true) : [];
if (!is_array($stats)) $stats = [];
$h = intval($stats["height"] ?? 0);
// update_stats.php `_updated`, eski pusher `last_updated` yazar; ikisini de destekle.
$stats_updated = $stats["_updated"] ?? ($stats["last_updated"] ?? "");

if ($method === "get_info") {
    echo json_encode([
        "jsonrpc" => "2.0", "id" => $id,
        "result" => [
            "height"                     => $h,
            "difficulty"                 => intval($stats["difficulty"] ?? 0),
            "status"                     => "OK",
            "synchronized"               => ($h > 0),
            "incoming_connections_count" => 0,
            "outgoing_connections_count" => 0,
            "mainnet"                    => true,
            "nettype"                    => "mainnet",
            "top_block_hash"             => ($stats["blocks"][0]["hash"] ?? ""),
            "already_generated_coins"    => intval($stats["already_generated_coins"] ?? 0),
            "last_updated"               => $stats_updated,
            "last_source"                => ($stats["last_source"] ?? ""),
            "_proxy"                     => "stats_fallback",
            "_cached"                    => true,
            "_tunnel_down"               => true,
        ],
    ]);
} elseif ($method === "get_height" || $method === "get_block_count") {
    echo json_encode([
        "jsonrpc" => "2.0", "id" => $id,
        "result" => ["height" => $h, "count" => $h, "_proxy" => "stats_fallback", "_cached" => true],
    ]);
} elseif ($method === "get_last_block_header") {
    $b = $stats["blocks"][0] ?? [];
    echo json_encode([
        "jsonrpc" => "2.0", "id" => $id,
        "result" => ["block_header" => $b, "_proxy" => "stats_fallback", "_cached" => true],
    ]);
} else {
    /* Diğer metotlar için tünel olmadan yanıt üretemeyiz */
    http_response_code(503);
    echo json_encode([
        "jsonrpc" => "2.0", "id" => $id,
        "error"   => [
            "code"    => -32603,
            "message" => "node_tunnel_unavailable",
            "data"    => "Reverse SSH tunnel to the node is down. Method '$method' requires a live node.",
        ],
        "_proxy" => "stats_fallback",
        "_cached" => true,
    ]);
}
