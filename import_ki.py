import urllib.request, json, subprocess

def rpc(method, params=None):
    data = json.dumps({"jsonrpc":"2.0","id":"0","method":method,"params":params or {}}).encode()
    req = urllib.request.Request("http://127.0.0.1:28083/json_rpc", data=data, headers={"Content-Type":"application/json"})
    return json.loads(urllib.request.urlopen(req, timeout=120).read())

# incoming_transfers ile key_images al
r = rpc("incoming_transfers", {"transfer_type": "available", "account_index": 0})
transfers = r.get("result", {}).get("transfers", [])
print(f"Transfers: {len(transfers)}")

# key image listesi
signed_key_images = []
for t in transfers:
    ki = t.get("key_image", "")
    if ki:
        signed_key_images.append({"key_image": ki, "signature": "0"*128})

print(f"Key images: {len(signed_key_images)}")

# import_key_images
if signed_key_images[:5]:  # Test with first 5
    r2 = rpc("import_key_images", {
        "signed_key_images": signed_key_images[:100],
        "offset": 0
    })
    print("import_key_images:", r2)

# create_outputs_from_input alternative: use export/import
# Try export_key_images then import
r3 = rpc("export_key_images", {"all": True})
exp_kis = r3.get("result", {}).get("signed_key_images", [])
print(f"Exported key images: {len(exp_kis)}")
if exp_kis:
    print("Sample:", exp_kis[0])
    
# Import back
if exp_kis:
    r4 = rpc("import_key_images", {"signed_key_images": exp_kis})
    print("Import result:", r4)

# Try transfer again
print("\n=== TRANSFER AFTER IMPORT ===")
r5 = rpc("transfer", {
    "destinations": [{"amount": 10000000000, "address": "WtUXoHBmWj82uyADrpnpee8wCG9CqGyef6UyJwo9gFq4RRGBbcgduaPLv2SoqA241giXmCeJ4xFX3NNXYr9cQdSZ31ZBG4pXPVi"}],
    "account_index": 0, "priority": 1, "ring_size": 7, "get_tx_key": True
})
print("Transfer:", r5)