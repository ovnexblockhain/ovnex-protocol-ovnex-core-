#!/usr/bin/env python3
import json, urllib.request

with open(r"C:\Ovnex_Blockhain\.ovnex_secrets.json", encoding="utf-8") as f:
    S = json.load(f)
H = {"Authorization": "token "+S["github_token"], "User-Agent":"OVNEX",
     "Accept":"application/vnd.github.v3+json"}
REPO = S["github_repo"]

def gh(path):
    req = urllib.request.Request(f"https://api.github.com/repos/{REPO}{path}", headers=H)
    with urllib.request.urlopen(req, timeout=15) as r:
        return json.loads(r.read())

runs = gh("/actions/runs?per_page=10").get("workflow_runs", [])
print("Runs:")
for run in runs:
    rid   = run.get("id","")
    rnum  = run.get("run_number","?")
    br    = str(run.get("head_branch",""))
    st    = str(run.get("status",""))
    co    = str(run.get("conclusion") or "")
    cr    = str(run.get("created_at",""))
    print(f"  ID={rid} #{rnum} branch={br} [{st}][{co}] {cr}")

print("\nReleases:")
rels = gh("/releases?per_page=5")
if isinstance(rels, list):
    for r in rels:
        tag = r.get("tag_name","")
        url = r.get("html_url","")
        print(f"  {tag} — {url}")
        for a in r.get("assets",[]):
            print(f"    {a['name']} ({a['size']//1024} KB) DL={a['browser_download_url']}")
