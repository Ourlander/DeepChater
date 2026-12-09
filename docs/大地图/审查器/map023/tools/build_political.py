"""Raster IDs for display only. Source geometry is mixed date, not 1450 legal boundaries."""
import json, hashlib, math
from pathlib import Path
import numpy as np
from PIL import Image
from shapely.geometry import Polygon, box
from shapely.ops import unary_union
from shapely import make_valid
from rasterio.features import rasterize
from affine import Affine
R=Path(__file__).resolve().parents[1]; S=R/'politics/source'; O=R/'politics'
read=lambda p:json.loads(p.read_text())
m=read(R/'data/manifest.json'); p=m['projection']; W,H=6144,3840
scale=Affine(m['widthKm']/W,0,0,0,m['depthKm']/H,0)
bounds=box(0,0,m['widthKm'],m['depthKm'])
def project(lon,lat):
 phi=math.radians(lat); th=p['n']*math.radians(lon-15); q=math.tan(math.pi/4-phi/2)/((1-p['E']*math.sin(phi))/(1+p['E']*math.sin(phi)))**(p['E']/2); r=p['A']*p['F']*q**p['n'];return ((r*math.sin(th)-p['x0'])/1000,(p['y1']-(p['rho0']-r*math.cos(th)))/1000)
def polygon(ring):
 if len(ring)<3:return None
 a=make_valid(Polygon([project(*v) for v in ring]));return a if not a.is_empty and a.area>0 else None
def shape(rings):
 a=[v for r in rings if (v:=polygon(r)) is not None];return unary_union(a).intersection(bounds) if a else Polygon()
land=np.asarray(Image.open(R/'data/land_mask.png').convert('L').resize((W,H),Image.Resampling.NEAREST))>=128
legacy=read(S/'legacy_geometry.json'); pol=read(S/'polities.json'); byid={a['id']:a for a in pol}; records=[None]; own=np.zeros((H,W),np.uint8); conflict=np.zeros_like(own,dtype=bool)
for a in legacy['polities']:
 g=shape(a['rings']); idx=len(records); b=byid[a['id']]; rec=dict(index=idx,id=a['id'],name=b['name'],legacyName=a['name'],color=b['color'],status='旧底稿：混合年代，未验证边界',label=None)
 if not g.is_empty:
  mask=rasterize([(g,1)],out_shape=(H,W),transform=scale,dtype='uint8').astype(bool)&land
  conflict|=mask&(own!=0);own[mask&(own==0)]=idx
  # anchor within largest component, with its label area for zoom prioritization
  parts=[v for v in getattr(g,'geoms',[g]) if v.area>0]; big=max(parts,key=lambda v:v.area) if parts else g; pt=big.representative_point();rec['label']=[pt.x,pt.y];rec['area']=round(big.area)
 records.append(rec)
own[conflict]=255
cells=read(S/'simulation_cells.json'); local=read(S/'local_simulation_regions.json'); tables={}; rasters={}
for level,items in [('l1',[a for a in cells if a['level']==1]),('l2',[a for a in cells if a['level']==2]),('local',local)]:
 shapes=[]; rows=[None]
 for a in items:
  g=shape(a['rings'] if level=='local' else [a['cell']]);i=len(rows);rows.append(dict(index=i,id=a['id'],name=a['name'],legacyOwner=a.get('legacyOwner'),status='艺术化计算区 / 非历史行政领地',enabledForPoliticalRules=False));
  if not g.is_empty: shapes.append((g,i))
 # Mark overlaps rather than awarding territory: additive coverage count + raster ID.
 from rasterio.enums import MergeAlg
 arr=rasterize(shapes,out_shape=(H,W),transform=scale,dtype='uint16');cnt=rasterize([(g,1) for g,_ in shapes],out_shape=(H,W),transform=scale,dtype='uint16',merge_alg=MergeAlg.add);arr[(cnt>1)|~land]=0
 rasters[level]=arr;tables[level]=rows
 print(level,len(rows)-1,'pixels',int(np.count_nonzero(arr)), 'overlap pixels',int(np.count_nonzero((cnt>1)&land)),flush=True)
# Data textures: no color-space correction, nearest filtering. Preserve source raster north-up.
a=rasters['l1'];b=rasters['l2'];c=rasters['local'];Image.fromarray(np.stack([own,a%256,a//256],axis=-1).astype('uint8')).save(O/'political_ids.png',optimize=True);Image.fromarray(np.stack([b%256,b//256,c],axis=-1).astype('uint8')).save(O/'district_ids.png',optimize=True)
ss=read(S/'settlements.json'); reviewed=[dict(id=a['id'],name=a['name'],x=project(a['lon'],a['lat'])[0],z=project(a['lon'],a['lat'])[1],controller=a['controller'],legalOwner=a['legalOwner'],sources=a['sources'],note=a['note']) for a in ss if a['controller'] is not None and a['review']!='pending']
for rec in reviewed:rec['color']=byid[rec['controller']]['color'];rec['controllerName']=byid[rec['controller']]['name']
meta=dict(width=W,height=H,widthKm=m['widthKm'],depthKm=m['depthKm'],polities=records,regions=tables,reviewed=reviewed,referenceDate='1450-09-01',releaseReady=False,stats=dict(landPixels=int(land.sum()),assignedPixels=int(np.count_nonzero((own!=0)&(own!=255))),unknownPixels=int(np.count_nonzero(land&(own==0))),overlapPixels=int(conflict.sum())),sourceHashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in S.glob('*.json')})
(O/'metadata.json').write_text(json.dumps(meta,ensure_ascii=False,separators=(',',':')));print(meta['stats'],len(reviewed),flush=True)
