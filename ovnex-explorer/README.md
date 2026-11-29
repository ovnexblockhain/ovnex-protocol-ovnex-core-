# OVNEX Block Explorer

Source files for https://ovnex.io/explorer.html and backend sync.

## Files
- `explorer.html`      — full frontend (copy of live site version)
- `sync_explorer.py`   — backend sync daemon (runs on Azure, pushes to Hostinger)
- `api/stats.json`     — cached chain data (auto-updated)
- `nginx.conf`         — optional self-hosted nginx config
