#!/usr/bin/env bash
# The legacy kit is deliberately fail-closed. See README.md.
set -euo pipefail
script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
if ! command -v python3 >/dev/null 2>&1; then
  if [[ "$#" -eq 1 && ( "$1" == "--help" || "$1" == "-h" ) ]]; then
    printf '%s\n' 'Usage: ./connect.sh --client codex [--dry-run] [--endpoint HTTPS_URL] [--verify|--uninstall]' 'Python 3.11+ required; other clients: https://docs.mmwhub.tech/clients/overview/'
    exit 0
  fi
  printf '%s\n' 'Python 3.11+ is required for safe legacy configuration. Use https://docs.mmwhub.tech/clients/overview/ or https://docs.mmwhub.ru/clients/overview/.' >&2
  exit 3
fi
exec python3 -I -B "$script_dir/connect_safe.py" "$@"
