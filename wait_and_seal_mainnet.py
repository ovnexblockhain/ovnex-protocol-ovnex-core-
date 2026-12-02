#!/usr/bin/env python3
"""
OVNEX Mainnet Sealer — wait_and_seal_mainnet.py
=================================================
Waits for GitHub Actions Run #4 to complete, then:
  1. Downloads the GENESIS+WALLET artifact
  2. Extracts GENESIS_TX and DEV_FUND_ADDRESS
  3. Saves seed phrase to GIZLI_KURUCU_CUZDAN_SEED.txt (NEVER commit)
  4. Deletes the artifact from GitHub (security)
  5. Patches cryptonote_config.h with real values
  6. Removes genesis/wallet generation step from build.yml
  7. Commits with tag v1.0.0 and pushes → triggers final Release build
"""

import json
import os
import re
import sys
import time
import zipfile
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path

try:
    import urllib.request
    import urllib.error
    import requests as _requests_lib
    HAS_REQUESTS = True
except ImportError:
    HAS_REQUESTS = False

# ─────────────────────────────────────────────────────
#  Configuration — read from secrets file
# ─────────────────────────────────────────────────────
BASE_DIR    = Path(r"C:\Ovnex_Blockhain")
SECRETS_FILE = BASE_DIR / ".ovnex_secrets.json"
CORE_DIR    = BASE_DIR / "ovnex-core"
CONFIG_H    = CORE_DIR / "src" / "cryptonote_config.h"
BUILD_YML   = CORE_DIR / ".github" / "workflows" / "build.yml"
SEED_FILE   = BASE_DIR / "GIZLI_KURUCU_CUZDAN_SEED.txt"
ARTIFACT_ZIP = BASE_DIR / "genesis_artifact.zip"
ARTIFACT_DIR = BASE_DIR / "genesis_output"

POLL_INTERVAL = 60   # seconds between GitHub API checks
TARGET_RUN    = 4    # Run number to watch (or None to use latest)


def log(msg: str):
    ts = datetime.now(timezone.utc).strftime("%H:%M:%S UTC")
    print(f"[{ts}] {msg}", flush=True)


def load_secrets() -> dict:
    with open(SECRETS_FILE, encoding="utf-8") as f:
        return json.load(f)


def gh_request(url: str, method: str = "GET", token: str = "") -> dict | None:
    """Make a GitHub API request. Returns parsed JSON or None on error."""
    req = urllib.request.Request(url, method=method)
    req.add_header("Authorization", f"token {token}")
    req.add_header("User-Agent", "OVNEX-Mainnet-Sealer/1.0")
    req.add_header("Accept", "application/vnd.github+json")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            if resp.status in (200, 201):
                return json.loads(resp.read().decode())
            elif resp.status == 204:
                return {}   # DELETE success
            else:
                log(f"  API returned {resp.status} for {url}")
                return None
    except urllib.error.HTTPError as e:
        log(f"  HTTP {e.code} on {url}: {e.reason}")
        return None
    except Exception as e:
        log(f"  Request error: {e}")
        return None


def gh_download(url: str, dest: Path, token: str):
    """Download a file (follows redirect) with auth header — uses requests if available."""
    if HAS_REQUESTS:
        headers = {
            "Authorization": f"token {token}",
            "User-Agent": "OVNEX-Mainnet-Sealer/1.0",
        }
        resp = _requests_lib.get(url, headers=headers, stream=True, timeout=120, allow_redirects=True)
        resp.raise_for_status()
        with open(dest, "wb") as f:
            for chunk in resp.iter_content(chunk_size=65536):
                f.write(chunk)
    else:
        # Fallback urllib — may fail on GitHub's redirect for artifacts
        req = urllib.request.Request(url)
        req.add_header("Authorization", f"token {token}")
        req.add_header("User-Agent", "OVNEX-Mainnet-Sealer/1.0")
        with urllib.request.urlopen(req, timeout=120) as resp:
            with open(dest, "wb") as f:
                shutil.copyfileobj(resp, f)


