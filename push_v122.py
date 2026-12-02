#!/usr/bin/env python3
"""
v1.2.2 commit, tag ve GitHub push
Fix: set_default_decimal_point ve get_unit switch'lerine case 8 eklendi
Fix: version.cpp.in -> OVNEX v1.2.2
"""
import json, subprocess, sys, time, os

with open(r"C:\Ovnex_Blockhain\.ovnex_secrets.json", encoding="utf-8") as f:
    S = json.load(f)

TOKEN    = S["github_token"]
REPO_URL = S["github_repo_url_with_token"]
REPO_DIR = r"C:\Ovnex_Blockhain\ovnex-core"
REPO_API = f"https://api.github.com/repos/{S['github_repo']}"
HEADERS  = {"Authorization": f"token {TOKEN}", "User-Agent": "OVNEX-Agent", "Accept": "application/vnd.github.v3+json"}

def run(cmd, cwd=None, check=True):
    print(f"  $ {' '.join(cmd) if isinstance(cmd, list) else cmd}")
    r = subprocess.run(cmd, shell=isinstance(cmd, str), cwd=cwd or REPO_DIR,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.stdout.strip(): print("   OUT:", r.stdout.strip()[:400])
    if r.stderr.strip(): print("   ERR:", r.stderr.strip()[:200])
    if check and r.returncode != 0:
        raise RuntimeError(f"Command failed: {r.returncode}")
    return r.stdout.strip()

print("\n=== ADIM 1: Git durumu ===")
run(["git", "status", "--short"])
run(["git", "diff", "--stat", "HEAD"])

print("\n=== ADIM 2: Değişiklikleri stage et ===")
run(["git", "add",
     "src/cryptonote_basic/cryptonote_format_utils.cpp",
     "src/version.cpp.in"])

print("\n=== ADIM 3: Commit ===")
run(["git", "commit", "-m",
     "fix: add case 8 to decimal point switch (OVNEX COIN=10^8)\n\n"
     "- set_default_decimal_point: add case 8 so wallet-rpc accepts OVNX 8-decimal\n"
     "- get_unit: add case 8 returning 'ovnex'\n"
     "- version.cpp.in: bump to v1.2.2 'OVNEX v1.2.2'"])

print("\n=== ADIM 4: Tag v1.2.2 ===")
run(["git", "tag", "-d", "v1.2.2"], check=False)  # Varsa sil
run(["git", "tag", "-a", "v1.2.2", "-m", "OVNEX v1.2.2 — decimal point fix"])

print("\n=== ADIM 5: Remote URL ayarla ve push ===")
run(["git", "remote", "set-url", "origin", REPO_URL])
run(["git", "push", "origin", "temp_main_check:main", "--force"])
run(["git", "push", "origin", "v1.2.2", "--force"])
# Hemen temizle
run(["git", "remote", "set-url", "origin", S["github_repo_url"]])

print("\n=== ADIM 6: GitHub Actions run tetiklendi mi? ===")
import urllib.request, json as _json
time.sleep(5)
req = urllib.request.Request(f"{REPO_API}/actions/runs?per_page=3", headers=HEADERS)
with urllib.request.urlopen(req) as resp:
    data = _json.loads(resp.read())
runs = data.get("workflow_runs", [])
print(f"  Son 3 run:")
run_id = None
for r in runs:
    print(f"    #{r['run_number']} [{r['status']}] {r['name']} — {r['head_branch']} — {r['created_at']}")
    if run_id is None and r['status'] in ['queued', 'in_progress']:
        run_id = r['id']
        run_num = r['run_number']

if run_id:
    print(f"\n  Run #{run_num} (ID: {run_id}) izleniyor...")
    with open(r"C:\Ovnex_Blockhain\.current_build_run_id.txt", "w") as f:
        f.write(str(run_id))
else:
    print("\n  Henüz run tetiklenmedi, birkaç saniye sonra tekrar kontrol et")

print("\nv1.2.2 push tamamlandı!")
print("Build izlemek için: python wait_v122_build.py")
