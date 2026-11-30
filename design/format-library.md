# Format library — index of the 102 atlas formats

Purpose: concept-engine fuel. Pick candidates here, then read the full entry in [format-library.json](format-library.json) before writing a prompt.

Source: the user's *Satisfying 3D Animation Reference Atlas — Blender Viral Lab* (30 Nov 2026), sections 3–18, parsed verbatim. `*` marks a value the atlas entry did not state: it is the family default from atlas §20 (named rigs, sound map, loop techniques). Tier = RTX 3060 cost tier (see [compute-cost-planning.md](compute-cost-planning.md)); only measured numbers are facts. Refs = `atlas_id`s in `atlas-evidence.jsonl` that show the mechanic (mechanics, palettes and pacing only: never copy the scene, characters, logos or music).

## How to use it

1. Filter by the chosen category key (1–8, unchanged) and by tier: in low-cost mode prefer **T1**.
2. Take 4–6 formats, load their JSON entries (`python -c "import json;d=json.load(open('references/format-library.json'));print([f for f in d['formats'] if f['format_id']=='5.6'])"`).
3. Build candidates as material + verb + visible progress + earned twist, using each entry's beat map, twists and pitfalls, then score them with [concept-engine.md](concept-engine.md).
4. Pitfalls in an entry become AVOID lines; the loop field becomes the LOOP plan; the light becomes the LIGHT line (spec in [satisfaction-lighting.md](satisfaction-lighting.md)).

## 1. Soft-body & squish

| ID | Format | Key | Tier | Light | Loop | Refs |
|---|---|---|---|---|---|---|
| 1.1 | Jelly cube poke | traditional | T2 | single spotlight | reverse-state* | 41, 44 |
| 1.2 | Soft cube through a grate | traditional | T2 | blind-slat sun | conveyor / modulo | 15, 26, 59 |
| 1.3 | Softness ladder (comparison) | traditional | T2 | window + bounce card | rotation symmetry | 3, 12, 41, 44, 97 |
| 1.4 | Stress-ball / squishy squeeze | traditional | T2 | single spotlight* | reverse-state | 32 |
| 1.5 | Soft drop onto obstacles | traditional | T2 | single spotlight | conveyor / modulo | 3, 25, 31, 38, 39 |
| 1.6 | Jelly stack wobble | traditional / hypnotic | T1 | window + bounce card | cyclic math | — |
| 1.7 | Suction cup & sticky peel | traditional | T1–T2 | single spotlight* | reverse-state* | — |

## 2. Clay, dough, sand & plastic deformation

| ID | Format | Key | Tier | Light | Loop | Refs |
|---|---|---|---|---|---|---|
| 2.1 | Clay emboss stamp | traditional | T1–T2 | single spotlight | reverse-state | — |
| 2.2 | Kinetic sand cutting | traditional | T2 | leaf dapple | hand-off* | — |
| 2.3 | Extrusion press | traditional | T1 | single spotlight | hand-off | — |
| 2.4 | Dough roll & lattice | traditional / assembly | T1 | window + bounce card | hand-off | — |
| 2.5 | Pottery throwing (jigger & jolley) | traditional | T1 | blind-slat sun | hand-off | — |
| 2.6 | Pin-art press | traditional / hypnotic | T1 | single spotlight | hand-off | 78 |

## 3. Slicing, cutting & cross-section reveals

| ID | Format | Key | Tier | Light | Loop | Refs |
|---|---|---|---|---|---|---|
| 3.1 | Layered strata slice | traditional | T1–T2 | blind-slat sun | reverse-state | 30, 50 |
| 3.2 | Soap & wax carving | traditional | T1 | blind-slat sun* | reverse-state* | — |
| 3.3 | Not-what-it-seems slice | traditional / experimental | T1–T2 | rim + backlight | reverse-state | 6, 9 |
| 3.4 | Wire cutter through block | traditional / hypnotic | T1–T2 | blind-slat sun* | reverse-state | — |
| 3.5 | Scanner / laser slice | hypnotic / experimental | T1 | blind-slat sun* | reverse-state | — |
| 3.6 | Onion-skin peel | traditional / experimental | T1–T2 | single spotlight | reverse-state | — |

