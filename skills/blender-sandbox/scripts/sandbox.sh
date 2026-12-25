#!/bin/bash
# Usage: sandbox.sh [command...]   (default: the MCP server)
# No network, no home folder, no display or session bus. Only $WORK is writable.
set -eu
HERE=$(dirname "$(readlink -f "$0")")
WORK=${BLENDER_WORKSPACE:-$HOME/Documents/blender}
[ $# -gt 0 ] || set -- /bin/bash /opt/blender-mcp/inner.sh
exec bwrap --unshare-all --die-with-parent --new-session --cap-drop ALL --clearenv \
  --ro-bind /usr /usr --symlink usr/bin /bin --symlink usr/bin /sbin --symlink usr/lib /lib --symlink usr/lib /lib64 \
  --ro-bind-try /etc/ld.so.cache /etc/ld.so.cache --ro-bind-try /etc/fonts /etc/fonts \
  --ro-bind-try /opt/rocm/lib /opt/rocm/lib --ro-bind-try /opt/intel/oneapi /opt/intel/oneapi \
  --proc /proc --dev /dev --tmpfs /tmp --dir /tmp/home \
  --ro-bind "$HERE" /opt/blender-mcp --bind "$WORK" "$WORK" --chdir "$WORK" \
  --setenv PATH /usr/bin --setenv HOME /tmp/home --setenv LANG C.UTF-8 \
  --setenv BLENDER_USER_EXTENSIONS /opt/blender-mcp/ext --setenv PYTHONDONTWRITEBYTECODE 1 \
  --setenv PYTHONPATH /opt/blender-mcp/server --setenv BLENDER_PATH /usr/bin/blender --setenv BLENDER_MCP_HOST 127.0.0.1 \
  "$@"
