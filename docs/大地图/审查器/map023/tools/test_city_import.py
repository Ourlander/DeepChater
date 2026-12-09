"""Exercise actual --apply in an isolated temporary dataset; live map untouched."""
import tempfile, json, shutil, sys
from pathlib import Path
import trimesh
import import_city_glb as I
origin=I.D;key='florence_near';source=origin/'glb'/f'{key}.glb';a,p,c=I.convert(source);assert a['triangles']==6188
try:I.convert(source,10)
except ValueError:pass
else:raise AssertionError('budget guard')
with tempfile.TemporaryDirectory() as tmp:
 I.D=Path(tmp);(I.D/'glb').mkdir();shutil.copy(origin/'models.json',I.D/'models.json');shutil.copy(source,I.D/'glb'/source.name);before=json.loads((I.D/'models.json').read_text());sys.argv=['import_city_glb.py',key,str(source),'--apply'];I.main();after=json.loads((I.D/'models.json').read_text());assert all(after[k]==v for k,v in before.items() if k!=key);assert after[key]['triangles']==a['triangles'];s=trimesh.load(I.D/'glb'/source.name,force='scene',process=False);assert sum(len(g.faces) for g in s.geometry.values())==a['triangles']
print('GLB conversion, budget rejection, isolated apply and reload passed')
