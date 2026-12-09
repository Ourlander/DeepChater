"""MAP-020: deterministic miniature near-LOD art. Retains mid LOD and all placement data.
Uses MAP-007 mesh writer; no claims of historic survey accuracy."""
from pathlib import Path
import json, math, random, numpy as np
R=Path(__file__).resolve().parents[1]
# Load only original geometry helpers, not its build entry point.
exec((R/'tools/build_settlements.py').read_text().split('\nassets={}')[0],globals())
D=R/'settlements'

def tint(c,k):return '#'+''.join(f'{max(0,min(255,round(v*k))):02x}' for v in rgb(c))
class TownMesh(Mesh):
 def transform(self,start,x,z,angle):
  c,s=math.cos(angle),math.sin(angle)
  for i in range(start,len(self.p)):
   a,b,d=self.p[i];self.p[i]=(x+c*a-s*d,b,z+s*a+c*d)
 def disk(self,x,z,r,y,h,col,n=12):
  for i in range(n):
   a=2*math.pi*i/n;b=2*math.pi*(i+1)/n
   p=(x+r*math.cos(a),y,z+r*math.sin(a));q=(x+r*math.cos(b),y,z+r*math.sin(b));P=(p[0],y+h,p[2]);Q=(q[0],y+h,q[2]);self.quad(p,P,Q,q,col);self.tri((x,y+h,z),Q,P,tint(col,1.04));self.tri((x,y,z),p,q,col)
 def strip(self,a,b,w,y,h,col):
  dx,dz=b[0]-a[0],b[1]-a[1];l=math.hypot(dx,dz);start=len(self.p);self.box(0,0,l,w,h,col,y);self.transform(start,(a[0]+b[0])/2,(a[1]+b[1])/2,math.atan2(dz,dx))
 def window(self,x,z,w,h,y,trim):
  self.quad((x-w/2,y,z),(x-w/2,y+h,z),(x+w/2,y+h,z),(x+w/2,y,z),'#443c33')
  self.quad((x-w*.63,y-h*.1,z-.0004),(x-w*.63,y,z-.0004),(x+w*.63,y,z-.0004),(x+w*.63,y-h*.1,z-.0004),trim)
 def dwelling(self,x,z,w,d,h,style,rng,angle=0,detail=True):
  wall,roof,trim,slope=styles[style]; wall=tint(wall,rng.uniform(.87,1.08));roof=tint(roof,rng.uniform(.79,1.14)); start=len(self.p)
  self.box(0,0,w,d,h,wall);self.box(0,0,w*1.035,d*1.035,.009,tint(trim,1.06),0);self.roof(0,0,w*1.12,d*1.09,h,w*slope,roof)
  self.box(0,0,.009,d*1.09,.006,tint(roof,1.12),h+w*slope-.002)
  self.box(0,0,w*1.06,d*1.06,.007,trim,h-.007)
  self.box(w*.25,d*.20,.016,.018,w*.36,tint(trim,.95),h+w*slope*.39)
  if detail:
   for side in [0,1,2,3]:
    a=side*math.pi/2; front=w if side%2==0 else d; depth=d if side%2==0 else w; st=len(self.p)
    for xx in [-front*.25,front*.25]:
     for yy in ([.40,.69] if h>.105 else [.59]):self.window(xx,-depth/2-.001,front*.13,h*.16,h*yy,trim)
    if side==0:self.window(0,-depth/2-.001,front*.20,h*.36,.008,trim)
    if style in ('central','northern'):
     for xx in [-front*.44,0,front*.44]:
      zz=-depth/2-.0015;self.quad((xx-.003,0,zz),(xx-.003,h,zz),(xx+.003,h,zz),(xx+.003,0,zz),trim)
     zz=-depth/2-.0016;self.quad((-front/2,h*.44,zz),(-front/2,h*.44+.006,zz),(front/2,h*.44+.006,zz),(front/2,h*.44,zz),trim)
    self.transform(st,0,0,a)
  self.transform(start,x,z,angle)
 def roundtower(self,x,z,r,h,style):
  wall,roof,trim,slope=styles[style];self.disk(x,z,r,0,h,wall,10);self.disk(x,z,r*1.13,h,.014,trim,10)
  for i in range(8):
   a=i*math.tau/8;st=len(self.p);self.box(0,0,r*.52,r*.43,r*.43,wall,h+.014);self.transform(st,x+r*.90*math.cos(a),z+r*.90*math.sin(a),a)
 def wallring(self,style,rx,rz,h):
  wall,roof,trim,slope=styles[style];corners=[(-rx*.72,-rz),(rx*.72,-rz),(rx,-rz*.63),(rx,rz*.63),(rx*.72,rz),(-rx*.72,rz),(-rx,rz*.63),(-rx,-rz*.63)]
  for i,a in enumerate(corners):
   b=corners[(i+1)%8];segments=[(a,b)]
   if i in (0,4):
    def t(k):return (a[0]+(b[0]-a[0])*k,a[1]+(b[1]-a[1])*k)
    segments=[(a,t(.41)),(t(.59),b)]
    for k in [.35,.65]:
     x,z=t(k);self.tower(x,z,.065,h+.08,style,True)
   for u,v in segments:
    self.strip(u,v,.034,0,h,wall);self.strip(u,v,.048,h,.012,trim)
    n=max(2,int(math.dist(u,v)/.055))
    for j in range(n):
     t=(j+.5)/n;x=u[0]+(v[0]-u[0])*t;z=u[1]+(v[1]-u[1])*t;st=len(self.p);self.box(0,0,.027,.044,.025,wall,h+.012);self.transform(st,x,z,math.atan2(v[1]-u[1],v[0]-u[0]))
  for x,z in corners:self.roundtower(x,z,.046,h+.046,style)

