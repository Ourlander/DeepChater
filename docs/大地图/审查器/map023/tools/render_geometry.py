"""CPU rasterization of actual old/new geometry; same camera and face lighting."""
import sys,json,math
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from numba import njit
R=Path(__file__).resolve().parents[1]; TMP=Path(sys.argv[1]);W,H=1050,680
@njit(cache=True)
def raster(points,tris,colors,img,depth):
 H,W=depth.shape
 for ti in range(len(tris)):
  ia,ib,ic=tris[ti];a,b,c=points[ia],points[ib],points[ic];den=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
  if abs(den)<1e-8:continue
  for y in range(max(0,int(math.floor(min(a[1],b[1],c[1])))),min(H-1,int(math.ceil(max(a[1],b[1],c[1]))))+1):
   for x in range(max(0,int(math.floor(min(a[0],b[0],c[0])))),min(W-1,int(math.ceil(max(a[0],b[0],c[0]))))+1):
    l=((b[1]-c[1])*(x+.5-c[0])+(c[0]-b[0])*(y+.5-c[1]))/den;k=((c[1]-a[1])*(x+.5-c[0])+(a[0]-c[0])*(y+.5-c[1]))/den;j=1-l-k
    if min(l,k,j)<-1e-7:continue
    zz=l*a[2]+k*b[2]+j*c[2]
    if zz<=depth[y,x]:continue
    depth[y,x]=zz;img[y,x]=colors[ti]
fontpath='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc';f=lambda n:ImageFont.truetype(fontpath,n,index=2)
for a in TMP.glob('*.json'):
 n=a.stem;m=json.loads(a.read_text());yaw=.18;pitch=1.15;r=np.array([math.cos(yaw),0,-math.sin(yaw)]);z=np.array([math.sin(yaw)*math.cos(pitch),math.sin(pitch),math.cos(yaw)*math.cos(pitch)]);up=np.cross(z,r);scale=W/m['span'];origin=np.array([m['cx'],m['cy'],m['cz']]);can=Image.new('RGB',(2*W+20,H+125),'#202c29');d=ImageDraw.Draw(can);title='意大利中部' if n=='Lazio' else '低地地区南部';d.text((16,10),title+' · 50地图公里视野 · 同一相机与几何光照',font=f(28),fill='#eee1c4');
 for i,kind in enumerate(['old','new']):
  v=np.fromfile(TMP/(n+'_'+kind+'.pos'),'<f4').reshape(-1,3);tri=np.fromfile(TMP/(n+'_'+kind+'.idx'),'<u4').reshape(-1,3);a,b,c=v[tri[:,0]],v[tri[:,1]],v[tri[:,2]];norm=np.cross(b-a,c-a);norm/=np.maximum(1e-9,np.linalg.norm(norm,axis=1))[:,None];norm=np.where(norm[:,1:2]<0,-norm,norm);light=np.array([-.46,.77,-.43]);light/=np.linalg.norm(light);shade=np.clip(.64+.45*(norm@light),.48,1.08);h=(a[:,1]+b[:,1]+c[:,1])/3/m['scale']*1000;w=np.clip(h/2000,0,1);color=np.array([117,141,94])*(1-w[:,None])+np.array([153,143,125])*w[:,None];color=np.clip(color*shade[:,None],0,255).astype('uint8');p=v-origin;pts=np.column_stack([W/2+p@r*scale,H/2-p@up*scale,p@z]);img=np.zeros((H,W,3),np.uint8);img[:]=[49,72,77];depth=np.full((H,W),-1e10,np.float32);raster(pts,tri,color,img,depth);can.paste(Image.fromarray(img),(i*(W+20),85));d.text((16+i*(W+20),51),'MAP-005 · 1.53 地图km 原网格' if i==0 else 'MAP-006 · 最细 0.382 地图km 局部网格',font=f(21),fill='#ded9ca');
 d.text((16,H+92),'真实旧高程恢复与重采样；未下载新30m测量数据 · 中性几何光照 · 12倍高度夸张 · CPU离线渲染',font=f(19),fill='#e9dfc8');can.save(R/(n+'_Geometry.jpg'),quality=94,subsampling=0);print(n,'done')
