---
name: browser-graphics-performance
description: Diagnose and optimize browser rendering safely across Firefox (Gecko), Chromium and Safari/WebKit, covering CSS animation, layout and paint, Canvas 2D, OffscreenCanvas, WebGL and WebGPU, plus GPU context loss, cross-origin textures and fingerprinting. Use whenever a page, animation, scroll, canvas, game, chart, shader or 3D scene is slow, janky, drains battery, uses too much GPU memory or behaves differently between browsers, and when writing new canvas/WebGL/WebGPU code.
---

# Safe browser graphics performance

Measure, change one thing, measure again. Engines and GPUs differ, so an improvement in one browser is only a hypothesis for the others.

## Workflow

1. Reproduce and record a baseline: browser, version, OS, GPU, device pixel ratio, frame times. At 60 Hz the whole frame has about 16.7 ms; at 120 Hz about 8.3 ms.
2. Find the bottleneck with the browser's profiler (`references/browsers.md`):
   - Long JavaScript: split work or move it to a worker.
   - Layout/style: fix layout thrashing, reduce affected DOM.
   - Paint: shrink painted areas, use compositor properties.
   - GPU: lower the resolution. If that helps a lot, fragment/pixel work is the limit; if not, look at draw calls, uploads and CPU work.
3. Apply the smallest relevant fix.
4. Re-measure in Firefox, Chromium and WebKit. Report before/after numbers, and state which browsers were not tested. Do not claim a speedup without measuring.

## DOM and CSS

- Animate `transform` and `opacity`. Animating `width`, `height`, `top` or `left` triggers layout.
- Read layout first, then write. Alternating them in a loop forces repeated layout:

```js
const width = box.offsetWidth;                         // read once
for (const p of paragraphs) p.style.width = `${width}px`; // then write
```

- Add `will-change` only to elements about to animate and remove it afterwards. Each layer costs GPU memory; `* { will-change: transform }` makes things worse.
- Long pages: `content-visibility: auto` with `contain-intrinsic-size: auto 500px` skips offscreen work without scrollbar jumps.
- Prefer CSS animations to script-driven ones, and native scrolling to JavaScript scrolling.
- Respect `prefers-reduced-motion`.

## Render only when needed

Drive drawing with `requestAnimationFrame`, base motion on elapsed time rather than frame count, and stop when nothing changes. Use `IntersectionObserver` for offscreen canvases and `visibilitychange` for timers and network work. Idle pages should use almost no CPU or GPU.

## Canvas 2D

- Pre-render repeated shapes to an offscreen canvas or `ImageBitmap`; call `bitmap.close()` when finished.
- Batch paths, minimize state changes, redraw only changed regions.
- Avoid `shadowBlur`, repeated text drawing and per-frame image scaling. Round `drawImage` coordinates.
- Use `getContext("2d", { alpha: false })` for opaque canvases.
- Put static and moving content on separate canvases.
- Cap the backing size, for example `Math.min(devicePixelRatio, 2)`. Doubling the ratio quadruples the pixels.
- Move heavy drawing to a worker with `canvas.transferControlToOffscreen()`.

For WebGL or WebGPU, read `references/gpu.md` before writing code.

## Security and stability

- Load cross-origin images with CORS (`img.crossOrigin = "anonymous"` before `src`, and a matching server header). Without it, 2D canvases become tainted and cannot be read back, and WebGL rejects the texture. Do not route around this with an open image proxy.
- Limit untrusted dimensions, vertex counts and file sizes before allocating. A small image file can decode to gigabytes.
- Do not run shader source from users without isolation and limits. Heavy shaders can freeze the whole desktop, not just the tab.
- Do not collect GPU names, limits or canvas hashes for tracking. Use capabilities locally to choose quality.
- Never make users disable browser protections: no `--disable-web-security`, `--ignore-gpu-blocklist`, `--enable-unsafe-webgpu` or Firefox `gfx.*` overrides as a product requirement. Such flags are for local diagnosis in a separate profile only.
- Enable cross-origin isolation only when needed, such as for `SharedArrayBuffer`. It does not isolate GPU timers.

## Sources

- https://web.dev/articles/stick-to-compositor-only-properties-and-manage-layer-count
- https://web.dev/articles/avoid-large-complex-layouts-and-layout-thrashing
- https://developer.mozilla.org/en-US/docs/Web/API/Canvas_API/Tutorial/Optimizing_canvas
- https://developer.mozilla.org/en-US/docs/Web/CSS/Reference/Properties/content-visibility
- https://webkit.org/blog/8970/how-web-content-can-affect-power-usage/
