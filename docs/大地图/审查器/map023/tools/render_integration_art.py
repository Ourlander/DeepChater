from pathlib import Path
import sys
import json, math, numpy as np
from PIL import Image,ImageDraw,ImageFont
from numba import njit
from scipy.ndimage import map_coordinates
legacy="--legacy" in sys.argv; legacyfarm="--legacy-farm" in sys.argv; root=Path(__file__).resolve().parents[1]; views=Path(sys.argv[1]); out=Path(sys.argv[sys.argv.index('--out')+1]) if '--out' in sys.argv else root;out.mkdir(exist_ok=True,parents=True); m=json.loads((root/'data/manifest.json').read_text());W,H=1440,864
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
    depth[y,x]=zz;img[y,x]=l*colors[ti,0]+k*colors[ti,1]+j*colors[ti,2]
meta=json.loads((root/'politics/metadata.json').read_text()); ids=np.asarray(Image.open(root/'politics/political_ids.png')); district=np.asarray(Image.open(root/'politics/district_ids.png')); palette=np.zeros((256,3),np.float32);palette[0]=[.27,.28,.25];palette[255]=[.49,.29,.19]
for rec in meta['polities'][1:]: palette[rec['index']]=(np.array(rec['color'])/255)**2.2
from scipy.ndimage import maximum_filter, minimum_filter
patches=json.loads((root/'politics/detail/manifest.json').read_text())['patches']
new=linear(np.asarray(Image.open(root/'surface/albedo.jpg'),dtype=np.float32)/255);sea=linear(np.array([0x42,0x6f,0x82])/255)
cover= np.asarray(Image.open(root/'landscape/cover.png'),dtype=np.float32)/255
water=np.asarray(Image.open(root/'water_art/water.png'),dtype=np.uint8)
fields=Image.open(root/'landscape'/('fields_legacy.png' if legacyfarm else 'fields.png')).convert('RGB')
for name,title,mode in [('Seam','意大利跨块近景','Landscape'),('Europe','欧洲大陆','Landscape'),('Europe','欧洲大陆','LandscapeAdministration'),('Florence','佛罗伦萨','Landscape'),('FlorenceClose','佛罗伦萨城镇近景','Landscape'),('Tuscany','托斯卡纳','LandscapeAdministration'),('Lakes','博登湖地区','Landscape'),('Garda','加尔达湖地区','Landscape'),('Coast','威尼斯及亚得里亚海岸','Landscape')]:
 if name not in ('Seam','Florence','FlorenceClose','Tuscany','Lakes','Coast'):continue
 if '--only' in sys.argv and name!=sys.argv[sys.argv.index('--only')+1]:continue
 if legacy and name!='Tuscany':continue
 if '--europe-only' in sys.argv and name!='Europe':continue
 if '--europe-only' not in sys.argv and name=='Europe':continue
 a=json.loads((views/(name+'.json')).read_text());v=np.fromfile(views/(name+'.pos'),'<f4').reshape(-1,3);uv=np.fromfile(views/(name+'.uv'),'<f4').reshape(-1,2);uv[:,1]=1-uv[:,1];tri=np.fromfile(views/(name+'.idx'),'<u4').reshape(-1,3);yaw,pitch=a['yaw'],a['pitch'];r=np.array([math.cos(yaw),0,-math.sin(yaw)]);z=np.array([math.sin(yaw)*math.cos(pitch),math.sin(pitch),math.cos(yaw)*math.cos(pitch)]);up=np.cross(z,r);origin=np.array([a['cx'],a['cy'],a['cz']]);scale=W/a['span'];
 def project(v):
  vv=v-origin;return np.column_stack([W/2+vv@r*scale,H/2-vv@up*scale,vv@z]);
 buf=np.zeros((H,W,2),np.float32);depth=np.full((H,W),-1e10,np.float32);raster(project(v),tri,uv,buf,depth);u,t=buf[:,:,0],buf[:,:,1];x=u*m['widthKm'];y=t*m['depthKm'];original=sample(old,u,t);land=sample(mask,u,t);ground=sample(new,u,t)
 def ds(u,v,repeat):
  texels=512*a['span']/W/repeat/math.sin(pitch);lod=max(0,math.log2(max(1,texels)));level=min(9,int(lod));dim=max(1,512>>level);dim2=max(1,dim//2);aa=sample(np.asarray(detail.resize((dim,dim),Image.Resampling.BOX),np.float32)/255,u,v,True);bb=sample(np.asarray(detail.resize((dim2,dim2),Image.Resampling.BOX),np.float32)/255,u,v,True);return aa+(bb-aa)*min(1,lod-level)-.5
 c=ds(x/32,y/32,32);b=ds((.8*x+.6*y)/6,(-.6*x+.8*y)/6,6);k=ds((.6*x-.8*y)/1.2,(.8*x+.6*y)/1.2,1.2);s=a['span'];wc=1-smooth(260,1100,s);wb=1-smooth(100,420,s);wk=1-smooth(45,150,s);var=.70*c[:,:,0]*wc+.52*b[:,:,0]*wb+.36*k[:,:,0]*wk;tint=.20*c[:,:,1]*wc+.15*b[:,:,1]*wb;ground*=np.clip(np.stack([1+var+tint,1+var,1+var-tint],axis=-1),.64,1.38);
 safe=np.where(depth>-1e9,depth,0);dy,dx=np.gradient(safe);normal=z[None,None,:]-dx[:,:,None]*scale*r[None,None,:]+dy[:,:,None]*scale*up[None,None,:];normal/=np.maximum(1e-9,np.linalg.norm(normal,axis=2))[:,:,None];normal*=np.where(normal[:,:,1]<0,-1,1)[:,:,None];oldhill=np.clip(.66+.43*(normal@np.array([-.46,.77,-.43])),.57,1.10)
 dem=sample(np.asarray(Image.open(root/'relief/europe.png'),dtype=np.float32)/255,u,t)*2-1;dem/=np.maximum(1e-8,np.linalg.norm(dem,axis=2,keepdims=True));pid=a.get('near')
 if pid and (root/'relief'/f'{pid}.png').exists():
  ix,iz=map(int,pid.split('_'));lu=u*m['tilesX']-ix;lv=t*m['tilesZ']-iz;lm=smooth(0,.025,np.minimum(np.minimum(lu,lv),np.minimum(1-lu,1-lv)))[:,:,None];loc=sample(np.asarray(Image.open(root/'relief'/f'{pid}.png'),dtype=np.float32)/255,np.clip(lu,0,1),np.clip(lv,0,1))*2-1;loc/=np.maximum(1e-8,np.linalg.norm(loc,axis=2,keepdims=True));dem=dem*(1-lm)+loc*lm;dem/=np.maximum(1e-8,np.linalg.norm(dem,axis=2,keepdims=True))
 rm=max(wb,.85);normal=normal*(1-.93*rm)+dem*(.93*rm);normal/=np.maximum(1e-8,np.linalg.norm(normal,axis=2,keepdims=True));hill=np.clip(.68+.49*(normal@np.array([-.46,.77,-.43])),.39,1.16)
 # World height from orthographic ray projection: original geometry unchanged.
 elev=np.maximum(0,(origin[1]+(H/2-(np.arange(H)[:,None]+.5))/scale*up[1]+safe*z[1])*1000/m['verticalScale']);slope=np.linalg.norm(normal[:,:,[0,2]],axis=2)/(np.maximum(.03,normal[:,:,1])*m['verticalScale']);rock=np.maximum(smooth(.13,.48,slope)*smooth(250,900,elev),.68*smooth(1700,2800,elev));stone=np.array([.37,.35,.31])*np.clip(1+.85*b[:,:,0]+.58*k[:,:,1],.60,1.40)[:,:,None];rw=(rock*.84*rm)[:,:,None];ground=ground*(1-rw)+stone*rw;ground*=(1+((oldhill*(1-rm)+hill*rm)-1)*max(wb,.85))[:,:,None];alpha=smooth(.18,.82,land)[:,:,None];near=sea*(1-alpha)+ground*alpha;mix=1;rgb=np.rint(np.clip(srgb(original*(1-mix)+near*mix),0,1)*255).astype('uint8');rgb[depth<-1e9]=[49,72,77]
 # Same map-aligned artistic cover and repeated field texture as the live shader.
 lc=sample(cover,u,t);repeat=7 if legacyfarm else 14; dim=fields.width
 # Approximate standard mip filtering to avoid aliasing of crop rows at distant scales.
 footprint=dim*s/W/repeat/max(.3,math.sin(pitch));level=max(0,math.log2(max(1,footprint)));n=max(1,dim>>int(level));n2=max(1,n//2)
 fa=linear(np.asarray(fields.resize((n,n),Image.Resampling.BOX),np.float32)/255);fb=linear(np.asarray(fields.resize((n2,n2),Image.Resampling.BOX),np.float32)/255);fu=(.94*x+.342*y)/repeat;fv=(-.342*x+.94*y)/repeat
 if legacyfarm:fv=-fv
 fc=sample(fa,fu,fv,True)*(1-level%1)+sample(fb,fu,fv,True)*(level%1)
 warm=smooth(.38,.77,y/m['depthKm']);tint=np.array([.94,1.03,1.05])+(np.array([1.08,1.,.90])-np.array([.94,1.03,1.05]))*warm[:,:,None]
 priority=smooth(.06,.30,lc[:,:,1]-.65*lc[:,:,0]);fc*=1 if legacyfarm else tint
 fade=np.clip((1800-s)/1200,.42,1)*land;lin=linear(rgb.astype(np.float32)/255);grove=smooth(.28,.70,.50+.22*np.sin(x*1.37+y*.38)*np.sin(y*1.19-x*.31)+.17*np.sin(x*.47-y*.83)+.10*np.cos(x*2.93+y*2.41));gf=1-smooth(.15,.95,2*s/W/math.sin(pitch));wood=np.clip(lc[:,:,0]*1.30,0,1)*(.56*(1-gf)+(.12+.88*grove)*gf);farm=np.clip(lc[:,:,1]*1.18*(1-.86*wood),0,1);light=np.clip(.62+.52*(normal@np.array([-.46,.77,-.43])),.48,1.15);slope=1-smooth(.08,.48,1-normal[:,:,1]);forest=(np.array([.027,.071,.034])+(np.array([.070,.139,.055])-np.array([.027,.071,.034]))*grove[:,:,None])*light[:,:,None];forest*= (1+.15*np.sin(x*10.7+np.sin(y*5.3))*np.sin(y*11.3+np.sin(x*4.7))*(1-smooth(.055,.30,2*s/W/math.sin(pitch))))[:,:,None];woodart=smooth(.15,.58,lc[:,:,0])*(.82*(1-gf)+(.32+.68*grove)*gf)*(1 if legacyfarm else 1-.78*priority);ww=(woodart*fade*.97)[:,:,None];lin=lin*(1-ww)+forest*ww;farmart=smooth(.08,.47,lc[:,:,1])*(1-.77*woodart) if legacyfarm else smooth(.06,.36,lc[:,:,1])*(1-.85*woodart);physical=np.linalg.norm(normal[:,:,[0,2]],axis=2)/(np.maximum(.03,normal[:,:,1])*m['verticalScale']);fw=(farmart*(1-(smooth(.09,.26,physical) if legacyfarm else smooth(.10,.28,physical)))*fade*.96)[:,:,None];lin=lin*(1-fw)+fc*light[:,:,None]*fw;rgb=np.rint(np.clip(srgb(lin),0,1)*255).astype('uint8');rgb[depth<-1e9]=[49,72,77];
 px=np.clip((u*meta['width']).astype(int),0,meta['width']-1);py=np.clip((t*meta['height']).astype(int),0,meta['height']-1);pp=ids[py,px];qq=district[py,px];owner=pp[:,:,0];zone=pp[:,:,1].astype('int32')+256*pp[:,:,2].astype('int32') if s>900 else qq[:,:,0].astype('int32')+256*qq[:,:,1].astype('int32');zone=np.where((s<=120)&(qq[:,:,2]>0),4096+qq[:,:,2].astype('int32'),zone)
 # Select the actual detail raster for each same-camera preview. Legacy ground and model meshes unchanged.
 patch=next((p for p in patches if p['id']==name.lower()),patches[0]); xmin,zmin,xmax,zmax=patch['boundsKm']; n=patch['size']; pu=(x-xmin)/(xmax-xmin); pv=(y-zmin)/(zmax-zmin); pin=(pu>=0)&(pu<1)&(pv>=0)&(pv<1)&(s<=420); localpol=np.asarray(Image.open(root/patch['paths']['pol'])); localdist=np.asarray(Image.open(root/patch['paths']['district'])); le=np.asarray(Image.open(root/patch['paths']['edge']),dtype=np.float32)/4
 ipx=np.clip((pu*n).astype(int),0,n-1);ipy=np.clip((pv*n).astype(int),0,n-1); lp=localpol[ipy,ipx]; lq=localdist[ipy,ipx]; lzone=lq[:,:,0].astype('int32')+256*lq[:,:,1].astype('int32'); lzone=np.where((s<=120)&(lq[:,:,2]>0),4096+lq[:,:,2].astype('int32'),lzone);oldowner=owner.copy();oldzone=zone.copy(); owner=np.where(pin,lp[:,:,0],owner);zone=np.where(pin,lzone,zone)
 landvalid=(depth>-1e9)&(land>.5);rgblinear=linear(rgb.astype('float32')/255);lum=rgblinear@np.array([.299,.587,.114]);
 if mode=='Reviewed': col=rgblinear*.22+(lum[:,:,None]*.72+.055)*.78
 else:
  shade=np.where(zone>0,.93+.14*np.mod(np.sin(zone*37.71)*413.2,1),1) if mode=='LandscapeAdministration' else 1.;blend=.46+.34*np.clip((s-140)/1600,0,1) if mode=='Political' else .29+.13*np.clip((s-140)/1600,0,1);col=rgblinear*(1-blend)+palette[owner]*(.76+.49*np.clip(lum,0,1))[:,:,None]*np.asarray(shade)[...,None]*blend
  # CPU approximation of the new local distance-based antialiasing; existing coarse edge outside.
  ds=sample(le,np.clip(pu,0,1),np.clip(pv,0,1));du0,du1=np.gradient(pu);dv0,dv1=np.gradient(pv);pixel=np.maximum(.12,n*np.sqrt((abs(du0)+abs(du1))**2+(abs(dv0)+abs(dv1))**2));
  def fadeedge(d,a,b):
   t=np.clip((d-a)/np.maximum(b-a,1e-6),0,1);return 1-t*t*(3-2*t)
  ow=fadeedge(ds[:,:,0],np.maximum(.52,pixel*.65),np.maximum(.75,pixel*1.45)); zw=fadeedge(ds[:,:,2 if s<=120 else 1],np.maximum(.52,pixel*.35),np.maximum(.72,pixel*.85));
  edge=maximum_filter(oldowner,size=3)!=minimum_filter(oldowner,size=3);ze=maximum_filter(oldzone,size=2)!=minimum_filter(oldzone,size=2)
  ow=np.where(pin,ow*.93,edge*.84);zw=np.where(pin,zw*.82,ze*.60)
  if mode=='LandscapeAdministration': col=col*(1-zw[:,:,None])+np.array([.16,.125,.075])*zw[:,:,None]
  col=col*(1-ow[:,:,None])+np.array([.065,.045,.025])*ow[:,:,None]
 if mode!='Landscape':rgb[landvalid]=np.rint(np.clip(srgb(col[landvalid]),0,1)*255).astype('uint8')
 wet=sample(water,u,t)/255.;lk=smooth(.12,.75,wet[:,:,0]);riv=smooth(.08,.65,wet[:,:,1])*.92*(1 if s>420 else .25 if s>180 else .12 if s>70 else .06);seaMask=1-smooth(.12,.65,land);dp=smooth(0,1,wet[:,:,2])[:,:,None];lakeTint=np.array([.102,.315,.326])*(1-dp)+np.array([.027,.132,.208])*dp;seaTint=np.array([.083,.282,.303])*(1-dp)+np.array([.022,.105,.177])*dp;lin=linear(rgb.astype(np.float32)/255);lin=lin*(1-seaMask[:,:,None])+seaTint*seaMask[:,:,None];lin=lin*(1-lk[:,:,None])+lakeTint*lk[:,:,None];rw=(riv*(1-lk)*(1-seaMask))[:,:,None];rgb=np.rint(np.clip(srgb(lin*(1-rw)+np.array([.043,.175,.260])*rw),0,1)*255).astype('uint8');rgb[depth<-1e9]=[49,72,77]
 bp=np.fromfile(views/(name+'.bpos'),'<f4').reshape(-1,3);bc=np.fromfile(views/(name+'.bcol'),'u1').reshape(-1,3,3);q=bp.reshape(-1,3,3);n=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]);n/=np.maximum(1e-9,np.linalg.norm(n,axis=1))[:,None];shade=np.clip(.59+.43*np.abs(n@np.array([-.45,.85,-.28])),.52,1);colors=np.clip(bc*shade[:,None,None],0,255).astype('uint8');buildings(project(bp),colors,rgb,depth)
 # Exact exported terrain and visible opaque caster triangles, same fixed sun as browser.
 before=rgb.copy();sun=np.array([-.46,.77,-.43]);sun/=np.linalg.norm(sun);lr=np.cross(np.array([0.,1.,0.]),sun);lr/=np.linalg.norm(lr);lu=np.cross(sun,lr);S=2048;sw=s*2;ls=S/sw;bias=.85/ls+.008;strength=.48*(1-np.clip((s-140)/180,0,1))
 def lightproject(v):
  vv=v-origin;return np.column_stack([S/2+vv@lr*ls,S/2-vv@lu*ls,vv@sun])
 lightdepth=np.full((S,S),-1e10,np.float32);dummy=np.zeros((S,S,2),np.float32);raster(lightproject(v),tri,uv,dummy,lightdepth)
 caster=np.fromfile(views/(name+'.cast'),'u1').astype(bool);assert len(caster)==len(bp)//3
 casterpos=bp.reshape(-1,3,3)[caster].reshape(-1,3);raster(lightproject(casterpos),np.arange(len(casterpos),dtype=np.uint32).reshape(-1,3),np.zeros((len(casterpos),2),np.float32),dummy,lightdepth)
 # Reconstruct camera-visible surface positions after all object rasterization.
 valid=depth>-1e9;dd=np.where(valid,depth,0);xx=(np.arange(W)[None,:]+.5-W/2)/scale;yy=(H/2-np.arange(H)[:,None]-.5)/scale
 sx=S/2+ls*(xx*(r@lr)+yy*(up@lr)+dd*(z@lr));sy=S/2-ls*(xx*(r@lu)+yy*(up@lu)+dd*(z@lu));sd=xx*(r@sun)+yy*(up@sun)+dd*(z@sun)
 inside=valid&(sx>=1)&(sx<S-1)&(sy>=1)&(sy<S-1);ix=np.clip(sx.astype(int),1,S-2);iy=np.clip(sy.astype(int),1,S-2);occ=np.zeros((H,W),np.float32)
 for oy in (-1,0,1):
  for ox in (-1,0,1):occ+=(lightdepth[iy+oy,ix+ox]>sd+bias)&inside
 occ/=9;rgb=np.rint(np.clip(srgb(linear(rgb.astype(np.float32)/255)*(1-strength*occ[:,:,None])),0,1)*255).astype(np.uint8)
 print(name,'caster triangles',int(caster.sum()),'shadow pixels',int((occ>.5).sum()),'visible',int(valid.sum()),flush=True)
 # Exact same camera, material and geometry, only cast-shadow difference. Labels added to main image below.
 pair=Image.new('RGB',(W*2+20,H+75),'#202c29');pair.paste(Image.fromarray(before),(0,50));pair.paste(Image.fromarray(rgb),(W+20,50));pd=ImageDraw.Draw(pair);pd.text((20,8),'MAP-016 光照（无投影）',font=f(27),fill='#eee3c6');pd.text((W+40,8),'MAP-017 统一太阳遮挡',font=f(27),fill='#eee3c6');pd.text((20,H+51),'相同实际网格、镜头与材质，仅增加静态投影 · CPU 离线对比',font=f(17),fill='#eee3c6');# Geometry comparison composed separately using exported views.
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
 elif mode!='Landscape':
  for rec in sorted(meta['polities'][1:],key=lambda r:r.get('area',0),reverse=True):
   if not rec['label'] or rec.get('area',0)*(W/s)**2<2200:continue
   x,y=pos(*rec['label']);label(rec['name'],x,y,25 if s>900 else 25)

 # Local planning labels are explicitly distinct from city and country names.
 if mode=='LandscapeAdministration' and s<=120:
  for rec in sorted(patch['labels'],key=lambda r:r['area'],reverse=True):
   if rec['area']*(W/s)**2<7500:continue
   xx,yy=pos(rec['x'],rec['z']);label(rec['name']+'区',xx,yy,17,fill='#f1d6a0')
 for city in sorted(a['cities'],key=lambda c:c['kind']!='capital'):
  if mode=='Reviewed' or (mode=='Political' and s>1000):continue
  xx,yy,_=project(np.array([[city['x'],city['y']+3,city['z']]]))[0];text=city['name'];ff=f(19 if city['kind']=='capital' else 15);box=d.textbbox((xx,yy-12),text,font=ff,anchor='ms');x0,y0,x1,y1=box
  if x0<5 or x1>W-5 or y0<5 or y1>H-5 or any(x0<bb[2]+8 and x1>bb[0]-8 and y0<bb[3]+5 and y1>bb[1]-5 for bb in used):continue
  used.append(box);d.text((xx,yy-12),text,font=ff,anchor='ms',fill='#fff1d2',stroke_width=2,stroke_fill='#29372d');
 canvas=Image.new('RGB',(W,H+105),'#202c29');canvas.paste(im,(0,65));d=ImageDraw.Draw(canvas);d.text((22,12),f'新纪元 · MAP-021  {title} / '+{'Landscape':'自然景观','LandscapeAdministration':'自然景观与行政规划'}[mode],font=f(31),fill='#eee3c6');d.text((22,H+75),f'{a["span"]} 地图公里视野 · 连续地形 / 地理参考与艺术化地貌 · CPU 离线网格渲染 · 非实机截图',font=f(18),fill='#e7dfc9');canvas.save(out/(name+'_IntegrationArt.jpg'),quality=94,subsampling=0);print(name,mode,flush=True)