## 4. Hydraulic press, crushing & compression

| ID | Format | Key | Tier | Light | Loop | Refs |
|---|---|---|---|---|---|---|
| 4.1 | Press vs soft object | traditional | T2 | single spotlight | reverse-state | — |
| 4.2 | Press vs layered object | traditional | T1–T2 | softbox + shaped strip* | reverse-state* | — |
| 4.3 | Press vs brittle object | traditional | T2 | rim + backlight | hand-off | — |
| 4.4 | Roller crush | traditional | T1 | blind-slat sun | conveyor / modulo | — |
| 4.5 | Vise squeeze | traditional | T1–T2 | window + bounce card | reverse-state | — |
| 4.6 | Press into a mould | traditional / assembly | T1 | softbox + shaped strip* | reverse-state* | — |

## 5. Precision fit, perfect loops & tolerance

| ID | Format | Key | Tier | Light | Loop | Refs |
|---|---|---|---|---|---|---|
| 5.1 | Shape through the hole | precision / hypnotic | T1 | single spotlight | conveyor / modulo | 42, 46, 49, 55 |
| 5.2 | Impossible fit | precision / experimental | T1 | single spotlight* | conveyor / modulo* | 5, 42, 46, 48 |
| 5.3 | Gear mesh & mechanism | hypnotic / precision | T1 | softbox + shaped strip | hand-off | 81 |
| 5.4 | Sliding tolerance (gauge block / piston) | precision | T1 | single spotlight* | conveyor / modulo* | — |
| 5.5 | Infinite conveyor fit | hypnotic / precision | T1 | single spotlight* | conveyor / modulo | 28, 67, 68, 76, 77, 82 |
| 5.6 | Ring stack & nesting | hypnotic | T1 | single spotlight* | conveyor / modulo* | — |
| 5.7 | Screw thread & bolt | precision / hypnotic | T1 | single spotlight* | conveyor / modulo* | — |

## 6. Rigid-body packing, marble runs, dominoes &

| ID | Format | Key | Tier | Light | Loop | Refs |
|---|---|---|---|---|---|---|
| 6.1 | Marble run | traditional / hypnotic | T1 | leaf dapple | reverse-state | 24, 35, 57 |
| 6.2 | Ball fill to pattern (mosaic reveal) | traditional / assembly | T2 | single spotlight | conveyor / modulo* | 2, 34, 56, 58, 84, 95 |
| 6.3 | Domino cascade | traditional / hypnotic | T1–T2 | leaf dapple* | reverse-state | — |
| 6.4 | Chain reaction (Rube Goldberg) | traditional / assembly | T1–T2 | leaf dapple* | conveyor / modulo* | 92 |
| 6.5 | Tetris-style packing | precision / assembly | T1 | leaf dapple* | conveyor / modulo* | 2, 21, 33 |
| 6.6 | Coin & token stacking | traditional | T1 | leaf dapple* | conveyor / modulo* | 8 |

## 7. Particles, grains & strands

| ID | Format | Key | Tier | Light | Loop | Refs |
|---|---|---|---|---|---|---|
| 7.1 | Hourglass & sand flow | traditional / hypnotic | T1–T2 | single spotlight | rotation symmetry* | 100 |
| 7.2 | Colour grain pour (sand art) | hypnotic / adaptation | T1 | leaf dapple* | rotation symmetry* | 91 |
| 7.3 | Bead curtain & chain fountain | hypnotic / experimental | T1 | leaf dapple* | rotation symmetry* | — |
| 7.4 | Strand comb & hair grooming | traditional | T2 | rim + backlight | rotation symmetry* | 18, 36, 45 |
| 7.5 | Ball pit fill & drain | traditional | T2 | leaf dapple* | rotation symmetry* | 27, 40, 52, 69, 70 |
| 7.6 | Magnetic filings & ferrofluid | hypnotic / experimental | T1 | softbox + shaped strip | rotation symmetry* | 52 |

## 8. Fluids & viscosity

