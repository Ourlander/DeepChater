"""Deterministic artistic miniature assets. Coordinates Y-up, footprint ~ 1 unit."""
from pathlib import Path
import json, math, random
import numpy as np
from PIL import Image
import trimesh
R=Path(__file__).resolve().parents[1]; D=R/'settlements'; (D/'glb').mkdir(exist_ok=True)
styles={
 'italian':('#d5bb91','#a75840','#8f7c60',.43),
 'atlantic':('#c4bbaa','#58606a','#8d8171',.75),
 'central':('#d7c5a8','#805044','#795c45',.82),
 'iberian':('#e0c79e','#b4774a','#b49b72',.38),
 'northern':('#b5a18a','#754b40','#6d5545',.85),
 'eastern':('#d7c6a0','#a16a50','#a79376',.34),
}
def rgb(s):return tuple(int(s[i:i+2],16) for i in (1,3,5))
class Mesh:
 def __init__(self):self.p=[];self.c=[]
 def tri(self,a,b,c,col):self.p.extend([a,b,c]);self.c.extend([rgb(col)]*3)
 def quad(self,a,b,c,d,col):self.tri(a,b,c,col);self.tri(a,c,d,col)
 def box(self,x,z,w,d,h,col,y=0):
  a=(x-w/2,y,z-d/2);b=(x+w/2,y,z-d/2);c=(x+w/2,y,z+d/2);e=(x-w/2,y,z+d/2);A,B,C,E=[(v[0],y+h,v[2]) for v in (a,b,c,e)]
  for q in [(a,A,B,b),(b,B,C,c),(c,C,E,e),(e,E,A,a),(A,E,C,B),(a,b,c,e)]:self.quad(*q,col)
 def roof(self,x,z,w,d,y,h,col):
  a=(x-w/2,y,z-d/2);b=(x+w/2,y,z-d/2);c=(x+w/2,y,z+d/2);e=(x-w/2,y,z+d/2);A=(x,y+h,z-d/2);B=(x,y+h,z+d/2)
  self.quad(a,e,B,A,col);self.quad(b,A,B,c,col);self.tri(a,A,b,col);self.tri(e,c,B,col)
 def dome(self,x,z,y,r,h,col):
  rings=[(0,1),(.32,.91),(.62,.69),(.86,.36),(1,.04)];n=8
  for (ya,ra),(yb,rb) in zip(rings,rings[1:]):
   for i in range(n):
    a=2*math.pi*i/n;b=2*math.pi*(i+1)/n
    def p(t,rr,yy):return (x+r*rr*math.cos(t),y+h*yy,z+r*rr*math.sin(t))
    self.quad(p(a,ra,ya),p(a,rb,yb),p(b,rb,yb),p(b,ra,ya),col)
 def house(self,x,z,w,d,h,style,detail):
  wall,roof,trim,slope=styles[style];self.box(x,z,w,d,h,wall);self.roof(x,z,w*1.09,d*1.08,h,w*slope,roof)
  if detail:
   for s in [-1,1]:
    self.box(x+s*w*.26,z-d*.501,w*.095,.004,h*.21,'#51493c',h*.52)
   self.box(x,z-d*.505,w*.15,.004,h*.35,'#5c4938')
   if style in ('central','northern'):
    for s in [-1,1]:self.box(x+s*w*.43,z-d*.508,w*.045,.005,h,trim)
    self.box(x,z-d*.509,w,.005,h*.055,trim,h*.45)
   self.box(x+w*.26,z,w*.12,d*.14,w*.38,trim,h+w*slope*.32)
 def tower(self,x,z,w,h,style,detail,spire=False):
  wall,roof,trim,slope=styles[style];self.box(x,z,w,w,h,wall);self.box(x,z,w*1.12,w*1.12,w*.13,trim,h)
  if spire:self.roof(x,z,w*1.17,w*1.17,h+w*.13,w*1.1,roof)
  else:
   for i in [-1,1]:
    for j in [-1,1]:self.box(x+i*w*.37,z+j*w*.37,w*.25,w*.25,w*.24,wall,h+w*.13)
  if detail:self.box(x,z-w*.504,w*.19,.003,h*.17,'#45433b',h*.65)
 def save(self,key):
  p=np.array(self.p,np.float32);c=np.array(self.c,np.uint8); faces=np.arange(len(p)).reshape(-1,3); mesh=trimesh.Trimesh(vertices=p,faces=faces,vertex_colors=c,process=False); mesh.export(D/'glb'/f'{key}.glb');return {'positions':np.round(p,5).flatten().tolist(),'colors':c.flatten().tolist(),'triangles':len(faces),'height':round(float(p[:,1].max()),4)}