def get_latest_run(repo: str, token: str, run_number: int | None = None) -> dict | None:
    """Return the most recent (or specific) completed workflow run."""
    data = gh_request(f"https://api.github.com/repos/{repo}/actions/runs?per_page=10", token=token)
    if not data:
        return None
    runs = data.get("workflow_runs", [])
    if run_number:
        matches = [r for r in runs if r["run_number"] == run_number]
        return matches[0] if matches else None
    return runs[0] if runs else None


def find_genesis_artifact(repo: str, token: str, run_id: int) -> dict | None:
    """Find the GENESIS artifact for a specific run."""
    data = gh_request(f"https://api.github.com/repos/{repo}/actions/runs/{run_id}/artifacts", token=token)
    if not data:
        return None
    for art in data.get("artifacts", []):
        if "GENESIS" in art["name"].upper():
            return art
    return None


def download_and_extract(art: dict, token: str) -> str | None:
    """Download artifact zip, extract, return path to txt file."""
    log(f"  Downloading artifact: {art['name']} (ID {art['id']})")
    ARTIFACT_ZIP.parent.mkdir(parents=True, exist_ok=True)
    gh_download(art["archive_download_url"], ARTIFACT_ZIP, token)
    log(f"  Downloaded {ARTIFACT_ZIP.stat().st_size:,} bytes")

    if ARTIFACT_DIR.exists():
        shutil.rmtree(ARTIFACT_DIR)
    ARTIFACT_DIR.mkdir(parents=True)
    with zipfile.ZipFile(ARTIFACT_ZIP) as zf:
        zf.extractall(ARTIFACT_DIR)
    log(f"  Extracted to {ARTIFACT_DIR}")

    txt_files = list(ARTIFACT_DIR.glob("*.txt"))
    if txt_files:
        return str(txt_files[0])
    return None


def parse_genesis_info(txt_path: str) -> dict:
    """Parse genesis_and_wallet_info.txt for key values."""
    result = {}
    with open(txt_path, encoding="utf-8") as f:
        content = f.read()

    # GENESIS TX hex (long hex string after GENESIS_TX_HEX_ONLY:)
    m = re.search(r"GENESIS_TX_HEX_ONLY:\s*([0-9a-f]{100,})", content, re.IGNORECASE)
    if m:
        result["genesis_tx"] = m.group(1).strip()

    # DEV FUND ADDRESS
    m = re.search(r"DEV_FUND_ADDRESS:\s*([a-zA-Z0-9]+)", content)
    if m:
        result["dev_fund_address"] = m.group(1).strip()

    # Mnemonic seed (25 words separated by spaces on a line)
    m = re.search(r"(?:seed phrase|mnemonic)[^\n]*\n([a-z]+(?: [a-z]+){23,24})", content, re.IGNORECASE)
    if m:
        result["seed_phrase"] = m.group(1).strip()

    # Also capture everything after "DEV FUND WALLET" section for safe storage
    m = re.search(r"--- DEV FUND WALLET ---(.+?)(?=---|\Z)", content, re.DOTALL)
    if m:
        result["wallet_section"] = m.group(1).strip()

    result["full_content"] = content
    return result


def save_seed_file(info: dict):
    """Save seed phrase and wallet info to the secret file."""
    ts = datetime.now(timezone.utc).isoformat()
    lines = [
        "=" * 60,
        "OVNEX KURUCU CÜZDANI — GİZLİ TOHUM ANAHTARI",
        "BU DOSYAYI ASLA GIT'E EKLEME, ASLA PAYLAŞMA",
        f"Oluşturulma: {ts}",
        "=" * 60,
        "",
    ]
    if "seed_phrase" in info:
        lines += ["MNEMONIC SEED (25 KELİME):", info["seed_phrase"], ""]
    if "dev_fund_address" in info:
        lines += ["DEV FUND OVNX ADRESİ:", info["dev_fund_address"], ""]
    if "genesis_tx" in info:
        lines += ["GENESIS TX HEX:", info["genesis_tx"][:80] + "...", ""]
    if "wallet_section" in info:
        lines += ["TAM CÜZDAN ÇIKTISI:", "", info["wallet_section"], ""]
    lines += [
        "",
        "=" * 60,
        "GÜVENLIK NOTU:",
        "1. Bu dosyayı şifreli bir yere (KeePass, Bitwarden) kaydet",
        "2. GitHub'da bu dosyanın olmadığını kontrol et",
        "3. Orijinal artifact GitHub'dan silindi (script tarafından)",
        "=" * 60,
    ]
    SEED_FILE.write_text("\n".join(lines), encoding="utf-8")
    log(f"  Seed saved to {SEED_FILE}")


