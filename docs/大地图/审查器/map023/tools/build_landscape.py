"""Artistic vegetation, existing source vectors. No historical land-cover claim."""
import argparse,json,math,hashlib
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
from scipy.ndimage import zoom, gaussian_filter, distance_transform_edt, map_coordinates
from scipy.spatial import cKDTree
from scipy.interpolate import RegularGridInterpolator
from shapely.geometry import LineString,Polygon,box
R=Path(__file__).resolve().parents[1]; out=R/'landscape';out.mkdir(exist_ok=True)
p=argparse.ArgumentParser();p.add_argument('source',type=Path,nargs='?',default=out/'source',help='original 审查器 directory');a=p.parse_args()
m=json.loads((R/'data/manifest.json').read_text()); W,H=2048,1280; rng=np.random.default_rng(1450); w,d=m['widthKm'],m['depthKm'];proj=m['projection']
def read(n):return json.loads((a.source/(n+'.js')).read_text().split(' = ',1)[1].strip().rstrip(';'))
def project(lon,lat):
 phi=math.radians(lat);th=proj['n']*math.radians(lon-15);q=math.tan(math.pi/4-phi/2)/((1-proj['E']*math.sin(phi))/(1+proj['E']*math.sin(phi)))**(proj['E']/2);r=proj['A']*proj['F']*q**proj['n'];return ((r*math.sin(th)-proj['x0'])/1000,(proj['y1']-(proj['rho0']-r*math.cos(th)))/1000)
land=np.array(Image.open(R/'data/land_mask.png').convert('L').resize((W,H),Image.Resampling.BOX))/255.; valid=land>.75
height=np.fromfile(R/'data/coarse.i16','<i2').reshape(m['tilesZ']*16+1,m['tilesX']*16+1).astype(float); y,x=np.mgrid[0:H,0:W]; yy=y/(H-1)*(height.shape[0]-1);xx=x/(W-1)*(height.shape[1]-1);h=map_coordinates(height,[yy,xx],order=1);dz,dx=np.gradient(h,d/H*1000,w/W*1000);slope=np.hypot(dx,dz)
def noise(rows,cols):
 arr=rng.random((rows,cols));return zoom(arr,(H/rows,W/cols),order=1)[:H,:W]
# Broad landscape patterns, not a remote-sensing classification. Distance is to original atlas settlements.
pts=np.array([[c['u']*w,c['v']*d] for c in m['cities']]); q=np.column_stack([(x.ravel()+.5)*w/W,(y.ravel()+.5)*d/H]);dist=cKDTree(pts).query(q,workers=2)[0].reshape(H,W)
n=.58*noise(33,53)+.29*noise(91,146)+.13*noise(230,368);n2=noise(85,136)
# Don't treat atlas coverage as historical population or infer actual climate from the DEM.
wood=np.clip((n-.30)*3.1,0,1)*np.clip((2400-h)/1400,0,1)*np.clip((.36-slope)/.24,0,1)
farms=np.clip(1-dist/35,0,1)*np.clip((.14-slope)/.11,0,1)*np.clip((1000-h)/700,0,1)*np.clip((n2-.22)*1.9,0,1)
farms*=1-.55*wood;wood*=1-.62*farms;wood*=valid;farms*=valid
rgb=np.uint8(np.round(np.stack([wood,farms,valid],-1)*255));Image.fromarray(rgb).save(out/'cover.png');(out/'cover.rgb').write_bytes(rgb.tobytes())
# A seamless repeat of irregular field parcels. Tile edges use the same color gutter.
im=Image.new('RGB',(512,512),(107,124,73));dr=ImageDraw.Draw(im);palette=[(154,146,87),(132,146,85),(174,151,90),(115,138,76),(147,130,82),(166,165,112)]
ys=[0,48,116,174,249,305,389,453,512]
for j in range(len(ys)-1):
 xs=[0];
 while xs[-1]<512:xs.append(min(512,xs[-1]+int(rng.integers(36,102))))
 for i in range(len(xs)-1):
  x0,x1,y0,y1=xs[i],xs[i+1],ys[j],ys[j+1];gap=int(rng.integers(2,5));col=palette[int(rng.integers(len(palette)))];
  if x1-x0<2*gap+4:continue
  dr.rectangle((x0+gap,y0+gap,x1-gap-1,y1-gap-1),fill=col)
  if rng.random()<.55:
   for k in range(x0+gap+3,x1-gap,7):dr.line((k,y0+gap+1,k,y1-gap-2),fill=tuple(max(0,c-13) for c in col),width=1)
