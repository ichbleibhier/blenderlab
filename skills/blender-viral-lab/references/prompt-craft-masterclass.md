# Prompt craft masterclass — how to write beautiful prompts that render well

Purpose: craft rules for ideas and specifications (idea selection, numbers, materials, light, choreography, sound) and the 12-point pre-delivery check.

Read with production-prompt-forge.md (format) and satisfaction-lighting.md (gates). This file is about *quality of ideas and specification*: how to invent a concept worth rendering, and how to describe it so an executing agent produces something gorgeous on the first or second try. Everything here is craft guidance, not audience evidence.

## 0 — Idea selection rule: beautiful AND doable beats ambitious (user rule, 2026-11-30)

Score every candidate **satisfaction × photoreal-achievability × ease** (1–5 each) and pick the highest product. A simpler idea that renders flawlessly beats a clever one that looks CG.
- **Easy to make photoreal:** polished/satin metal, glass, chrome, wood, stone, marble, rigid machined parts; motion that is rigid or analytic (rolling, orbiting, sliding, precise fits, pins), driven by real HDRIs.
- **Hard (avoid unless proven):** soft or waxy deformables (soap shavings, clay curls), fluids, cloth, organic tissue, and complex multi-part machines.
- Lesson: PLANE-01 (soap planer, then a flywheel machine) never looked real and was retired. VORTEX-01 (chrome and glass marbles in a satin metal gravity well) looked premium within two passes.
- **Premium set by default:** a luxury interior HDRI as blurred background bokeh (e.g. Poly Haven music_hall_01) plus a polished dark stone surface (fine-veined black marble) or a scanned wood bench. Never a plain wall, a black void or a cheap plank floor. The user explicitly asked for "premium, fancy".

## 1 — The concept engine (do this privately before writing)

**V28: run the scored engine in [concept-engine.md](concept-engine.md)** (candidates from [format-library.md](format-library.md), nine-dimension score table shown to the user, palette pass, beat rules). The parts below are how to build each candidate. Build each candidate from four parts:

1. **Hero material** with a strong tactile identity: satin clay, translucent gel, solid glass, brushed brass, kinetic sand, wax, folded paper, porcelain slip, felt, ice, layered resin.
2. **Verb** a viewer can feel: press, roll, slice, peel, pour, snap, seat, stack, unfurl, compress, extrude, carve, fold, release.
3. **Visible progress:** a field that fills, a pattern that grows row by row, a stack that rises, a gap that narrows, a colour that sweeps.
4. **Second payoff (the "twist"):** something the viewer did not expect from the first half: a cross-section reveals hidden layers; the pattern resolves into an image; the last piece is the one that locks everything; the pressed object turns out to be a mould for something else; light passes through the finished piece and projects a shape.

The strongest concepts have a twist that is *causally earned* by the first action (STRATA-01: pressing bends hidden layers, the slice shows it). Avoid twists that are unrelated surprises.

### Hook archetypes (first 0.5 s)
- Already-in-contact: the tool is touching the material on frame 1.
- Near-miss tension: something approaching a tight gap.
- Incomplete pattern: one empty slot in an otherwise perfect grid.
- Overloaded state: heavy roller poised, clay visibly thick.
Never open on an empty set, a title, or a slow camera move.

### Payoff archetypes
Reveal (cut/peel/lift), completion (last piece seats), transformation (shape/colour change), release (pop/unclip/spring), light event (glint, projection, caustic), order-from-chaos (scattered pieces align).

## 2 — Specification that renders beautifully

Vague adjectives produce generic renders. Every hero element needs **numbers**:
- size in mm or m, radii, bevels/fillets (real objects have 0.3–1 mm edge rounding; sharp CG edges look fake);
- palette in hex with roles (hero, secondary, accent, ground) and a value contrast plan (hero must differ from ground by clear lightness, not just hue);
- material parameters (roughness range, metallic, IOR, transmission, subsurface radius, anisotropy), plus *imperfection* (micro pitting, fingerprints, dust, edge wear) at restrained intensity;
- light positions as angles and ratios (key elevation, fill ratio like 1/6, rim direction), and a named light concept;
- camera focal length, angle down, distance or framing fraction, safe zones.

