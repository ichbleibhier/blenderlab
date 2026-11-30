# Photorealism gate — be harsh (mandatory before calling anything "photoreal")

Purpose: the pass/fail review every look-dev frame must survive before anyone sees it: realism, plus hero/background contrast and phone-size readability. Default verdict FAIL.

The user's standing complaint: renders were praised as photoreal too easily. From now on, review every look-dev pass like a **critical product photographer comparing against a real photo**. Default verdict is FAIL until every item passes. Never use the words "photoreal", "looks great" or "done" for a pass that has an open failure. Say plainly what fails.

## Pre-show rule (never skip)
**Do not show the user any image, preview or package until its half-res hero frame has passed this gate.** If a pass fails, fix it first. The user must never be the one to discover that something looks bad.

## How to review (every pass)
1. Render at least one **half-resolution (540×960), ≥48 spp** frame of the hero moment. Don't judge realism from quarter-res thumbnails, which hide every flaw.
2. Ask: *"If this frame were posted next to a real macro photo of the same object, which one would people call CGI, and why?"* List every reason.
3. Score each check below as **PASS / FAIL**. Report FAILs first, in one line each, with the concrete fix. Only then mention what works.
4. Fix, re-render the same frame, and repeat. Stop only when every check passes, or when the remaining failure is explicitly accepted by the user.

## Checks (common CG tells seen in this project)
| # | Check | Failure seen | Fix |
|---|---|---|---|
| 1 | Material identity | wet clay read as glossy chocolate/plastic | real reference values: wet clay = satin (rough 0.3–0.6) with *patchy* gloss streaks, low coat; desaturate |
| 2 | Texture attachment | object-space noise **swam and stretched** on a deforming/spinning mesh | UVs or stored rest coordinates on every deforming mesh; scanned textures on UVs |
| 3 | Texture realism | flat colour, procedural-only surfaces, "no texture" on hero props | scanned CC0 PBR (Poly Haven) on hero surfaces; machined/lathe rings, scratches, smears with real relief |
| 4 | Surface direction | random blotches where real process leaves directional marks | match the process: throwing = horizontal rings; planing = along-stroke; brushing = anisotropic tangent |
| 5 | Decals vs matter | slip smear looked like a flat pasted blob | give deposits relief (bump/geometry), wet edges, darker wet tone, varied coverage |
| 6 | Highlights | repeated parallel highlight bands, clipped speculars | fewer/larger soft sources, HDRI for natural reflections, no strong strip lights on curved hero |
| 7 | Scale cues | edges too sharp, bevels missing, parts floating | 0.3–1 mm bevels, contact shadows, seated joints, nothing floating |
| 8 | Exposure & tone | overexposed pale materials, crushed black bands | expose for the hero material; avoid empty black/white regions in frame |
| 9 | Composition | hero tiny, tools occluding the payoff | hero fills 70–85% width; the satisfying event must never be hidden by a tool |
| 10 | Motion physics | pins launching ballistically, unmotivated motion | physical constraints (friction, no ballistic push), believable timing |
| 11 | Readability at phone size | 1.6 mm stripes invisible; thin wire invisible | features ≥6–8 px at 1080 wide; thicken layers/wires; contrast |
| 13 | Imperfections | pristine, perfectly clean CG surfaces | satlib `add_imperfections` on every material (smudges, dust specks, micro-scratch roughness, micro-bump) + geometric irregularity (wavy hand-cut sides, soft uneven edges, wobble) |
| 14 | Projection stretching | image textures streaked on side faces (flat Z projection) | BOX projection for object-space image textures; UVs on deforming meshes; never scale objects that carry textures |
| 16 | Background / set | beige wall, plank floor, black void = cheap | premium HDRI bokeh + polished stone/wood surface; tasteful, warm |
| 17 | Moire / aliasing | fine ring textures shimmer | avoid fine periodic textures; use noise-based variation |
| 15 | Intriguing objects | generic frames/boxes/floating tools ("weird, not satisfying") | every tool and prop is a crafted object worth looking at: mirror steel, polished brass, oak/walnut, visible mechanisms that cause the motion (flywheel + connecting rod, rails, thumbwheels) |
| 12 | Denoise/noise | grain, blotchy denoise | adequate samples + denoiser; check crops |
| 18 | Hero/background contrast (measured) | brass hero melting into a brass-toned room; chrome on peach | `concept_lab.py contrast --image hero.png --hero x,y,w,h --bg x,y,w,h` on the half-res hero frame must PASS the contrast rule (visual-appeal-rules.md §5): luminance ≥ 3:1, or hue ≥ 100° apart with chroma ≥ 0.06 and ≥ 1.25:1 plus a visible rim. Fix the background first |
| 19 | Phone-size readability | payoff unreadable when the frame is 360 px wide; label, wire or layer lines vanish | downscale the hero frame to 360×640 and look: the payoff, the action and the brand (if chosen) must read; every key feature ≥ 8 px at 1080 wide (`concept_lab.py phone`); nothing important in the bottom 20 % or right 15 % |
| 20 | Brand craftsmanship | glowing/neon/emissive "satisfy.exe", floating text, sticker/decal/overlay look, default font, big plaque | the mark is cut, stamped, cast or inlaid into a real part (satlib `engrave_brand`), refined font with tracking, depth visible in the cut-edge highlight, < 3 % of frame, readable at full res in the payoff hold; any glow or floating text is an automatic FAIL |

Checks 18–20 are part of the gate: a frame that looks real but fails contrast, phone readability or brand craftsmanship is still **FAIL**.

## Reporting template (to the user)
"**Realism verdict: FAIL** — (1) clay reads as plastic: too glossy/saturated; (2) …. Fixing: …." then later "**PASS** at half-res on frame N (remaining known compromise: …)". Keep it short and honest. The user explicitly wants harsh standards.
