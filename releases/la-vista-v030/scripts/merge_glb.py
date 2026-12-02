import struct,json,copy,hashlib
from pathlib import Path
P=Path(__file__).resolve().parents[1]
base=Path('/Volumes/Frank 1TB/OpenClaw Storage/builds-v1/checkpoints/la-vista-v029-window-bar-20261129-66f3209f/artifact/roll-em-up-la-vista-web-export-v029/model.glb')
def read(p):
 b=p.read_bytes();n=struct.unpack_from('<I',b,12)[0];d=json.loads(b[20:20+n]);z=20+n;size=struct.unpack_from('<I',b,z)[0];return d,b[z+8:z+8+size]
a,ab=read(base);b,bb=read(P/'letters.glb');original=copy.deepcopy(a)
assert len(a['buffers'])==len(b['buffers'])==1
assert not any(k in b for k in ['textures','images','skins','animations'])
offset=len(ab);offsets={k:len(a.get(k,[])) for k in ['accessors','bufferViews','meshes','materials','nodes']}
for v in b['bufferViews']:v['byteOffset']=v.get('byteOffset',0)+offset
for v in b['accessors']:v['bufferView']+=offsets['bufferViews']
for m in b['meshes']:
 for p in m['primitives']:
  p['attributes']={k:v+offsets['accessors'] for k,v in p['attributes'].items()}
  if 'indices' in p:p['indices']+=offsets['accessors']
  if 'material' in p:p['material']+=offsets['materials']
for n in b['nodes']:
 if 'mesh' in n:n['mesh']+=offsets['meshes']
 if 'children' in n:n['children']=[x+offsets['nodes'] for x in n['children']]
for k in offsets:a.setdefault(k,[]).extend(b.get(k,[]))
a['scenes'][a.get('scene',0)]['nodes'] += [n+offsets['nodes'] for n in b['scenes'][b.get('scene',0)]['nodes']]
for key in ['extensionsUsed','extensionsRequired']:
 if key in b:a[key]=list(dict.fromkeys(a.get(key,[])+b[key]))
binary=ab+bb;a['buffers'][0]['byteLength']=len(binary)
j=json.dumps(a,separators=(',',':')).encode();j+=b' '*((-len(j))%4);binary+=b'\x00'*((-len(binary))%4)
out=struct.pack('<III',0x46546c67,2,12+8+len(j)+8+len(binary))+struct.pack('<II',len(j),0x4e4f534a)+j+struct.pack('<II',len(binary),0x004e4942)+binary
(P/'model.glb').write_bytes(out)
c,cb=read(P/'model.glb');assert cb[:len(ab)]==ab
for k in ['nodes','meshes','accessors','bufferViews','materials']:assert c[k][:len(original.get(k,[]))]==original.get(k,[]),k
for k in ['images','textures','samplers']:assert c.get(k)==original.get(k),k
assert len(out)<100*1024*1024
proof={'status':'passed','originalBinaryUnchanged':True,'originalNodeMeshMaterialAccessorPrefixesUnchanged':True,'originalImagesTexturesSamplersUnchanged':True,'addedMeshes':len(b['meshes']),'baseSha256':hashlib.sha256(base.read_bytes()).hexdigest(),'sha256':hashlib.sha256(out).hexdigest(),'sizeBytes':len(out)}
(P/'merge-proof.json').write_text(json.dumps(proof,indent=2));print(json.dumps(proof))
