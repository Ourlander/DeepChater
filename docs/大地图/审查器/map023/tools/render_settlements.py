"""Render actual model buffers with a CPU z-buffer (not a concept image)."""
from pathlib import Path
import json, math
import numpy as np
from PIL import Image,ImageDraw,ImageFont
R=Path(__file__).resolve().parents[1];A=json.loads((R/'settlements/models.json').read_text());font='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
f=lambda n:ImageFont.truetype(font,n,index=2)
def raster(p,c,img,dep):
 H,W=dep.shape
 for k in range(len(c)):
  a,b,d=p[k*3:k*3+3];den=(b[1]-d[1])*(a[0]-d[0])+(d[0]-b[0])*(a[1]-d[1])
  if abs(den)<1e-8:continue
  lo=np.maximum(0,np.floor(np.min([a[:2],b[:2],d[:2]],axis=0)).astype(int));hi=np.minimum([W-1,H-1],np.ceil(np.max([a[:2],b[:2],d[:2]],axis=0)).astype(int));x0,y0=lo;x1,y1=hi
  if x0>x1 or y0>y1:continue
  x,y=np.meshgrid(np.arange(x0,x1+1)+.5,np.arange(y0,y1+1)+.5)
  u=((b[1]-d[1])*(x-d[0])+(d[0]-b[0])*(y-d[1]))/den;v=((d[1]-a[1])*(x-d[0])+(a[0]-d[0])*(y-d[1]))/den;w=1-u-v;z=u*a[2]+v*b[2]+w*d[2];target=dep[y0:y1+1,x0:x1+1];ok=(u>=-1e-6)&(v>=-1e-6)&(w>=-1e-6)&(z>target);target[ok]=z[ok];img[y0:y1+1,x0:x1+1][ok]=c[k]
def view(key,W=530,H=400):
 a=A[key];p=np.array(a['positions']).reshape(-1,3);c=np.array(a['colors']).reshape(-1,3)[::3];
 # simple plinth; preview ground only
 base=np.array([[-.54,-.018,-.54],[.54,-.018,-.54],[.54,-.018,.54],[-.54,-.018,-.54],[.54,-.018,.54],[-.54,-.018,.54]]);p=np.concatenate([base,p]);c=np.concatenate([np.array([[130,123,98]]*2),c]);q=p.reshape(-1,3,3);n=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]);n/=np.maximum(1e-9,np.linalg.norm(n,axis=1))[:,None];light=np.array([-.45,.85,-.28]);shade=np.clip(.59+.43*np.abs(n@light),.52,1);color=np.clip(c*shade[:,None],0,255).astype('uint8');yaw=2.52;pitch=.81;right=np.array([math.cos(yaw),0,-math.sin(yaw)]);eye=np.array([math.sin(yaw)*math.cos(pitch),math.sin(pitch),math.cos(yaw)*math.cos(pitch)]);up=np.cross(eye,right);scale=min(W*.70,H*.72);pts=np.column_stack([W/2+p@right*scale,H*.56-p@up*scale,p@eye]);img=np.zeros((H,W,3),np.uint8);img[:]=[52,65,60];dep=np.full((H,W),-1e10);raster(pts,color,img,dep);return Image.fromarray(img)
def sheet(filename,title,subtitle,items):
 W,H=550,410;rows=(len(items)+2)//3;im=Image.new('RGB',(W*3+48,(H+47)*rows+112),'#202d29');d=ImageDraw.Draw(im);d.text((22,12),title,font=f(32),fill='#f2e7d0');d.text((22,56),subtitle,font=f(19),fill='#c4c6b6');
 for i,(key,label) in enumerate(items):
  x=12+(i%3)*(W+8);y=95+(i//3)*(H+47);im.paste(view(key,W,H),(x,y));d.text((x+10,y+H+5),f'{label} · {A[key]["triangles"]:,} 三角形',font=f(20),fill='#e7d9bd')
 im.save(R/filename,quality=94,subsampling=0)
sheet('Regional_Architecture.jpg','MAP-007 · 地域建筑模型','同一比例 / 实际网格离线渲染 / 艺术化类型，不代表完整历史复原',[('italian_city_near','意大利城镇'),('atlantic_city_near','西欧大西洋地区'),('central_city_near','中欧城镇'),('iberian_city_near','伊比利亚城镇'),('northern_city_near','北欧城镇'),('eastern_city_near','东部与地中海东岸（占位）')])
sheet('Landmark_Models.jpg','MAP-007 · 1450年地标轮廓','实际近景网格 / 佛罗伦萨穹顶、威尼斯宫殿、布鲁日早期方塔；非建筑测绘',[('florence_near','佛罗伦萨'),('venice_near','威尼斯'),('bruges_near','布鲁日')])
sheet('Settlement_Types.jpg','MAP-007 · 聚落类型与层级','同一比例 / 实际近景网格 / 未来可替换为其他 Agent 的美术资产',[(f'italian_{k}_near',n) for k,n in [('capital','首府'),('city','城市'),('port','港口'),('town','镇'),('village','村庄'),('castle','城堡')]])
