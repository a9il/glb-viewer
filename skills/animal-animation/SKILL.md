---
name: animal-animation
description: "Animate animals believably: gaits, footfall order, walk/trot/gallop cycles, body bounce, overlap, seamless loops. Use when creating, reviewing or fixing any creature or animal animation, walk or run cycle, whether keyed by hand or generated in code. For two-legged dinosaurs also use dinosaur-movement."
---

# Animal animation

Items marked (S) come from the source below; the rest is general practice.

## Footfalls
| Gait | Order | Airborne moment |
|---|---|---|
| Walk (S) | left hind, left fore, right hind, right fore | none |
| Trot | diagonal pairs together, half a cycle apart | short |
| Rotary gallop (S) | left hind, right hind, right fore, left fore | yes |

Elephants are an exception (S). Get reference for the actual species before starting.

## Method
1. Set four main poses: two strides, two passing (S). Pose the whole body on each, not only the legs.
2. Treat a quadruped walk as two human walks offset in time (S). Hips and chest are two bouncing balls, the head a third, each slightly later than the one before.
3. Body is lowest just after a foot lands, highest as it passes over the planted foot (walk). Two bounces per stride.
4. Add overlap down each chain, then feet and toes, tail last (S).
5. Personality comes from the motion between stride and passing (S). Change speed with both frame count and stride length. A slow, heavy walk can be about 40 frames (S).

## Rules that catch most faults
- **Sliding feet:** while planted in an in-place cycle, a foot must move back at constant speed. Ground speed = contact travel / contact time; state it so a game can match it.
- **Limping or hitching:** left and right must be the same curve half a cycle apart (S).
- **Loop pop:** last key equals first key, and speeds match too. In code, use only functions periodic over the cycle.
- **Popping knees:** keep the leg below about 98% of full extension.
- **Floaty:** too little vertical hip and chest movement, or flat tangents stalling at extremes (S).
- **Robotic:** every joint peaks on the same frame. Delay each joint down the chain.

Check numerically, not only by eye: lowest foot point per frame, loop gap per vertex, maximum leg extension.

Source: https://gamedeveloper.com/art/animating-four-legged-beasts (Cathy Feraday Miller)
