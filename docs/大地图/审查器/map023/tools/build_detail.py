"""Rebuild independent land mask and periodic artistic detail maps; no new geodata."""
import sys,json
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
from scipy.ndimage import gaussian_filter, distance_transform_edt, binary_erosion
root=Path(__file__).resolve().parents[1]; d=root/'data'; m=json.loads((d/'manifest.json').read_text()); p=m['projection']
cart=Path(sys.argv[1]); c=json.loads(cart.read_text().split('=',1)[1].rstrip(';\r\n'))
w,h=8192,5120
# Rasterize polygon coverage independently of the coarse baked color. XOR matches MAP-004 ring handling.
mask=np.zeros((h,w),bool)
for ring in c['land']:
 a=np.asarray(ring); phi=np.radians(a[:,1]); theta=p['n']*np.radians(a[:,0]-15); q=np.tan(np.pi/4-phi/2)/((1-p['E']*np.sin(phi))/(1+p['E']*np.sin(phi)))**(p['E']/2); r=p['A']*p['F']*q**p['n']; x=(r*np.sin(theta)-p['x0'])/p['extentX']*(w-1);z=(p['y1']-(p['rho0']-r*np.cos(theta)))/p['extentY']*(h-1)
 x0=max(0,int(np.floor(x.min())));x1=min(w,int(np.ceil(x.max()))+1);z0=max(0,int(np.floor(z.min())));z1=min(h,int(np.ceil(z.max()))+1)
 if x1<=x0 or z1<=z0:continue
 im=Image.new('1',(x1-x0,z1-z0));ImageDraw.Draw(im).polygon(list(zip(x-x0,z-z0)),fill=1);mask[z0:z1,x0:x1]^=np.asarray(im)
Image.fromarray(mask.astype('uint8')*255).save(d/'land_mask.png',optimize=True)
# Near coast, extend interior land color to avoid blue bleed when sampling the independent mask.
base=Image.open(d/'relief.jpg').convert('RGB'); a=np.array(base); bw,bh=base.size
bm=np.asarray(Image.fromarray(mask.astype('uint8')*255).resize((bw,bh),Image.Resampling.NEAREST))>127
interior=binary_erosion(bm,iterations=2); assert interior.any()
near=distance_transform_edt(~bm)<=5
idx=distance_transform_edt(~interior,return_distances=False,return_indices=True)
extend=(~interior)&near; a[extend]=a[idx[0][extend],idx[1][extend]]
Image.fromarray(a).save(d/'land_color.png',optimize=True)
# Seamless periodic textures: toroidal filtering gives continuous texture across the wrap.
rng=np.random.default_rng(1450); size=512
def norm(a):return (a-a.mean())/(a.std()+1e-8)
def noise(s):return norm(gaussian_filter(rng.normal(size=(size,size)),s,mode='wrap'))
a=noise(22)*.45+noise(7)*.35+noise(2)*.15+noise(.6)*.05
b=noise(12)*.30+noise(4)*.4+noise(1.1)*.30
# Two independent channels: luminance and subtle hue. Avoid literal photographs or modern land use.
tex=np.stack([np.clip(.5+.19*a,0,1),np.clip(.5+.19*b,0,1),np.clip(.5+.19*noise(5),0,1)],axis=2)
Image.fromarray(np.rint(tex*255).astype('uint8')).save(d/'detail.png',optimize=True)
meta={'maskSize':[w,h],'sourceRings':len(c['land']),'sourceVertices':sum(map(len,c['land'])),'maskSpacingKm':[m['widthKm']/w,m['depthKm']/h],'baseSize':[bw,bh],'detailSize':[size,size],'worldRepeatsKm':[32,6,1.2],'seed':1450,'notes':'artistic periodic detail only; not measured terrain or 1450 land cover; mask inherits source coverage and uncertainty'}
(d/'detail_meta.json').write_text(json.dumps(meta,indent=2));print(meta)
