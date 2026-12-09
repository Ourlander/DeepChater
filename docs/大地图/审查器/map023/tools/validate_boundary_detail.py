import json,hashlib
from pathlib import Path
import numpy as np
from PIL import Image
R=Path(__file__).resolve().parents[1]; manifest=json.loads((R/'politics/detail/manifest.json').read_text()); meta=json.loads((R/'politics/metadata.json').read_text()); checked=0; edges=0
for p in manifest['patches']:
 a,b,e=[np.asarray(Image.open(R/p['paths'][k])) for k in ['pol','district','edge']]; assert a.shape==b.shape==e.shape==(p['size'],p['size'],3); c=a[:,:,1].astype('uint16')+256*a[:,:,2].astype('uint16'); d=b[:,:,0].astype('uint16')+256*b[:,:,1].astype('uint16'); l=b[:,:,2]; own=a[:,:,0]; assert np.all((own<len(meta['polities']))|(own==255)); assert c.max()<len(meta['regions']['l1']); assert d.max()<len(meta['regions']['l2']); assert l.max()<len(meta['regions']['local']); assert np.count_nonzero(own==255)==p['counts']['owner']['overlapPixels'];
 for i,arr in enumerate([own,d,np.where(l>0,4096+l.astype('uint16'),d)]):
  x=arr[:,:-1]!=arr[:,1:]; y=arr[:-1,:]!=arr[1:,:]; ed=e[:,:,i]; assert np.all(ed[:,:-1][x]==2) and np.all(ed[:,1:][x]==2);assert np.all(ed[:-1,:][y]==2) and np.all(ed[1:,:][y]==2); edges+=int(x.sum()+y.sum());
 checked+=own.size
for name,h in manifest['sourceHashes'].items():assert hashlib.sha256((R/'politics/source'/name).read_bytes()).hexdigest()==h
print(json.dumps({'localPixels':checked,'edgeInterfaces':edges,'sourceHashes':len(manifest['sourceHashes']),'result':'passed'}))