| ID | Format | Key | Tier | Light | Loop | Refs |
|---|---|---|---|---|---|---|
| 8.1 | Honey drizzle & liquid rope coiling | traditional | T1 | blind-slat sun | cyclic math | 11, 23, 64, 85 |
| 8.2 | Viscosity comparison race | traditional / hybrid | T2–T3 | window + bounce card | cache crossfade* | 11, 13, 23, 99 |
| 8.3 | Paint pour & swirl (fluid art) | traditional / adaptation, hypnotic | T1–T2 | rim + backlight* | cache crossfade* | — |
| 8.4 | Liquid metal | traditional / hypnotic | T1 | rim + backlight* | cache crossfade* | — |
| 8.5 | Chocolate / glaze coating | traditional | T1 | rim + backlight* | cache crossfade* | 85 |
| 8.6 | Colour drop in water | hypnotic | T3 | rim + backlight* | cache crossfade* | — |
| 8.7 | Pour into shape | precision / traditional | T1 | rim + backlight* | cache crossfade* | 7 |

## 9. Music & synchronisation

| ID | Format | Key | Tier | Light | Loop | Refs |
|---|---|---|---|---|---|---|
| 9.1 | Ball hits key melody | hypnotic | T1 | single spotlight | reverse-state | 43, 53, 54, 79, 87 |
| 9.2 | Marimba / music machine | hypnotic / traditional | T1 | single spotlight* | cyclic math* | 65, 80, 92 |
| 9.3 | Polyrhythm pendulums / orbits | hypnotic | T1 | single spotlight* | cyclic math* | 16, 29 |
| 9.4 | Drum machine marbles | hypnotic | T1 | single spotlight* | cyclic math* | 54 |
| 9.5 | Xylophone staircase | hypnotic | T1 | single spotlight* | cyclic math* | 72, 80 |
| 9.6 | Bell tree & chimes cascade | hypnotic | T1–T2 | rim + backlight | cyclic math* | — |

## 10. Hypnotic & mathematical

| ID | Format | Key | Tier | Light | Loop | Refs |
|---|---|---|---|---|---|---|
| 10.1 | Pendulum wave | hypnotic | T1 | gallery spot* | cyclic math | — |
| 10.2 | Kinetic sculpture | hypnotic | T1 | gallery spot | cyclic math* | 16 |
| 10.3 | Spiral & Fibonacci growth | hypnotic | T1 | gallery spot* | cyclic math* | 17, 63 |
| 10.4 | Harmonograph / Lissajous drawing | hypnotic / adaptation | T1 | gallery spot* | cyclic math* | 75 |
| 10.5 | Impossible geometry | hypnotic / experimental | T1 | gallery spot* | cyclic math* | — |
| 10.6 | Ring wave & ripple fields | hypnotic | T1 | gallery spot* | cyclic math* | 67, 78 |
| 10.7 | Zoetrope (3D animation turntable) | hypnotic / experimental | T1 | gallery spot* | cyclic math* | — |

## 11. Morphs, unfolding & transformations

| ID | Format | Key | Tier | Light | Loop | Refs |
|---|---|---|---|---|---|---|
| 11.1 | Shape morph loop | hypnotic / experimental | T1 | window + bounce card* | reverse-state* | 1, 19, 22, 88, 89, 93 |
| 11.2 | Origami fold & unfold | hypnotic / assembly | T1 | window + bounce card | reverse-state* | — |
| 11.3 | Voxel build & dissolve | assembly / hypnotic | T1 | window + bounce card* | reverse-state* | 71 |
| 11.4 | Transforming object | assembly / experimental | T1 | window + bounce card* | reverse-state* | — |
| 11.5 | Puzzle box opening | precision / assembly | T1 | single spotlight | reverse-state* | — |
| 11.6 | Material metamorphosis | experimental | T2 | window + bounce card* | reverse-state* | 1 |

## 12. Cloth, inflatables & membranes

| ID | Format | Key | Tier | Light | Loop | Refs |
|---|---|---|---|---|---|---|
| 12.1 | Vacuum seal | traditional | T2 | window + bounce card* | reverse-state* | — |
| 12.2 | Balloon inflate & pop | traditional | T2 | window + bounce card* | reverse-state* | — |
| 12.3 | Cloth drape reveal | traditional | T2 | window + bounce card* | reverse-state* | 4, 10, 37, 94 |
| 12.4 | Cloth through a ring | traditional / precision | T2 | window + bounce card* | reverse-state* | — |
| 12.5 | Bubble wrap & membrane press | traditional | T1 | window + bounce card* | reverse-state* | — |
| 12.6 | Knit & weave | assembly / traditional | T1–T2 | window + bounce card* | reverse-state* | — |

