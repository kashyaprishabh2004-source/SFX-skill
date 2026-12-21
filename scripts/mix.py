import os, argparse, json, math, subprocess
from pathlib import Path

def run(*args):
    subprocess.run(args, check=True)

def final_audio_graph(has_audio, duck=False, target_lufs=None):
    if has_audio and duck:
        graph = ('[0:a:0]aresample=48000,aformat=channel_layouts=stereo,asplit=2[original][key];'
                 '[1:a:0][key]sidechaincompress=threshold=0.025:ratio=6:attack=10:release=250[ducked];'
                 '[original][ducked]amix=inputs=2:duration=longest:normalize=0')
    elif has_audio:
        graph = '[0:a:0][1:a]amix=inputs=2:duration=longest:normalize=0'
    elif target_lufs is not None:
        graph = '[1:a:0]anull'
    else:
        return None
    graph += ',alimiter=limit=0.95:level=0:latency=1'
    if target_lufs is not None:
        graph += f',loudnorm=I={target_lufs}:TP=-1.5:LRA=7,aresample=48000'
    return graph + '[a]'

def main():
    p=argparse.ArgumentParser()
    p.add_argument('video',type=Path); p.add_argument('cues',type=Path)
    p.add_argument('--library',type=Path,default=Path(os.environ.get('SFX_LIBRARY', 'assets/sfx_library')))
    p.add_argument('--output',type=Path,default=Path('output.mp4'))
    p.add_argument('--stem',type=Path,default=Path('sfx.wav'))
    p.add_argument('--duck', action='store_true', help='Reduce SFX when original audio is active (not speech isolation)')
    p.add_argument('--target-lufs', type=float, help='Optional final mix loudness target, -24 to -12 LUFS')
    a=p.parse_args()
    if a.target_lufs is not None and not -24 <= a.target_lufs <= -12:
        p.error('Target loudness must be between -24 and -12 LUFS')
    if len({a.video.resolve(),a.output.resolve(),a.stem.resolve()})!=3 or a.output.exists() or a.stem.exists(): p.error('Use distinct, new output paths')
    info=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_format','-show_streams','-of','json',str(a.video)]))
    d=float(info['format']['duration']); root=a.library.resolve()
    if not math.isfinite(d) or d<=0: p.error('Invalid duration')
    cues=json.loads(a.cues.read_text()); inputs=['-f','lavfi','-i','anullsrc=r=48000:cl=stereo']; filters=[f'[0:a]atrim=duration={d}[base]']; labels=['[base]']
    if not isinstance(cues,list): p.error('Expected JSON array')
    for i,c in enumerate(cues,1):
        f=(root/c['file']).resolve(); t=float(c['time']); g=float(c.get('gain_db',-18)); length=float(c.get('duration',d-t))
        if not f.is_relative_to(root) or not f.is_file(): p.error(f'Missing or invalid sound: {f}')
        if not all(map(math.isfinite,(t,g,length))) or not 0<=t<d or not -80<=g<=0 or length<=0: p.error(f'Invalid cue {i}')
        inputs+=['-i',str(f)]; filters.append(f'[{i}:a]aresample=48000,aformat=channel_layouts=stereo,atrim=duration={min(length,d-t)},asetpts=PTS-STARTPTS,volume={g}dB,adelay={round(t*1000)}:all=1[s{i}]'); labels.append(f'[s{i}]')
    filters.append(''.join(labels)+f'amix=inputs={len(labels)}:duration=first:normalize=0,alimiter=limit=0.8:level=0:latency=1[mix]')
    for f in (a.output,a.stem): f.parent.mkdir(parents=True,exist_ok=True)
    run('ffmpeg','-v','error','-nostdin','-n',*inputs,'-filter_complex',';'.join(filters),'-map','[mix]','-c:a','pcm_s24le',str(a.stem))
    cmd=['ffmpeg','-v','error','-nostdin','-n','-i',str(a.video),'-i',str(a.stem),'-map','0:v:0','-c:v','copy']
    has_audio = any(s['codec_type']=='audio' for s in info['streams'])
    graph = final_audio_graph(has_audio, a.duck, a.target_lufs)
    if graph:
        cmd += ['-filter_complex', graph, '-map', '[a]']
    else:
        cmd += ['-map','1:a:0']
    run(*cmd,'-c:a','aac','-b:a','320k','-t',str(d),str(a.output))
if __name__=='__main__': main()
