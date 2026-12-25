#!/usr/bin/env bash
set -euo pipefail

# Remove the user-level AppImage install created by packaging/common/installer.py.
# Clipboard history is kept unless --with-data is passed.

rm -f "${HOME}/.local/bin/ClipNest.AppImage"
rm -f "${HOME}/.local/share/applications/clipnest.desktop"
rm -f "${HOME}/.config/autostart/clipnest.desktop"
rm -f "${HOME}/.local/share/icons/hicolor/256x256/apps/clipnest.png"

if [[ "${1:-}" == "--with-data" ]]; then
  data_home="${XDG_DATA_HOME:-${HOME}/.local/share}"
  rm -rf "${data_home}/ClipNest"
  echo "ClipNest AppImage and local history were removed."
else
  echo "ClipNest AppImage was removed. History remains in the user data folder."
fi