im.save(out/'fields.png')
roads=read('l1_roads_natural');water=read('l1_water');local=read('l2_vectors');paths=[];bounds=box(0,0,w,d)
def add(records,kind,source):
 for i,r in enumerate(records):
  if r.get('m')=='sea':continue
  pts=r.get('pts',[])
  if len(pts)<2:continue
  try:g=LineString([project(*v) for v in pts]).intersection(bounds)
  except (ValueError,TypeError):continue
  for j,line in enumerate([g] if g.geom_type=='LineString' else getattr(g,'geoms',[])):
   if line.geom_type!='LineString' or line.length<.01:continue
   p=[[round(x,4),round(z,4)] for x,z in line.coords]; b=[round(v,4) for v in line.bounds];paths.append({'id':f'{source}_{i}_{j}','kind':kind if kind=='river' else ('main' if r.get('cls')=='main' else 'track' if r.get('cls')=='track' else 'road'),'bounds':b,'pts':p,'source':source})
add(roads['roads'],'road','atlas_road');add(roads['tracks'],'road','atlas_track');add(local['roads'],'road','tuscany_road');add(water['rivers'],'river','natural_earth_50m')
# Optional previously delivered Arno schematic; explicit provenance and no duplicate from an overlapping source check.
arno=Path(__file__).resolve().parents[2]/'DeepChater_MAP002/data/arno_schematic.json'
# Store earlier data in this package for reproducibility if present.
if arno.exists() and not (out/'arno_schematic.json').exists():(out/'arno_schematic.json').write_bytes(arno.read_bytes())
if (out/'arno_schematic.json').exists():add([{'pts':json.loads((out/'arno_schematic.json').read_text())['points']}],'river','arno_schematic')
(out/'paths.json').write_text(json.dumps(paths,separators=(',',':')))
# Modern source lake outlines and symbolic river widths, not historical hydrography.
WW,HH=8192,5120
lake=Image.new('L',(WW,HH));river=Image.new('L',(WW,HH));ld=ImageDraw.Draw(lake);rd=ImageDraw.Draw(river)
def pixel(x,z):return (x/w*WW,z/d*HH)
lakes=[]
for i,pts in enumerate(water['lakes']):
 try:g=Polygon([project(*v) for v in pts]).buffer(0).intersection(bounds)
 except (ValueError,TypeError):continue
 for j,poly in enumerate([g] if g.geom_type=='Polygon' else getattr(g,'geoms',[])):
  if poly.geom_type!='Polygon' or poly.area<.01:continue
  ld.polygon([pixel(x,z) for x,z in poly.exterior.coords],fill=255)
  for ring in poly.interiors:ld.polygon([pixel(x,z) for x,z in ring.coords],fill=0)
  lakes.append({'id':f'lake_{i}_{j}','bounds':list(poly.bounds),'areaMapKm2':poly.area,'outline':list(poly.exterior.coords)})
for rec in paths:
 if rec['kind']=='river':rd.line([pixel(*v) for v in rec['pts']],fill=255,width=2,joint='curve')
Image.merge('RGB',(lake,river,Image.new('L',(WW,HH)))).save(out/'water.png',optimize=True)
(out/'lakes.json').write_text(json.dumps(lakes,separators=(',',':')))
wet=np.asarray(lake.resize((W,H),Image.Resampling.BOX))>0
rgb[wet]=0;Image.fromarray(rgb).save(out/'cover.png');(out/'cover.rgb').write_bytes(rgb.tobytes())
meta={'lakeCount':len(lakes),'waterWidth':WW,'waterHeight':HH,'width':W,'height':H,'fieldRepeatKm':7,'seed':1450,'paths':len(paths),'pathCounts':{k:sum(r['kind']==k for r in paths) for k in ['main','road','track','river']},'sourceNotes':['landscape cover and fields are artistic, not historical land use','original atlas roads and tracks are schematic, not navigable gameplay paths','Natural Earth modern rivers and lake outlines; Arno approximate control points; river width symbolic'],'sourceHashes':{n:hashlib.sha256((a.source/(n+'.js')).read_bytes()).hexdigest() for n in ['l1_roads_natural','l1_water','l2_vectors']}}
(out/'meta.json').write_text(json.dumps(meta,indent=2));print(meta)