def make(style,kind,detail,landmark=None):
 m=Mesh(); rng=random.Random(style+kind+str(landmark)); wall,roof,trim,slope=styles[style]
 # Ground plinth intentionally omitted, runtime embeds a small foundation into terrain.
 if kind=='castle':
  m.box(0,0,.32,.27,.25,wall);m.tower(0,0,.17,.41,style,detail)
  for x in [-.32,.32]:
   for z in [-.29,.29]:m.tower(x,z,.12,.18,style,detail)
  for x in [-.32,.32]:m.box(x,0,.045,.58,.12,trim)
  for z in [-.29,.29]:m.box(0,z,.64,.045,.12,trim)
  return m
 count={'capital':26,'city':20,'port':16,'town':12,'village':7}[kind]
 # Same base buildings across LOD; omit small details in mid.
 cells=[(i,j) for i in range(-2,3) for j in range(-2,3) if i!=0 and j!=0];rng.shuffle(cells)
 if landmark: cells=[(i,j) for i,j in cells if not (abs(i)<=1 and abs(j)<=1)]
 for i,j in cells[:min(count,len(cells))]:
  x=i*.17+rng.uniform(-.017,.017);z=j*.17+rng.uniform(-.017,.017);w=rng.uniform(.105,.14);d=rng.uniform(.11,.15);h=rng.uniform(.075,.13)
  m.house(x,z,w,d,h,style,detail)
 if kind=='capital' and not landmark:
  for x,z in [(-.17,0),(.17,0),(0,.30),(0,-.30)]:m.house(x,z,.13,.12,.14,style,detail)
 if kind!='village' and not landmark:
  m.box(0,0,.15,.25,.14,wall);m.roof(0,0,.17,.26,.14,.085,roof);m.tower(-.12,.10,.09,.27,style,detail,style in ('central','atlantic','northern'))
 elif kind=='village':m.house(0,0,.16,.18,.10,style,detail)
 if kind in ('capital','city') and landmark!='venice':
  for x in [-.45,.45]:m.box(x,0,.035,.90,.085,trim)
  for z in [-.45,.45]:m.box(0,z,.90,.035,.085,trim)
  for x in [-.45,.45]:
   for z in [-.45,.45]:m.tower(x,z,.085,.135,style,detail)
  if detail:
   for i in range(-4,5):
    for s in [-1,1]:m.box(i*.10,s*.45,.045,.035,.032,wall,.085);m.box(s*.45,i*.10,.035,.045,.032,wall,.085)
 if kind=='port' or landmark=='venice':
  # symbolic warehouse district, no assumed coast orientation or fabricated waterway
  m.box(0,.46,.31,.12,.09,wall);m.roof(0,.46,.33,.13,.09,.055,roof)
 if landmark=='florence':
  m.box(.04,-.09,.24,.31,.19,'#ddd0b3');m.box(.04,-.10,.25,.25,.075,'#b8b79a',.19);m.dome(.04,-.10,.265,.145,.19,'#ac563e');m.tower(-.14,-.11,.084,.39,'italian',detail)
 elif landmark=='venice':
  m.box(.03,-.09,.33,.23,.19,'#e0cbb4');m.box(.03,-.09,.33,.23,.055,'#bb9e88',.19)
  for i in range(-3,4):m.box(.03+i*.044,-.207,.014,.005,.07,'#544b40',.025);m.box(.03+i*.044,-.207,.014,.005,.045,'#786453',.12)
 elif landmark=='bruges':
  m.box(0,-.1,.29,.19,.13,'#a96d53');m.tower(0,-.10,.135,.36,'central',detail,False)
 return m

def region(lon,lat):
 # Broad artistic allocation only, never used for jurisdiction/culture identity.
 if lon>24 or lat<37 and lon>0:return 'eastern'
 if lon<1 and lat<44:return 'iberian'
 if 6<lon<19 and lat<47:return 'italian'
 if lat>55:return 'northern'
 if lon<6:return 'atlantic'
 return 'central'
assets={}
for st in styles:
 for kind in ['capital','city','port','town','village','castle']:
  for level in ['mid','near']:
   key=f'{st}_{kind}_{level}';assets[key]=make(st,kind,level=='near').save(key)
for name,st,kind in [('florence','italian','capital'),('venice','italian','capital'),('bruges','central','port')]:
 for level in ['mid','near']:
  key=f'{name}_{level}';assets[key]=make(st,kind,level=='near',name).save(key)
(D/'models.json').write_text(json.dumps(assets,separators=(',',':')))
m=json.loads((R/'data/manifest.json').read_text()); sources={c['id']:c for c in json.loads((D/'source_settlements.json').read_text())};mask=np.asarray(Image.open(R/'data/land_mask.png'));H,W=mask.shape;records=[]
for c in m['cities']:
 s=sources[c['id']];st=region(s['lon'],s['lat']);kind=c['kind'];x=round(c['u']*(W-1));y=round(c['v']*(H-1));u,v=c['u'],c['v']; status='original_land';shift=0
 if mask[y,x]<128:
  # Max 4 map km; only render anchor, never geography. If none, retain dot only.
  candidates=[]
  for yy in range(max(0,y-6),min(H,y+7)):
   for xx in range(max(0,x-6),min(W,x+7)):
    dd=math.hypot((xx/(W-1)-u)*m['widthKm'],(yy/(H-1)-v)*m['depthKm'])
    if mask[yy,xx]>=128 and dd<=4:candidates.append((dd,yy,xx))
  if candidates:
   shift,yy,xx=min(candidates);u=xx/(W-1);v=yy/(H-1);status='visual_land_offset'
  else:status='marker_only_water'
 special={'loc_fi_florence':'florence','loc_venice':'venice','loc_bruges':'bruges'}.get(c['id']);prefix=special or f'{st}_{kind}'
 records.append(dict(id=c['id'],name=c['name'],kind=kind,style=st,u=c['u'],v=c['v'],renderU=u,renderV=v,anchor=status,offsetMapKm=round(shift,5),assetMid=prefix+'_mid',assetNear=prefix+'_near',historicalReview=s['review']))
(D/'placements.json').write_text(json.dumps(records,ensure_ascii=False,separators=(',',':')))
print('assets',len(assets),'records',len(records),'triangles',sum(a['triangles'] for a in assets.values()))
