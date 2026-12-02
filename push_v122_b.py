#!/usr/bin/env python3
"""Push + tag + build watch for v1.2.2"""
import json, subprocess, sys, time
import urllib.request, urllib.error

with open(r"C:\Ovnex_Blockhain\.ovnex_secrets.json", encoding="utf-8") as f:
    S = json.load(f)

TOKEN    = S["github_token"]
REPO_URL = S["github_repo_url_with_token"]
REPO_DIR = r"C:\Ovnex_Blockhain\ovnex-core"
REPO_API = f"https://api.github.com/repos/{S['github_repo']}"
HEADERS  = {"Authorization": f"token {TOKEN}", "User-Agent": "OVNEX-Agent",
            "Accept": "application/vnd.github.v3+json"}

def run(cmd, cwd=None, check=True):
    print(f"  $ {' '.join(cmd)}")
    r = subprocess.run(cmd, cwd=cwd or REPO_DIR, capture_output=True,
                       text=True, encoding="utf-8", errors="replace")
    if r.stdout.strip(): print("   OUT:", r.stdout.strip()[:400])
    if r.stderr.strip(): print("   ERR:", r.stderr.strip()[:200])
    if check and r.returncode != 0:
        raise RuntimeError(f"rc={r.returncode}")
    return r.stdout.strip()

def gh(path, method="GET", body=None):
    url = REPO_API + path
    data = json.dumps(body).encode() if body else None
    req  = urllib.request.Request(url, data=data, headers={**HEADERS,"Content-Type":"application/json"}, method=method)
    try:
        with urllib.request.urlopen(req) as resp:
            return json.loads(resp.read())
    except urllib.error.HTTPError as e:
        print(f"  HTTP {e.code}: {e.read().decode()[:200]}")
        return {}

print("\n=== Tag v1.2.2 (varsa sil) ===")
# Remote tag'i sil
gh("/git/refs/tags/v1.2.2", "DELETE")
time.sleep(1)

print("\n=== Local tag sil & yeniden oluştur ===")
run(["git", "tag", "-d", "v1.2.2"], check=False)
run(["git", "tag", "-a", "v1.2.2", "-m", "OVNEX v1.2.2 decimal point fix"])

print("\n=== Push: main + tag ===")
run(["git", "remote", "set-url", "origin", REPO_URL])
run(["git", "push", "origin", "temp_main_check:main", "--force"])
run(["git", "push", "origin", "v1.2.2", "--force"])
run(["git", "remote", "set-url", "origin", S["github_repo_url"]])
print("  ✓ Push tamamlandı")

print("\n=== Build başlamasını bekle ===")
time.sleep(10)
run_id = None
for attempt in range(12):
    runs = gh("/actions/runs?per_page=5&event=push").get("workflow_runs", [])
    for r in runs:
        if r["head_branch"] == "main" and r["status"] in ["queued","in_progress"]:
            run_id = r["id"]
            run_num = r["run_number"]
            print(f"  ✓ Build Run #{run_num} (ID:{run_id}) başladı — {r['status']}")
            break
    if run_id:
        break
    print(f"  Bekleniyor... ({attempt+1}/12)")
    time.sleep(10)

if not run_id:
    # Tag push ile tetiklenmiş olabilir
    runs = gh("/actions/runs?per_page=5").get("workflow_runs", [])
    for r in runs:
        if r["status"] in ["queued","in_progress"]:
            run_id = r["id"]
            run_num = r["run_number"]
            print(f"  Run #{run_num} (ID:{run_id}) — {r['status']} [{r['head_branch']}]")
            break

if not run_id:
    print("  Build başlamadı! GitHub Actions sayfasını kontrol et.")
    sys.exit(0)

with open(r"C:\Ovnex_Blockhain\.current_build_run_id.txt", "w") as f:
    f.write(str(run_id))

print(f"\n=== Build izleniyor (Run #{run_num}) ===")
print("  Tahmini süre: 15-25 dakika (ccache ile)")
start = time.time()
while True:
    elapsed = int(time.time() - start)
    info = gh(f"/actions/runs/{run_id}")
    status     = info.get("status","?")
    conclusion = info.get("conclusion","")
    print(f"  [{elapsed:4d}s] status={status} conclusion={conclusion}")
    if status == "completed":
        if conclusion == "success":
            print(f"\n  ✓✓✓ BUILD BAŞARILI! ({elapsed//60}m {elapsed%60}s)")
        else:
            print(f"\n  ✗ BUILD BAŞARISIZ: {conclusion}")
        break
    if elapsed > 2400:
        print("  Timeout (40 dk) — build devam ediyor, elle kontrol et")
        break
    time.sleep(60)

# Artifact URL
print("\n=== Release / Artifact ===")
releases = gh("/releases?per_page=3").get("", [])
if isinstance(releases, list):
    for rel in releases:
        print(f"  {rel.get('tag_name')} — {rel.get('html_url','')}")
print(f"\n  GitHub Actions: https://github.com/{S['github_repo']}/actions/runs/{run_id}")
