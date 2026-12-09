"""MAP010 deterministic artistic field texture and fixed approximate lake heights.
All positions and source polygons retained. No new DEM or historic land use.
"""
from pathlib import Path
import json, numpy as np
from PIL import Image
from scipy.spatial import cKDTree
from scipy.ndimage import map_coordinates, gaussian_filter
R=Path(__file__).resolve().parents[1]; D=R/'landscape'; m=json.loads((R/'data/manifest.json').read_text()); rng=np.random.default_rng(145010)
# Periodic, nonrectangular parcels; local rows rotate independently. All texture borders wrap.
N=1024; n=9; xy=np.array([(i,j) for j in range(n) for i in range(n)],float);xy=(xy+rng.uniform(.14,.86,xy.shape))/n
q=np.stack(np.meshgrid((np.arange(N)+.5)/N,(np.arange(N)+.5)/N),axis=-1)
# A small periodic distortion breaks the hard Voronoi straight edges.
x,y=q[:,:,0],q[:,:,1]; xx=(x+.010*np.sin(2*np.pi*(4*y+2*x))+.004*np.sin(2*np.pi*9*y))%1; yy=(y+.008*np.cos(2*np.pi*(3*x-2*y)))%1
v,ids=cKDTree(xy,boxsize=1).query(np.stack([xx,yy],axis=-1),k=2)
first=ids[:,:,0];delta=(q-xy[first]+.5)%1-.5;angle=rng.uniform(0,np.pi,len(xy)); phase=delta[:,:,0]*np.cos(angle[first])+delta[:,:,1]*np.sin(angle[first]);rows=np.sin(2*np.pi*phase*rng.uniform(75,145,len(xy))[first]); palette=np.array([[154,151,87],[181,161,97],[116,143,76],[143,155,95],[166,137,83],[187,174,119],[106,133,73],[153,133,88]],float); colors=palette[rng.integers(0,len(palette),len(xy))][first].copy(); rowStrength=rng.uniform(2,10,len(xy))[first]; colors+=rows[:,:,None]*rowStrength[:,:,None]; gap=np.clip((v[:,:,1]-v[:,:,0]-.002)/.006,0,1); noise=gaussian_filter(rng.normal(0,1,(N,N)),1.3,mode='wrap')*8; colors=colors*gap[:,:,None]+np.array([91,112,65])*(1-gap[:,:,None]);colors+=noise[:,:,None];Image.fromarray(np.clip(colors,0,255).astype('uint8')).save(D/'fields.png')
# Lake levels from existing finest continent tiles, stable independent of visible LOD.
lakes=json.loads((D/'lakes.json').read_text()); w,d=m['widthKm'],m['depthKm'];tw=w/m['tilesX'];td=d/m['tilesZ'];cache={}
def sample(x,z):
 a=min(m['tilesX']-1,max(0,int(x/tw))); b=min(m['tilesZ']-1,max(0,int(z/td))); key=(a,b)
 if key not in cache:cache[key]=np.fromfile(R/f'data/tiles/{a}_{b}.i16','<i2').reshape(m['segments']+1,m['segments']+1).astype(float)
 return float(map_coordinates(cache[key], [[(z/td-b)*m['segments']],[(x/tw-a)*m['segments']]],order=1,mode='nearest')[0])
for lake in lakes:
 pts=np.array(lake['outline']); samples=[]
 for a,b in zip(pts[:-1],pts[1:]):
  k=max(1,int(np.ceil(np.linalg.norm(b-a)/1.5)))
  for t in np.arange(k)/k:samples.append(sample(*(a+(b-a)*t)))
 q25,q75=np.percentile(samples,[25,75]);lake['surfaceApproxM']=round(max(0,q75),1);lake['shoreSpreadM']=round(float(q75-q25),1);lake['surfaceSource']='MAP009 existing DEM shore p75; artistic approximation, not surveyed water level'
# Two source polygons are the Upper/Lower Lake Constance reference. Modern approximate
# elevation, not a 1450 water-level reconstruction. Correct only this test area.
for lake in lakes:
 if lake['id'] in {'lake_85_0','lake_91_0'}:
  lake['surfaceApproxM']=395.0;lake['shoreCorrection']=True;lake['shoreBlendMapKm']=5.0;lake['surfaceSource']='Modern approximate 395 m; https://doi.org/10.1371/journal.pone.0294752 ; artistic shoreline transition, not historical level'
(D/'lake_surfaces.json').write_text(json.dumps(lakes,separators=(',',':')))
print('generated',len(lakes),'lake approximations and irregular periodic 1024 texture')
