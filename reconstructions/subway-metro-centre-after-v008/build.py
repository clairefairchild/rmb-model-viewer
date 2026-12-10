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
assert sum(x['supported_corners'] for x in contact)==32,contactTrials
# Conservative enclosing-box distance is a LOWER bound on actual surface separation.
# Pony is finite-height, not an imaginary infinitely tall plane.
def boxdist(a,b):return math.sqrt(sum(max(0,a[0][k]-b[1][k],b[0][k]-a[1][k])**2 for k in range(3)))
clearance=sorted([{'part':o.name,'surface_distance_lower_bound_inches':boxdist(bounds([o]),W)/I,'bounds':simple(bounds([o]))} for o in group(oven) if o.type=='MESH'],key=lambda v:v['surface_distance_lower_bound_inches']);assert clearance[0]['surface_distance_lower_bound_inches']>=6
# All visible scene meshes are checked for genuine intersections with moved equipment.
cache={}
def tree(o):
 if o.name not in cache:
  ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());me=ev.to_mesh();cache[o.name]=BVHTree.FromPolygons([ev.matrix_world@v.co for v in me.vertices],[list(p.vertices) for p in me.polygons]);ev.to_mesh_clear()
 return cache[o.name]
others=[o for o in S.objects if o.type=='MESH' and o.name in web and o.name not in allowed and o not in group(table)];collisions=[]
for a in [o for r in [oven,nemco] for o in group(r) if o.type=='MESH']:
 ab=bounds([a])
 for b in others:
  bbx=bounds([b])
  if min(min(ab[1][k],bbx[1][k])-max(ab[0][k],bbx[0][k]) for k in range(3))<=1e-6:continue
  if tree(a).overlap(tree(b)):collisions.append([a.name,b.name])
assert not collisions,collisions
# Separate equipment boxes are disjoint by6 inches. The cold unit stays24in beyond the operating front.
NB=bb(nemco);assert (OB[0].x-NB[1].x)/I>=5.999;assert (C[0].x-OB[1].x)/I>=23.999
# Obtainable rear service access by sliding Nemco18in toward front, unchanged supported native model.
placed=nemco.matrix_world.copy();nemco.location.x-=18*I;bpy.context.view_layer.update();service={'nemco_bounds':simple(bb(nemco)),'rear_gap_inches':(OB[0].x-bb(nemco)[1].x)/I,'contacts':contacts(nf)};assert sum(x['supported_corners'] for x in service['contacts'])==16;assert service['rear_gap_inches']>=23.999;nemco.matrix_world=placed;bpy.context.view_layer.update()
# Record nearby equipment to distinguish 24in side/cooking requirements from behind-unit Nemco.
rootbounds=[]
for r in S.objects:
 if r.type=='EMPTY' and r.name.startswith('AFTER') and r not in [oven,nemco,table] and any(o.type=='MESH' and o.name in web for o in group(r)):
  rb=bb(r);dist=boxdist(OB,rb)/I
  if dist<100:rootbounds.append({'name':r.name,'bounds':simple(rb),'distance_lower_bound_inches':dist})
for r in [oven,nemco]:
 for k in list(r.keys()):
  if isinstance(r[k],str) and any(t in r[k].lower() for t in ['unsupported','7.209','v007','24in separation','24 in separation']):r[k]='Superseded by v008 rigid quarter-turn placement; see revision manifest.'
