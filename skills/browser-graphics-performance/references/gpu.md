# WebGL and WebGPU

## Choosing

Use WebGL 2 for broad support. Use WebGPU for compute or CPU-bound scenes with many draw calls, with a WebGL fallback. `navigator.gpu` can exist while no adapter is available, so check both:

```js
async function getGPUDevice() {
  const adapter = await navigator.gpu?.requestAdapter();
  return adapter ? adapter.requestDevice() : null; // null: use WebGL 2
}
```

Create the canvas context only after deciding: a canvas that has one context type cannot switch to another.

## WebGL speed

- Batch draws using instancing, texture atlases and static VAOs.
- Avoid stalls in the frame loop: `getError`, `getParameter`, `checkFramebufferStatus`, `finish`, CPU `readPixels`. Cache queried values.
- Compile all shaders, then link all programs, then check status. Use `KHR_parallel_shader_compile` when available. Query compile logs only if linking fails.
- Move work from fragment to vertex shaders where quality allows. Render at lower resolution and upscale if pixel-bound.
- Upload textures before drawing. Allocate with `texStorage2D`, but benchmark image/video uploads, where `texImage2D` can be faster.
- Use mipmaps for 3D textures viewed at a distance, and compressed textures (Basis Universal covers device differences).
- Prefer RGBA8 to RGB8. In WebGL, avoid `alpha: false`: it can be slow on some platforms, unlike in Canvas 2D. Output alpha 1.0 instead.
- Use `invalidateFramebuffer` for finished depth/multisample attachments, especially on mobile.
- For readback, use a `PIXEL_PACK_BUFFER`, `fenceSync` and `flush`, poll in later tasks, then `getBufferSubData`. Full code is in the MDN guide below.

## Memory

Browsers do not expose available VRAM. Keep your own estimate, offer quality levels, and delete unused textures, buffers and framebuffers explicitly. An RGBA8 texture uses width × height × 4 bytes, plus about a third with mipmaps.

## Losing the GPU

Drivers reset and memory runs out. WebGL only restores if the default action is prevented:

```js
canvas.addEventListener("webglcontextlost", (e) => {
  e.preventDefault();
  cancelAnimationFrame(frameId);
});
canvas.addEventListener("webglcontextrestored", () => {
  initResources(); // recreate everything, including extensions
  frameId = requestAnimationFrame(render);
});
```

Test it with `gl.getExtension("WEBGL_lose_context")`: call `loseContext()`, then `restoreContext()` in a later task.

WebGPU: watch `device.lost`. If `info.reason !== "destroyed"`, request a new adapter and device and rebuild resources. Limit retries and fall back if it keeps failing. Listen for `uncapturederror` too.

## WebGPU speed

- Create pipelines ahead of time with `createRenderPipelineAsync` / `createComputePipelineAsync`.
- Reuse bind groups, pipelines and buffers; use render bundles for static draws.
- Use `queue.writeBuffer` for ordinary updates. Do not await `mapAsync` within a frame you need to present.
- Call `destroy()` on large buffers and textures instead of waiting for garbage collection.
- Request only the features and limits needed.

## Safety

- Browsers validate commands and bounds, but shader out-of-bounds results are not predictable. Clamp indices yourself.
- Split long compute jobs. Watchdogs can terminate them and lose the device.
- Treat `timestamp-query` as optional and imprecise; differences can be negative. Remove profiling from production.
- Check `getExtension()` for null and query limits; do not assume 16k textures or float render targets.

Sources: https://developer.mozilla.org/en-US/docs/Web/API/WebGL_API/WebGL_best_practices, https://registry.khronos.org/webgl/specs/latest/1.0/, https://www.w3.org/TR/webgpu/