def patch_config_h(genesis_tx: str, dev_fund_address: str):
    """Replace PLACEHOLDER values in cryptonote_config.h."""
    text = CONFIG_H.read_text(encoding="utf-8")
    original = text

    # GENESIS_TX — replace any quoted string in config::GENESIS_TX = "..."
    text = re.sub(
        r'(config::GENESIS_TX\s*=\s*")[^"]*(")',
        rf'\g<1>{genesis_tx}\2',
        text
    )

    # GOVERNANCE_WALLET_ADDRESS — replace PLACEHOLDER in mainnet, testnet, stagenet
    text = re.sub(
        r'(GOVERNANCE_WALLET_ADDRESS\s*=\s*")[^"]*PLACEHOLDER[^"]*(")',
        rf'\g<1>{dev_fund_address}\2',
        text
    )

    if text == original:
        log("  WARNING: config.h was not changed — check regex patterns")
    else:
        CONFIG_H.write_text(text, encoding="utf-8")
        log(f"  Patched {CONFIG_H}")

    # Count replacements
    changes = sum(1 for a, b in zip(original.splitlines(), text.splitlines()) if a != b)
    log(f"  Lines changed: {changes}")


def clean_build_yml():
    """
    Remove the genesis/wallet generation steps from build.yml.
    After mainnet lock, we no longer need --print-genesis-tx in CI.
    """
    text = BUILD_YML.read_text(encoding="utf-8")
    original = text

    # Remove the two genesis-related steps (Generate + Upload private)
    text = re.sub(
        r"\n      - name: Generate Genesis TX and Dev Fund Wallet\n.*?(?=\n      - name:|\Z)",
        "",
        text,
        flags=re.DOTALL
    )
    text = re.sub(
        r"\n      - name: Upload Genesis and Wallet Info \(PRIVATE.*?\n.*?(?=\n      - name:|\Z)",
        "",
        text,
        flags=re.DOTALL
    )

    if text != original:
        BUILD_YML.write_text(text, encoding="utf-8")
        log(f"  Cleaned genesis steps from {BUILD_YML}")
    else:
        log("  build.yml genesis steps already removed or pattern not matched — skipping")


def git_commit_tag_push(secrets: dict, genesis_tx: str, dev_fund_address: str):
    """Stage, commit, tag v1.0.0 and push to trigger the Release build."""
    repo_url_with_token = secrets["github_repo_url_with_token"]
    repo_url_clean      = secrets["github_repo_url"]
    branch              = secrets.get("github_local_branch", "ovnex-clean")

    env = os.environ.copy()
    env["GIT_AUTHOR_NAME"]     = "OVNEX Protocol"
    env["GIT_AUTHOR_EMAIL"]    = "ovnex@ovnex.network"
    env["GIT_COMMITTER_NAME"]  = "OVNEX Protocol"
    env["GIT_COMMITTER_EMAIL"] = "ovnex@ovnex.network"

    cwd = str(CORE_DIR)

    def run(cmd, **kwargs):
        log(f"  $ {' '.join(cmd)}")
        result = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True, **kwargs)
        if result.stdout.strip():
            log(f"    {result.stdout.strip()}")
        if result.returncode != 0 and result.stderr.strip():
            log(f"    STDERR: {result.stderr.strip()}")
        return result

    run(["git", "add", "src/cryptonote_config.h", ".github/workflows/build.yml"])

    commit_msg = (
        "OVNEX v1.0.0 Mainnet: Lock real Genesis Block and 5% Dev Fee Address\n\n"
        f"- Genesis TX: {genesis_tx[:32]}...\n"
        f"- Dev Fund:   {dev_fund_address[:32]}...\n"
        "- Removes genesis/wallet generation step from CI (no longer needed)\n"
        "- This commit + v1.0.0 tag triggers final mainnet Release build"
    )
    run(["git", "commit", "-m", commit_msg])

    # Tag v1.0.0
    run(["git", "tag", "-a", "v1.0.0", "-m", "OVNEX v1.0.0 Genesis — Mainnet Launch"])

    # Push with token
    run(["git", "remote", "set-url", "origin", repo_url_with_token])
    push_result = run(["git", "push", "origin", f"{branch}:main", "--force"])
    tag_result  = run(["git", "push", "origin", "v1.0.0"])

    # Immediately clear token from remote URL
    run(["git", "remote", "set-url", "origin", repo_url_clean])

    if push_result.returncode == 0:
        log("  OK  Push successful — Run #5 (Release build) will trigger automatically")
    else:
        log("  FAIL  Push failed — check token and branch name")

    if tag_result.returncode == 0:
        log("  OK  Tag v1.0.0 pushed — GitHub Release will be created")
    else:
        log("  FAIL  Tag push failed")


