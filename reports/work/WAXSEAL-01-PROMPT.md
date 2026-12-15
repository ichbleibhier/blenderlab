# WAXSEAL-01 — Wax Seal Press (V29.1 production spec, built as jobs/WAXSEAL-01)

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
Cream cotton cards ride a charcoal felt belt across an oiled walnut tray. Each arrives with a domed blob of deep red sealing wax. A brass seal on a turned walnut handle comes down, presses the blob and rocks once; the wax spreads into a round seal with an irregular edge. The seal lifts with a sticky pull and leaves the crest standing in the wax: a beaded rim, a ring and a six-petal rose (payoff). Then the belt carries the sealed card away as the next card slides in, and it happens twice per loop. 10 s seamless loop, 300 frames, 1080x1920, 30 fps.

VISUAL DESIGN / BRAND
- WAX: blob 23 mm across and 6.2 mm high spreads to a 32 mm seal 2.6 mm thick with 1.1 mm crest relief; deep red #6A0A10, glossy with subsurface.
- SEAL: 34 mm brass die, walnut handle 21 mm; cards 110 x 78 mm cotton #EFE6D2; felt belt #151417; walnut tray (black_walnut_veneer_01 scan).
- Brand: "satisfy.exe" maker's mark, refined serif, holly inlay set flush into the top of the walnut front rail via satlib engrave_brand; no glow, no plaque, no overlay.
- PALETTE CHECK: hero #AC4D41 vs background #DDD2C7: analogous (38°), luminance 3.63:1, chroma 0.127/0.019 → PASS (luminance-carried)
- Measured (half-res f75): seal vs card 3.63:1 PASS; vs desk 3.57:1 PASS.
- LIGHT: window + bounce card (rig_window_bounce), soft front key, warm rim. Camera locked, 60 mm, 58 deg down, f/22.

TIMELINE (30 fps)
- f1: opens mid-press: the seal already pressing into the red wax [sound: wax_press]
- f9: the seal reaches the bottom of its stroke [sound: seal_bottom]
- f21: the seal rocks once in the wax [sound: wax_press]
- f41: the seal lifts with a sticky pull [sound: wax_lift]
- f61: PAYOFF: the crest in the wax, chime; payoff hold 1.2 s [sound: seal_chime]
- f96: RESET beat: the belt carries the sealed card away [sound: card_slide]
- f120: sliding [sound: card_slide]
- f133: the belt stops [sound: belt_stop]
- f147: the seal touches the second blob [sound: wax_touch]
- f159: pressed [sound: seal_bottom]
- f191: lift [sound: wax_lift]
- f211: the second seal [sound: seal_chime]
- f246: the belt moves again [sound: card_slide]
- f270: sliding [sound: card_slide]
- f283: stop [sound: belt_stop]
- LOOP: cyclic program: two identical 5 s cycles; cards are interchangeable, each moves one slot per cycle and the one leaving on the left is re-used off-screen on the right with a fresh dome; frame N+1 == frame 1 (loop_verify images mean_abs 0.0, max_abs 0.0; satlib.max_loop_error < 1e-9).

TECHNICAL PLAN
- T1: rigid keys + a point cache per wax blob (polar mesh: dome -> disc -> crest); Cycles, denoised; sounds.json from the V29 library (only soft_material_ok takes on the wax), make_audio to about -16 LUFS; benchmark on the factory PC (render_kit benchmark).
```
