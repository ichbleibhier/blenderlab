# FERRO-01 — production spec (V28 template; built as jobs/FERRO-01)

```text
ENVIRONMENT (my PC, factory route)
- Built in the cloud, rendered by RUN_FACTORY.bat on: RTX 3060 12 GB, Ryzen 5 5600X, 32 GB, Windows, Blender C:\blender\blender.exe 4.2.1 LTS.
- Built with tools/satlib.py and tested on bpy 4.2.0. Never post, buy, or install anything new.

CARRIED-FORWARD LEARNING
- GALTON/FLIPTILE/GIMBAL rejected on sight (brown-on-brown, nothing tactile, plaque labels): black ferrofluid on a coral colour field, a liquid you want to touch, a small engraved mark.
- VORTEX-01 "too fast, you can barely see them": the magnet moves at 47-80 mm/s, every spike stands for 0.5 s or more, the crown is held 1.3 s.
- THROW-01 "too harsh": no clicks; soft pops at -21 dB, low glides, a soft thud.
- Locked camera, imperfections on every material, textures never stretch.

OBJECTIVE
A mirror-steel magnet on a brass quill comes down over a polished brass dish of ferrofluid: spikes rise ring by ring in a hex lattice, the spike field follows the magnet across the dish and chases it round a full circle, then the centre of the pool stands up as a crown (payoff). The quill pulls away and the spikes melt into a mirror pool with one ripple: 10 s seamless loop, 300 frames, original design.

VISUAL DESIGN / BRAND
- Brand: "satisfy.exe" engraved with dark fill into the white marble plinth top, 4.8 mm cap height, 0.6 mm deep, refined serif (satlib engrave_brand, style engraved), right of centre in front of the dish; never glowing, never a plaque.
- HERO: ferrofluid pool 112 mm across, 4 mm deep, heightfield 96 rings x 288 segments in a point cache; spikes on a 9.5 mm hex lattice, 5 mm base radius, up to 15 mm tall; base #060607, roughness 0.06, specular 0.4.
- DISH: polished brass lathe profile, 124 mm outer diameter, 12 mm tall, rolled lip. MAGNET: mirror-steel cylinder 18 mm, brass collar, ebony grip, 7 mm brass quill rising out of frame.
- SET: coral seamless sweep (painted plaster tinted #B8664F), procedural white marble plinth 170 x 170 x 32 mm; music_hall_01 HDRI for reflections.
- PALETTE: hero #101114 (ferrofluid), background field #B8664F (coral), accent brass #C9A45C.
- PALETTE CHECK: hero #101114 vs background #B8664F: split-complementary/triadic (126°), luminance 4.54:1, chroma 0.006/0.111 → PASS (luminance-carried)
- LIGHT: softbox + shaped strip (rig_softbox_strip, key 9 W, strip 20 W placed so the spikes carry its reflection) + warm rim 6 W behind; look-dev alternative rim + backlight (rig_rim_backlight).
- CAMERA: locked, 85 mm lens, 40° down, 0.37 m, f/14 focused between the crown and the mark.

TIMELINE / CHOREOGRAPHY (30 fps, frames 1-300)
- f1: magnet already descending over the pool, the first ring of spikes standing up [sound: quill_slide]
- f27: second ring rises [sound: spike_rise]
- f41: quill slides right; the spike field follows it across the dish [sound: quill_slide]
- f77: spikes pop up ahead and melt behind the magnet [sound: spike_rise]
- f101: magnet starts a full circle [sound: quill_slide]
- f136: half way round, the crown chases it [sound: quill_slide]
- f171: back to the centre and down to its lowest point [sound: quill_slide]
- f200: PAYOFF: full crown, the centre of the pool stands up as a hex crown of tall spikes; hold 1.3 s [sound: crown_lock]
- f246: RESET beat: the quill pulls away and the spikes melt into a mirror pool with one ripple [sound: pool_ripple]
- f254: last spikes sink [sound: spike_melt]
- f275: ripple fades, magnet comes back down [sound: pool_ripple]
- LOOP: reverse-state (the field lets go; the pool heals itself), first-order spike lag simulated over three warm-up periods so frame N+1 == frame 1 exactly (cache error 0); verified with loop_verify.py pc2 and loop_verify.py images.

TECHNICAL PLAN
- Format 7.6 magnetic filings & ferrofluid, cost tier T1 (heightfield point cache, opaque materials); forecast 10-14 s/frame, to confirm with the render_kit benchmark on the PC.
- Field model: B = (21 mm)^2 / d^2 from the magnet bottom; spike amplitude = clip((B - 0.32)/(1.03))^0.8 with a 3.5-frame lag; mound under the magnet; spikes draw volume from the pool (mean height kept near 0).
- MESH_CACHE before SUBSURF; no handlers or drivers; events.json from spike births and melts.

LOOK DEVELOPMENT, PERFORMANCE AND AUDIO
- Quarter-res sheet under softbox + strip and rim + backlight; half-res f215 through the photoreal gate (1-20) with contrast measured on the render; phone check: spikes 10 mm wide = 69 px at 1080.
- Audio: spike_rise soft pops (-21 dB, max 2 per 100 ms), quill_slide low glide, crown_lock soft thud, spike_melt low press, pool_ripple glide. Nothing bright.

RENDER / DELIVERY
- 1080x1920, 30 fps, 300 frames, Cycles, denoised every frame, factory encoder.

AVOID
- A bronze-mirror pool (fixed: lower metallic, higher camera angle); a pale plastic grip (now ebony); white marble blown out; spikes popping with no lag.

DEFINITION OF DONE
- BUILD_OK; gate PASS at half-res; loop_verify PASS; precheck PASS; AUDIO_OK. Creative rating is the user's.
```
