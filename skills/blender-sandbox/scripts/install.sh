#!/bin/bash
# Installs the official Blender Lab MCP server (pinned commit, hash-locked packages) behind the sandbox.
# Linux x86-64, Python 3.14, Blender 5.1+, bubblewrap, git.  Usage: install.sh [destination]
set -euo pipefail
HERE=$(dirname "$(readlink -f "$0")")
DEST=${1:-$HOME/.local/share/blender-mcp}
TAG=v1.0.3 COMMIT=2cea8d566dde07fbac28a61d698909d69724e853
[ ! -e "$DEST" ] || { echo "$DEST already exists; move it away first." >&2; exit 1; }
for tool in blender bwrap git python3; do command -v $tool >/dev/null || { echo "Missing: $tool" >&2; exit 1; }; done
SRC=$(mktemp -d); trap 'rm -rf "$SRC"' EXIT
git -c advice.detachedHead=false clone -q --depth 1 --branch $TAG https://projects.blender.org/lab/blender_mcp.git "$SRC/repo"
[ "$(git -C "$SRC/repo" rev-parse HEAD)" = $COMMIT ] || { echo "Tag $TAG no longer matches the reviewed commit." >&2; exit 1; }
mkdir -p "$DEST/ext/user_default" "$DEST/server" "${BLENDER_WORKSPACE:-$HOME/Documents/blender}"
cp -r "$SRC/repo/addon/blender_mcp_addon" "$DEST/ext/user_default/mcp"
cp -r "$SRC/repo/mcp/blmcp" "$DEST/server/"
cp "$HERE"/{sandbox.sh,inner.sh,requirements.lock} "$DEST/"
python3 -m venv "$DEST/venv"
"$DEST/venv/bin/pip" -q --disable-pip-version-check install --only-binary :all: --require-hashes --no-deps -r "$DEST/requirements.lock"
echo "Installed. Register it with:  claude mcp add --scope user blender -- $DEST/sandbox.sh"
