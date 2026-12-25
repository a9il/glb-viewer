---
name: blender-sandbox
description: "Run Blender safely on Linux through the sandboxed official Blender MCP server or a sandboxed command line. Use whenever a task needs Blender: running bpy scripts, inspecting .blend files, modelling, rendering, converting or exporting models, or using, updating or troubleshooting the blender MCP server."
---

# Blender in a sandbox

Blender Python can do anything the user can, and .blend files can carry scripts. Always go through the sandbox; never run generated scripts or downloaded .blend files with plain `blender`.

- **MCP server `blender`:** official Blender Lab server v1.0.3 with its own headless Blender, started per session. `execute_blender_code` must assign a dict to `result`. The scene is lost when the session ends, so save to the workspace.
- **Script:** `~/.local/share/blender-mcp/sandbox.sh blender -b --factory-startup --python-exit-code 1 --python ~/Documents/blender/SCRIPT.py`

## Setup
If `~/.local/share/blender-mcp` does not exist, ask the user, then run `scripts/install.sh` from this skill and register it with the command it prints. It needs Linux x86-64, Python 3.14, Blender 5.1+ and bubblewrap.

## Limits (deliberate)
- Only `~/Documents/blender` is visible and writable. Copy inputs in. To use another folder, set `BLENDER_WORKSPACE`; never set it to the home folder.
- No network, so asset downloads fail. No GPU: use Cycles on CPU with low samples, or check exports in the GLB viewer.
- No window: screenshot and `jump_to_*` tools do not work, and it cannot see a Blender the user has open.

If something is blocked, tell the user. Do not loosen `sandbox.sh`, add network access, or enable the add-on in the user's normal Blender without being asked: its port has no password.

## Update
Clone the new tag from https://projects.blender.org/lab/blender_mcp, read the diff in `addon/` and `mcp/blmcp/`, replace `ext/user_default/mcp` and `server/blmcp`. Python packages are pinned by hash in `requirements.lock`. After a system Python upgrade (3.14 to 3.15), rebuild `venv` and the lock.
