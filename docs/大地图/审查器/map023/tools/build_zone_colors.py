"""Build render-only adjacent-district color assignments from existing ID maps.
No source IDs or polygons are changed. Emit palette indices for art_profile.js.
"""
import json,re
from pathlib import Path
import numpy as np
from PIL import Image
root=Path(__file__).resolve().parents[1]
colors=['#bfa569','#a77083','#729ca7','#879a61','#bd8560','#9a92bc','#5e9985','#c2b88c','#a9715e','#7e92bb','#a2aa78','#b78eaa']
rgb=np.array([[int(c[i:i+2],16) for i in (1,3,5)] for c in colors],float)
dist=np.linalg.norm(rgb[:,None,:]-rgb[None,:,:],axis=2)
graph={}
def scan(p,d,level):
 a=np.asarray(Image.open(root/p)); b=np.asarray(Image.open(root/d)); zone=(a[:,:,1].astype(np.int32)+256*a[:,:,2].astype(np.int32)) if level==1 else (b[:,:,0].astype(np.int32)+256*b[:,:,1].astype(np.int32));
 if level==3: zone=np.where(b[:,:,2]>0,4096+b[:,:,2].astype(np.int32),zone)
 zone=np.where((a[:,:,0]>0)&(a[:,:,0]<255),zone,0)
 if level==1: zone=np.where(zone>0,zone+4608,0)
 for k in np.unique(zone):
  if k:graph.setdefault(int(k),set())
 for x,y in [(zone[:,:-1],zone[:,1:]),(zone[:-1,:],zone[1:,:])]:
  m=(x!=y)&(x!=0)&(y!=0); pairs=np.unique(np.minimum(x[m],y[m]).astype(np.int64)*8192+np.maximum(x[m],y[m]))
  for v in pairs:
   a,b=divmod(int(v),8192);graph[a].add(b);graph[b].add(a)
for l in (1,2,3):scan('politics/political_ids.png','politics/district_ids.png',l)
for p in json.loads((root/'politics/detail/manifest.json').read_text())['patches']:
 for l in (2,3):scan(p['paths']['pol'],p['paths']['district'],l)
assigned={};usage=[0]*len(colors)
while len(assigned)<len(graph):
 k=max((x for x in graph if x not in assigned),key=lambda x:(len({assigned[y] for y in graph[x] if y in assigned}),len(graph[x]),-x)); used=[assigned[y] for y in graph[k] if y in assigned]; j=max(range(len(colors)),key=lambda j:(min([dist[j,v] for v in used] or [1000]),-usage[j],-j));assigned[k]=j;usage[j]+=1
indices=[-1]*5632
for k,v in assigned.items():indices[k]=v
edges=[(k,y) for k,g in graph.items() for y in g if k<y]; same=sum(assigned[k]==assigned[y] for k,y in edges); assert not same
out={'colors':colors,'indices':indices,'zones':len(assigned),'adjacencies':len(edges),'sameColorAdjacencies':same,'minimumRGBDistance':round(min(dist[assigned[k],assigned[y]] for k,y in edges),2)}
(root/'politics/zone_colors.json').write_text(json.dumps(out,separators=(',',':'))+'\n')
p=root/'art_profile.js';s=p.read_text();line='const districtPalette='+json.dumps(out,separators=(',',':'))+';';s=re.sub(r'^const districtPalette=.*?;$',line,s,flags=re.M) if 'const districtPalette=' in s else s.replace('const anchors=[',line+'\nconst anchors=[');p.write_text(s)
print({k:v for k,v in out.items() if k not in ('colors','indices')})