def city(style,kind,landmark=None):
 m=TownMesh();rng=random.Random('map020/'+style+'/'+kind+'/'+str(landmark));wall,roof,trim,slope=styles[style]
 if kind=='castle':
  m.wallring(style,.36,.32,.12);m.box(0,-.06,.25,.20,.22,wall);m.roof(0,-.06,.27,.22,.22,.095,roof);m.roundtower(.17,-.12,.065,.32,style);m.tower(-.15,.10,.10,.25,style,True,True);m.dwelling(.05,.15,.14,.1,.07,style,rng);return m
 # Main streets, internal square and distinct quarters; no rectangular housing grid.
 large=kind in ('capital','city'); n={'capital':28,'city':22,'port':19,'town':14,'village':8}[kind]
 if large and landmark!='venice':m.wallring(style,.46,.43,.082)
 for a,b in [((0,-.43),(0,.43)),((-.40,.025),(.40,.025))]:m.strip(a,b,.043,.001,.003,'#aa9577')
 if kind!='village':m.box(0,.08,.19,.14,.004,'#b6a58b',.001)
 # Jittered rows facing streets, rotated around quarter-specific axes, avoiding central monument.
 pts=[]
 for i in range(-3,4):
  for j in range(-3,4):
   x=i*.111+rng.uniform(-.012,.012);z=j*.108+rng.uniform(-.012,.012)
   if abs(x)<.069 or abs(z-.025)<.07 or (abs(x)<.19 and abs(z)<.21):continue
   if x*x/.42**2+z*z/.40**2>1.10:continue
   pts.append((x,z))
 rng.shuffle(pts)
 for x,z in pts[:n]:
  w=rng.uniform(.071,.092);d=rng.uniform(.073,.103);h=rng.uniform(.068,.125)*(1.15 if large else .9)
  m.dwelling(x,z,w,d,h,style,rng,(0 if abs(x)>abs(z) else math.pi/2)+rng.uniform(-.16,.16))
 if landmark=='florence':
  # Prior historical envelope: octagonal dome, no finished lantern; campanile.
  m.box(.047,-.10,.173,.28,.145,'#d9c8a7');m.box(.047,-.10,.23,.086,.13,'#ded0b5');m.roof(.047,-.20,.178,.12,.145,.055,'#a05b41');m.disk(.047,-.085,.100,.145,.073,'#b3af94',8);m.dome(.047,-.085,.218,.108,.145,'#b35c44');
  for i in range(8):
   a=i*math.tau/8
   rings=[(0,1),(.32,.91),(.62,.69),(.86,.36),(1,.04)]
   for (ya,ra),(yb,rb) in zip(rings,rings[1:]):
    def p(t,r,y):return (.047+.109*r*math.cos(t),.218+.145*y,-.085+.109*r*math.sin(t))
    m.quad(p(a-.025,ra,ya),p(a-.025,rb,yb),p(a+.025,rb,yb),p(a+.025,ra,ya),'#e0bb91')
  m.tower(-.092,-.19,.071,.34,'italian',True);m.box(-.092,-.19,.078,.078,.009,'#ded0b4',.29)
 elif landmark=='venice':
  # Symbolic palazzo, not invented canals or a surveyed historical shoreline.
  m.box(.035,-.10,.31,.19,.16,'#d6bfa3');m.roof(.035,-.10,.32,.20,.16,.048,'#aa6148')
  for i in range(7):
   x=-.095+i*.043;m.box(x,-.199,.013,.008,.071,'#e9d6bd',.005);m.window(x,-.201,.022,.031,.105,'#e5c6a6')
  m.tower(-.145,.12,.075,.29,'italian',True,True)
 elif landmark=='bruges':
  m.box(0,-.085,.23,.18,.115,'#ab7358');m.roof(0,-.085,.24,.19,.115,.085,'#634b40');m.tower(0,-.085,.11,.33,'central',True,False)
 elif kind=='village':m.dwelling(.055,-.065,.14,.17,.085,style,rng,math.pi/2)
 else:
  m.box(.03,-.10,.13,.20,.125,wall);m.roof(.03,-.10,.14,.21,.125,.075,roof);m.tower(-.09,-.05,.065,.235,style,True,style in ('central','atlantic','northern'))
 if kind=='port' or landmark=='venice':
  for x in [-.14,.14]:m.dwelling(x,.31,.125,.12,.08,style,rng,math.pi/2,False)
 return m

if __name__=='__main__':
 assets=json.loads((D/'models.json').read_text());counts={};previous=json.loads((D/'city_art.json').read_text())['nearRebuilt'] if (D/'city_art.json').exists() else {}
 for key in sorted(assets):
  if not key.endswith('_near'):continue
  parts=key.split('_');name=parts[0];landmark=None
  if name in ('florence','venice','bruges'):
   landmark=name;style='central' if name=='bruges' else 'italian';kind='port' if name=='bruges' else 'capital'
  else:style,kind=parts[:2]
  before=previous.get(key,{}).get('before',assets[key]['triangles']);m=city(style,kind,landmark);a=m.save(key);assets[key]=a;counts[key]={'before':before,'after':a['triangles']}
 (D/'models.json').write_text(json.dumps(assets,separators=(',',':')))
 (D/'city_art.json').write_text(json.dumps({'version':'MAP-020','scope':'artistic strategic miniature, not historical reconstruction','nearRebuilt':counts,'midUnchanged':True,'placementUnchanged':True},indent=2))
 print(len(counts),'near assets;',sum(x['after'] for x in counts.values()),'near triangles;',sum(a['triangles'] for a in assets.values()),'all triangles')
