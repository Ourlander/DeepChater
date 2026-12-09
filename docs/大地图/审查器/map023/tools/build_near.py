"""Rebuild a parent tile with native DEM and optional local georeferenced DEM.
No synthetic elevation. Outer boundary matches existing parent coarse lattice.
Usage: python tools/build_near.py [--geotiff FILE --parent X_Z --source-name NAME --nominal-m METRES]
"""
import argparse, hashlib, json
from pathlib import Path
import numpy as np
from scipy.ndimage import map_coordinates
from PIL import Image
R=Path(__file__).resolve().parents[1]; M=json.loads((R/'data/manifest.json').read_text()); N=1024
W,D=M['widthKm'],M['depthKm']; X,Z=M['tilesX'],M['tilesZ']; P=M['projection']; native=json.loads((R/'native_dem/manifest.json').read_text()); out=R/'near'; out.mkdir(exist_ok=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def smooth(t):
 t=np.clip(t,0,1);return t*t*(3-2*t)
def sample(a,u,v):return map_coordinates(a,[v*(a.shape[0]-1),u*(a.shape[1]-1)],order=1,mode='nearest')
def parent_grid(x,z):
 q=np.linspace(0,1,N+1);u,v=np.meshgrid((x+q)/X,(z+q)/Z);return q,u,v

def warp_geotiff(path,x,z,n=N):
 import rasterio
 from rasterio.warp import reproject, Resampling
 from rasterio.transform import from_origin
 # Original project Lambert conformal conic: 35/65 standard parallels, 50N origin, 15E central meridian.
 crs='+proj=lcc +lat_1=35 +lat_2=65 +lat_0=50 +lon_0=15 +datum=WGS84 +units=m +no_defs'
 # Native F/rho0 are standard LCC constants multiplied by n (original generator omitted /n in F).
 # Preserve map geometry; convert native x/y and sample spacing to standard LCC metres for GDAL.
 k=P['n'];dx=W*1000/X/n/k;dy=D*1000/Z/n/k;left=(P['x0']+x*W*1000/X)/k;top=(P['y1']-z*D*1000/Z)/k
 dest=np.full((n+1,n+1),np.nan,np.float32)
 with rasterio.open(path) as src:
  if not src.crs:raise ValueError('GeoTIFF requires source CRS')
  if src.count!=1:raise ValueError('Use a single elevation band in metres')
  reproject(source=rasterio.band(src,1),destination=dest,src_nodata=src.nodata,dst_nodata=np.nan,dst_crs=crs,dst_transform=from_origin(left-dx/2,top+dy/2,dx,dy),resampling=Resampling.bilinear)
 return dest

def build(x,z,external=None):
 q,u,v=parent_grid(x,z); uu,vv=np.meshgrid(q,q)
 parent=np.fromfile(R/'data/tiles'/f'{x}_{z}.i16',dtype='<i2').reshape(257,257)
 old=sample(parent.astype(np.float32),uu,vv); h=old.copy(); source=[]; coverage=np.zeros_like(h)
 for t in native['tiles'][1:]:
  a,b,c,d=t['rect']; hit=(u>=a)&(u<=c)&(v>=b)&(v<=d)
  if not hit.any():continue
  f=R/'native_dem'/t['file'];assert sha(f)==t['sha256'];raw=np.fromfile(f,dtype='<f4').reshape(t['h'],t['w']);assert np.isfinite(raw).all()
  ix=np.where(hit); us=u[ix];vs=v[ix]; vals=sample(raw,(us-a)/(c-a),(vs-b)/(d-b)); edge=np.minimum.reduce([(us-a)*W,(c-us)*W,(vs-b)*D,(d-vs)*D]); weight=smooth(edge/(8 if t['name']=='italy_z9' else 3)); h[ix]+=weight*(vals-h[ix]); coverage[ix]=np.maximum(coverage[ix],weight)
  source.append(dict(name=t['name'],rect=t['rect'],spacingKm=t['spacingKm'],sha256=t['sha256']))
 if external:
  path,name,nominal=external;vals=warp_geotiff(path,x,z);valid=np.isfinite(vals)&(vals>=-500)&(vals<=9000)
  if not valid.any():raise ValueError('No valid elevation samples in selected parent')
  from scipy.ndimage import distance_transform_edt
  weight=smooth(distance_transform_edt(valid,sampling=(D/Z/N,W/X/N))/3);weight[~valid]=0
  h=np.where(valid,h+weight*(vals-h),h);coverage=np.maximum(coverage,weight);source.append(dict(name=name,nominalMetres=nominal,sha256=sha(path),validFraction=float(valid.mean()),note='User-declared source resolution; warped to output grid. Units must be metres; verify vertical datum.'))
 # Reuse existing land mask; it is still only as accurate as prior coastline data.
 mask=np.asarray(Image.open(R/'data/land_mask.png').convert('L'),np.float32)/255
 h=np.where(sample(mask,u,v)>=.5,h,0)
 edge=np.minimum.reduce([uu*W/X,(1-uu)*W/X,vv*D/Z,(1-vv)*D/Z]); w=smooth(edge/12);h=old+w*(h-old)
 a=np.rint(np.clip(h,0,32767)).astype('<i2');a[0,:]=np.rint(old[0,:]);a[-1,:]=np.rint(old[-1,:]);a[:,0]=np.rint(old[:,0]);a[:,-1]=np.rint(old[:,-1]);
 f=out/f'{x}_{z}.i16';a.tofile(f)
 return dict(id=f'{x}_{z}',x=x,z=z,file=f'near/{f.name}',segments=N,spacingKm=[W/X/N,D/Z/N],standardProjectedSpacingM=[W/X/N/P['n']*1000,D/Z/N/P['n']*1000],sources=source,sha256=sha(f),changedSamples=int(np.count_nonzero(a!=np.rint(old))),meanAbsChangeM=float(np.abs(a-old).mean()),maxAbsChangeM=float(np.abs(a-old).max()))

def main():
 p=argparse.ArgumentParser();p.add_argument('--geotiff',type=Path);p.add_argument('--parent');p.add_argument('--source-name');p.add_argument('--nominal-m',type=float);a=p.parse_args(); mf=out/'manifest.json'
 if a.geotiff:
  if not a.parent or not a.source_name or not a.nominal_m or a.nominal_m<=0: p.error('GeoTIFF requires parent, source name and nominal-m')
  x,z=map(int,a.parent.split('_'));assert 0<=x<X and 0<=z<Z
  data=json.loads(mf.read_text()) if mf.exists() else {'version':1,'subdivision':4,'parents':[]};item=build(x,z,(a.geotiff,a.source_name,a.nominal_m));data['parents']=[r for r in data['parents'] if r['id']!=item['id']]+[item]
 else:
  ids=set()
  for t in native['tiles'][1:]:
   a,b,c,d=t['rect'];ids.update((x,z) for x in range(int(a*X),int(np.ceil(c*X))) for z in range(int(b*Z),int(np.ceil(d*Z))))
  data=dict(version=1,subdivision=4,parents=[build(x,z) for x,z in sorted(ids)])
 mf.write_text(json.dumps(data,ensure_ascii=False,indent=2)); print(json.dumps([(x['id'],x['changedSamples']) for x in data['parents']]))
if __name__=='__main__':main()
