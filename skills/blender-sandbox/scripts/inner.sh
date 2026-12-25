#!/bin/bash
# --online-mode only satisfies the add-on's own check: this sandbox has no network at all.
# Runs INSIDE the sandbox: headless Blender plus the MCP server, talking over the sandbox's private loopback.
blender --background --factory-startup --online-mode --disable-autoexec \
  --addons bl_ext.user_default.mcp --command blender_mcp --host 127.0.0.1 --port 9876 >/tmp/blender.log 2>&1 </dev/null &
for _ in $(seq 100); do (exec 3<>/dev/tcp/127.0.0.1/9876) 2>/dev/null && break; sleep 0.1; done
exec /opt/blender-mcp/venv/bin/python -m blmcp
