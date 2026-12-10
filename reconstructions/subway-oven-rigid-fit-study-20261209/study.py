import bpy,json,sys,hashlib,math,struct,urllib.request
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).parent));from helpers import *
O=Path('output');O.mkdir(exist_ok=True);IN=Path('input');IN.mkdir(exist_ok=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
base='https://models.ronismacbar.com/models/subway-metro-centre-after-v007/'
for f,h in [('scene-08cd2cb52b6d.blend','08cd2cb52b6dd2d8decded6ff87c79b7ee7388ea8448acc1fca08df41ef00a43'),('f320c6cd661e.glb','f320c6cd661ecc1f8157e2e824cd1bfd6880ec566dd73b08a28f3ae35f545200')]:
 (IN/f).write_bytes(urllib.request.urlopen(base+f).read());assert sha(IN/f)==h
raw=(IN/'f320c6cd661e.glb').read_bytes();doc=json.loads(raw[20:20+struct.unpack_from('<I',raw,12)[0]]);web={n.get('name') for n in doc['nodes']}
bpy.ops.wm.open_mainfile(filepath=str((IN/'scene-08cd2cb52b6d.blend').resolve()));S=bpy.context.scene;D=bpy.data.objects;bpy.context.view_layer.update()
oven=D['AFTER Lincoln V2500 1353 QS oven'];nemco=D['AFTER Nemco 9020 chiller'];table=D['AFTER Stainless table 60x30 oven and Nemco'];wall=D['AFTER Original Subway customer screen 206in x 4in'];cold=D['AFTER Cold prep well'];T=bb(table);W=bb(wall);C=bb(cold);original=oven.matrix_world.copy();nm=nemco.matrix_world.copy();pivot=center(oven)
baseFP={o.name:fingerprint(o) for o in S.objects};meshFP={o.name:meshhash(o) for o in S.objects if o.type=='MESH'};matFP={m.name:matfinger(m) for m in bpy.data.materials};allowed={o.name for r in [oven,nemco] for o in group(r)}
feet=[o for o in group(oven) if o.type=='MESH' and o.name.startswith('AFTER Oven | Foot')];nf=[o for o in group(nemco) if o.type=='MESH' and 'Qualitative rubber foot' in o.name];assert len(feet)==len(nf)==4
rot=Matrix.Translation(pivot)@Matrix.Rotation(-math.pi/2,4,'Z')@Matrix.Translation(-pivot);oven.matrix_world=rot@original;bpy.context.view_layer.update();B=bb(oven);F=bounds(feet);dx=C[0].x-24*I-B[1].x;dy=T[1].y-F[1].y-.02*I
oven.matrix_world=Matrix.Translation((dx,dy,0))@rot@original;bpy.context.view_layer.update();OB=bb(oven);NB=bb(nemco);ndx=OB[0].x-6*I-NB[1].x;nemco.matrix_world=Matrix.Translation((ndx,0,0))@nm;bpy.context.view_layer.update()
def contacts(fs):
 res=[]
 for f in fs:
  b=bounds([f]);hits=0
  for x in [b[0].x,b[1].x]:
   for y in [b[0].y,b[1].y]:
    p=Vector((x,y,b[0].z))
    for t in group(table):
     if t.type!='MESH':continue
     inv=t.matrix_world.inverted();hit,pt,_,_=t.ray_cast(inv@(p+Vector((0,0,.002))),inv.to_3x3()@Vector((0,0,-1)),distance=.01)
     if hit and abs((t.matrix_world@pt).z-p.z)<.00002:hits+=1;break
  res.append({'name':f.name,'bounds':simple(b),'supported_corners':hits})
 return res
contact=contacts(feet+nf);inset=.02;contactTrials=[{'inset_inches':inset,'corners':sum(x['supported_corners'] for x in contact)}]
for trialInset in [.125,.25,.375,.5,.625]:
 if sum(x['supported_corners'] for x in contact)==32:break
 dy-= (trialInset-inset)*I;inset=trialInset;oven.matrix_world=Matrix.Translation((dx,dy,0))@rot@original;bpy.context.view_layer.update();OB=bb(oven);contact=contacts(feet+nf);contactTrials.append({'inset_inches':inset,'corners':sum(x['supported_corners'] for x in contact)})

diagnostic={'contact_trials':contactTrials,'feet':contact,'table_components':[{'name':o.name,'bounds':simple(bounds([o]))} for o in group(table) if o.type=='MESH'],'rays':[]}
for f in feet:
 b=bounds([f])
 for x in [b[0].x,b[1].x]:
  for y in [b[0].y,b[1].y]:
   point=Vector((x,y,b[0].z));r=[]
   for t in group(table):
    if t.type!='MESH':continue
    inv=t.matrix_world.inverted();hit,pt,_,_=t.ray_cast(inv@(point+Vector((0,0,.02))),inv.to_3x3()@Vector((0,0,-1)),distance=.1)
    if hit:r.append({'part':t.name,'hit_z':(t.matrix_world@pt).z,'foot_gap_inches':(point.z-(t.matrix_world@pt).z)/I})
   diagnostic['rays'].append({'foot':f.name,'point':list(point),'hits':r})
(O/'contact-diagnostic.json').write_text(json.dumps(diagnostic,indent=2))
