import json,trimesh,numpy as np
from pathlib import Path
D=Path(__file__).resolve().parents[1]/'settlements';a=json.loads((D/'models.json').read_text());counts=0
for k,v in a.items():
 s=trimesh.load(D/'glb'/f'{k}.glb',force='scene',process=False);t=sum(len(g.faces) for g in s.geometry.values());assert t==v['triangles'],(k,t,v['triangles']);assert all(np.isfinite(g.vertices).all() for g in s.geometry.values());counts+=t
print('GLB roundtrip:',len(a),'assets',counts,'triangles')
