# Visual appeal rules — colour, texture and contrast that read on a phone

Purpose: turn the atlas's textures-and-colours analysis (§1C) into palette and texture rules for every prompt, reconciled with the user's no-pristine-CG taste.

Read with [concept-engine.md](concept-engine.md) (the palette pass uses these rules) and [photoreal-gate.md](photoreal-gate.md) (checks 18–19 enforce them on renders).

## 1. What the 100 reference videos show (descriptive only)

**Caveats, always quote them with the numbers:** a selected sample of videos that already went viral (96 Shorts, 4 TikToks), lifetime counts at different ages, and traits that overlap heavily (one video can be glossy, gold and on pink at once). These medians describe the sample; they do not predict views and do not prove causes. Licensed-character videos (Minecraft, Pikachu, Kirby) inflate some traits, especially pastel backgrounds.

### Atlas §1C table (as published in the user's doc, 30 Nov 2026)
| Visual trait | Videos | Median views | Read |
|---|---|---|---|
| All 100 | 100 | 1.56M | baseline |
| Glossy / reflective hero | 21 | 2.09M | highlights that move with the object read instantly at phone size |
| Saturated pastel studio (pink, peach, lavender, magenta, mauve, purple) | 25 | 2.09M | strongest background family, but inflated by IP videos that also use it |
| Emissive / glowing elements | 9 | 2.30M | music and 2D-sim formats; glow marks the event |
| Glass / transparent containers and tubes | 15 | 1.88M | lets the viewer see inside: fill level, squeeze, path |
| Warm wood (parquet, walnut, grain) | 17 | 1.88M | dominant in seamless-loop and fit videos; tactile, premium |
| Turquoise / teal studio | 11 | 1.74M | usually behind a warm hero: complementary contrast |
| Marble plinth or base | 6 | 1.54M | the "premium test rig" look |
| Black background | 11 | 1.31M | cheap but less distinctive |
| Rainbow / multicolour | 12 | 1.29M | not a standout on its own |
| Gold hero material | 21 | 1.16M | so common it no longer differentiates |
| Chrome / silver / metal | 13 | 0.93M | needs a strong coloured background to pop |

The atlas reports 12 licensed-character videos with a median of about 4.6M against 1.56M for the whole set.

### Re-derived from the sidecar (`atlas-visual-tags.jsonl`, keyword rules + hand-read backgrounds)
Counts differ from the doc's because tags were re-derived per video; `recommend_lab.py` prints this table in `visual_priors`. The sidecar flags 13 licensed videos: it also counts #41, whose Pikachu overlay the doc's IP flag missed.

| Trait (sidecar) | n | Median | n excl. licensed | Median excl. licensed |
|---|---|---|---|---|
| All | 100 | 1.56M | 87 | 1.37M |
| Glossy hero | 19 | 2.11M | 15 | 1.88M |
| Transparent apparatus | 13 | 1.88M | 11 | 1.30M |
| Wood | 18 | 1.77M | 16 | 1.54M |
| Saturated pastel background | 17 | 3.38M | 10 | **1.59M** |
| Cool (turquoise/teal/blue/green) background | 14 | 1.63M | 13 | 1.74M |
| Dark/black background | 31 | 1.34M | 31 | 1.34M |
| Neutral (white/gray/beige) background | 19 | 0.99M | 17 | 0.95M |
| Warm hero on cool background (complementary) | 8 | 1.63M | 8 | 1.63M |

Read: once licensed videos are removed, the pastel "advantage" mostly disappears; neutral backgrounds sit lowest in this sample; nothing here is large or clean enough to override the user's ratings or real post stats.

## 2. The recurring recipe (use as the default starting palette)
1. **One warm, glossy hero against one cool, flat, saturated background**, roughly opposite on the colour wheel: gold on turquoise, red on teal, caramel on turquoise, raspberry on turquoise, yellow on magenta.
2. **A solid, seamless studio colour, not a scene,** for soft-body, packing and comparison formats, so nothing competes with the hero.
3. **A neutral "lab" base under the hero:** marble with brass trim, pale or walnut wood, a white circular plinth. It says "test rig" and makes the action feel fair.
4. **Transparent apparatus** (glass tubes, funnels, cubes with thin brass rims) when the internal state is the story.
5. **High-saturation categorical colour only where colour carries information** (counts, layers, targets), never as decoration.

