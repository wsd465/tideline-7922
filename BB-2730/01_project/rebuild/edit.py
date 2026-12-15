"""Build the portable Blender sequencer project from existing deliverables."""
import bpy,sys
from pathlib import Path
root=Path(sys.argv[sys.argv.index('--')+1]).resolve()
folder=root/'05_edit'
folder.mkdir(exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.preferences.filepaths.save_version=0
s=bpy.context.scene
s.name='TIDELINE | SH010 + stereo'
s.frame_start=1
s.frame_end=480
s.render.resolution_x=1920
s.render.resolution_y=1080
s.render.resolution_percentage=100
s.render.fps=24
s.view_settings.view_transform='Standard'
s.render.image_settings.file_format='FFMPEG'
s.render.ffmpeg.format='MPEG4'
s.render.ffmpeg.codec='H264'
s.render.ffmpeg.constant_rate_factor='PERC_LOSSLESS'
s.render.ffmpeg.audio_codec='AAC'
s.render.ffmpeg.audio_bitrate=224
s.render.ffmpeg.audio_mixrate=48000
s.render.filepath='//../07_output/TIDELINE_recoded_'
a=s.sequence_editor_create()
seq=a.strips.new_image('SH010 • 16 bit',str(root/'04_render/SH010/SH010_0001.png'),1,1)
for i in range(2,481):seq.elements.append(f'SH010_{i:04d}.png')
seq.frame_final_duration=480
seq.directory='//../04_render/SH010/'
wav=a.strips.new_sound('Sea | 48 kHz',str(root/'06_audio/Breaker_flux.wav'),2,1)
wav.sound.filepath='//../06_audio/Breaker_flux.wav'
wav.frame_final_duration=480
for f in [100,214,334]:s.timeline_markers.new('Impact '+str(f),frame=f)
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        area.type='SEQUENCE_EDITOR'
        area.spaces.active.view_type='SEQUENCER_PREVIEW'
s.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(folder/'Assembly.blend'),relative_remap=False)
bpy.ops.wm.open_mainfile(filepath=str(folder/'Assembly.blend'))
s=bpy.context.scene
for st in s.sequence_editor.strips:
    print(st.name,st.frame_final_duration,st.frame_start)
    assert st.frame_final_duration==480
    if st.type=='IMAGE':
        assert len(st.elements)==480
        for element in st.elements:
            assert (Path(bpy.path.abspath(st.directory))/element.filename).is_file()
    else: assert Path(bpy.path.abspath(st.sound.filepath)).is_file()
