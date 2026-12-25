# GLB Viewer: free offline GLB and glTF viewer with animation

[![Build](https://github.com/a9il/glb-viewer/actions/workflows/build.yml/badge.svg)](https://github.com/a9il/glb-viewer/actions/workflows/build.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

**View GLB files and play glTF animations in your browser.** The whole viewer is one HTML file. There is nothing to install, it works offline, and your 3D models never leave your computer.

![GLB viewer playing an animated low-poly T. rex, with animation timeline and model details](docs/animated-glb-dinosaur.png)

**[Open the live viewer](https://a9il.github.io/glb-viewer/)** and drop in a model, or try the [sample dinosaur](https://a9il.github.io/glb-viewer/samples/dinosaur.glb).

## Quick start

To use it offline:

1. [Download the project](https://github.com/a9il/glb-viewer/archive/refs/heads/main.zip) and unzip it.
2. Open `glb-viewer.html` in your browser.
3. Drop a `.glb` file on the page. Try [`samples/dinosaur.glb`](samples/dinosaur.glb).

## Features

- **Animation player:** timeline, frame stepping, playback speed, looping, and smooth blending between clips
- **All core glTF animation:** skeletal (bones), object movement, and morph targets
- **Compressed models:** Draco, Meshopt and KTX2 / Basis Universal, with decoders built in
- **Model details:** size, triangles, parts, draw calls, estimated memory, clips and bones
- **Inspection:** wireframe, grid, standard views, light or dark background, double-click to orbit a point
- **Fast on large files:** merges and instances static parts, and stops drawing when nothing moves
- **Private by design:** a strict Content Security Policy blocks network access

![Scrubbing the roar animation of a low-poly dinosaur in the GLB animation viewer](docs/glb-animation-timeline.png)

## Keyboard shortcuts

| Key | Action | Key | Action |
|---|---|---|---|
| `O` | Open file | `Space` | Play or pause |
| `F` | Fit model | `,` `.` | Previous or next frame |
| `1` `2` `3` | Front, right, top | `[` `]` | Previous or next clip |
| `W` | Wireframe | `L` | Loop |
| `G` | Grid | `B` | Background |

## Supported files

| Format | Support |
|---|---|
| `.glb` (glTF 2.0) | Yes |
| `.gltf` with everything embedded | Yes |
| `.gltf` with separate `.bin` or image files | No. Export as a single GLB |
| glTF 1.0, FBX, OBJ, STL | No |
| Material, light or camera animation (`KHR_animation_pointer`) | Not played; the viewer tells you |

It needs WebGL 2. The animation player has been tested in Firefox 162 on Linux. Chromium and Safari have not been tested yet; [reports are welcome](https://github.com/a9il/glb-viewer/issues).

## Sample: animated low-poly dinosaur

[`samples/`](samples) has a rigged T. rex with 1,236 triangles, 26 bones and four looping clips: Idle, Walk, Run and Roar.

- `dinosaur.glb`: ready for the viewer or a game engine
- `dinosaur.blend`: Blender source
- `build_dino.py`: Python script that builds the mesh, rig and animation

```sh
blender -b --factory-startup --python samples/build_dino.py
```

The clips play in place. For feet that do not slide, move the walk at about 1.75 m/s and the run at about 6.2 m/s.

## Build from source

You need Python 3.12 or newer on Linux x64. No Node.js.

```sh
python3 src/build.py glb-viewer.html
```

The script downloads pinned versions of three.js and esbuild and checks their hashes. Edit the files in `src/`, not `glb-viewer.html`.

## Claude Code skills

[`skills/`](skills) has the [Claude Code](https://claude.com/claude-code) skills used to make this project. Each one lists the sources it draws on.

| Skill | Used for |
|---|---|
| [browser-graphics-performance](skills/browser-graphics-performance/SKILL.md) | Fast WebGL rendering |
| [secure-javascript](skills/secure-javascript/SKILL.md) | Content Security Policy and safe file handling |
| [animal-animation](skills/animal-animation/SKILL.md) | Gaits, timing and seamless loops |
| [dinosaur-movement](skills/dinosaur-movement/SKILL.md) | Theropod balance, tail and leg motion |
| [low-poly-dinosaur](skills/low-poly-dinosaur/SKILL.md) | Modelling, rigging and GLB export |
| [blender-sandbox](skills/blender-sandbox/SKILL.md) | Running Blender and its MCP server without network or home-folder access |

To install them, copy the folders you want. This replaces any files of the same name:

```sh
mkdir -p ~/.claude/skills
cp -r skills/* ~/.claude/skills/
```

## FAQ

**How do I open a GLB file without installing software?** Download this project, open `glb-viewer.html`, and drop the file on the page.

**Are my models uploaded?** No. Files are read inside the page, and its security policy blocks connections to other sites.

**Why does my animation not play?** Check that the clip was exported. In Blender, enable Animation in the glTF export settings and export as `.glb`.

## License

[MIT](LICENSE), including the sample model and skills. Embedded libraries keep their own licences: see [third-party notices](THIRD_PARTY_NOTICES.md).