oven['placement_revision']='v008: rigid clockwise90deg, four native feet supported, controls toward back kitchen with24in clear tabletop, pony minimum3D clearance over6in.';nemco['placement_revision']='v008: native dimensions;6in behind oven, can translate18in frontward for obtainable24in oven rear service clearance.'
changed=[n for n,h in baseFP.items() if fingerprint(D[n])!=h];assert set(changed)<=allowed;assert all(meshhash(D[n])==h for n,h in meshFP.items());assert all(matfinger(bpy.data.materials[n])==h for n,h in matFP.items());assert abs(simple(T)['inches'][1]-30)<.001;assert abs(T[0].y-W[1].y)<1e-6
S['revision']='Subway AFTER v008 original-size rigid quarter-turn oven placement'
report={'status':'rigid_candidate_passed','source_native_sha256':sha(IN/'scene-08cd2cb52b6d.blend'),'source_glb_sha256':sha(IN/'f320c6cd661e.glb'),'table_after':simple(T),'wall_contact_gap_inches':(T[0].y-W[1].y)/I,'oven_after':simple(OB),'nemco_after':simple(NB),'oven_rotation_degrees':-90,'rotation_pivot_m':list(pivot),'oven_translation_after_rotation_inches':[dx/I,dy/I,0],'nemco_translation_inches':[ndx/I,0,0],'appliance_foot_support':contact,'edge_contact_trials':contactTrials,'table_edge_inset_inches':inset,'pony_surface_clearance_lower_bounds':clearance,'pony_all_height_horizontal_gap_inches':(OB[0].y-W[1].y)/I,'cold_control_front_gap_inches':(C[0].x-OB[1].x)/I,'obtainable_rear_service':service,'nearby_roots':rootbounds,'actual_scene_mesh_intersections':collisions,'all_mesh_hashes':meshFP,'all_material_hashes':matFP,'unchanged_object_fingerprints':{n:h for n,h in baseFP.items() if n not in allowed},'changed_objects':changed,'all_native_geometry_unchanged':True,'table_and_seating_unchanged':True,'room_and_door_paths_unchanged':True,'clearance_interpretation':'Six inches to actual finite-height pony surfaces. Conservative part-box to complete pony-box lower bound exceeds6in. The shorter horizontal plan projection is not clearance to an infinitely tall wall. Visualization only, not installation approval.'}
saved={o.name:fingerprint(o) for o in S.objects};bpy.ops.wm.save_as_mainfile(filepath=str((O/'scene.blend').resolve()),compress=True);bpy.ops.wm.open_mainfile(filepath=str((O/'scene.blend').resolve()));S=bpy.context.scene;assert all(fingerprint(bpy.data.objects[n])==h for n,h in saved.items());report['native_reopen_fingerprint_match']=True
for o in S.objects:
 if o.type=='MESH':o.hide_render=o.name not in web
bpy.ops.object.select_all(action='DESELECT')
for o in S.objects:
 if o.type=='MESH' and not o.hide_render:
  o.hide_set(False);o.select_set(True);par=o.parent
  while par:par.hide_set(False);par.select_set(True);par=par.parent
bpy.ops.export_scene.gltf(filepath=str(O/'model.glb'),export_format='GLB',use_selection=True,export_extras=False,export_apply=True,export_cameras=False,export_lights=False,export_animations=False)
S.render.engine='CYCLES';S.cycles.device='CPU';S.cycles.samples=12;S.cycles.use_denoising=True;S.render.resolution_x=1400;S.render.resolution_y=900;S.render.resolution_percentage=100
views=[('01-employee-quarter-turn',(5.9,-.8,2.1),(4.9,-2.65,1.04),35,None),('02-front-wall-contact',(4.6,-4.8,1.8),(4.8,-2.8,.8),28,None),('03-above-fit',(4.8,-2.8,8),(4.8,-2.8,0),24,3.8),('04-pony-clearance',(5.9,-3.9,1.45),(5.1,-2.85,1.08),40,None)]
for name,loc,target,lens,ortho in views:
 d=bpy.data.cameras.new(name);o=bpy.data.objects.new(name,d);S.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler();d.lens=lens;d.clip_start=.02
 if ortho:d.type='ORTHO';d.ortho_scale=ortho
 for n in ['Service front drywall soffit','Menu header actual source line','Beverage drywall soffit']:bpy.data.objects[n].hide_render=bool(ortho)
 S.camera=o;S.render.filepath=str(O/(name+'.png'));bpy.ops.render.render(write_still=True)
report['files']={p.name:{'bytes':p.stat().st_size,'sha256':sha(p)} for p in O.iterdir() if p.name in ['scene.blend','model.glb'] or p.suffix=='.png'};(O/'revision-manifest.json').write_text(json.dumps(report,indent=2));print('V008_RIGID_CANDIDATE_BUILT')
