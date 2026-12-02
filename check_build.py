#!/usr/bin/env python3
import json, urllib.request, time, sys

with open(r"C:\Ovnex_Blockhain\.ovnex_secrets.json", encoding="utf-8") as f:
    S = json.load(f)

H = {"Authorization": "token "+S["github_token"], "User-Agent": "OVNEX",
     "Accept": "application/vnd.github.v3+json"}
REPO = S["github_repo"]

def gh(path):
    req = urllib.request.Request(f"https://api.github.com/repos/{REPO}{path}", headers=H)
    with urllib.request.urlopen(req) as r:
        return json.loads(r.read())

# Son 5 run
print("=== Son GitHub Actions Runs ===")
runs = gh("/actions/runs?per_page=5").get("workflow_runs", [])
active_id = None
for run in runs:
    rn = run["run_number"]
    st = run["status"]
    co = run.get("conclusion","")
    br = run["head_branch"]
    cr = run["created_at"]
    rid = run["id"]
    print(f"  #{rn} [{st}][{co}] branch={br} {cr} ID={rid}")
    if st in ["queued","in_progress"] and active_id is None:
        active_id = rid

# Aktif build varsa izle
if active_id:
    print(f"\n=== Aktif Build ID={active_id} izleniyor ===")
    start = time.time()
    while True:
        info = gh(f"/actions/runs/{active_id}")
        st = info["status"]
        co = info.get("conclusion","")
        el = int(time.time()-start)
        print(f"  [{el:4d}s] {st} / {co}", flush=True)
        if st == "completed":
            if co == "success":
                print(f"\n  BUILD BASARILI! ({el//60}m{el%60}s)")
                # Artifact/Release URL
                print(f"  Release: https://github.com/{REPO}/releases/tag/v1.2.2")
            else:
                print(f"\n  BUILD BASARISIZ: {co}")
                # Log URL
                print(f"  Actions: https://github.com/{REPO}/actions/runs/{active_id}")
            break
        if el > 2400:
            print("  40 dk timeout")
            break
        time.sleep(60)
else:
    print("\nAktif build yok — push başarısız olmuş olabilir")
    # Push durumunu kontrol et
    commits = gh("/commits?per_page=3")
    print("Son commitler:")
    for c in commits:
        print(f"  {c['sha'][:8]} {c['commit']['message'][:60]}")
