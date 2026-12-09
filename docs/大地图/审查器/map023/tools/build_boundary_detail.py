"""Direct local rerasterization of inherited vector data; display only."""
import json,math
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt
from rasterio.features import rasterize
from rasterio.enums import MergeAlg
from affine import Affine
from shapely.geometry import Polygon,box
from shapely.ops import unary_union
from shapely import make_valid
R=Path(__file__).resolve().parents[1]; S=R/'politics/source'; O=R/'politics/detail'; O.mkdir(exist_ok=True)
read=lambda p:json.loads(p.read_text()); m=read(R/'data/manifest.json'); p=m['projection']; meta=read(R/'politics/metadata.json'); legacy=read(S/'legacy_geometry.json'); cells=read(S/'simulation_cells.json'); local=read(S/'local_simulation_regions.json')
def project(lon,lat):
 phi=math.radians(lat); th=p['n']*math.radians(lon-15); q=math.tan(math.pi/4-phi/2)/((1-p['E']*math.sin(phi))/(1+p['E']*math.sin(phi)))**(p['E']/2); r=p['A']*p['F']*q**p['n']; return ((r*math.sin(th)-p['x0'])/1000,(p['y1']-(p['rho0']-r*math.cos(th)))/1000)
def shape(rings):
 a=[]
 for ring in rings:
  if len(ring)>=3:
   g=make_valid(Polygon([project(*v) for v in ring]));
   if not g.is_empty and g.area>0:a.append(g)
 return unary_union(a) if a else Polygon()
levels={'owner':[(shape(a['rings']),i+1) for i,a in enumerate(legacy['polities'])], 'l1':[(shape([a['cell']]),i+1) for i,a in enumerate(b for b in cells if b['level']==1)],'l2':[(shape([a['cell']]),i+1) for i,a in enumerate(b for b in cells if b['level']==2)],'local':[(shape(a['rings']),i+1) for i,a in enumerate(local)]}
land=np.asarray(Image.open(R/'data/land_mask.png').convert('L')); H,W=land.shape; N=2048
# Distances at half-grid interfaces, quantized in quarter texels.
def distance(a):
 h,w=a.shape; e=np.ones((2*h+1,2*w+1),bool); v=a[:,:-1]!=a[:,1:]; q=a[:-1,:]!=a[1:,:]
 if not (v.any() or q.any()):return np.full(a.shape,255,np.uint8)
 e[1::2,2:-1:2]&=~v; e[2:-1:2,1::2]&=~q
 e[:-1:2,2:-1:2]&=~v; e[2::2,2:-1:2]&=~v
 e[2:-1:2,:-1:2]&=~q; e[2:-1:2,2::2]&=~q
 return np.rint(np.clip(distance_transform_edt(e)[1::2,1::2]*2,0,255)).astype(np.uint8)
patches=[]
for name,lon,lat,size,maxspan in [('tuscany',11,43.7,320,180),('lakes',9.45,47.65,240,140),('florence',11.25,43.77,80,50)]:
 cx,cz=project(lon,lat); x,z=cx-size/2,cz-size/2; rect=[x,z,x+size,z+size]; b=box(*rect); step=size/N; tr=Affine(step,0,x,0,step,z)
 ix=np.clip(((x+(np.arange(N)+.5)*step)/m['widthKm']*W).astype(int),0,W-1); iz=np.clip(((z+(np.arange(N)+.5)*step)/m['depthKm']*H).astype(int),0,H-1); lm=land[np.ix_(iz,ix)]>=128
 arrays={}; counts={}
 for lev,items in levels.items():
  pairs=[(g,i) for g,i in items if not g.is_empty and g.intersects(b)]; a=rasterize(pairs,out_shape=(N,N),transform=tr,dtype='uint16') if pairs else np.zeros((N,N),np.uint16); cnt=rasterize([(g,1) for g,_ in pairs],out_shape=(N,N),transform=tr,dtype='uint16',merge_alg=MergeAlg.add) if pairs else np.zeros_like(a); a[~lm]=0;a[(cnt>1)&lm]=255 if lev=='owner' else 0; arrays[lev]=a; counts[lev]={'sourceShapes':len(pairs),'assignedPixels':int(np.count_nonzero(a)),'overlapPixels':int(np.count_nonzero((cnt>1)&lm))}
 a,c,d,l=[arrays[k] for k in ['owner','l1','l2','local']]; effective=np.where(l>0,4096+l,d)
 paths={k:f'politics/detail/{name}_{k}.png' for k in ['pol','district','edge']}
 Image.fromarray(np.stack([a,c%256,c//256],-1).astype('uint8')).save(R/paths['pol'],optimize=True)
 Image.fromarray(np.stack([d%256,d//256,l],-1).astype('uint8')).save(R/paths['district'],optimize=True)
 Image.fromarray(np.stack([distance(a),distance(d),distance(effective)],-1)).save(R/paths['edge'],optimize=True)
 labels=[]
 for g,i in levels['local']:
  part=g.intersection(b)
  if not part.is_empty and part.area>0:
   pt=part.representative_point(); labels.append({'index':i,'name':meta['regions']['local'][i]['name'],'x':pt.x,'z':pt.y,'area':part.area})
 patches.append({'id':name,'boundsKm':rect,'uv':[x/m['widthKm'],1-(z+size)/m['depthKm'],size/m['widthKm'],size/m['depthKm']],'size':N,'stepKm':step,'maxSpan':maxspan,'paths':paths,'counts':counts,'labels':labels}); print(name,step,counts,flush=True)
(O/'manifest.json').write_text(json.dumps({'version':1,'status':'existing mixed-date source, display only','distanceUnits':'quarter texel, saturated at 255','patches':patches,'sourceHashes':meta['sourceHashes']},ensure_ascii=False,indent=2))