### Material recipe starters (tune with swatches; these are starting points)
| Material | Starting parameters | Realism keys |
|---|---|---|
| Satin clay / plasticine | base roughness 0.55–0.7, subsurface weight 0.1–0.25 short warm radius, specular 0.3–0.4 | micro pitting normal, slight sheen on fresh cuts, no gloss |
| Translucent gel/jelly | transmission 0.9–1, IOR 1.33–1.36, roughness 0.05–0.15, volume absorption tinted | internal depth, soft caustic on ground, wobble with damping |
| Solid glass marble | IOR 1.45–1.52, roughness 0–0.03, internal cane geometry sparse | real inclusions few and varied; avoid candy-uniform swirls |
| Brushed brass | metallic 1, roughness 0.25–0.38, anisotropic 0.5–0.8 along tool direction | patina in recesses, never fully clipped highlights |
| Walnut (finished) | neutral brown albedo (not orange), roughness 0.35–0.5 satin | grain along board length per part, end grain at cuts, joinery lines |
| Porcelain / ceramic | roughness 0.15–0.3, subsurface small, clearcoat optional 0.2 | glaze pooling at edges, slight unevenness |
| Kinetic sand | roughness 0.9, displacement grain, no specular | crumbling edges, granular collapse |
| Honed stone/slate | roughness 0.55–0.7, PBR from Poly Haven | real scale: grain size matches object scale |

### Lighting recipes (pick one named concept per video; render A/B)
- **Blind-slat raking sun:** low warm key (8–15°) through slats → stripes plus long relief shadows. Best for embossing/texture reveals.
- **Theatrical single spot:** hard key from 45° above with soft bounce; dark falloff vignette. Best for hero objects and glass.
- **Leaf dapple:** gobo of foliage, slow sway (only if motivated) — organic, warm.
- **Window softbox + reflection card:** large soft key, controlled long specular strip on glossy forms. Best for liquids and porcelain.
- **Underlit glow:** light through translucent material from below. Best for gel/resin.
Always: hero brighter or more saturated than surroundings, rim light separating silhouette, no flat ambient wash, no clipped speculars, shadow shapes that read at phone size.

### Camera recipes
- 50–85 mm locked, 25–40° down, subject filling 70–85% of frame width (9:16).
- Overhead 90° for patterns and mosaics (orthographic-looking with 85–100 mm).
- Low macro 15–20° with shallow depth of field (f/4–f/8 equivalent) for contact close-ups.
- No ending zoom/pullback unless the user explicitly asks (standing preference).

## 3 — Choreography that feels satisfying

- A beat every 0.5–1.5 s: name each beat with a frame range.
- Speed curve with intent: ease in under load, slight acceleration as the action "finds its rhythm", deliberate slowdown before the payoff.
- Physical causality is visible: what pushes, what resists, what releases.
- Escalation: each repeated event slightly bigger, faster or more complex than the previous one, or with a variation (one row pops later, a final heavier press).
- The payoff gets screen time (1–2 s hold) and a unique sound.
- Loop or clean end: either the end state equals the start state (seamless loop) or ends on a strong held frame that cuts back to frame 1 crisply.

## 4 — Sound design palette

Map every visible event to a material-specific sound family (see audio-quality.md): contact/pressure, release/suction pop, settle click, glide, slice, slide, impact. Distinct sound per distinct physical phase. Sparse, soft attacks, natural tails, no music unless asked, no synthetic drones. The payoff gets the most distinctive sound.

## 5 — Branding done beautifully (only when chosen)

Physical, not overlaid: stamped into clay, engraved on brass, etched in glass, inlaid in wood, formed by the pattern itself. Subtle = legible at phone size during the hold, under 3% of frame area, never over the action. Mirror lettering on dies. Verify spelling in a rendered still.

