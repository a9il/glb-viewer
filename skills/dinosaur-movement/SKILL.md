---
name: dinosaur-movement
description: "Animate dinosaur movement, especially two-legged theropods such as T. rex and raptors: walk, run, idle, roar, tail and head balance. Use for any dinosaur animation, rigging for movement, or when a dinosaur walk looks stiff, floaty, or human."
---

# Dinosaur movement

Use with animal-animation (gait basics). (S) = from the study below; numbers in the table are tuned artistic values that worked in the example script in the low-poly-dinosaur skill, not measurements of real animals.

## Balance
- The body is a seesaw over the hips: spine near level, tail out behind, never dragging.
- The tail swings left while the left leg pushes back, right for the right (S). Simulating Coelophysis without a tail raised muscle effort by 18%, and swinging it the wrong way also cost more (S).
- Delay each tail bone behind the previous one, and grow the swing toward the tip.
- Hips yaw with the stride; chest and neck cancel it, so the head stays level and aimed. A small late head bob is enough.

## Legs
Theropods walk on their toes. The backward "knee" is the ankle: thigh forward, shin back, foot forward. Feet land close to the midline.
Contact with toes slightly raised, flat stance, heel lifts first, toes leave last, toes curl in the swing. Limit curl by foot height or the claws cut through the ground.

| 2.6 m hip height | Walk | Run |
|---|---|---|
| Cycle | 1.4 s | 0.67 s |
| Each foot on ground | 62% | 40% (both feet leave the ground) |
| Hip bounce | 4.5 cm | 7.5 cm |
| Forward lean | 1 degree | 6 degrees |
| Tail swing | 0.20 rad | 0.16 rad |
| Lag per tail bone | 4.5% of cycle | 4.5% |

Heavier animal: slower cycle, less bounce, longer contact. Small raptor: the reverse, with quicker head movement.

## Other clips
- **Idle:** two breaths per loop, slow weight shift, head turns that lead the neck. Feet stay planted.
- **Roar:** pull back and down first (about 20%), thrust forward with jaw open, small fast head shake, slow settle. Tail drops as the head rises. Start and end on the idle stance so clips blend.

Four-legged dinosaurs: use the walk order in animal-animation, with little bounce for heavy sauropods.

Source: https://www.aaas.org/news/some-bipedal-dinosaurs-may-have-wagged-their-tails (Bishop et al. 2021, Science Advances, abi7348)
