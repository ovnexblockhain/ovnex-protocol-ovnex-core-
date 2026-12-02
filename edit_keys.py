import subprocess
import json
import os
import base64
import struct

keys_file = "/home/azureuser/ovnex/wallet/founder_v5.wallet.keys"
print(f"Keys file size: {os.path.getsize(keys_file)} bytes")

# First 20 bytes - magic header
with open(keys_file, "rb") as f:
    header = f.read(32)
print(f"Header hex: {header.hex()}")
print(f"Header as text: {header[:20]}")

# Check if it starts with JSON
# Monero keys file format: chacha20-encrypted JSON
# Magic: "monero wallet cache\n" or similar
if b"monero" in header or b"wallet" in header or b"{" in header:
    print("Might be text/JSON format")
else:
    print("Binary/encrypted format")
    
# wallet2.cpp stores keys encrypted with chacha20
# We cannot decrypt without the password
# However, we can try reading with correct password via wallet-cli

# Alternative: Create new wallet with ask_password=never flag
# by using --generate-from-view-key (view only) or via expected behavior

# Check wallet --help for password options
r = subprocess.run(["/home/azureuser/ovnex/bin/ovnex-wallet-cli", "--help"], capture_output=True, text=True)
pwd_flags = [l for l in r.stdout.split("\n") if "password" in l.lower() or "ask" in l.lower() or "prompt" in l.lower()]
print("Password-related flags:")
for f in pwd_flags:
    print(" ", f.strip())