"""Deterministic symbolic agricultural atlas. No changes to geography/land use.
2048 texels / 14 legacy map km; field boundaries and rows deliberately exaggerated.
"""
from pathlib import Path
import json, numpy as np
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter
from PIL import Image, ImageDraw, ImageFont
R=Path(__file__).resolve().parents[1]; D=R/'landscape'; N=2048; side=14; rng=np.random.default_rng(145019)
seeds=(np.array([(i,j) for j in range(side) for i in range(side)])+rng.uniform(.12,.88,(side*side,2)))/side
# Periodic warped Voronoi boundaries; shared world-aligned edges.
y,x=np.meshgrid((np.arange(N,dtype=np.float32)+.5)/N,(np.arange(N,dtype=np.float32)+.5)/N,indexing='ij')
xx=(x+.012*np.sin(2*np.pi*(3*y+x))+.005*np.sin(2*np.pi*(8*y-2*x)))%1
yy=(y+.009*np.sin(2*np.pi*(2*x-y))+.004*np.cos(2*np.pi*(7*x+3*y)))%1
v,ids=cKDTree(seeds,boxsize=1).query(np.stack([xx,yy],axis=-1),k=2,workers=2); i=ids[:,:,0]; edge=(v[:,:,1]-v[:,:,0]).astype(np.float32); del v,ids,xx,yy
kind=rng.choice(4,len(seeds),p=[.38,.29,.21,.12]); kind[:4]=np.arange(4)
# cereal, meadow, vineyard-like rows, orchard-like crowns. Crop species not asserted.
pal=np.array([[190,167,87],[111,148,76],[144,150,73],[161,154,99]],np.float32)
shade=rng.uniform(-14,14,(len(seeds),1)); color=(pal[kind]+shade)[i].astype(np.float32)
a=rng.uniform(0,np.pi,len(seeds)); dx=(x-seeds[i,0]+.5)%1-.5; dy=(y-seeds[i,1]+.5)%1-.5; p=dx*np.cos(a[i])+dy*np.sin(a[i]); q=-dx*np.sin(a[i])+dy*np.cos(a[i]); k=kind[i]
# Deliberately broadened graphic motifs so they survive strategic zoom.
rows=np.cos(2*np.pi*p*rng.uniform(100,160,len(seeds))[i]); grain=np.cos(2*np.pi*p*245)
color+=(np.where(k==0,grain*10,np.where(k==1,3*np.sin(q*155),0)))[:,:,None]
vr=np.clip((rows+.25)*1.4,0,1); weight=(k==2)*vr*.73;color=color*(1-weight[:,:,None])+np.array([68,106,49],np.float32)*weight[:,:,None]
# Orchard crowns in paired rows, with a shaded side, not additional 3D forest trees.
px=(p*115+.5)%1-.5;py=(q*100+.5)%1-.5;dist=np.sqrt((px/.33)**2+(py/.33)**2); crown=np.clip((1.1-dist)*4,0,1)*(k==3);color=color*(1-crown[:,:,None])+np.array([66,100,57],np.float32)*crown[:,:,None]
# Narrow unplanted margins and selected hedge banks. All colors are baked albedo, not lighting.
gap=np.clip((edge-.0011)/.0026,0,1);margin=np.array([105,124,66],np.float32);color=color*gap[:,:,None]+margin*(1-gap[:,:,None]); noise=gaussian_filter(rng.normal(0,1,(N,N)).astype(np.float32),1.4,mode='wrap')*7;color+=noise[:,:,None]
im=Image.fromarray(np.clip(color,0,255).astype(np.uint8)); im.save(D/'fields.png')
meta={'seed':145019,'dimensions':[N,N],'repeatMapKm':14,'parcelsPerRepeat':len(seeds),'classes':dict(zip(['cereal','pasture','vineyard_like','orchard_like'],np.bincount(kind,minlength=4).tolist())),'historicalLandUse':False,'note':'Symbolic agriculture. Periodic texture; no individual historical parcel, crop, farm owner or production data. Rows/crowns enlarged for legibility.'}; (D/'farm_art.json').write_text(json.dumps(meta,indent=2))
# Small atlas reference, not a map screenshot.
canvas=Image.new('RGB',(1050,1080),'#26332c');canvas.paste(im.resize((1010,1010),Image.Resampling.LANCZOS),(20,48));d=ImageDraw.Draw(canvas);f=ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',23,index=2);d.text((20,8),'MAP-019 农业材质图集 · 艺术化田块（非真实地籍）',font=f,fill='#f0e5ce');canvas.save(R/'Farm_Atlas.jpg',quality=94,subsampling=0)
print(meta)