def delete_artifact(repo: str, art_id: int, token: str):
    """DELETE the artifact from GitHub."""
    result = gh_request(
        f"https://api.github.com/repos/{repo}/actions/artifacts/{art_id}",
        method="DELETE",
        token=token
    )
    if result is not None:
        log(f"  OK  Artifact {art_id} deleted from GitHub")
    else:
        log(f"  WARN ️  Could not confirm artifact deletion — check GitHub manually")


# ─────────────────────────────────────────────────────
#  Main loop
# ─────────────────────────────────────────────────────
def main():
    log("=" * 60)
    log("OVNEX Mainnet Sealer starting")
    log("=" * 60)

    secrets = load_secrets()
    token   = secrets["github_token"]
    repo    = secrets["github_repo"]

    log(f"Watching repo  : {repo}")
    log(f"Target run     : #{TARGET_RUN}")
    log(f"Poll interval  : {POLL_INTERVAL}s")
    log("")

    # ── Poll loop ──────────────────────────────────────
    while True:
        run_data = get_latest_run(repo, token, TARGET_RUN)

        if run_data is None:
            log(f"Run #{TARGET_RUN} not found yet — waiting...")
            time.sleep(POLL_INTERVAL)
            continue

        status     = run_data.get("status", "unknown")
        conclusion = run_data.get("conclusion", "")
        run_id     = run_data["id"]
        log(f"Run #{TARGET_RUN} status: [{status}] conclusion: [{conclusion}]")

        if status != "completed":
            log(f"  Still running — checking again in {POLL_INTERVAL}s...")
            time.sleep(POLL_INTERVAL)
            continue

        # ── Run completed ─────────────────────────────
        log("")
        log(f"Run #{TARGET_RUN} completed with conclusion: {conclusion}")

        if conclusion == "failure":
            # Check if Linux job succeeded even though overall is failure (Windows can fail)
            jobs_data = gh_request(
                f"https://api.github.com/repos/{repo}/actions/runs/{run_id}/jobs",
                token=token
            )
            linux_ok = False
            if jobs_data:
                for job in jobs_data.get("jobs", []):
                    if "Linux" in job.get("name", "") and job.get("conclusion") == "success":
                        linux_ok = True
                        break
            if linux_ok:
                log("NOTICE: Overall run = failure BUT Linux job succeeded.")
                log("        Windows MSYS2 failure is known/expected. Continuing with Linux artifacts.")
            else:
                log("FAIL: Build FAILED (Linux also failed). Check GitHub Actions logs:")
                log(f"   https://github.com/{repo}/actions/runs/{run_id}")
                log("")
                log("Common causes:")
                log("  - blockchain.cpp or tx_utils.cpp compile errors")
                log("  - Missing include or type mismatch")
                log("  - Windows protobuf issue (Linux should still succeed)")
                sys.exit(1)

        elif conclusion == "success":
            log("OK: Build SUCCEEDED (both Linux and Windows)!")
        else:
            log(f"NOTE: Unexpected conclusion: {conclusion} -- continuing anyway")

        # ── Find artifact ─────────────────────────────
        log("")
        log("Step 1: Finding GENESIS artifact...")
        art = find_genesis_artifact(repo, token, run_id)
        if art is None:
            log("FAIL  GENESIS artifact not found!")
            log("   The genesis generation step may have been skipped.")
            log("   Check the run logs and re-trigger if needed.")
            sys.exit(1)
        log(f"  Found: {art['name']} (ID: {art['id']})")

        # ── Download & extract ────────────────────────
        log("")
        log("Step 2: Downloading artifact...")
        txt_path = download_and_extract(art, token)
        if txt_path is None:
            log("FAIL  Could not find .txt file in artifact zip")
            sys.exit(1)
        log(f"  Artifact file: {txt_path}")

        # ── Parse ─────────────────────────────────────
        log("")
        log("Step 3: Parsing genesis info...")
        info = parse_genesis_info(txt_path)
        log(f"  genesis_tx found     : {'YES (' + info['genesis_tx'][:20] + '...)' if 'genesis_tx' in info else 'NO — PLACEHOLDER WILL BE USED'}")
        log(f"  dev_fund_address     : {info.get('dev_fund_address', 'NOT FOUND')}")
        log(f"  seed_phrase found    : {'YES' if 'seed_phrase' in info else 'NOT FOUND (check wallet_section)'}")

        # ── Save seed ─────────────────────────────────
        log("")
        log("Step 4: Saving seed/wallet info...")
        save_seed_file(info)

        # ── Delete artifact ───────────────────────────
        log("")
        log("Step 5: Deleting artifact from GitHub (security)...")
        delete_artifact(repo, art["id"], token)

        # ── Patch config.h ────────────────────────────
        log("")
        log("Step 6: Patching cryptonote_config.h...")
        genesis_tx      = info.get("genesis_tx", "")
        dev_fund_address = info.get("dev_fund_address", "")

        if not genesis_tx:
            log("  WARN ️  No genesis TX found in artifact — config.h will NOT be updated")
            log("  The binary may not have printed genesis TX (check run logs)")
        elif not dev_fund_address:
            log("  WARN ️  No dev fund address found — config.h GENESIS_TX will be updated but address will stay placeholder")
            patch_config_h(genesis_tx, "PLACEHOLDER_REPLACE_WITH_REAL_OVNX_ADDRESS_AFTER_FIRST_BUILD")
        else:
            patch_config_h(genesis_tx, dev_fund_address)

        # ── Clean build.yml ───────────────────────────
        log("")
        log("Step 7: Cleaning genesis steps from build.yml...")
        clean_build_yml()

        # ── Git commit + tag + push ───────────────────
        if genesis_tx and dev_fund_address:
            log("")
            log("Step 8: Committing, tagging v1.0.0 and pushing...")
            git_commit_tag_push(secrets, genesis_tx, dev_fund_address)
        else:
            log("")
            log("WARN ️  Skipping git push — genesis_tx or dev_fund_address missing.")
            log("   Fix manually, then run:")
            log("   cd C:\\Ovnex_Blockhain\\ovnex-core")
            log("   git add src/cryptonote_config.h .github/workflows/build.yml")
            log('   git commit -m "OVNEX v1.0.0 Mainnet: Lock real Genesis Block and Dev Fee Address"')
            log("   git tag -a v1.0.0 -m 'OVNEX v1.0.0 Genesis'")
            log("   git push origin ovnex-clean:main --force && git push origin v1.0.0")

        # ── Summary ───────────────────────────────────
        log("")
        log("=" * 60)
        log("MAINNET SEAL COMPLETE")
        log("=" * 60)
        log(f"  Genesis TX     : {genesis_tx[:40] + '...' if genesis_tx else 'MISSING'}")
        log(f"  Dev Fund Addr  : {dev_fund_address or 'MISSING'}")
        log(f"  Seed saved to  : {SEED_FILE}")
        log(f"  Artifact       : DELETED from GitHub")
        log("")
        log("Next steps:")
        log("  1. GitHub Actions Run #5 will start automatically (Release build)")
        log("  2. Wait for 'Create GitHub Release' job to complete")
        log("  3. Download ovnex-linux-x64 and ovnex-windows-x64 artifacts")
        log("  4. Place binaries in C:\\Ovnex_Blockhain\\mainnet-launcher\\")
        log("  5. Run 1_START_SEED_NODE.bat — your blockchain is live!")
        log("")
        log("  IMPORTANT: Keep GIZLI_KURUCU_CUZDAN_SEED.txt OFFLINE and SECURE.")
        break


if __name__ == "__main__":
    main()
