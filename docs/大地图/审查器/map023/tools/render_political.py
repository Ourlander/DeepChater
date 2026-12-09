from pathlib import Path
import sys
import json, math, numpy as np
from PIL import Image,ImageDraw,ImageFont
from numba import njit
from scipy.ndimage import map_coordinates
root=Path(__file__).resolve().parents[1]; views=Path(sys.argv[1]); out=root; m=json.loads((root/'data/manifest.json').read_text());W,H=2000,1200
# Reuse original CPU texture rasterizer and filtering functions without executing the comparison script.
s=(root/'tools/render_compare.py').read_text();exec(s[s.index('@njit'):s.index('for file in sorted')].replace('cache=True','cache=False'))
@njit
def buildings(points,colors,img,depth):
 H,W=depth.shape
 for ti in range(len(colors)):
  a,b,c=points[ti*3:ti*3+3];den=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
  if abs(den)<1e-8:continue
  for y in range(max(0,int(math.floor(min(a[1],b[1],c[1])))),min(H-1,int(math.ceil(max(a[1],b[1],c[1]))))+1):
   for x in range(max(0,int(math.floor(min(a[0],b[0],c[0])))),min(W-1,int(math.ceil(max(a[0],b[0],c[0]))))+1):
    l=((b[1]-c[1])*(x+.5-c[0])+(c[0]-b[0])*(y+.5-c[1]))/den;k=((c[1]-a[1])*(x+.5-c[0])+(a[0]-c[0])*(y+.5-c[1]))/den;j=1-l-k
    if min(l,k,j)<-1e-7:continue
    zz=l*a[2]+k*b[2]+j*c[2]
    if zz<=depth[y,x]:continue
    depth[y,x]=zz;img[y,x]=colors[ti]
