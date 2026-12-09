"""Preserve source-resolution DEM; no synthetic upsampling. Optional input path to original terrain.js."""
import sys,json,base64,hashlib
from pathlib import Path
import numpy as np
root=Path(__file__).resolve().parents[1]; src=Path(sys.argv[1]); raw=src.read_bytes();t=json.loads(raw.decode().split('=',1)[1].rstrip(';\r\n'));out=root/'native_dem';out.mkdir(exist_ok=True);p=t['projection'];records=[]
for b in t['tiles']:
 buf=base64.b64decode(b['data']);a=np.frombuffer(buf,'<f4');assert a.size==b['w']*b['h'] and np.isfinite(a).all();name=b['name']+'.f32';(out/name).write_bytes(buf);u,v,U,V=b['rect'];records.append(dict(name=b['name'],file=name,w=b['w'],h=b['h'],rect=b['rect'],spacingKm=[(U-u)*p['extentX']/1000/(b['w']-1),(V-v)*p['extentY']/1000/(b['h']-1)],sha256=hashlib.sha256(buf).hexdigest()))
(out/'manifest.json').write_text(json.dumps(dict(sourceSha256=hashlib.sha256(raw).hexdigest(),projection=p,tiles=records,format='little-endian float32 metres; rows north to south; native source samples; not yet connected to MAP-004 mesh'),indent=2));print('native grids',[(x['name'],x['w'],x['h']) for x in records])
