import paramiko, json, re, subprocess

PEM  = r"C:\Ovnex_Blockhain\ovnex_key.pem"
HOST = "172.174.131.15"
USER = "azureuser"
SECRETS = r"C:\Ovnex_Blockhain\.ovnex_secrets.json"

with open(SECRETS, encoding="utf-8") as f:
    sec = json.load(f)

c = paramiko.SSHClient()
c.set_missing_host_key_policy(paramiko.AutoAddPolicy())
c.connect(HOST, 22, USER, pkey=paramiko.RSAKey.from_private_key_file(PEM), timeout=15)

def run(ssh, cmd, t=15):
    _, so, se = ssh.exec_command(cmd, timeout=t, get_pty=False)
    return so.read().decode("utf-8","replace").strip(), se.read().decode("utf-8","replace").strip()

# Log'dan genesis TX hex'i cek
print("[1] Genesis TX log'dan okunuyor...")
out,_ = run(c, "grep 'genesis miner tx hex' ~/ovnex/logs/node1.log 2>/dev/null | head -1")
print("    Log satiri: " + out[:200])

# Hex'i parse et
genesis_hex = ""
m = re.search(r'genesis miner tx hex:\s*([0-9a-f]+)', out)
if m:
    genesis_hex = m.group(1)
    print("    [OK] Genesis TX hex: " + genesis_hex[:40] + "...")
else:
    # Tum log'u tara
    out2,_ = run(c, "grep -a 'miner tx hex' ~/ovnex/logs/*.log 2>/dev/null | head -3")
    print("    Genis arama: " + out2[:200])
    m2 = re.search(r'hex:\s*([0-9a-f]+)', out2)
    if m2:
        genesis_hex = m2.group(1)
        print("    [OK] Genesis TX hex bulundu: " + genesis_hex[:40] + "...")

c.close()

if not genesis_hex:
    print("[!!] Genesis TX hex bulunamadi!")
    print("    Log'da araniyor...")
    exit(1)

# cryptonote_config.h oku ve guncelle
print("\n[2] cryptonote_config.h guncelleniyor...")
config_path = r"C:\Ovnex_Blockhain\ovnex-core\src\cryptonote_config.h"

with open(config_path, encoding="utf-8") as f:
    content = f.read()

# Mevcut GENESIS_TX degerini bul
m_gen = re.search(r'GENESIS_TX\s*=\s*"([^"]*)"', content)
if m_gen:
    old_genesis = m_gen.group(1)
    print("    Mevcut GENESIS_TX: " + old_genesis[:40] + "...")
    print("    Yeni GENESIS_TX:   " + genesis_hex[:40] + "...")

    # Degistir
    new_content = content.replace(
        'GENESIS_TX = "%s"' % old_genesis,
        'GENESIS_TX = "%s"' % genesis_hex
    )
    if new_content == content:
        # Farkli format dene
        new_content = re.sub(
            r'(GENESIS_TX\s*=\s*")[^"]*(")',
            r'\g<1>' + genesis_hex + r'\2',
            content
        )

    if new_content != content:
        with open(config_path, "w", encoding="utf-8") as f:
            f.write(new_content)
        print("    [OK] cryptonote_config.h guncellendi")
    else:
        print("    [!!] GENESIS_TX satirı degistirilemedi")
        # Manuel goster
        lines = [l for l in content.splitlines() if "GENESIS_TX" in l or "GENESIS_NONCE" in l]
        print("    Ilgili satirlar:")
        for l in lines[:5]: print("      " + l.strip())
else:
    print("    [!!] GENESIS_TX satiri bulunamadi")
    # Arama
    lines = [l for l in content.splitlines() if "GENESIS" in l]
    print("    GENESIS satirlari:")
    for l in lines[:5]: print("      " + l.strip())

# CURRENT_TRANSACTION_VERSION kontrol
# Genesis TX asset_type=ZEPH sorunu icin versiyon kontrolu
print("\n[3] Transaction version kontrol...")
lines_ver = [l for l in content.splitlines() if "CURRENT_TRANSACTION_VERSION" in l or "TRANSACTION_VERSION" in l]
for l in lines_ver[:5]:
    print("    " + l.strip())

# Git commit + push
print("\n[4] Git commit + push...")
gh_token = sec.get("github_token","")
gh_repo  = sec.get("github_repo","ovnexblockhain/ovnex-protocol-ovnex-core-")

# ovnex-core dizininde commit
cmds = [
    ["git","-C",r"C:\Ovnex_Blockhain\ovnex-core","config","user.email","info@ovnex.io"],
    ["git","-C",r"C:\Ovnex_Blockhain\ovnex-core","config","user.name","OVNEX Architect"],
    ["git","-C",r"C:\Ovnex_Blockhain\ovnex-core","add","src/cryptonote_config.h"],
    ["git","-C",r"C:\Ovnex_Blockhain\ovnex-core","commit","-m",
     "fix: update GENESIS_TX with correct genesis block hash (Azure test)"],
]
for cmd in cmds:
    r2 = subprocess.run(cmd, capture_output=True, text=True)
    out_g = (r2.stdout + r2.stderr).strip()
    if out_g: print("    git: " + out_g[:80])

# Push with token
repo_url = "https://ovnexblockhain:%s@github.com/%s.git" % (gh_token, gh_repo)
push_r = subprocess.run(
    ["git","-C",r"C:\Ovnex_Blockhain\ovnex-core","push",repo_url,"HEAD:main"],
    capture_output=True, text=True, timeout=60)
print("    push: " + (push_r.stdout + push_r.stderr).strip()[:150])

# Token'i temizle
subprocess.run(
    ["git","-C",r"C:\Ovnex_Blockhain\ovnex-core","remote","set-url","origin",
     "https://github.com/%s.git" % gh_repo],
    capture_output=True)

print("\n[DONE]")
print("Genesis TX: " + genesis_hex[:60] + "...")
print("Sonraki adim: GitHub Actions build tamamlaninca yeni binary Azure'a yuklenecek")
print("Build URL: https://github.com/%s/actions" % gh_repo)
