# Optional organic branding

Purpose: how to integrate the "satisfy.exe" brand physically and subtly, only when chosen.

At intake ask name/logo/both/no branding (category-workflow.md). If enabled obtain exact supplied brand/account spelling and/or authorized logo file; never invent a brand or copy a third party's logo. Ask prominence only when relevant; default subtle and state it; balanced intentional secondary, prominent a central part/payoff only on request. The VISUAL DESIGN / BRAND heading is art-direction naming, not permission to add account branding. No brand means no maker's mark/name/logo/watermark by default.

Physical integration: subtle emboss on roller/clay alongside lattice (inverse male/female pattern, mirror lettering on die as needed, check final legibility and contact clearance), engraving on a brass mechanism, ceramic maker's mark, etch on glass, branded assembly component, color/shape mosaic motif, polished inlay. Use actual geometry or legitimate texture/material treatment under scene lighting, correct normals/roughness and contact, scale with object. Don't obscure hook, target, assembly fit or tactile action; keep visible at phone scale without becoming dominant. No floating logo, intrusive watermark, intro/outro or generic overlay unless explicitly requested. Keep branding consistent over loop and all frames; verify spelling/logo geometry on actual rendered still and motion. For absent logo file ask or use no logo if delegated/authorized; never generate false exact logo. Record asset provenance, placement, mode, prominence, visibility moments and whether approved. Do not conflate brand with social platform account or consent to publish. Track branded versus nonbranded variants as one-variable experiments; no causal claim without comparable posts.

## Craftsmanship standard for the brand (user rule, 2026-11-30: applies to every scene, including ones already in progress)

The user dislikes cheap brand text: "I don't like it when it puts like a cheap glowy text that says it; make it fancy, engraved or something like that." So "satisfy.exe" must look like a maker's mark a craftsman cut into a real object, never like a label someone typed on top.

**Never:** emissive/glowing/neon letters, bloom or halo on the text, letters floating or hovering, flat 2D overlays, decals with no depth, default-font extruded text sitting on a surface, big name plaques or product labels, rainbow/gradient text, text that moves or pulses, text brighter than the hero.

**Do one of these (pick the one that fits the object's material):**
| Method | Best on | How (satlib `engrave_brand`) |
|---|---|---|
| Engraved + dark fill | brass, steel, chrome, granite | boolean-cut 0.15-0.4 mm deep into the real part, dark oxidised fill (#1A140C, roughness 0.5) sitting 0.05 mm below the surface, crisp cut walls that catch a highlight |
| Gilt engraving | walnut, black granite, dark lacquer | cut 0.2-0.4 mm, fill with gold leaf (#D4AF5A metal, roughness 0.25-0.35), fill slightly below the surface so the edges shadow |
| Debossed / stamped | clay, leather, soft metal, wax | pressed 0.3-0.6 mm with a soft raised shoulder; no fill, the shadow carries it; stamped as an event in the timeline when it can be (a mark punch beat) |
| Raised cast / embossed | cast brass, ceramic | raised 0.2-0.4 mm with a bevelled edge, same material as the part |
| Inlay | wood, stone | flush brass or mother-of-pearl letters set into a routed pocket, 0.05 mm proud at most |

**Typography:** a refined font with real character: an engraver's serif or a clean geometric sans, set with letter-spacing (tracking) about +4 %, never Blender's default Bfont when a better system font exists (`satlib.brand_font()` picks one and falls back). Exact lowercase "satisfy.exe". Cap height 2.5-5 mm on a 0.15-0.3 m hero, under 3 % of the frame, readable in the payoff hold at full res, quiet at phone size.

**Placement:** on a functional part where a maker would sign it (a collar, rim, die face, base front edge, tool handle ferrule), aligned to the part's curvature or edge, lit by the scene's own light (it reads through the highlight on the cut edges), never on the payoff surface itself, never floating.

**Gate:** photoreal-gate check 20 (brand craftsmanship): FAIL if the brand glows, floats, reads as a sticker/label/plaque, uses the default font without reason, or has no physical depth. `concept_lab.py precheck` flags glow/neon/emissive/overlay/plaque near the brand.