## 13. Ball simulations, races & 2D-physics shorts in 3D

| ID | Format | Key | Tier | Light | Loop | Refs |
|---|---|---|---|---|---|---|
| 13.1 | Escape the rings | adaptation / hybrid | T1 | blind-slat sun | reverse-state | 17, 60, 61, 86 |
| 13.2 | The growing ball | adaptation | T1 | single spotlight* | reverse-state* | 34, 51 |
| 13.3 | Marble race with eliminations | hybrid | T1–T2 | single spotlight* | reverse-state | — |
| 13.4 | Which colour wins (territory battle) | adaptation / hybrid | T1 | single spotlight* | reverse-state* | — |
| 13.5 | Bounce count / every ball hits the dot | adaptation / hypnotic | T1* | single spotlight* | reverse-state* | 51, 73, 83, 90 |
| 13.6 | Spiral & maze escape | adaptation / precision | T1 | single spotlight* | reverse-state* | 62, 74 |

## 14. Destruction & fracture

| ID | Format | Key | Tier | Light | Loop | Refs |
|---|---|---|---|---|---|---|
| 14.1 | Glass & crystal shatter | traditional | T2 | rim + backlight | reverse-state* | 20 |
| 14.2 | Cell-fracture wall / tower | traditional | T2 | rim + backlight* | reverse-state* | 14, 47 |
| 14.3 | Shredder & grinder | traditional | T1–T2 | rim + backlight* | reverse-state* | — |
| 14.4 | Wrecking ball / pendulum impact | traditional | T2 | rim + backlight* | reverse-state | 8 |
| 14.5 | Brittle sugar / caramel crack | traditional | T1 | rim + backlight* | reverse-state* | — |
| 14.6 | Crumble to dust | traditional / experimental | T2 | rim + backlight* | reverse-state* | 50 |

## 15. Machine ASMR & craft processes

| ID | Format | Key | Tier | Light | Loop | Refs |
|---|---|---|---|---|---|---|
| 15.1 | CNC milling | traditional | T1 | softbox + shaped strip* | conveyor / modulo* | — |
| 15.2 | Laser engraving | traditional / hypnotic | T1–T2 | softbox + shaped strip* | conveyor / modulo* | — |
| 15.3 | 3D-print layers | assembly / traditional | T1 | softbox + shaped strip* | conveyor / modulo* | — |
| 15.4 | Glass blowing | traditional | T1–T2 | single spotlight | conveyor / modulo* | — |
| 15.5 | Forging | traditional | T1 | softbox + shaped strip* | conveyor / modulo* | — |
| 15.6 | Candle dipping & wax layering | traditional | T1 | softbox + shaped strip* | conveyor / modulo* | — |
| 15.7 | Wrapping / labelling machine | assembly | T1 | softbox + shaped strip* | conveyor / modulo* | — |
| 15.8 | Knitting / weaving loom machine | assembly / hypnotic | T1–T2 | softbox + shaped strip* | conveyor / modulo* | — |

## 16. Interactive challenges & assembly

| ID | Format | Key | Tier | Light | Loop | Refs |
|---|---|---|---|---|---|---|
| 16.1 | Stop at the time | precision | T1 | gallery spot* | cyclic math* | — |
| 16.2 | Pause to align | precision | T1 | gallery spot* | cyclic math* | 61 |
| 16.3 | Count the items | hybrid | T1–T2 | gallery spot* | cyclic math* | 21, 27 |
| 16.4 | Odd one out | hybrid / hypnotic | T1* | gallery spot* | cyclic math* | — |
| 16.5 | Build the object (timed assembly) | assembly | T1 | gallery spot* | cyclic math* | — |
| 16.6 | Predict the winner | hybrid | T1* | gallery spot* | cyclic math* | 12, 90 |
