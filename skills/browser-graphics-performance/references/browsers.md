# Per-browser diagnosis and support

## Firefox (Gecko)

- Use the Firefox Profiler from https://profiler.firefox.com. Choose the "Web Developer" preset for sites, or the graphics preset for GPU problems. The toolbar popup has less overhead than the DevTools panel.
- `about:support` shows whether graphics are hardware accelerated. Check this first on Linux.
- Profiles can contain URLs and other private data. Review before uploading or sharing.
- `webgl.perf.max-warnings = -1` in `about:config` shows WebGL performance warnings. Local diagnosis only.

## Chromium

- DevTools Performance panel for frames, layout and paint; Rendering tab for paint flashing and layer borders; Layers panel for layer count and memory.
- `chrome://gpu` shows acceleration status and driver workarounds.

## Safari / WebKit

- Web Inspector Timelines: "Layout & Rendering", "JavaScript & Events" and CPU. A background page should record no activity.
- Enable paint flashing and compositing borders to see repaints and layers.
- WebKit defaults to the integrated GPU on dual-GPU Macs. Request `powerPreference: "high-performance"` only when justified.
- WebKitGTK (GNOME Web) runs on Linux but uses a different graphics stack from Safari. It does not replace testing on macOS and iOS.

## Support (checked 2026-12-25)

| Feature | Chromium | Firefox | Safari |
|---|---|---|---|
| OffscreenCanvas | 69 | 105 | 16.4 |
| `content-visibility` | 85 | 125 | 18 |
| WebGPU | 113 Windows/macOS/ChromeOS; 121 Android (some GPUs) | 141 Windows; 145-147 macOS on Apple silicon | 26 |
| WebGPU on Linux | 144 Intel Gen12+; 147 NVIDIA on Wayland; others behind a flag | Nightly only | Not applicable |

WebGPU support changes quickly: recheck https://github.com/gpuweb/gpuweb/wiki/Implementation-Status. Always feature-detect; do not sniff user agents.
