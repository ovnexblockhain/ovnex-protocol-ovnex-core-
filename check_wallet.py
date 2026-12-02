import os
import subprocess

# Wallet dosyalarını listele
wdir = "/home/azureuser/ovnex/wallet"
files = os.listdir(wdir) if os.path.exists(wdir) else []
print("Wallet files:")
for f in files:
    full = os.path.join(wdir, f)
    size = os.path.getsize(full)
    print(f"  {f}: {size} bytes")

# founder.wallet keys dosyası
keys_file = "/home/azureuser/ovnex/wallet/founder.wallet.keys"
if os.path.exists(keys_file):
    # First 100 bytes - magic header
    with open(keys_file, "rb") as f:
        header = f.read(100)
    print(f"\nKeys file header (hex): {header[:20].hex()}")

# wallet.keys dosyasından cache_key alınamaz ama version kontrol edilebilir
# (sadece salt bilgisi - actual key encrypted)

# Expect hala calisiyor mu?
r = subprocess.run(["pgrep", "-fa", "expect|wallet-cli"], capture_output=True, text=True)
print("\nRunning processes:", r.stdout.strip())