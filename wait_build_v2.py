#!/usr/bin/env python3
"""Non-blocking build watcher — tek bir kontrol yapar"""
import json, urllib.request, sys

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
print("ID         | #   | Branch       | Status     | Conclusion  | Created")
print("-"*85)
for run in runs:
    print(f"{run['id']} | #{run['run_number']:3d} | {run['head_branch']:12s} | {run['status']:10s} | {run.get('conclusion',''):10s} | {run['created_at']}")

# En son başarılı linux build'ın artifacts
print("\n=== Releases ===")
rels = gh("/releases?per_page=5")
if isinstance(rels, list):
    for r in rels:
        print(f"  {r.get('tag_name','')} — {r.get('html_url','')}")
        for a in r.get("assets",[]):
            print(f"    {a['name']} ({a['size']//1024} KB) — {a['browser_download_url']}")
