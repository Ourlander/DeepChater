"""Synthetic fixtures test the importer only, never included as real geography."""
import tempfile,json
from pathlib import Path
import numpy as np,rasterio
from rasterio.transform import from_origin
from pyproj import Transformer
from export_hires import export,CRS
from build_near import warp_geotiff,P,W,D,X,Z
# Confirm native formula equals scaled standard LCC, using independent PROJ.
import math
forward=Transformer.from_crs('EPSG:4326',CRS,always_xy=True)
for lon in [-10,0,15,30,45]:
 for lat in [35,40,50,60,65]:
  phi=math.radians(lat);theta=P['n']*math.radians(lon-15);q=math.tan(math.pi/4-phi/2)/((1-P['E']*math.sin(phi))/(1+P['E']*math.sin(phi)))**(P['E']/2);rho=P['A']*P['F']*q**P['n'];x,y=forward.transform(lon,lat);assert abs(rho*math.sin(theta)-P['n']*x)<.01;assert abs(P['rho0']-rho*math.cos(theta)-P['n']*y)<.01
with tempfile.TemporaryDirectory() as tmp:
 t=Path(tmp);cx,cy=Transformer.from_crs('EPSG:4326',CRS,always_xy=True).transform(13.04760874792367,42.64082714368137);f=t/'fixture.tif';spacing=30;n=1400;xx=np.arange(n)[None,:];yy=np.arange(n)[:,None];a=(500+xx*.15+yy*.2).astype('float32')
 with rasterio.open(f,'w',driver='GTiff',width=n,height=n,count=1,dtype='float32',crs=CRS,transform=from_origin(cx-n*spacing/2,cy+n*spacing/2,spacing,spacing),nodata=-9999) as dst:dst.write(a,1)
 out=t/'export';m=export(f,out,13.04760874792367,42.64082714368137,10,30,128,30,'SYNTHETIC TEST ONLY');r={(x['x'],x['z']):np.fromfile(out/x['file'],'<f4').reshape(129,129) for x in m['records']};edges=0
 for (x,z),a in r.items():
  if (x+1,z) in r:assert np.array_equal(a[:,-1],r[x+1,z][:,0]);edges+=1
  if (x,z+1) in r:assert np.array_equal(a[-1,:],r[x,z+1][0,:]);edges+=1
 assert np.isfinite(list(r.values())).all()
 try:export(f,t/'bad',13.04760874792367,42.64082714368137,150,90,128,30,'SYNTHETIC TEST ONLY')
 except ValueError:pass
 else:raise AssertionError('missing coverage accepted')
 # Validate actual reprojection to parent lattice, with partial nodata expected.
 a=warp_geotiff(f,7,6);assert np.isfinite(a).any() and np.isnan(a).any()
 print(json.dumps(dict(syntheticTiles=len(r),syntheticSharedEdges=edges,coverageRejection=True,parentReprojection=True,projectionControlPoints=25)))
