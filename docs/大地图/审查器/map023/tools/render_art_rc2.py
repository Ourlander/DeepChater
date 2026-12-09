from pathlib import Path
import sys, subprocess
import json, math, numpy as np
from PIL import Image,ImageDraw,ImageFont
from numba import njit
from scipy.ndimage import map_coordinates
legacy="--legacy" in sys.argv; legacyfarm="--legacy-farm" in sys.argv; root=Path(__file__).resolve().parents[1]; views=Path(sys.argv[1]); out=Path(sys.argv[sys.argv.index('--out')+1]) if '--out' in sys.argv else root;out.mkdir(exist_ok=True,parents=True); m=json.loads((root/'data/manifest.json').read_text());W,H=1440,864
profile=json.loads((root/"art_profile.snapshot.json").read_text())
def color(key):
 h=profile["palette"][key]; v=np.array([int(h[i:i+2],16)/255 for i in (1,3,5)]);return np.where(v<=.04045,v/12.92,((v+.055)/1.055)**2.4)
def weight(span):
 return json.loads(subprocess.check_output(["node","-e", "console.log(JSON.stringify(require(process.argv[1]).visibility(Number(process.argv[2]))))",str(root/"art_profile.js"),str(span)]))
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
meta=json.loads((root/'politics/metadata.json').read_text()); ids=np.asarray(Image.open(root/'politics/political_ids.png')); district=np.asarray(Image.open(root/'politics/district_ids.png')); palette=np.zeros((256,3),np.float32);palette[0]=[.24,.25,.23];palette[255]=[.49,.29,.19]
for rec in meta['polities'][1:]:
 h=profile['countries'].get(str(rec['index']));p=[int(h[i:i+2],16) for i in (1,3,5)] if h else rec['color'];palette[rec['index']]=(np.array(p)/255)**2.2
