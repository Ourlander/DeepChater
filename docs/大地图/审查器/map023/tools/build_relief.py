"""Generate continuous shading normals from existing DEM; no new terrain."""
from pathlib import Path
import json,numpy as np,sys
from scipy.ndimage import gaussian_filter, map_coordinates
from PIL import Image
root=Path(__file__).resolve().parents[1]; m=json.loads((root/'data/manifest.json').read_text()); near=json.loads((root/'near/manifest.json').read_text()); N=m['segments']; nx=m['tilesX']; nz=m['tilesZ']; w=m['widthKm']; d=m['depthKm']; vs=m['verticalScale']/1000
out=root/'relief';out.mkdir(exist_ok=True)
a=None
if "--missing-only" not in sys.argv:
 a=np.empty((nz*N+1,nx*N+1),dtype=np.int16)
 for j in range(nz):
  for i in range(nx):
   b=np.fromfile(root/f'data/tiles/{i}_{j}.i16','<i2').reshape(N+1,N+1)
   a[j*N:j*N+N+1,i*N:i*N+N+1]=b
lakes=json.loads((root/'landscape/lake_surfaces.json').read_text())
def corrected(h,x0,z0,dx,dz):
 h=h.astype('float32').copy()
 for l in lakes:
  if not l.get('shoreCorrection') or not l.get('shoreBlendMapKm',0)>0:continue
  r=l['shoreBlendMapKm'];b=l['bounds']; x1=max(0,int(np.floor((b[0]-r-x0)/dx)));x2=min(h.shape[1],int(np.ceil((b[2]+r-x0)/dx))+1);z1=max(0,int(np.floor((b[1]-r-z0)/dz)));z2=min(h.shape[0],int(np.ceil((b[3]+r-z0)/dz))+1)
  if x1>=x2 or z1>=z2:continue
  xx,zz=np.meshgrid(x0+np.arange(x1,x2)*dx,z0+np.arange(z1,z2)*dz);inside=np.zeros(xx.shape,bool);dist=np.full(xx.shape,np.inf);p=l['outline']
  for A,B in zip(p,p[1:]+p[:1]):
   ax,az=A;bx,bz=B;vx=bx-ax;vz=bz-az;den=vx*vx+vz*vz;t=np.clip(((xx-ax)*vx+(zz-az)*vz)/max(den,1e-12),0,1);dist=np.minimum(dist,np.hypot(xx-ax-t*vx,zz-az-t*vz))
   if vz:inside^=((az>zz)!=(bz>zz))&(xx<vx*(zz-az)/vz+ax)
  u=np.where(inside,0,np.clip(dist/r,0,1));q=1-u*u*(3-2*u);target=l['surfaceApproxM']-.035/vs;h[z1:z2,x1:x2]=h[z1:z2,x1:x2]*(1-q)+target*q
 return h

def make(h,x0,z0,dx,dz,width,height,path):
 h=corrected(h,x0,z0,dx,dz); s=gaussian_filter(h,.85,mode='nearest'); gz,gx=np.gradient(s*vs,dz,dx); inv=1/np.sqrt(1+gx*gx+gz*gz); v=np.stack([-gx*inv,inv,-gz*inv],axis=-1)
 yy,xx=np.meshgrid((np.arange(height)+.5)*(h.shape[0]-1)/height,(np.arange(width)+.5)*(h.shape[1]-1)/width,indexing='ij');coords=[yy,xx]
 img=np.stack([map_coordinates(v[:,:,k],coords,order=1,mode='nearest') for k in range(3)],axis=-1);img/=np.maximum(1e-8,np.linalg.norm(img,axis=-1,keepdims=True));assert np.isfinite(img).all() and img[:,:,1].min()>0
 Image.fromarray(np.rint((img*.5+.5)*255).astype('uint8')).save(path,optimize=True)
 print(path.name,width,height,flush=True)
if a is not None:make(a,0,0,w/(nx*N),d/(nz*N),4096,2560,out/'europe.png')
del a
parents=[]
for p in near['parents']:
 if '--missing-only' in sys.argv and (out/(p['id']+'.png')).exists():parents.append(p['id']);continue
 n=p['segments'];b=np.fromfile(root/p['file'],'<i2').reshape(n+1,n+1);dx=w/nx/n;dz=d/nz/n
 make(b,p['x']*w/nx,p['z']*d/nz,dx,dz,1024,1024,out/(p['id']+'.png'));parents.append(p['id'])
(out/'manifest.json').write_text(json.dumps({'globalSize':[4096,2560],'parentSize':[1024,1024],'parents':parents,'filterSigmaSamples':.85,'data':'MAP-012 unchanged elevation; artistic shading only'},indent=2))
