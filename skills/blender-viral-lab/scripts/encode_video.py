"""Encode frames/####.png + audio.wav into an H.264/AAC MP4 using Blender's own FFmpeg (no separate ffmpeg needed).

    blender -b --factory-startup --python encode_video.py -- frames output/STRATA-01_final.mp4 audio.wav 30
Works on Blender 4.2 LTS .. 5.x (sequences/strips API difference handled).
"""
import bpy, sys, os, glob

a = sys.argv[sys.argv.index('--') + 1:]
frames_dir, out_mp4 = os.path.abspath(a[0]), os.path.abspath(a[1])
audio = os.path.abspath(a[2]) if len(a) > 2 and a[2] not in ('', 'none') else None
fps = int(a[3]) if len(a) > 3 else 30
files = sorted(f for f in glob.glob(os.path.join(frames_dir, '[0-9][0-9][0-9][0-9].png')))
if not files:
    sys.exit('no frames found in ' + frames_dir)

sc = bpy.context.scene
sc.render.fps = fps
ed = sc.sequence_editor_create()
coll = ed.strips if hasattr(ed, 'strips') else ed.sequences
img = coll.new_image('frames', files[0], channel=1, frame_start=1)
for f in files[1:]:
    img.elements.append(os.path.basename(f))
w, h = img.elements[0].orig_width, img.elements[0].orig_height
sc.frame_start, sc.frame_end = 1, len(files)
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w or 1080, h or 1920, 100
if audio and os.path.exists(audio):
    try:
        coll.new_sound('audio', audio, channel=2, frame_start=1)
    except RuntimeError as e:          # e.g. Blender build without audio support
        print('WARNING: could not add audio:', e); audio = None
r = sc.render
if hasattr(r.image_settings, 'media_type'):       # Blender 5.x
    r.image_settings.media_type = 'VIDEO'
r.image_settings.file_format = 'FFMPEG'
r.ffmpeg.format = 'MPEG4'
r.ffmpeg.codec = 'H264'
r.ffmpeg.constant_rate_factor = 'HIGH'
r.ffmpeg.ffmpeg_preset = 'GOOD'
r.ffmpeg.gopsize = fps
r.ffmpeg.audio_codec = 'AAC' if audio else 'NONE'
r.ffmpeg.audio_bitrate = 320
r.ffmpeg.audio_mixrate = 48000
r.ffmpeg.audio_channels = 'STEREO'
sc.view_settings.view_transform = 'Standard'     # frames are already tone-mapped; don't apply AgX twice
r.use_sequencer = True
os.makedirs(os.path.dirname(out_mp4), exist_ok=True)
r.filepath = out_mp4
bpy.ops.render.render(animation=True)
print('ENCODE_OK', out_mp4, len(files), 'frames', f'{w}x{h}', 'audio' if audio else 'no audio')