from scipy.ndimage import maximum_filter, minimum_filter
patches=json.loads((root/'politics/detail/manifest.json').read_text())['patches']
new=linear(np.asarray(Image.open(root/'surface/albedo.jpg'),dtype=np.float32)/255);sea=linear(np.array([0x42,0x6f,0x82])/255)
cover= np.asarray(Image.open(root/'landscape/cover.png'),dtype=np.float32)/255
water=np.asarray(Image.open(root/'water_art/water.png'),dtype=np.uint8)
fields=Image.open(root/'landscape'/('fields_legacy.png' if legacyfarm else 'fields.png')).convert('RGB')
for name,title,mode in [('Europe','欧洲大陆','Landscape'),('Europe','欧洲大陆','Political'),('Europe','欧洲大陆','LandscapeAdministration'),('Tuscany','托斯卡纳','LandscapeAdministration'),('Tuscany','托斯卡纳','Landscape'),('Florence','佛罗伦萨','Landscape'),('Florence','佛罗伦萨','LandscapeAdministration')]:
 if '--only' in sys.argv and name!=sys.argv[sys.argv.index('--only')+1]:continue
 if '--mode' in sys.argv and mode!=sys.argv[sys.argv.index('--mode')+1]:continue
 a=json.loads((views/(name+'.json')).read_text());v=np.fromfile(views/(name+'.pos'),'<f4').reshape(-1,3);uv=np.fromfile(views/(name+'.uv'),'<f4').reshape(-1,2);uv[:,1]=1-uv[:,1];tri=np.fromfile(views/(name+'.idx'),'<u4').reshape(-1,3);yaw,pitch=a['yaw'],a['pitch'];r=np.array([math.cos(yaw),0,-math.sin(yaw)]);z=np.array([math.sin(yaw)*math.cos(pitch),math.sin(pitch),math.cos(yaw)*math.cos(pitch)]);up=np.cross(z,r);origin=np.array([a['cx'],a['cy'],a['cz']]);scale=W/a['span'];
 def project(v):
  vv=v-origin;return np.column_stack([W/2+vv@r*scale,H/2-vv@up*scale,vv@z]);
 buf=np.zeros((H,W,2),np.float32);depth=np.full((H,W),-1e10,np.float32);raster(project(v),tri,uv,buf,depth);u,t=buf[:,:,0],buf[:,:,1];x=u*m['widthKm'];y=t*m['depthKm'];original=sample(old,u,t);land=sample(mask,u,t);ground=sample(new,u,t)
 def ds(u,v,repeat):
  texels=512*a['span']/W/repeat/math.sin(pitch);lod=max(0,math.log2(max(1,texels)));level=min(9,int(lod));dim=max(1,512>>level);dim2=max(1,dim//2);aa=sample(np.asarray(detail.resize((dim,dim),Image.Resampling.BOX),np.float32)/255,u,v,True);bb=sample(np.asarray(detail.resize((dim2,dim2),Image.Resampling.BOX),np.float32)/255,u,v,True);return aa+(bb-aa)*min(1,lod-level)-.5
 c=ds(x/32,y/32,32);b=ds((.8*x+.6*y)/6,(-.6*x+.8*y)/6,6);k=ds((.6*x-.8*y)/1.2,(.8*x+.6*y)/1.2,1.2);s=a['span'];art=weight(s);wc=(1-smooth(260,1100,s))*art['detail'];wb=(1-smooth(100,420,s))*art['detail'];wk=(1-smooth(45,150,s))*art['detail'];var=.70*c[:,:,0]*wc+.52*b[:,:,0]*wb+.36*k[:,:,0]*wk;tint=.20*c[:,:,1]*wc+.15*b[:,:,1]*wb;ground*=np.clip(np.stack([1+var+tint,1+var,1+var-tint],axis=-1),.64,1.38);
 safe=np.where(depth>-1e9,depth,0);dy,dx=np.gradient(safe);normal=z[None,None,:]-dx[:,:,None]*scale*r[None,None,:]+dy[:,:,None]*scale*up[None,None,:];normal/=np.maximum(1e-9,np.linalg.norm(normal,axis=2))[:,:,None];normal*=np.where(normal[:,:,1]<0,-1,1)[:,:,None];oldhill=np.clip(.66+.43*(normal@np.array([-.46,.77,-.43])),.57,1.10)
 dem=sample(np.asarray(Image.open(root/'relief/europe.png'),dtype=np.float32)/255,u,t)*2-1;dem/=np.maximum(1e-8,np.linalg.norm(dem,axis=2,keepdims=True));pid=a.get('near')
 if pid and (root/'relief'/f'{pid}.png').exists():
  ix,iz=map(int,pid.split('_'));lu=u*m['tilesX']-ix;lv=t*m['tilesZ']-iz;lm=smooth(0,.025,np.minimum(np.minimum(lu,lv),np.minimum(1-lu,1-lv)))[:,:,None];loc=sample(np.asarray(Image.open(root/'relief'/f'{pid}.png'),dtype=np.float32)/255,np.clip(lu,0,1),np.clip(lv,0,1))*2-1;loc/=np.maximum(1e-8,np.linalg.norm(loc,axis=2,keepdims=True));dem=dem*(1-lm)+loc*lm;dem/=np.maximum(1e-8,np.linalg.norm(dem,axis=2,keepdims=True))
 rm=max(wb,.85);normal=normal*(1-.93*rm)+dem*(.93*rm);normal/=np.maximum(1e-8,np.linalg.norm(normal,axis=2,keepdims=True));hill=np.clip(.68+.49*(normal@np.array([-.46,.77,-.43])),.39,1.16)
 # World height from orthographic ray projection: original geometry unchanged.
 elev=np.maximum(0,(origin[1]+(H/2-(np.arange(H)[:,None]+.5))/scale*up[1]+safe*z[1])*1000/m['verticalScale']);slope=np.linalg.norm(normal[:,:,[0,2]],axis=2)/(np.maximum(.03,normal[:,:,1])*m['verticalScale']);rock=np.maximum(smooth(.13,.48,slope)*smooth(250,900,elev),.68*smooth(1700,2800,elev));stone=(np.array([.37,.35,.31])*.70+color("rock")*.30)*np.clip(1+.85*b[:,:,0]+.58*k[:,:,1],.60,1.40)[:,:,None];rw=(rock*.84*rm)[:,:,None];ground=ground*(1-rw)+stone*rw;ground*=(1+((oldhill*(1-rm)+hill*rm)-1)*max(wb,.85))[:,:,None];alpine=smooth(1900,3500,elev)*(1-.55*smooth(.18,.55,slope));aa=(alpine*.78*art["macro"])[:,:,None];ground=ground*(1-aa)+color("snow")*np.clip(hill,.55,1)[:,:,None]*aa;far=art["macro"];atlasRelief=1+far*(np.clip(1+1.65*(normal@np.array([-.46,.77,-.43])/np.linalg.norm([-.46,.77,-.43])-.77),.42,1.36)-1);legacyMix=(.46*far*land)[:,:,None];ground=ground*(1-legacyMix)+original*legacyMix; climate=smooth(.38,.77,y/m["depthKm"])[:,:,None]; biome=color("temperate")*(1-climate)+color("mediterranean")*climate; bm=(.14*far*(1-rock)*land)[:,:,None];ground=(ground*(1-bm)+biome*np.clip(hill,.55,1.15)[:,:,None]*bm)*atlasRelief[:,:,None];alpha=smooth(.18,.82,land)[:,:,None];near=sea*(1-alpha)+ground*alpha;mix=1;rgb=np.rint(np.clip(srgb(original*(1-mix)+near*mix),0,1)*255).astype('uint8');rgb[depth<-1e9]=[25,43,49]
 # Same map-aligned artistic cover and repeated field texture as the live shader.
 lc=sample(cover,u,t);repeat=7 if legacyfarm else 14; dim=fields.width
 # Approximate standard mip filtering to avoid aliasing of crop rows at distant scales.
 footprint=dim*s/W/repeat/max(.3,math.sin(pitch));level=max(0,math.log2(max(1,footprint)));n=max(1,dim>>int(level));n2=max(1,n//2)
 fa=linear(np.asarray(fields.resize((n,n),Image.Resampling.BOX),np.float32)/255);fb=linear(np.asarray(fields.resize((n2,n2),Image.Resampling.BOX),np.float32)/255);fu=(.94*x+.342*y)/repeat;fv=(-.342*x+.94*y)/repeat
 if legacyfarm:fv=-fv
 fc=sample(fa,fu,fv,True)*(1-level%1)+sample(fb,fu,fv,True)*(level%1)
 warm=smooth(.38,.77,y/m['depthKm']);tint=np.array([.94,1.03,1.05])+(np.array([1.08,1.,.90])-np.array([.94,1.03,1.05]))*warm[:,:,None]
 priority=smooth(.06,.30,lc[:,:,1]-.65*lc[:,:,0]);fc*=1 if legacyfarm else tint;fc=fc*.90+color("farm")*.10
 fade=art["wood"]*land;lin=linear(rgb.astype(np.float32)/255);grove=smooth(.28,.70,.50+.22*np.sin(x*1.37+y*.38)*np.sin(y*1.19-x*.31)+.17*np.sin(x*.47-y*.83)+.10*np.cos(x*2.93+y*2.41));gf=1-smooth(.15,.95,2*s/W/math.sin(pitch));wood=np.clip(lc[:,:,0]*1.30,0,1)*(.56*(1-gf)+(.12+.88*grove)*gf);farm=np.clip(lc[:,:,1]*1.18*(1-.86*wood),0,1);light=np.clip(.62+.52*(normal@np.array([-.46,.77,-.43])),.48,1.15);slope=1-smooth(.08,.48,1-normal[:,:,1]);forest=(color("forest")*(.48+.70*grove[:,:,None]))*light[:,:,None];forest*= (1+.15*np.sin(x*10.7+np.sin(y*5.3))*np.sin(y*11.3+np.sin(x*4.7))*(1-smooth(.055,.30,2*s/W/math.sin(pitch))))[:,:,None];woodart=smooth(.15,.58,lc[:,:,0])*(.82*(1-gf)+(.32+.68*grove)*gf)*(1 if legacyfarm else 1-.78*priority);ww=(woodart*fade*.97)[:,:,None];lin=lin*(1-ww)+forest*ww;farmart=smooth(.08,.47,lc[:,:,1])*(1-.77*woodart) if legacyfarm else smooth(.06,.36,lc[:,:,1])*(1-.85*woodart);physical=np.linalg.norm(normal[:,:,[0,2]],axis=2)/(np.maximum(.03,normal[:,:,1])*m['verticalScale']);fw=(farmart*(1-(smooth(.09,.26,physical) if legacyfarm else smooth(.10,.28,physical)))*art["farm"]*land*.96)[:,:,None];lin=lin*(1-fw)+fc*light[:,:,None]*fw;rgb=np.rint(np.clip(srgb(lin),0,1)*255).astype('uint8');rgb[depth<-1e9]=[25,43,49];
 px=np.clip((u*meta['width']).astype(int),0,meta['width']-1);py=np.clip((t*meta['height']).astype(int),0,meta['height']-1);pp=ids[py,px];qq=district[py,px];owner=pp[:,:,0];zone=pp[:,:,1].astype('int32')+256*pp[:,:,2].astype('int32') if s>900 else qq[:,:,0].astype('int32')+256*qq[:,:,1].astype('int32');zone=np.where((s<=120)&(qq[:,:,2]>0),4096+qq[:,:,2].astype('int32'),zone)
 # Select the actual detail raster for each same-camera preview. Legacy ground and model meshes unchanged.
 patch=next((p for p in patches if p['id']==name.lower()),patches[0]); xmin,zmin,xmax,zmax=patch['boundsKm']; n=patch['size']; pu=(x-xmin)/(xmax-xmin); pv=(y-zmin)/(zmax-zmin); pin=(pu>=0)&(pu<1)&(pv>=0)&(pv<1)&(s<=420); localpol=np.asarray(Image.open(root/patch['paths']['pol'])); localdist=np.asarray(Image.open(root/patch['paths']['district'])); le=np.asarray(Image.open(root/patch['paths']['edge']),dtype=np.float32)/4
 ipx=np.clip((pu*n).astype(int),0,n-1);ipy=np.clip((pv*n).astype(int),0,n-1); lp=localpol[ipy,ipx]; lq=localdist[ipy,ipx]; lzone=lq[:,:,0].astype('int32')+256*lq[:,:,1].astype('int32'); lzone=np.where((s<=120)&(lq[:,:,2]>0),4096+lq[:,:,2].astype('int32'),lzone);oldowner=owner.copy();oldzone=zone.copy(); owner=np.where(pin,lp[:,:,0],owner);zone=np.where(pin,lzone,zone)
 landvalid=(depth>-1e9)&(land>.5);rgblinear=linear(rgb.astype('float32')/255);lum=rgblinear@np.array([.299,.587,.114]);
 if mode=='Reviewed': col=rgblinear*.22+(lum[:,:,None]*.72+.055)*.78
 else:
  blend=art['politics'] if mode=='Political' else art['administration']; pigment=palette[owner].copy()
  if mode=='LandscapeAdministration':
   dp=profile['districtPalette']; index=np.array(dp['indices']); zonekey=zone+4608 if s>900 else zone; j=index[np.clip(zonekey,0,len(index)-1)]; pigments=np.array([[int(c[i:i+2],16)/255 for i in (1,3,5)] for c in dp['colors']]); pigments=np.rint(linear(pigments)*255)/255; wgt=(art['zoneMix']*((j>=0)&(zone>0)&(owner>0)&(owner<255)))[:,:,None];pigment=pigment*(1-wgt)+pigments[np.maximum(j,0)]*wgt
  col=rgblinear*(1-blend)+pigment*(.76+.49*np.clip(lum,0,1))[:,:,None]*(1+.95*(atlasRelief-1))[:,:,None]*blend
  # CPU approximation of the new local distance-based antialiasing; existing coarse edge outside.
  ds=sample(le,np.clip(pu,0,1),np.clip(pv,0,1));du0,du1=np.gradient(pu);dv0,dv1=np.gradient(pv);pixel=np.maximum(.12,n*np.sqrt((abs(du0)+abs(du1))**2+(abs(dv0)+abs(dv1))**2));
  def fadeedge(d,a,b):
   t=np.clip((d-a)/np.maximum(b-a,1e-6),0,1);return 1-t*t*(3-2*t)
  ow=fadeedge(ds[:,:,0],np.maximum(.52,pixel*.65),np.maximum(.75,pixel*1.45)); zw=fadeedge(ds[:,:,2 if s<=120 else 1],np.maximum(.58,pixel*.70),np.maximum(.90,pixel*1.65));
  edge=maximum_filter(oldowner,size=3)!=minimum_filter(oldowner,size=3);ze=maximum_filter(oldzone,size=3)!=minimum_filter(oldzone,size=3)
  ow=np.where(pin,ow*.93,edge*.77);zw=np.where(pin,zw*.87,ze*.82)*art["borders"]
  if mode=='LandscapeAdministration':
   col=col*(1-zw[:,:,None])+np.where(pin[:,:,None],np.array([.13,.085,.035]),np.array([.65,.47,.20]))*zw[:,:,None]
   inner=(pin*fadeedge(ds[:,:,2 if s<=120 else 1],np.maximum(.30,pixel*.16),np.maximum(.56,pixel*.62))*.78*art['borders'])[:,:,None];col=col*(1-inner)+np.array([.78,.57,.27])*inner
  col=col*(1-ow[:,:,None])+np.array([.065,.045,.025])*ow[:,:,None]
 if mode!='Landscape':rgb[landvalid]=np.rint(np.clip(srgb(col[landvalid]),0,1)*255).astype('uint8')
 wet=sample(water,u,t)/255.;lk=smooth(.12,.75,wet[:,:,0]);riv=smooth(.08,.65,wet[:,:,1])*.92*art["riverRaster"];seaMask=1-smooth(.12,.65,land);dp=smooth(0,1,wet[:,:,2])[:,:,None];lakeTint=np.array([.102,.315,.326])*(1-dp)+np.array([.027,.132,.208])*dp;seaTint=np.array([.083,.282,.303])*(1-dp)+np.array([.022,.105,.177])*dp;seaTint=seaTint*(1-far)+(color("shallowSea")*(1-dp)+color("deepSea")*dp)*far;lin=linear(rgb.astype(np.float32)/255);lin=lin*(1-seaMask[:,:,None])+seaTint*seaMask[:,:,None];lin=lin*(1-lk[:,:,None])+lakeTint*lk[:,:,None];rw=(riv*(1-lk)*(1-seaMask))[:,:,None];rgb=np.rint(np.clip(srgb(lin*(1-rw)+np.array([.043,.175,.260])*rw),0,1)*255).astype('uint8');rgb[depth<-1e9]=[25,43,49]
 bp=np.fromfile(views/(name+'.bpos'),'<f4').reshape(-1,3);bc=np.fromfile(views/(name+'.bcol'),'u1').reshape(-1,3,3);q=bp.reshape(-1,3,3);n=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]);n/=np.maximum(1e-9,np.linalg.norm(n,axis=1))[:,None];shade=np.clip(.59+.43*np.abs(n@np.array([-.45,.85,-.28])),.52,1);shade=np.where(np.fromfile(views/(name+'.cast'),'u1')>0,shade,1.);colors=np.clip(bc*shade[:,None,None],0,255).astype('uint8');buildings(project(bp),colors,rgb,depth)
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
 # Screen-space typography uses the SAME JS layout/style functions as the viewer.
 im=Image.fromarray(rgb);d=ImageDraw.Draw(im);items=[]
 base=np.fromfile(root/'data/coarse.i16','<i2').reshape(m['tilesZ']*16+1,m['tilesX']*16+1)
 def pos(x,z):
  if not(0<=x<m['widthKm'] and 0<=z<m['depthKm']):return -100,-100
  hh=base[round(z/m['depthKm']*(base.shape[0]-1)),round(x/m['widthKm']*(base.shape[1]-1))]*m['verticalScale']/1000;xx,yy,_=project(np.array([[x,hh+3,z]]))[0];return float(xx),float(yy)
 def add(id,text,kind,area,x,y):items.append(dict(id=id,text=text,kind=kind,area=area,x=float(x),y=float(y)))
 def js(q):return json.loads(subprocess.check_output(['node',str(root/'tools/layout_labels.cjs')],input=json.dumps(q).encode()))
 modeid={'Landscape':'terrain','Political':'political','LandscapeAdministration':'administration'}[mode]
 for i,rec in enumerate(meta['polities']):
  if rec and rec.get('label'):add('pol'+str(i),rec['name'],'nation',rec['area'],*pos(*rec['label']))
 for i,city in enumerate(a['cities']):
  xx,yy,_=project(np.array([[city['x'],city['y']+3,city['z']]]))[0];add('city'+str(i),city['name'],city['kind'],0,xx,yy)
 if modeid=='administration' and s<=165:
  for i,rec in enumerate(patch['labels']):add('district'+str(i),rec['name']+'区','district',rec['area'],*pos(rec['x'],rec['z']))
 def projgeo(lon,lat):
  p=m['projection'];phi=math.radians(lat);th=p['n']*math.radians(lon-15);q=math.tan(math.pi/4-phi/2)/((1-p['E']*math.sin(phi))/(1+p['E']*math.sin(phi)))**(p['E']/2);rho=p['A']*p['F']*q**p['n'];return ((rho*math.sin(th)-p['x0'])/1000,(p['y1']-(p['rho0']-rho*math.cos(th)))/1000)
 initial=js(dict(action='styles',items=[],span=s,w=W,mode=modeid))
 for i,(text,lon,lat,kind) in enumerate(initial['geo']):add('geo'+str(i),text,kind,0,*pos(*projgeo(lon,lat)))
 styles=js(dict(action='styles',items=items,span=s,w=W,mode=modeid))['styles'];nodes={};measured=[]
 for item,st in zip(items,styles):
  if not st:continue
  ff=ImageFont.truetype('/usr/share/fonts/opentype/noto/Noto'+('Serif' if st.get('serif') else 'Sans')+'CJK-'+('Bold' if st['weight']>=700 else 'Regular')+'.ttc',st['size'],index=2)
  measured.append(dict(item,**st,width=float(ff.getlength(item['text']))+max(0,len(item['text'])-1)*st['spacing']+8,height=st['size']*1.35+4));nodes[item['id']]=(item,ff)
 placements=js(dict(action='layout',items=measured,w=W,h=H))
 for q in placements:
  item,ff=nodes[q['id']];kind=item['kind'];fill='#d5e7e6' if kind=='water' else '#f1d6a0' if kind=='district' else '#ffefd0';x,y=q['x'],q['y']
  if q['marker']:
   px,py=q['anchorX'],q['anchorY'];r=4 if kind=='capital' else 3;d.ellipse((px-r,py-r,px+r,py+r),fill='#49372a' if kind=='capital' else '#f5e6c7',outline='#f6df9e' if kind=='capital' else '#29352d',width=2 if kind=='capital' else 1)
  d.text((x,y),item['text'],font=ff,anchor='mm',fill=fill,stroke_width=1 if kind in ('water','nation','range') else 2,stroke_fill='#243a43' if kind=='water' else '#29352d')
 sc=initial['scale'];bx=W-190;by=H-45;d.rounded_rectangle((bx-12,by-13,W-16,H-12),radius=4,fill='#202c29',outline='#a58a54');d.text((bx,by-9),str(sc['value'])+' 地图km',font=f(14),fill='#f2e6ca');d.line((bx,by+16,bx+sc['pixels'],by+16),fill='#f2e6ca',width=2)
 canvas=Image.new('RGB',(W,H+105),'#202c29');canvas.paste(im,(0,65));d=ImageDraw.Draw(canvas);d.text((22,12),f'新纪元 · MAP-023 RC2  {title} / '+{'Landscape':'自然地形','LandscapeAdministration':'行政规划（非历史领地）','Political':'国家疆界（混合年代底稿）'}[mode],font=f(31),fill='#eee3c6');d.text((22,H+75),f'{s} 地图公里视野 · 实际网格 CPU 离线渲染 · 地理参考与艺术化地貌 · 非实机截图',font=f(18),fill='#e7dfc9');suffix={'Landscape':'Terrain','LandscapeAdministration':'Administration','Political':'Political'}[mode];canvas.save(out/(name+'_RC2'+suffix+'.jpg'),quality=94,subsampling=0);print(name,mode,'labels',len(placements),flush=True)
