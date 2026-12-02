import struct,json,copy,hashlib
from pathlib import Path
P=Path(__file__).resolve().parents[1];base=P.parent/'la-vista-v031-wall-period-20261202/model.glb'
def read(p):
 b=p.read_bytes();n=struct.unpack_from('<I',b,12)[0];d=json.loads(b[20:20+n]);z=20+n;size=struct.unpack_from('<I',b,z)[0];return d,b[z+8:z+8+size]
a,ab=read(base);b,bb=read(P/'canvases.glb');original=copy.deepcopy(a)
assert len(a['buffers'])==len(b['buffers'])==1;assert not any(k in b for k in ['skins','animations'])
offset=len(ab);keys=['accessors','bufferViews','meshes','materials','nodes','images','textures','samplers'];offsets={k:len(a.get(k,[])) for k in keys}
for v in b['bufferViews']:v['byteOffset']=v.get('byteOffset',0)+offset
for v in b['accessors']:v['bufferView']+=offsets['bufferViews']
for im in b.get('images',[]):im['bufferView']+=offsets['bufferViews']
for tex in b.get('textures',[]):
 if 'source' in tex:tex['source']+=offsets['images']
 if 'sampler' in tex:tex['sampler']+=offsets['samplers']
def material_textures(d):
 if isinstance(d,dict):
  for k,v in d.items():
   if k.endswith('Texture') and isinstance(v,dict) and 'index' in v:v['index']+=offsets['textures']
   else:material_textures(v)
 elif isinstance(d,list):
  for v in d:material_textures(v)
for m in b.get('materials',[]):material_textures(m)
for m in b['meshes']:
 for p in m['primitives']:
  p['attributes']={k:v+offsets['accessors'] for k,v in p['attributes'].items()}
  if 'indices' in p:p['indices']+=offsets['accessors']
  if 'material' in p:p['material']+=offsets['materials']
for n in b['nodes']:
 if 'mesh' in n:n['mesh']+=offsets['meshes']
 if 'children' in n:n['children']=[x+offsets['nodes'] for x in n['children']]
for k in keys:
 if k in b:a.setdefault(k,[]).extend(b[k])
a['scenes'][a.get('scene',0)]['nodes'] += [n+offsets['nodes'] for n in b['scenes'][b.get('scene',0)]['nodes']]
for key in ['extensionsUsed','extensionsRequired']:
 if key in b:a[key]=list(dict.fromkeys(a.get(key,[])+b[key]))
binary=ab+bb;a['buffers'][0]['byteLength']=len(binary);j=json.dumps(a,separators=(',',':')).encode();j+=b' '*((-len(j))%4);binary+=b'\x00'*((-len(binary))%4)
out=struct.pack('<III',0x46546c67,2,12+8+len(j)+8+len(binary))+struct.pack('<II',len(j),0x4e4f534a)+j+struct.pack('<II',len(binary),0x004e4942)+binary;(P/'model.glb').write_bytes(out)
c,cb=read(P/'model.glb');assert cb[:len(ab)]==ab
for k in keys:assert c.get(k,[])[:len(original.get(k,[]))]==original.get(k,[]),k
assert len(out)<100*1024*1024
proof={'status':'passed','originalBinaryUnchanged':True,'originalNodesMeshesMaterialsAccessorsImagesTexturesSamplersUnchanged':True,'addedMeshes':len(b['meshes']),'addedNodes':len(b['nodes']),'baseSha256':hashlib.sha256(base.read_bytes()).hexdigest(),'sha256':hashlib.sha256(out).hexdigest(),'sizeBytes':len(out)};(P/'merge-proof.json').write_text(json.dumps(proof,indent=2));print(json.dumps(proof))
