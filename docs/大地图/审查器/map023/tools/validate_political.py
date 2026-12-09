import json,hashlib
from pathlib import Path
import numpy as np
from PIL import Image
r=Path(__file__).resolve().parents[1]; p=r/'politics';m=json.loads((p/'metadata.json').read_text());a=np.asarray(Image.open(p/'political_ids.png'));b=np.asarray(Image.open(p/'district_ids.png'));land=np.asarray(Image.open(r/'data/land_mask.png').convert('L').resize((m['width'],m['height']),Image.Resampling.NEAREST))>=128
assert a.shape==b.shape==(m['height'],m['width'],3)
assert not np.any(a[~land]);assert not np.any(b[~land]);own=a[:,:,0];l1=a[:,:,1].astype('uint16')+256*a[:,:,2].astype('uint16');l2=b[:,:,0].astype('uint16')+256*b[:,:,1].astype('uint16');local=b[:,:,2];assert np.all((own<=45)|(own==255));assert l1.max()<=860 and l2.max()<=3410 and local.max()<=18
assert m['stats']['landPixels']==int(land.sum());assert m['stats']['unknownPixels']==int((land&(own==0)).sum());assert m['stats']['overlapPixels']==int((own==255).sum());assert m['stats']['assignedPixels']+m['stats']['unknownPixels']+m['stats']['overlapPixels']==m['stats']['landPixels'];assert np.all(l1[land]>0)
for name,expected in m['sourceHashes'].items():assert hashlib.sha256((p/'source'/name).read_bytes()).hexdigest()==expected
for lev,arr in [('l1',l1),('l2',l2),('local',local)]:
 records=m['regions'][lev];assert all(not a['enabledForPoliticalRules'] for a in records[1:]);assert len({a['id'] for a in records[1:]})==len(records)-1
 print(lev,'total records',len(records)-1,'visible IDs',len(np.unique(arr[arr>0])))
assert m['releaseReady'] is False; print('pixels',m['stats'],'water zero, ID ranges, source hashes, release gate OK')