meta=json.loads((root/'politics/metadata.json').read_text()); ids=np.asarray(Image.open(root/'politics/political_ids.png')); district=np.asarray(Image.open(root/'politics/district_ids.png')); palette=np.zeros((256,3),np.float32);palette[0]=[.27,.28,.25];palette[255]=[.49,.29,.19]
for rec in meta['polities'][1:]: palette[rec['index']]=(np.array(rec['color'])/255)**2.2
from scipy.ndimage import maximum_filter, minimum_filter
for name,title,mode in [('Europe','欧洲大陆','Political'),('Europe','欧洲大陆','Administration'),('Tuscany','托斯卡纳','Political'),('Tuscany','托斯卡纳','Administration'),('Europe','欧洲大陆','Reviewed'),('Florence','佛罗伦萨','Administration')]:
 a=json.loads((views/(name+'.json')).read_text());v=np.fromfile(views/(name+'.pos'),'<f4').reshape(-1,3);uv=np.fromfile(views/(name+'.uv'),'<f4').reshape(-1,2);uv[:,1]=1-uv[:,1];tri=np.fromfile(views/(name+'.idx'),'<u4').reshape(-1,3);yaw,pitch=a['yaw'],a['pitch'];r=np.array([math.cos(yaw),0,-math.sin(yaw)]);z=np.array([math.sin(yaw)*math.cos(pitch),math.sin(pitch),math.cos(yaw)*math.cos(pitch)]);up=np.cross(z,r);origin=np.array([a['cx'],a['cy'],a['cz']]);scale=W/a['span'];
 def project(v):
  vv=v-origin;return np.column_stack([W/2+vv@r*scale,H/2-vv@up*scale,vv@z]);
 buf=np.zeros((H,W,2),np.float32);depth=np.full((H,W),-1e10,np.float32);raster(project(v),tri,uv,buf,depth);u,t=buf[:,:,0],buf[:,:,1];x=u*m['widthKm'];y=t*m['depthKm'];original=sample(old,u,t);land=sample(mask,u,t);ground=sample(new,u,t)
 def ds(u,v,repeat):
  texels=512*a['span']/W/repeat/math.sin(pitch);lod=max(0,math.log2(max(1,texels)));level=min(9,int(lod));dim=max(1,512>>level);dim2=max(1,dim//2);aa=sample(np.asarray(detail.resize((dim,dim),Image.Resampling.BOX),np.float32)/255,u,v,True);bb=sample(np.asarray(detail.resize((dim2,dim2),Image.Resampling.BOX),np.float32)/255,u,v,True);return aa+(bb-aa)*min(1,lod-level)-.5
 c=ds(x/32,y/32,32);b=ds((.8*x+.6*y)/6,(-.6*x+.8*y)/6,6);k=ds((.6*x-.8*y)/1.2,(.8*x+.6*y)/1.2,1.2);s=a['span'];wc=1-smooth(260,1100,s);wb=1-smooth(100,420,s);wk=1-smooth(45,150,s);var=.70*c[:,:,0]*wc+.52*b[:,:,0]*wb+.36*k[:,:,0]*wk;tint=.20*c[:,:,1]*wc+.15*b[:,:,1]*wb;ground*=np.clip(np.stack([1+var+tint,1+var,1+var-tint],axis=-1),.64,1.38);alpha=smooth(.18,.82,land)[:,:,None];near=sea*(1-alpha)+ground*alpha;mix=1-smooth(600,1800,s);rgb=np.rint(np.clip(srgb(original*(1-mix)+near*mix),0,1)*255).astype('uint8');rgb[depth<-1e9]=[49,72,77]
 px=np.clip((u*meta['width']).astype(int),0,meta['width']-1);py=np.clip((t*meta['height']).astype(int),0,meta['height']-1);pp=ids[py,px];qq=district[py,px];owner=pp[:,:,0];zone=pp[:,:,1].astype('int32')+256*pp[:,:,2].astype('int32') if s>900 else qq[:,:,0].astype('int32')+256*qq[:,:,1].astype('int32');zone=np.where((s<=120)&(qq[:,:,2]>0),4096+qq[:,:,2].astype('int32'),zone)
 landvalid=(depth>-1e9)&(land>.5);rgblinear=linear(rgb.astype('float32')/255);lum=rgblinear@np.array([.299,.587,.114]);
 if mode=='Reviewed': col=rgblinear*.22+(lum[:,:,None]*.72+.055)*.78
 else:
  shade=np.where(zone>0,.93+.14*np.mod(np.sin(zone*37.71)*413.2,1),1) if mode=='Administration' else 1.;blend=.80 if mode=='Political' else .56;col=rgblinear*(1-blend)+palette[owner]*(.76+.49*np.clip(lum,0,1))[:,:,None]*np.asarray(shade)[...,None]*blend
  edge=maximum_filter(owner,size=3)!=minimum_filter(owner,size=3);ze=maximum_filter(zone,size=2)!=minimum_filter(zone,size=2)
  if mode=='Administration': col[ze]=col[ze]*.4+np.array([.11,.10,.08])*.6
  col[edge]=col[edge]*.16+np.array([.065,.045,.025])*.84
 rgb[landvalid]=np.rint(np.clip(srgb(col[landvalid]),0,1)*255).astype('uint8')
 bp=np.fromfile(views/(name+'.bpos'),'<f4').reshape(-1,3);bc=np.fromfile(views/(name+'.bcol'),'u1').reshape(-1,3)[::3];q=bp.reshape(-1,3,3);n=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]);n/=np.maximum(1e-9,np.linalg.norm(n,axis=1))[:,None];shade=np.clip(.59+.43*np.abs(n@np.array([-.45,.85,-.28])),.52,1);colors=np.clip(bc*shade[:,None],0,255).astype('uint8');buildings(project(bp),colors,rgb,depth)
 im=Image.fromarray(rgb);d=ImageDraw.Draw(im);used=[]
 base=np.fromfile(root/'data/coarse.i16','<i2').reshape(m['tilesZ']*16+1,m['tilesX']*16+1)
 def pos(x,z):
  if not(0<=x<m['widthKm'] and 0<=z<m['depthKm']):return -100,-100
  h=base[round(z/m['depthKm']*(base.shape[0]-1)),round(x/m['widthKm']*(base.shape[1]-1))]*m['verticalScale']/1000;xx,yy,_=project(np.array([[x,h+5,z]]))[0];return xx,yy
 def label(text,x,y,size,fill='#fff3d4'):
  ff=f(size);box=d.textbbox((x,y),text,font=ff,anchor='mm',stroke_width=2);x0,y0,x1,y1=box
  if x0<10 or x1>W-10 or y0<10 or y1>H-10 or any(x0<b[2]+6 and x1>b[0]-6 and y0<b[3]+4 and y1>b[1]-4 for b in used):return
  used.append(box);d.text((x,y),text,font=ff,anchor='mm',fill=fill,stroke_width=2,stroke_fill='#273329')
 if mode=='Reviewed':
  for rec in meta['reviewed']:
   x,y=pos(rec['x'],rec['z']);d.ellipse((x-6,y-6,x+6,y+6),fill=tuple(rec['color']),outline='#f9e8bc',width=2);label(rec['name']+' · '+rec['controllerName'],x,y-18,18)
 else:
  for rec in sorted(meta['polities'][1:],key=lambda r:r.get('area',0),reverse=True):
   if not rec['label'] or rec.get('area',0)*(W/s)**2<2200:continue
   x,y=pos(*rec['label']);label(rec['name'],x,y,25 if s>900 else 25)

 for city in sorted(a['cities'],key=lambda c:c['kind']!='capital'):
  if mode=='Reviewed' or (mode=='Political' and s>1000):continue
  xx,yy,_=project(np.array([[city['x'],city['y']+3,city['z']]]))[0];text=city['name'];ff=f(19 if city['kind']=='capital' else 15);box=d.textbbox((xx,yy-12),text,font=ff,anchor='ms');x0,y0,x1,y1=box
  if x0<5 or x1>W-5 or y0<5 or y1>H-5 or any(x0<bb[2]+8 and x1>bb[0]-8 and y0<bb[3]+5 and y1>bb[1]-5 for bb in used):continue
  used.append(box);d.text((xx,yy-12),text,font=ff,anchor='ms',fill='#fff1d2',stroke_width=2,stroke_fill='#29372d');
 canvas=Image.new('RGB',(W,H+105),'#202c29');canvas.paste(im,(0,65));d=ImageDraw.Draw(canvas);d.text((22,12),f'新纪元 · MAP-008  {title} / '+{'Political':'国家版图（旧底稿）','Administration':'行政规划区','Reviewed':'已核对城市控制点'}[mode],font=f(31),fill='#eee3c6');d.text((22,H+75),f'{a["span"]} 地图公里视野 · 灰色为未定归属 · 旧疆界混合年代，行政规划区非历史行政区 · CPU 离线渲染 / 非游戏截图',font=f(18),fill='#e7dfc9');canvas.save(out/(name+'_'+mode+'.jpg'),quality=95,subsampling=0);print(name,mode,flush=True)
