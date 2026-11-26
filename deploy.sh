#!/bin/sh
# Sync the skin to the CoreELEC box and restart Kodi (for testing; releases go through GitHub -> the Kodi repo).
# Restart, not ReloadSkin(): reloading the skin while an add-on's Python is running (e.g. POV still scraping)
# crashes Kodi 22 RC.
# Usage: ./deploy.sh [skin id]   (default skin.nocturne.custom; KODI_HOST or BOX_ADDRESS)
set -e
HOST="${KODI_HOST:-BOX_ADDRESS}"
SKIN="${1:-skin.nocturne.custom}"
cd "$(dirname "$0")"

rsync -a --delete --exclude '.DS_Store' "$SKIN/" "root@$HOST:/storage/.kodi/addons/$SKIN/"
rsync -a "$SKIN/keymaps/" "root@$HOST:/storage/.kodi/userdata/keymaps/"
ssh -o BatchMode=yes "root@$HOST" 'systemctl restart kodi'
echo "Deployed $SKIN to $HOST and restarted Kodi."
