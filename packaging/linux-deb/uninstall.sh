#!/usr/bin/env bash
set -euo pipefail

# Remove the system package. User history is kept unless --with-data is passed.

if [[ "${EUID}" -ne 0 ]]; then
  echo "Run with sudo: sudo packaging/linux-deb/uninstall.sh"
  exit 1
fi

apt-get remove -y clipnest

rm -f "${SUDO_USER:+/home/${SUDO_USER}}/.local/share/applications/clipnest.desktop"
if [[ -n "${SUDO_USER:-}" ]]; then
  user_home="$(getent passwd "${SUDO_USER}" | cut -d: -f6)"
  rm -f "${user_home}/.local/share/applications/clipnest.desktop"
  rm -f "${user_home}/.config/autostart/clipnest.desktop"
  if [[ "${1:-}" == "--with-data" ]]; then
    data_home="${XDG_DATA_HOME:-${user_home}/.local/share}"
    rm -rf "${data_home}/ClipNest"
    echo "ClipNest package and local history were removed."
    exit 0
  fi
fi

echo "ClipNest package was removed. History remains in the user data folder."
