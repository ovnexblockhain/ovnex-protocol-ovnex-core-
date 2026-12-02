import subprocess, hashlib

# Binary version ve build time
r = subprocess.run(["/home/azureuser/ovnex/bin/ovnexd", "--version"], capture_output=True, text=True)
print("VERSION:", r.stdout.strip() + r.stderr.strip())

# Binary hash karşılaştır
with open("/home/azureuser/ovnex/bin/ovnexd", "rb") as f:
    h = hashlib.md5(f.read()).hexdigest()
print("BINARY_MD5:", h)

with open("/home/azureuser/ovnex/bin/ovnexd.v1.2.2.bak", "rb") as f:
    h2 = hashlib.md5(f.read()).hexdigest()
print("BACKUP_MD5:", h2)

print("SAME_BINARY:", h == h2)