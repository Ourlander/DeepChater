"""Export an actual georeferenced elevation raster to a shared-node local lattice.
No synthetic filling. Output outside coverage is NaN and cannot be used as terrain.
This data pipeline does NOT yet stream these tiles in the strategic web viewer.
"""
import argparse,hashlib,json,math
from pathlib import Path
import numpy as np
import rasterio
from rasterio.warp import reproject,Resampling
from rasterio.transform import from_origin
from pyproj import Transformer
ROOT=Path(__file__).resolve().parents[1]
NATIVE=json.loads((ROOT/'native_dem/manifest.json').read_text())['projection']
CRS='+proj=lcc +lat_1=35 +lat_2=65 +lat_0=50 +lon_0=15 +datum=WGS84 +units=m +no_defs'

def export(src,out,lon,lat,span_km,spacing,segments,nominal,source):
 if not (0<spacing<=1000 and 0<span_km<=500 and segments in (64,128,256,512) and nominal>0 and source):raise ValueError('invalid parameters')
 out=Path(out);out.mkdir(parents=True,exist_ok=True)
 if (out/'manifest.json').exists():raise FileExistsError('Use a new output directory to avoid stale tiles')
 cx,cy=Transformer.from_crs('EPSG:4326',CRS,always_xy=True).transform(lon,lat)
 tiles=math.ceil(span_km*1000/(spacing*segments));n=tiles*segments
 if n>4096:raise ValueError('Region exceeds 4096 segments per axis; split offline into smaller windows')
 # Global anchor: every exported window has samples on the same metric lattice.
 tilewidth=spacing*segments;left=math.floor((cx-n*spacing/2)/tilewidth)*tilewidth;top=math.ceil((cy+n*spacing/2)/tilewidth)*tilewidth
 # Include the requested full centered window even after snapping to the tile lattice.
 if left+n*spacing<cx+span_km*500 or top-n*spacing>cy-span_km*500:tiles+=1;n=tiles*segments
 if n>4096:raise ValueError('Aligned extent exceeds max segments')
 h=np.full((n+1,n+1),np.nan,dtype='float32')
 with rasterio.open(src) as r:
  if not r.crs or r.count!=1:raise ValueError('Single-band DEM with CRS required')
  reproject(rasterio.band(r,1),h,src_nodata=r.nodata,dst_nodata=np.nan,dst_crs=CRS,dst_transform=from_origin(left-spacing/2,top+spacing/2,spacing,spacing),resampling=Resampling.bilinear)
 valid=np.isfinite(h)&(h>=-500)&(h<=9000);h[~valid]=np.nan
 if not valid.all():raise ValueError(f'Incomplete/invalid DEM coverage: {valid.mean():.1%}; use a larger mosaic or smaller window. No fabricated fill.')
 records=[]
 for z in range(tiles):
  for x in range(tiles):
   a=h[z*segments:z*segments+segments+1,x*segments:x*segments+segments+1];f=out/f'{int(left//tilewidth)+x}_{int(top//tilewidth)-z}.f32';a.astype('<f4').tofile(f);records.append(dict(x=x,z=z,file=f.name,sha256=hashlib.sha256(f.read_bytes()).hexdigest()))
 meta=dict(version=1,crs=CRS,source=source,sourceNominalMetres=nominal,nativeMapScale=NATIVE['n'],nativeMapOrigin={'x0':NATIVE['x0'],'y1':NATIVE['y1']},sourceSha256=hashlib.sha256(Path(src).read_bytes()).hexdigest(),spacingMetres=spacing,segments=segments,tilesX=tiles,tilesZ=tiles,westMetres=left,northMetres=top,format='float32 LE metres; node grid west-east, north-south',records=records,warning='Output spacing is not source accuracy; verify datum, units, licence and historical plausibility. No integration in MAP-006 live viewer.')
 (out/'manifest.json').write_text(json.dumps(meta,indent=2,ensure_ascii=False));return meta
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('src',type=Path);p.add_argument('out',type=Path);p.add_argument('--lon',type=float,required=True);p.add_argument('--lat',type=float,required=True);p.add_argument('--span-km',type=float,required=True);p.add_argument('--spacing',type=float,choices=[30,90,100,250],default=90);p.add_argument('--segments',type=int,default=256);p.add_argument('--nominal-m',type=float,required=True);p.add_argument('--source',required=True);a=p.parse_args();print(json.dumps(export(a.src,a.out,a.lon,a.lat,a.span_km,a.spacing,a.segments,a.nominal_m,a.source),ensure_ascii=False,indent=2))
