"""Import a static, untextured, vertex/material-colored strategic GLB proxy.
Normalizes the mesh to Y-up unit footprint, grounded at y=0. Does not change placements.
Usage: python tools/import_city_glb.py asset_key approved_model.glb [--apply]
Default dry-run. Only existing keys, no animation/texture support. Keep source backup.
"""
import argparse, json, re, os, tempfile
from pathlib import Path
import numpy as np, trimesh
R=Path(__file__).resolve().parents[1]; D=R/'settlements'
def convert(path,limit=12000):
 if path.suffix.lower()!='.glb':raise ValueError('GLB only')
 # Reject unsupported features rather than silently discarding them.
 with path.open('rb') as f:
  import struct
  head=f.read(12)
  if len(head)!=12 or head[:4]!=b'glTF' or struct.unpack('<I',head[4:8])[0]!=2:raise ValueError('glTF 2.0 binary required')
  size,typ=struct.unpack('<II',f.read(8));meta=json.loads(f.read(size))
 if meta.get('animations') or meta.get('skins') or meta.get('textures') or any(p.get('targets') or p.get('mode',4)!=4 for m in meta.get('meshes',[]) for p in m.get('primitives',[])):raise ValueError('Only static untextured triangles; bake textures into vertex colors first')
 if meta.get('extensionsRequired'):raise ValueError('Required glTF extensions unsupported')
 for mat in meta.get('materials',[]):
  if mat.get('alphaMode','OPAQUE')!='OPAQUE':raise ValueError('Transparent materials unsupported')
 sc=trimesh.load(path,force='scene',process=False);points=[];colors=[];total=0
 for name in sorted(sc.graph.nodes_geometry):
  transform,key=sc.graph[name];g=sc.geometry[key]
  if not isinstance(g,trimesh.Trimesh) or not len(g.faces):raise ValueError('Invalid triangle geometry')
  v=trimesh.transform_points(g.vertices,transform);faces=np.asarray(g.faces).copy()
  if np.linalg.det(transform[:3,:3])<0:faces=faces[:,[0,2,1]]
  tri=v[faces]; total+=len(tri)
  if total>limit:raise ValueError(f'Triangle budget exceeded: {total} > {limit}')
  visual=g.visual
  if visual.kind=='vertex':
   c=np.asarray(visual.vertex_colors);c=c[faces][...,:3]
  elif visual.kind=='face':c=np.repeat(np.asarray(visual.face_colors)[:,:3][:,None,:],3,axis=1)
  else:
   material=getattr(visual,'material',None);factor=getattr(material,'baseColorFactor',None)
   if factor is None:factor=[192,175,150,255]
   factor=np.asarray(factor,dtype=float)[:3];factor=factor*255 if np.max(factor)<=1 else factor;c=np.broadcast_to(np.rint(factor).astype(np.uint8),tri.shape)
  points.append(tri.reshape(-1,3));colors.append(c.reshape(-1,3))
 if not points:raise ValueError('Empty model')
 p=np.concatenate(points);c=np.concatenate(colors).astype(np.uint8)
 if not np.isfinite(p).all():raise ValueError('Non-finite geometry')
 lo,hi=p.min(0),p.max(0);scale=max(hi[0]-lo[0],hi[2]-lo[2]);
 if scale<=1e-8:raise ValueError('Invalid footprint')
 p=(p-np.array([(lo[0]+hi[0])/2,lo[1],(lo[2]+hi[2])/2]))/scale*.94
 if p[:,1].max()>1.25:raise ValueError('Too tall for miniature proxy')
 p=np.round(p,5).astype(np.float32);q=p.reshape(-1,3,3);ok=np.linalg.norm(np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]),axis=1)>1e-10
 p=q[ok].reshape(-1,3);c=c.reshape(-1,3,3)[ok].reshape(-1,3)
 if not len(p):raise ValueError('Degenerate triangles')
 return {'positions':p.flatten().tolist(),'colors':c.flatten().tolist(),'triangles':len(p)//3,'height':float(p[:,1].max())},p,c

def main():
 ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('key');ap.add_argument('glb',type=Path);ap.add_argument('--apply',action='store_true');a=ap.parse_args();models=json.loads((D/'models.json').read_text());
 if a.key not in models:raise ValueError('Unknown asset key; use an existing key')
 near=a.key.endswith('_near');pair=a.key.rsplit('_',1)[0]+('_mid' if near else '_near');limit=12000 if near else min(3000,models[pair]['triangles']);model,p,c=convert(a.glb,limit)
 if near and model['triangles']<models[pair]['triangles']:raise ValueError('Near model must have at least as many triangles as paired mid')
 print(json.dumps({'key':a.key,'triangles':model['triangles'],'height':model['height'],'apply':a.apply},ensure_ascii=False))
 if not a.apply:return
 # Write both outputs in a staging folder; preserve rollback originals in memory.
 jf=D/'models.json';gf=D/'glb'/f'{a.key}.glb';oldj=jf.read_bytes();oldg=gf.read_bytes();models[a.key]=model
 with tempfile.TemporaryDirectory(dir=D) as tmp:
  tj=Path(tmp)/'models.json';tg=Path(tmp)/'model.glb';tj.write_text(json.dumps(models,separators=(',',':')));trimesh.Trimesh(vertices=p,faces=np.arange(len(p)).reshape(-1,3),vertex_colors=c,process=False).export(tg)
  try:os.replace(tg,gf);os.replace(tj,jf)
  except Exception:gf.write_bytes(oldg);jf.write_bytes(oldj);raise
if __name__=='__main__':main()
