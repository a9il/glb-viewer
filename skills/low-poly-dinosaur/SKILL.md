---
name: low-poly-dinosaur
description: "Model, colour, rig and export low-poly dinosaurs in Blender as animated GLB files. Use when making or changing a low-poly dinosaur or similar creature, building one from a Python script, or fixing skinning, vertex colour or glTF animation export problems."
---

# Low-poly dinosaur

`scripts/build_dino.py` is a complete tested example (Blender 5.3): theropod, 1,236 triangles, 26 bones, Idle/Walk/Run/Roar. Copy it into the Blender workspace and edit; run it with the blender-sandbox skill. It writes next to itself.

## Shape
1. Work from a side-view reference; the silhouette matters most (S). By hand: start at the head from a cube, extrude along the body, and mirror with clipping on (S).
2. In code: loft 8-sided rings along the bone chain from tail tip to skull. Add limbs, jaw, teeth and claws as separate closed shells pushed into the body.
3. Keep about three rings around every bending joint (S), fewer elsewhere.
4. Flat shading. Colour per face with a face-corner colour attribute, one material: no textures or UVs, one draw call.

## Rig
root > hips > spine > chest > neck1 > neck2 > head > jaw; hips > tail1-6; hips > thigh > shin > foot > toes; chest > arm > hand.
- Rings on a joint: 50/50 between the two bones. Mid-bone: 100%. Never more than 4 bones per vertex; weights sum to 1.
- Teeth, eyes and claws: 100% one bone.
- Model facing -Y with feet at Z=0; that becomes +Z forward, Y up in glTF.

## Export
- One NLA track per clip, named as the clip; `export_animation_mode='NLA_TRACKS'`, `export_force_sampling=True`. IK and constraints are baked, never exported.
- Vertex colour exports only if a Color Attribute node feeds Base Color (`export_vertex_color='MATERIAL'`).
- Reset the pose before exporting.
- Fetch the evaluated depsgraph again after every `frame_set`; a reused one gives stale vertices and checks that wrongly pass.

## Before finishing
Check triangle count, influences, ground contact and loop gap (the script prints these), then look at every clip in the GLB viewer (`glb-viewer.html`) from the side, front and three-quarter.

Source (S): https://design.tutsplus.com/tutorials/modeling-uvmapping-and-texturing-a-low-poly-t-rex-in-blender-part-1--cg-12763
