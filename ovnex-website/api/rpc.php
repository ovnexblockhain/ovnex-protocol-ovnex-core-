<?php
header("Content-Type: application/json");
header("Access-Control-Allow-Origin: *");
header("Access-Control-Allow-Methods: GET, POST, OPTIONS");
header("Access-Control-Allow-Headers: Content-Type");
if ($_SERVER["REQUEST_METHOD"] === "OPTIONS") { echo "{}"; exit; }
$nodes = ["http://134.119.219.122:28081", "http://146.0.231.58:28081"];
$raw = file_get_contents("php://input");
$req = json_decode($raw, true) ?? [];
$method = $req["method"] ?? "get_info";
$allowed = ["get_info","get_connections","get_height","get_block_headers_range","get_block","get_block_header_by_height","get_block_header_by_hash","get_transactions","get_fee_estimate","get_block_count"];
if (!in_array($method, $allowed)) { http_response_code(403); echo json_encode(["error" => "method_not_allowed"]); exit; }
$payload = json_encode(["jsonrpc"=>"2.0","id"=>"0","method"=>$method,"params"=>$req["params"]??[]]);
foreach ($nodes as $node) {
    $ctx = stream_context_create(["http"=>["method"=>"POST","header"=>"Content-Type: application/json\r\n","content"=>$payload,"timeout"=>5,"ignore_errors"=>true]]);
    $resp = @file_get_contents($node."/json_rpc", false, $ctx);
    if ($resp !== false && ($d = json_decode($resp, true))) { $d["_node"] = $node; echo json_encode($d); exit; }
    $resp2 = @file_get_contents($node."/get_info", false, stream_context_create(["http"=>["method"=>"GET","timeout"=>5,"ignore_errors"=>true]]));
    if ($resp2 !== false) { echo $resp2; exit; }
}
http_response_code(503); echo json_encode(["error" => "no_nodes_reachable", "tried" => $nodes]);
?>