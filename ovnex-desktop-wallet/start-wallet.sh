#!/bin/bash
cd "$(dirname "$0")"
if ! command -v node &>/dev/null; then
  echo "Node.js not found. Install with: sudo apt install nodejs npm"
  exit 1
fi
if [ ! -d "node_modules/electron" ]; then
  echo "Installing dependencies (first run)..."
  npm install
fi
echo "Starting OVNEX Desktop Wallet..."
npx electron . 2>/dev/null || node_modules/.bin/electron .
