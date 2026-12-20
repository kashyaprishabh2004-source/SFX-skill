"""Import manually reviewed CC0 audio; deduplicate exact bytes and record provenance."""
import argparse, hashlib, json, shutil, subprocess
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('folder',type=Path); p.add_argument('--source',required=True); p.add_argument('--license-file',type=Path,required=True); p.add_argument('--confirm-cc0',action='store_true',required=True)
p.add_argument('--library',type=Path,default=Path('assets/sfx_library'))
a=p.parse_args(); notice=a.license_file.read_text(encoding='utf-8'); a.library.mkdir(parents=True,exist_ok=True)
if not any(s in notice.lower() for s in ('cc0','creative commons zero')): p.error('CC0 notice not found; manual review required')
manifest=a.library/'imported.json'; rows=json.loads(manifest.read_text()) if manifest.exists() else []
seen={r['sha256'] for r in rows}; dest=a.library/'imported'; dest.mkdir(exist_ok=True)
for f in sorted(a.folder.rglob('*')):
 if not f.is_file() or f.suffix.lower() not in {'.wav','.ogg','.flac','.mp3'}: continue
 h=hashlib.sha256(f.read_bytes()).hexdigest()
 if h in seen: continue
 try:
  info=json.loads(subprocess.check_output(['ffprobe','-v','error','-select_streams','a:0','-show_streams','-show_format','-of','json',str(f)]))
  if not info['streams']: continue
  duration=float(info['format']['duration'])
  if duration<=0: continue
 except (ValueError,KeyError,subprocess.CalledProcessError): continue
 target=dest/(h[:16]+'_'+f.name); shutil.copyfile(f,target); seen.add(h)
 rows.append(dict(file=str(target.relative_to(a.library)),sha256=h,source=a.source,original=f.name,license='CC0-1.0',license_notice=notice,duration=duration,sample_rate=info['streams'][0].get('sample_rate'),review='user-confirmed license; listening review pending'))
 manifest.write_text(json.dumps(rows,indent=2),encoding='utf-8')
print(f'{len(rows)} unique imported sounds recorded')
