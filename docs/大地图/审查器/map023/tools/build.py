"""Merge supplied DEM tiles into a continuous shared lattice. No new measured terrain."""
import sys,json,base64,hashlib
from pathlib import Path
import numpy as np
from scipy.ndimage import map_coordinates,gaussian_filter
from PIL import Image,ImageDraw
root=Path(__file__).resolve().parents[1]; src=Path(sys.argv[1]); albedo=Path(sys.argv[2]); out=root/'data'; (out/'tiles').mkdir(parents=True,exist_ok=True)
t=json.loads(src.read_text().split('=',1)[1].rstrip(';\r\n')); p=t['projection']; nx,nz,N=16,10,256; W,D=p['extentX']/1000,p['extentY']/1000
X=np.linspace(0,1,nx*N+1); Z=np.linspace(0,1,nz*N+1)
h=np.zeros((len(Z),len(X)),np.float32); source=[]; prev=None
for i,b in enumerate(t['tiles']):
 a,c,e,f=b['rect']; raw=np.frombuffer(base64.b64decode(b['data']),'<f4').reshape(b['h'],b['w']); assert np.isfinite(raw).all(); ix=np.flatnonzero((X>=a)&(X<=e)); iz=np.flatnonzero((Z>=c)&(Z<=f)); u,v=np.meshgrid((X[ix]-a)/(e-a)*(b['w']-1),(Z[iz]-c)/(f-c)*(b['h']-1)); val=map_coordinates(raw,[v,u],order=1,mode='nearest'); dx=(e-a)*W/(b['w']-1); dz=(f-c)*D/(b['h']-1)
 if i==0: h[:]=val; blend=0
 else:
  blend=16 if i in (1,3) else 3
  edge=np.minimum(np.minimum((X[ix]-a)*W,(e-X[ix])*W)[None,:],np.minimum((Z[iz]-c)*D,(f-Z[iz])*D)[:,None]); weight=np.clip(edge/blend,0,1);weight=weight*weight*(3-2*weight); old=h[np.ix_(iz,ix)]; h[np.ix_(iz,ix)]=old+(val-old)*weight
 source.append(dict(name=b['name'],rect=b['rect'],spacingKm=[dx,dz],blendKm=blend))
# Cartographic land mask aligns water color and terrain. The original land polygons
# are clipped at their survey bounds; outside them is masked, not asserted ocean.
cart=src.with_name('cartography.js'); c=json.loads(cart.read_text().split('=',1)[1].rstrip(';\r\n')); land=np.zeros(h.shape,bool)
for ring in c['land']:
 a=np.asarray(ring); phi=np.radians(a[:,1]);theta=p['n']*np.radians(a[:,0]-15);ratio=np.tan(np.pi/4-phi/2)/((1-p['E']*np.sin(phi))/(1+p['E']*np.sin(phi)))**(p['E']/2);rho=p['A']*p['F']*ratio**p['n']; px=(rho*np.sin(theta)-p['x0'])/p['extentX']*(len(X)-1);pz=(p['y1']-(p['rho0']-rho*np.cos(theta)))/p['extentY']*(len(Z)-1)
 x0=max(0,int(np.floor(px.min())));x1=min(len(X),int(np.ceil(px.max()))+1);z0=max(0,int(np.floor(pz.min())));z1=min(len(Z),int(np.ceil(pz.max()))+1)
 if x1<=x0 or z1<=z0:continue
 mask=Image.new('1',(x1-x0,z1-z0));ImageDraw.Draw(mask).polygon(list(zip(px-x0,pz-z0)),fill=1);land[z0:z1,x0:x1]^=np.asarray(mask)
h=np.where(land,h,0)
h=np.rint(np.clip(h,0,32767)).astype('<i2'); h[::16,::16].tofile(out/'coarse.i16')
for z in range(nz):
 for x in range(nx):h[z*N:z*N+N+1,x*N:x*N+N+1].tofile(out/'tiles'/f'{x}_{z}.i16')
# Reuse original artistic color, bake a consistent global directional relief. Sea remains flat.
im=Image.open(albedo).convert('RGB'); tw,th=im.size; hh=np.asarray(Image.fromarray(h.astype('float32')).resize((tw,th),Image.Resampling.BILINEAR)); dz,dx=np.gradient(gaussian_filter(hh,.75)); sx=dx/(W/(tw-1)*1000)*12; sz=dz/(D/(th-1)*1000)*12; light=(.84+.38*sx+.37*sz)/np.sqrt(1+sx*sx+sz*sz); shade=np.clip(.56+.52*light,.49,1.22); shade=np.where(hh>2,shade,1); rgb=np.clip(np.asarray(im)*shade[:,:,None],0,255).astype('uint8');Image.fromarray(rgb).save(out/'relief.jpg',quality=94,subsampling=0)
# Keep source settlement IDs and projected positions, no owner assignment.
cart=src.with_name('cartography.js'); c=json.loads(cart.read_text().split('=',1)[1].rstrip(';\r\n')); cities=[]
for q in c['cities']:
 phi=np.radians(q['lat']); theta=p['n']*np.radians(q['lon']-15); ratio=np.tan(np.pi/4-phi/2)/((1-p['E']*np.sin(phi))/(1+p['E']*np.sin(phi)))**(p['E']/2); rho=p['A']*p['F']*ratio**p['n']; u=(rho*np.sin(theta)-p['x0'])/p['extentX'];v=(p['y1']-(p['rho0']-rho*np.cos(theta)))/p['extentY'];
 if 0<=u<=1 and 0<=v<=1:cities.append(dict(id=q['id'],name=q['n'],kind=q['t'],u=float(u),v=float(v)))
m=dict(version=1,widthKm=W,depthKm=D,tilesX=nx,tilesZ=nz,segments=N,coarse=16,verticalScale=12,levels=[16,32,64,128,256],triangleBudget=650000,cacheLimit=24,sourceSha256=hashlib.sha256(src.read_bytes()).hexdigest(),projection=p,sources=source,cities=cities,notes='Merged interpolation, not new DEM. Heights nonnegative integer meters; outside source land polygons flattened (including clipped coverage); x east, z south; north at v=0. Artistic exaggeration 12x.')
(out/'manifest.json').write_text(json.dumps(m,ensure_ascii=False,indent=2)); print('built',h.shape,'tiles',nx*nz,'height',h.min(),h.max(),'cities',len(cities))
