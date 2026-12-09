"""Render actual exported LOD mesh using CPU rasterization; no WebGL needed."""
import math,json,sys
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from numba import njit
@njit(cache=True)
def drawtri(points,tris,uv,tex,colors,img,depth,textured):
 H,W=depth.shape;th,tw=tex.shape[:2]
 for ti in range(tris.shape[0]):
  ia,ib,ic=tris[ti];a=points[ia];b=points[ib];c=points[ic];den=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1]);
  if abs(den)<1e-8:continue
  x0=max(0,int(math.floor(min(a[0],b[0],c[0]))));x1=min(W-1,int(math.ceil(max(a[0],b[0],c[0]))));y0=max(0,int(math.floor(min(a[1],b[1],c[1]))));y1=min(H-1,int(math.ceil(max(a[1],b[1],c[1]))))
  for y in range(y0,y1+1):
   for x in range(x0,x1+1):
    l=((b[1]-c[1])*(x+.5-c[0])+(c[0]-b[0])*(y+.5-c[1]))/den;k=((c[1]-a[1])*(x+.5-c[0])+(a[0]-c[0])*(y+.5-c[1]))/den;j=1-l-k
    if min(l,k,j)<-1e-7:continue
    zz=l*a[2]+k*b[2]+j*c[2]
    if zz<=depth[y,x]:continue
    depth[y,x]=zz
    if textured:
     u=l*uv[ia,0]+k*uv[ib,0]+j*uv[ic,0];vv=l*uv[ia,1]+k*uv[ib,1]+j*uv[ic,1];tx=min(tw-1,max(0,int(u*(tw-1)+.5)));ty=min(th-1,max(0,int(vv*(th-1)+.5)));txf=min(tw-1.,max(0.,u*(tw-1)));tyf=min(th-1.,max(0.,vv*(th-1)));tx0=int(txf);ty0=int(tyf);tx1=min(tw-1,tx0+1);ty1=min(th-1,ty0+1);fx=txf-tx0;fy=tyf-ty0
     for ch in range(3):img[y,x,ch]=(1-fy)*((1-fx)*tex[ty0,tx0,ch]+fx*tex[ty0,tx1,ch])+fy*((1-fx)*tex[ty1,tx0,ch]+fx*tex[ty1,tx1,ch])
    else:img[y,x]=colors[ia]

root=Path(__file__).resolve().parents[1]; views=Path(sys.argv[1]);m=json.loads((root/'data/manifest.json').read_text());tex=np.asarray(Image.open(root/'data/relief.jpg').convert('RGB'));fontpath='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'; serif='/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc'
def font(n,b=False):return ImageFont.truetype(serif if b else fontpath,n,index=2)
base=np.fromfile(root/'data/coarse.i16','<i2').reshape(m['tilesZ']*16+1,m['tilesX']*16+1)
for file in sorted(views.glob('*.json')):
 a=json.loads(file.read_text()); name=file.stem; v=np.fromfile(views/(name+'.pos'),'<f4').reshape(-1,3);uv=np.fromfile(views/(name+'.uv'),'<f4').reshape(-1,2);uv[:,1]=1-uv[:,1];tri=np.fromfile(views/(name+'.idx'),'<u4').reshape(-1,3);sw,sh=1800,1100;ss=2;ww,hh=sw*ss,sh*ss;yaw,pitch=a['yaw'],a['pitch'];r=np.array([math.cos(yaw),0,-math.sin(yaw)]);f=np.array([math.sin(yaw)*math.cos(pitch),math.sin(pitch),math.cos(yaw)*math.cos(pitch)]);up=np.cross(f,r);origin=np.array([a['cx'],0,a['cz']]);scale=ww/a['span'];
 def project(v):
  v=v-origin;return np.column_stack([ww/2+v@r*scale,hh/2-v@up*scale,v@f])
 img=np.zeros((hh,ww,3),np.uint8);img[:]=[49,72,77];depth=np.full((hh,ww),-1e10,np.float32);drawtri(project(v),tri,uv,tex,np.zeros((1,3),np.uint8),img,depth,True);can=Image.fromarray(img).resize((sw,sh),Image.Resampling.LANCZOS);del img,depth;d=ImageDraw.Draw(can);used=[]
 for c in sorted(m['cities'],key=lambda c:0 if c['kind']=='capital' else 1):
  if a['span']>1800 and c['kind']!='capital':continue
  if a['span']>450 and c['kind'] not in ['capital','city','port']:continue
  x,z=c['u']*m['widthKm'],c['v']*m['depthKm']; h=base[round(c['v']*(base.shape[0]-1)),round(c['u']*(base.shape[1]-1))]*m['verticalScale']/1000;pt=project(np.array([[x,h+3,z]]))[0];xx,yy=pt[:2]/ss
  if not(65<xx<sw-65 and 100<yy<sh-90):continue
  fnt=font(21 if c['kind']=='capital' else 16,c['kind']=='capital');b=d.textbbox((xx,yy+7),c['name'],font=fnt,anchor='mt',stroke_width=2)
  if any(b[0]<o[2]+5 and b[2]>o[0]-5 and b[1]<o[3]+4 and b[3]>o[1]-4 for o in used):continue
  used.append(b);d.ellipse((xx-3,yy-3,xx+3,yy+3),fill='#f8dc9e',outline='#383e34');d.text((xx,yy+7),c['name'],font=fnt,anchor='mt',fill='#fff0ca',stroke_width=2,stroke_fill='#2e3c32')
 title={'Europe_Overview':'欧洲大陆','Alps_Detail':'阿尔卑斯区域','Tuscany_Detail':'托斯卡纳区域','Flanders_Detail':'佛兰德区域'}[name];d.rectangle((0,0,sw,76),fill='#202c29');d.line((0,75,sw,75),fill='#a58a54',width=2);d.text((28,13),'新 纪 元',font=font(34,True),fill='#e6d7ad');d.text((245,25),title+' · 连续地形 / MAP-004',font=font(22),fill='#dcd7c5');d.text((1768,25),f"视野 {a['span']} km",font=font(20),anchor='ra',fill='#dcd7c5');d.rectangle((0,1034,sw,sh),fill='#202c29');d.line((0,1034,sw,1034),fill='#a58a54',width=2);d.text((26,1055),f"实际 LOD 网格离线渲染 · {a['triangles']:,} 三角形 · {a['refined']} 精细块 · 地形艺术化夸张",font=font(18),fill='#dcd7c5');d.text((1768,1055),'非 Unity 实机截图',font=font(18),anchor='ra',fill='#dcd7c5');can.save(root/(name+'.jpg'),quality=94);print(name,'rendered')
