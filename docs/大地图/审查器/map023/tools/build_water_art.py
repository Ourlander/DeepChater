"""Extract modern selected natural lake outlines from locally installed basemap-data 2.0.0.
No DEM change. Source coordinates and data attribution retained under LGPL-3.0-or-later.
"""
from pathlib import Path
import json, math, hashlib, numpy as np, cv2
from PIL import Image, ImageDraw
from shapely.geometry import Polygon
from importlib.util import find_spec
R=Path(__file__).resolve().parents[1]; D=R/'water_art'; D.mkdir(exist_ok=True)
m=json.loads((R/'data/manifest.json').read_text()); p=m['projection']; w,d=m['widthKm'],m['depthKm']
s=Path(next(iter(find_spec('mpl_toolkits.basemap_data').submodule_search_locations))); data=(s/'gshhs_i.dat').read_bytes(); meta=(s/'gshhsmeta_i.dat').read_text()
# GSHHG ID, Chinese name, previous ID (if present), modern approximate level, reference.
refs={'italy':'https://academic.oup.com/view-large/82440645','swiss':'https://datalakes.epfl.ch/lakemorphology','constance':'https://doi.org/10.1371/journal.pone.0294752'}
sel={'33537':('日内瓦湖','lake_65_0',372,'swiss'),'33590':('博登湖','lake_91_0',395,'constance'),'35105':('下湖','lake_85_0',395,'constance'),'33680':('加尔达湖',None,65,'italy'),'34334':('科莫湖',None,198,'italy'),'33979':('纳沙泰尔湖',None,429,'swiss'),'35296':('苏黎世湖',None,406,'swiss'),'35506':('卢加诺湖',None,271,'swiss'),'36166':('比尔湖',None,429,'swiss')}
def project(lon,lat):
 phi=np.radians(lat);th=p['n']*np.radians(lon-15);q=np.tan(np.pi/4-phi/2)/((1-p['E']*np.sin(phi))/(1+p['E']*np.sin(phi)))**(p['E']/2);rho=p['A']*p['F']*q**p['n'];return np.column_stack(((rho*np.sin(th)-p['x0'])/1000,(p['y1']-(p['rho0']-rho*np.cos(th)))/1000))
old=json.loads((R/'landscape/lake_surfaces.json').read_text()); by={a['id']:a for a in old}; features=[]; audit=[]
for line in meta.splitlines():
 a=line.split(); gid=a[-1]
 if gid not in sel:continue
 name,prev,level,ref=sel[gid]; c=np.frombuffer(data,'<f4',count=int(a[2])*2,offset=int(a[5])).reshape(-1,2).astype(float); assert a[0]=='2';
 if not np.array_equal(c[0],c[-1]):c=np.vstack((c,c[0]))
 points=project(*c.T); g=Polygon(points);assert g.is_valid and g.area>0 and g.bounds[0]>=0 and g.bounds[1]>=0 and g.bounds[2]<=w and g.bounds[3]<=d
 ident=prev or 'gshhg_'+gid; before=by.get(ident); rec={'id':ident,'name':name,'outline':points.tolist(),'bounds':list(g.bounds),'areaMapKm2':g.area,'surfaceApproxM':level,'surfaceSource':refs[ref]+'; modern approximate level, not historical','shoreCorrection':True,'shoreBlendMapKm':4 if prev else 2.5,'geometrySource':'GSHHG 2.3.6 intermediate, basemap-data 2.0.0, LGPL-3.0-or-later','sourceId':gid};by[ident]=rec;features.append({'type':'Feature','properties':{'id':gid,'name':name,'source_meta':line},'geometry':{'type':'Polygon','coordinates':[c.tolist()]}});audit.append({'id':ident,'name':name,'beforePoints':len(before['outline']) if before else 0,'afterPoints':len(points),'levelM':level,'sourceId':gid})
assert len(features)==len(sel)
lakes=list(by.values());(D/'lakes.json').write_text(json.dumps(lakes,ensure_ascii=False,separators=(',',':')));(D/'gshhg_selected.geojson').write_text(json.dumps({'type':'FeatureCollection','features':features},ensure_ascii=False,separators=(',',':')))
(D/'source.json').write_text(json.dumps({'source':'basemap-data 2.0.0 GSHHG 2.3.6 intermediate','license':'LGPL-3.0-or-later','sourceURL':'https://github.com/matplotlib/basemap/tree/v2.0.0/data/basemap_data','dataSha256':hashlib.sha256(data).hexdigest(),'metaSha256':hashlib.sha256(meta.encode()).hexdigest(),'audit':audit},ensure_ascii=False,indent=2))
# The old raster is preserved. R = revised lake mask; G = inherited river mask;
# B = distance into water, normalized independently for inland/sea. Not bathymetry.
orig=Image.open(R/'landscape/water.png').convert('RGB'); W,H=orig.size; lake=Image.new('L',(W,H)); ld=ImageDraw.Draw(lake)
for l in lakes:ld.polygon([(x/w*(W-1),z/d*(H-1)) for x,z in l['outline']],fill=255)
sea=np.asarray(Image.open(R/'data/land_mask.png').convert('L').resize((W,H),Image.Resampling.BILINEAR))<128
lk=np.asarray(lake)>127; B=np.zeros((H,W),np.uint8)
for mask,km in [(sea,12),(lk,3)]:
 dist=cv2.distanceTransform(mask.astype(np.uint8),cv2.DIST_L2,5); vals=np.rint(np.clip((dist-.5)*w/W/km,0,1)*255).astype('uint8');B[mask]=vals[mask];del dist,vals
Image.merge('RGB',(lake,orig.getchannel('G'),Image.fromarray(B))).save(D/'water.png',optimize=True)
print('lake records',len(lakes),'updates',audit,'raster',W,H)
