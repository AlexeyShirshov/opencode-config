#!/usr/bin/env bash
set -euo pipefail

here=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
config_home=${XDG_CONFIG_HOME:-$HOME/.config}
herdr_bin=${HERDR_BIN_PATH:-herdr}

install -Dm0644 "$here/config.toml" "$config_home/herdr/config.toml"

if "$herdr_bin" plugin list --json 2>/dev/null \
  | grep -q '"plugin_id":"local.workspace-size"'; then
  "$herdr_bin" plugin unlink local.workspace-size >/dev/null
fi
"$herdr_bin" plugin link "$here/plugins/workspace-size" >/dev/null
"$herdr_bin" server reload-config >/dev/null

"$herdr_bin" config check
"$herdr_bin" plugin list | sed -n '1,4p'
