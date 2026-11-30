"""Make a phone-friendly review preview (540x960 H.264/AAC, ~2-3 MB) + poster JPEG from a finished MP4.
Uses Blender's own FFmpeg (no extra installs).
    blender -b --factory-startup --python make_preview.py -- <final.mp4> <preview.mp4> <poster.jpg>
"""
import bpy, sys, os

a = sys.argv[sys.argv.index('--') + 1:]
src, dst, poster = (os.path.abspath(x) for x in a[:3])
sc = bpy.context.scene
ed = sc.sequence_editor_create()
coll = ed.strips if hasattr(ed, 'strips') else ed.sequences
mv = coll.new_movie('clip', src, channel=1, frame_start=1)
try:
    coll.new_sound('audio', src, channel=2, frame_start=1)
    has_audio = True
except RuntimeError:
    has_audio = False
sc.render.fps = int(round(mv.fps)) if getattr(mv, 'fps', 0) else 30
sc.frame_start, sc.frame_end = 1, mv.frame_final_duration
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = 540, 960, 100
sc.view_settings.view_transform = 'Standard'
r = sc.render
r.use_sequencer = True
# poster (frame at ~93% of the clip)
r.image_settings.file_format = 'JPEG'; r.image_settings.quality = 82
sc.frame_set(max(1, int(mv.frame_final_duration * 0.93)))
r.filepath = poster
bpy.ops.render.render(write_still=True)
# preview video
if hasattr(r.image_settings, 'media_type'):
    r.image_settings.media_type = 'VIDEO'
r.image_settings.file_format = 'FFMPEG'
r.ffmpeg.format = 'MPEG4'; r.ffmpeg.codec = 'H264'
r.ffmpeg.constant_rate_factor = 'MEDIUM'; r.ffmpeg.ffmpeg_preset = 'GOOD'
r.ffmpeg.audio_codec = 'AAC' if has_audio else 'NONE'; r.ffmpeg.audio_bitrate = 128; r.ffmpeg.audio_mixrate = 48000
r.filepath = dst
bpy.ops.render.render(animation=True)
print('PREVIEW_OK', dst, os.path.getsize(dst) if os.path.exists(dst) else 0, flush=True)