## 3. Reconciling the data with the user's taste
- **Glossy wins in the sample; pristine CG fails the user's gate.** Keep the gloss and add micro-imperfection: faint fingerprints and smudges in roughness, sparse dust, roughness variation of ±0.03–0.08, edge wear, tiny geometric irregularity. Never a uniform clearcoat.
- **Flat saturated studio vs the user's premium set** (out-of-focus luxury HDRI + polished stone or walnut): the data favours flat colour; the user asked for premium and fancy. Default rule: **premium set with a single dominant background hue**. Pick the HDRI and its exposure so the defocused background reads as one cool or saturated colour field behind a warm hero (e.g. a teal-toned interior, or a coloured seamless sweep with a stone plinth). When the hero is strong enough on its own, test the flat-studio variant as an A/B look-dev still and pick by the photoreal gate plus contrast check.
- **No candy look** (user): saturate the background, not the hero. Hero colour comes from real material (brass, honey, walnut, rose quartz), not from paint.
- **Gold on gold loses** (#31): give the hero a different material from the apparatus.
- **Chrome needs colour around it** to have anything to reflect.

## 4. Textures that read at phone size
- One strong moving highlight on a glossy, near-clean surface: brass, chrome, glass, gel.
- Translucent, light-through materials (subsurface, transmission): teal or amber gel, honey, glass. Backlight or rim them.
- Visible **wood grain** on loop and fit videos; grain runs along each part's length (no stretching: UVs or BOX projection, see [material-assets.md](material-assets.md)).
- **Repetitive micro-pattern** that moves (rings, pins, pips, honeycomb): density becomes satisfaction. Keep periods ≥ 8 px at 1080 wide or it shimmers (moiré).
- **Engraved or stamped labels**, never floating text; phone UI covers overlays.
- Minimum readable feature: **8 px at 1080 px width** (≈ 2.7 px on a 360-px phone preview). Check with `concept_lab.py phone`.

## 5. Contrast rule (measured, not guessed)
Every prompt states hero, background and accent colours as hex values plus:
- **Hue relationship** (angle between hero and background hues): complementary 150–180°, split/triadic 100–150°, adjacent-contrast 45–100°, analogous < 45°.
- **Luminance contrast ratio** (WCAG relative luminance, (L1+0.05)/(L2+0.05)).

Pass when **either** the ratio is ≥ 3.0, **or** the hues are ≥ 100° apart, both colours have chroma ≥ 0.06 (OKLCH) and the ratio is ≥ 1.25, with a rim or edge light separating the silhouette. Analogous palettes with a ratio < 3.0 fail (e.g. #99, glossy pink on purple). `concept_lab.py palette` computes all of it; the photoreal gate re-measures it on the rendered hero frame (`concept_lab.py contrast --image`).

## 6. Default satisfy.exe palettes (all pass `concept_lab.py palette`; tune in look-dev)
| Name | Hero | Background field | Base | Accent | Check |
|---|---|---|---|---|---|
| Brass on deep teal | polished brass #C9A45C | deep teal #1F6F6B | black marble | warm rim 3200 K | 107°, 2.52:1, hue-carried: rim light required |
| Honey on dark turquoise | amber honey/resin #D9902B | dark turquoise #1E5F5D | pale walnut | brass rim | 123°, 2.8:1, hue-carried |
| Rose quartz on slate teal | rose-quartz gel #E3A3A8 | slate teal #2F5E63 | white marble | gold leaf | 169°, 3.47:1 |
| Copper on ink blue | copper #B8693A | ink blue #1D3557 | black marble | cool spec strip | 152°, 3.01:1 |
| Chrome on ink blue | mirror steel #C8CCD0 | ink blue #1D3557 | walnut | warm rim | 7.65:1 |
| Walnut on muted peach | walnut #5E4634 | muted peach #E8B49A | white marble | brass | 4.76:1 |

Measured failures worth remembering: chrome on peach (1.14:1, chroma 0.007: chrome takes its colour from its surroundings) and amber on a mid turquoise #2A9D9A (1.25:1: too close in lightness). Darken the field instead.
