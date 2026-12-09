"""Render the actual MAP-004 LOD mesh with old material and CPU approximation of MAP-005 shader.
No GPU; mip level approximated from view span, not GPU derivatives. Identical camera for both.
"""
import json,sys,math
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from numba import njit
from scipy.ndimage import map_coordinates
root=Path(__file__).resolve().parents[1]; views=Path(sys.argv[1]);m=json.loads((root/'data/manifest.json').read_text()); W,H=1200,760
@njit(cache=True)
def raster(points,tris,uv,buf,depth):
 H,W=depth.shape
 for t in tris:
  ia,ib,ic=t;a,b,c=points[ia],points[ib],points[ic];den=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1]);
  if abs(den)<1e-8:continue
  for y in range(max(0,int(math.floor(min(a[1],b[1],c[1])))),min(H-1,int(math.ceil(max(a[1],b[1],c[1]))))+1):
   for x in range(max(0,int(math.floor(min(a[0],b[0],c[0])))),min(W-1,int(math.ceil(max(a[0],b[0],c[0]))))+1):
    l=((b[1]-c[1])*(x+.5-c[0])+(c[0]-b[0])*(y+.5-c[1]))/den;k=((c[1]-a[1])*(x+.5-c[0])+(a[0]-c[0])*(y+.5-c[1]))/den;j=1-l-k
    if min(l,k,j)<-1e-7:continue
    zz=l*a[2]+k*b[2]+j*c[2]
    if zz<=depth[y,x]:continue
    depth[y,x]=zz;buf[y,x,0]=l*uv[ia,0]+k*uv[ib,0]+j*uv[ic,0];buf[y,x,1]=l*uv[ia,1]+k*uv[ib,1]+j*uv[ic,1]
def linear(c):return np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
def srgb(c):return np.where(c<=.0031308,c*12.92,1.055*np.maximum(c,0)**(1/2.4)-.055)
def smooth(a,b,x):t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
def sample(im,u,v,wrap=False):
 h,w=im.shape[:2]; x=u*w-.5;y=v*h-.5
 if im.ndim==2:return map_coordinates(im,[y,x],order=1,mode='grid-wrap' if wrap else 'nearest')
 return np.stack([map_coordinates(im[:,:,c],[y,x],order=1,mode='grid-wrap' if wrap else 'nearest') for c in range(im.shape[2])],axis=-1)
old=linear(np.asarray(Image.open(root/'data/relief.jpg').convert('RGB'),dtype=np.float32)/255);new=linear(np.asarray(Image.open(root/'data/land_color.png').convert('RGB'),dtype=np.float32)/255);mask=np.asarray(Image.open(root/'data/land_mask.png'),dtype=np.float32)/255;detail=Image.open(root/'data/detail.png').convert('RGB');sea=linear(np.array([0x35,0x59,0x68])/255)
font='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc';f=lambda n:ImageFont.truetype(font,n,index=2)
for file in sorted(views.glob('*.json')):
 a=json.loads(file.read_text());n=file.stem;v=np.fromfile(views/(n+'.pos'),'<f4').reshape(-1,3);uv=np.fromfile(views/(n+'.uv'),'<f4').reshape(-1,2);uv[:,1]=1-uv[:,1];tri=np.fromfile(views/(n+'.idx'),'<u4').reshape(-1,3);yaw,pitch=a['yaw'],a['pitch'];r=np.array([math.cos(yaw),0,-math.sin(yaw)]);z=np.array([math.sin(yaw)*math.cos(pitch),math.sin(pitch),math.cos(yaw)*math.cos(pitch)]);up=np.cross(z,r);vv=v-np.array([a['cx'],0,a['cz']]);scale=W/a['span'];pts=np.column_stack([W/2+vv@r*scale,H/2-vv@up*scale,vv@z]);buf=np.zeros((H,W,2),np.float32);depth=np.full((H,W),-1e10,np.float32);raster(pts,tri,uv,buf,depth);u,t=buf[:,:,0],buf[:,:,1];x=u*m['widthKm'];y=t*m['depthKm'];original=sample(old,u,t);land=sample(mask,u,t);ground=sample(new,u,t)
 def ds(u,v,repeat):
  # approximate standard texture mip filtering at projected screen footprint
  texels=512*a['span']/W/repeat/math.sin(pitch); lod=max(0,math.log2(max(1,texels)));level=min(9,int(lod));dim=max(1,512>>level);dim2=max(1,dim//2);aa=sample(np.asarray(detail.resize((dim,dim),Image.Resampling.BOX),np.float32)/255,u,v,True);bb=sample(np.asarray(detail.resize((dim2,dim2),Image.Resampling.BOX),np.float32)/255,u,v,True);return aa+(bb-aa)*min(1,lod-level)-.5
 c=ds(x/32,y/32,32);b=ds((.8*x+.6*y)/6,(-.6*x+.8*y)/6,6);k=ds((.6*x-.8*y)/1.2,(.8*x+.6*y)/1.2,1.2);s=a['span'];wc=1-smooth(260,1100,s);wb=1-smooth(100,420,s);wk=1-smooth(45,150,s);var=.70*c[:,:,0]*wc+.52*b[:,:,0]*wb+.36*k[:,:,0]*wk;tint=.20*c[:,:,1]*wc+.15*b[:,:,1]*wb;ground*=np.clip(np.stack([1+var+tint,1+var,1+var-tint],axis=-1),.64,1.38);alpha=smooth(.18,.82,land)[:,:,None];near=sea*(1-alpha)+ground*alpha;mix=1-smooth(600,1800,s);after=original*(1-mix)+near*mix
 can=Image.new('RGB',(2*W+24,H+120),'#202c29');d=ImageDraw.Draw(can);titles={'Florence':'佛罗伦萨','Flanders':'佛兰德','Alps':'阿尔卑斯'};d.text((16,10),f'{titles[n]} · 同一地形网格 / 同一100公里镜头',font=f(28),fill='#efe3c7');d.text((16,53),'原 MAP-004：单张地表颜色图',font=f(20),fill='#d1d8c7');d.text((W+24,53),'MAP-005：独立海岸遮罩 + 多尺度艺术细节',font=f(20),fill='#d1d8c7');
 for i,color in enumerate([original,after]):
  rgb=np.rint(np.clip(srgb(color),0,1)*255).astype('uint8');rgb[depth<-1e9]=[49,72,77];can.paste(Image.fromarray(rgb),(i*(W+24),83))
 d.text((16,H+89),'同一实际 LOD 三维网格的 CPU 离线材质对比 · 非实时 GPU 截图 · 未增加真实高程精度',font=f(19),fill='#efe3c7');can.save(root/(n+'_Compare.jpg'),quality=95,subsampling=0);print(n,'comparison rendered')