## 6 — Prompt writing style

- Address the executing agent in second person, imperative, concrete.
- Name things once (HERO SLAB, DIE ROLLER) and refer by name.
- Bullet lists inside sections; no long paragraphs; numbers everywhere.
- Every AVOID item names the shortcut and the correct method.
- Definition of done separates technical checks and creative checks.
- Include the ENVIRONMENT block when the run is local (local-pc-runbook.md §4).
- Target 900–1,500 words for High tier; longer only when a mechanism genuinely needs it.

## 7 — Adapt every prompt to what is known

Before writing, pull: latest feedback summary + adapt_lab.py directives + preferences.json + relevant production-lessons.md entries. Write a 3–6 line **Carried-forward learning** list inside the prompt's VISUAL DESIGN or AVOID sections (e.g. "No end zoom — user disliked it in MARBLE-SUNSET-01"). Show the user, outside the prompt, what changed because of their feedback or stats.

## 8 — Pre-delivery check (12 points; must pass before showing the user)

Score each 1–5 privately; any score ≤ 2 means revise before delivering. Points 3, 4, 5, 6 and 7 are also checked mechanically by `concept_lab.py precheck --prompt PROMPT.md` (a text lint; it never replaces judgement).
1. **Hook on frame 1:** something already moving or in contact; a stranger knows within 1 s what will happen.
2. **Tactile verb and visible causality:** what pushes, what resists, what releases.
3. **Beat density:** a visible change at least every 1.5 s (aim 0.5–1.0 s), listed with frame numbers.
4. **Earned payoff held 1–2 s,** visible at phone size, thumbnail-worthy.
5. **Distinct sound per phase:** each mechanically different phase has its own timbre; the payoff gets the most distinctive one.
6. **Reset is a satisfying beat** with a named loop method and numeric N+1 == 1 verification (`loop_verify.py`).
7. **Contrast:** palette check line with hue relationship and luminance ratio → PASS (visual-appeal-rules.md §5).
8. **Numbers** for geometry (mm), materials (roughness/IOR/etc.), light, camera; hex colours with roles.
9. **Named light** from the seven rigs, suited to the mechanic, plus one look-dev alternative.
10. **Feasible:** cost tier stated, benchmark-first forecast, cheapest reliable realisation (satlib builder where one exists).
11. **Carries forward** user ratings, notes and stats directives (Carried-forward learning block).
12. **Original and honest:** no copied scene, character, logo, brand or music; no virality promise; renders never claimed before they exist.
Do not show the numeric self-score as evidence; mention only the revisions it caused. (The concept score table *is* shown, labelled as design judgement.)

## 9 — Gold-standard example

STRATA-01 (2026-11-29, prompt issued, not yet rendered): four-layer clay slab, brass ripple-scale die, raking blind-slat light, suction pops at row release, wire slice, strata fold reveal, "satisfy.exe" debossed cartouche, Cycles OptiX on the user's RTX 3060, ENVIRONMENT block for Windows. Use it as a structural model, not a template to clone; vary material, verb and twist for the next concepts.

## 10 — Concept starters bank (original, vary freely)

- Glass pebble mosaic that, when the last pebble seats, refracts a hidden image onto the floor.
- Porcelain slip poured into a spinning mould; the demould reveals a gyroid lattice.
- Wax block planed in ribbons; the final pass reveals an embedded coloured spiral.
- Folded paper tessellation that collapses flat, then springs into a dome.
- Kinetic sand pressed by a hex stamp; a brush sweeps away to show glossy resin inlays beneath.
- Layered resin puck sliced on a turntable, exposing a topographic map.
- Brass ball-bearing cascade that fills a spiral track and finally rings a tuned bar.
- Gel cube squeezed through a star die, then recovering slowly with damped wobble.
- Ice block sliced with a hot wire, slices fan out like a deck of cards.
- Felt strips woven by a mechanical loom; the last weft locks a two-colour pattern.
