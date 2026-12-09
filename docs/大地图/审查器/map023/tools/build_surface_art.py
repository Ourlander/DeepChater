"""Artistic albedo from existing height and cover; no new geodata."""
from pathlib import Path
import json,numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
root=Path(__file__).resolve().parents[1];m=json.loads((root/'data/manifest.json').read_text());w,h=4096,2560;N=m['segments'];nx,nz=m['tilesX'],m['tilesZ'];out=root/'surface';out.mkdir(exist_ok=True)
a=np.empty((nz*N+1,nx*N+1),dtype=np.int16)
for j in range(nz):
 for i in range(nx):a[j*N:j*N+N+1,i*N:i*N+N+1]=np.fromfile(root/f'data/tiles/{i}_{j}.i16','<i2').reshape(N+1,N+1)
def resize(a):return np.asarray(Image.fromarray(a.astype('float32')).resize((w,h),Image.Resampling.BILINEAR))
def sm(a,b,x):t=np.clip((x-a)/(b-a),0,1);return t*t*(3-2*t)
def mix(a,b,t):return a*(1-t[...,None])+np.array(b,dtype='float32')*t[...,None]
elev=np.maximum(0,resize(a));del a
forest=np.asarray(Image.open(root/'landscape/cover.png').getchannel('R').resize((w,h),Image.Resampling.BILINEAR),dtype=np.float32)/255
rng=np.random.default_rng(145014);noise=resize(gaussian_filter(rng.normal(size=(160,256)),1.0));noise=(noise-noise.mean())/(noise.std()+1e-6);fine=resize(rng.random((640,1024),dtype=np.float32)-.5)
moist=np.clip(.38+.40*forest+.10*noise,0,1);grass=mix(np.array([169,155,93],np.float32),[113,151,89],moist)
grass=mix(grass,[126,151,101],sm(400,1700,elev)*.55);grass=mix(grass,[147,141,126],sm(1400,2800,elev)*.82);grass=mix(grass,[219,221,214],sm(2600,3700,elev)*.95);grass+=(noise*3+fine*6)[...,None]
rgb=np.uint8(np.rint(np.clip(grass,0,255)));Image.fromarray(rgb).save(out/'albedo.jpg',quality=94,subsampling=0)
(out/'manifest.json').write_text(json.dumps({'size':[w,h],'seed':145014,'source':'existing DEM and artistic cover only','palette':'artistic sRGB, unlit albedo, no coast baked','historicalLandUse':False,'newElevationData':False},indent=2));print('albedo',rgb.shape,flush=True)
