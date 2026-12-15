# POPUPCARD-01 — Pop-up Castle Card (V29.1 production spec, built as jobs/POPUPCARD-01)

```text
CARRIED-FORWARD LEARNING
- GLASSFIT-01 reject 5 (photoreal 2, sound 2, loop 3; "Looks CGI", "Boring", "Loop jumps", "Bad sound"): nothing levitates, no glass, no glowing light box; every reset is a visible mechanical move; wood/brass/paper Foley with kalimba notes.
- SPIRALRUN-01 approve 7 ("Great sound"; photoreal 3, loop 2): the audience likes it best (27 likes on 526 TikTok views); keep the tactile clicks, drop the CGI look.
- DIALSPIN-01 6/10 (payoff 2): every payoff is a plain new thing - a castle standing up, a crest in wax, a medallion behind an iris.
- MIURA-01 4/10 ("not realistic"): every shape change is made by a tool you can see (the page lifter, the seal, the iris lever).
- TRUCHET-01 8/10 ("Love the materials", "Great lighting", "Perfect loop"): scanned walnut and maple, window + bounce light.
- Audience (analytics.json 2026-12-15 17:08 UTC): most viewers leave at 0:01, so frame 1 is a moving moment.
- Brand is a crafted maker's mark (holly inlay), never glowing, never a plaque. Original designs.

OBJECTIVE
A heavy cream card lies on a walnut tray, hinged at its spine. A brass lifter arm behind the spine raises the back page from flat to upright; as it rises, four parallel-fold paper layers stand up between the pages - a hedge, the castle wall with its gate, two towers with red roofs, and blue hills - in front of a printed dawn sky (payoff). Then the lifter lowers the page and every layer folds flat between the pages. 8 s seamless loop (the 7-8 s completion test), 240 frames, 1080x1920, 30 fps.

VISUAL DESIGN / BRAND
- CARD: 200 x 200 mm pages, 0.6 mm cardstock with fibre texture, brass lifter arm 90 x 6 x 3 mm, hinge knuckles 8 mm, walnut tray 250 x 260 x 20 mm; layers creased at 30/58/86/112 mm from the spine, 20-100 mm tall, silhouettes cut by alpha maps.
- COLOURS: hedge #3F6B3A, stone #B9B2A4, roofs #A83A2C, hills #5E7FA0, sky #8FB4D6 to #F3D9B0; walnut tray (black_walnut_veneer_01 scan), slate-blue leather desk and wall (fabric_leather_02).
- Brand: "satisfy.exe" maker's mark, refined serif, holly inlay set flush into the walnut tray's front via satlib engrave_brand; no glow, no plaque, no overlay.
- PALETTE CHECK: hero #C3B8B0 vs background #242D39: complementary (163°), luminance 7.16:1, chroma 0.017/0.025 → PASS (luminance-carried)
- Measured (half-res f62): castle vs wall 7.16:1 PASS; vs walnut tray 4.51:1 PASS.
- LIGHT: window + bounce card (rig_window_bounce), soft front key, warm rim. Camera locked, 50 mm, 20 deg down, f/20 (the tray front stays sharp).

TIMELINE (30 fps)
- f1: opens mid-opening: the page rising, the castle layers standing up [sound: layer_snap]
- f13: paper rustle as the layers unfold [sound: paper_rustle]
- f17: the hills layer snaps upright [sound: layer_snap]
- f31: the towers stand [sound: layer_snap]
- f41: the page reaches upright and stops [sound: page_stop]
- f47: PAYOFF: the whole castle standing, chime; payoff hold 1.4 s [sound: castle_chime]
- f91: RESET beat: the lifter lowers the page, the layers fold [sound: paper_fold]
- f121: folding [sound: paper_fold]
- f151: almost closed [sound: paper_fold]
- f177: the card closes [sound: card_close]
- f197: the lifter clicks, ready [sound: lifter_tick]
- f213: the page starts to rise again [sound: paper_rustle]
- f223: the hedge snaps up [sound: layer_snap]
- LOOP: cyclic program: the page opens and closes once per loop; every panel's corners are an exact function of the page angle (parallel folds: d*b, h*u(phi), d*b + h*u(phi)), point-cached; frame N+1 == frame 1 (loop_verify images mean_abs 0.0, max_abs 0.0; satlib.max_loop_error < 1e-9).

TECHNICAL PLAN
- T1: rigid keys + a point cache per paper panel (4 vertices each); artwork rasterised at build time and packed; Cycles, denoised; sounds.json from the V29 library, make_audio to about -16 LUFS; benchmark on the factory PC (render_kit benchmark).
```
