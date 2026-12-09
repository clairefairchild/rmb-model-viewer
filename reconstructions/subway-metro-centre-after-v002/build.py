"""Subway AFTER-only fitout. Immutable public source assets, no private photos."""
import bpy,json,math,hashlib,struct,urllib.request,copy
from pathlib import Path
from mathutils import Vector,Matrix
O=Path('output');O.mkdir(exist_ok=True);I=.0254
BEFORE=Path('public/models/subway-metro-centre-existing-v001/scene-72303f40f85d.blend')
AFTER=Path('public/models/subway-metro-centre-after-v001/scene-b4cbb7a27519.blend')
T=Path('input/taquitos.glb');BG=Path('public/models/subway-metro-centre-existing-v001/d1c6173b69c9.glb')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
expected={BEFORE:'72303f40f85d9b2a8cf8d7f666ef5849374e41f3f43956603a2eadb0daa010e8',AFTER:'b4cbb7a27519d922cf6eac94cfb2674bfcbb98dcb23ec008a57ac269fed3d80f',T:'aa3ef8536e5f35ccb6b2ba5494852f4bf67b89d17a751fb4b20fd611c9b2a916',BG:'d1c6173b69c91ae205b0dada646662ed49bbc8ed2e407d838815616e9700de06'}
for p,h in expected.items():assert sha(p)==h,str(p)
def bounds(obs):
 bpy.context.view_layer.update();ps=[o.matrix_world@Vector(c) for o in obs if o.type=='MESH' for c in o.bound_box];return [Vector([min(p[i] for p in ps) for i in range(3)]),Vector([max(p[i] for p in ps) for i in range(3)])]
def groupobs(r):return [r]+list(r.children_recursive)
def bb(r):return bounds(groupobs(r))
def simple(b):return {'min':list(b[0]),'max':list(b[1]),'inches':list((b[1]-b[0])/I)}
def fingerprint(o):
 d={'type':o.type,'parent':o.parent.name if o.parent else None,'world':[list(r) for r in o.matrix_world],'local':[list(r) for r in o.matrix_local],'hide_render':o.hide_render,'hide_viewport':o.hide_viewport,'props':{k:str(v) for k,v in o.items()},'materials':[m.name if m else None for m in getattr(o.data,'materials',[])]}
 if o.type=='MESH':d['vertices']=[list(v.co) for v in o.data.vertices];d['polys']=[(list(p.vertices),p.material_index,p.use_smooth) for p in o.data.polygons]
 return hashlib.sha256(json.dumps(d,sort_keys=True).encode()).hexdigest()
bpy.ops.wm.open_mainfile(filepath=str(AFTER.resolve()));S=bpy.context.scene;bpy.context.view_layer.update();baseline={o.name:fingerprint(o) for o in S.objects};sourcecount=len(baseline)
# Spatially scoped removal: original front-line cabinetry and the opposite two
# stainless back counters. The low end pony wall and all its devices stay exact.
removegroups=['ASSET_ServiceLine','ASSET_BackCounters','ASSET_SinkBank'];removed=[]
for n in removegroups:
 for o in groupobs(bpy.data.objects[n]):
  removed.append(o.name)
# Exact adjacent sink left of three-comp bank, not the separate vegetable sink.
removed.extend(['Wall hand sink','Hand sink basin','Hand wash faucet'])
for n in removed:bpy.data.objects.remove(bpy.data.objects[n],do_unlink=True)
# Preserve the original bank's wall water filters, which shared its parent but
# are not sink equipment. Restore these exact objects from the source below.
filters=[n for n in removed if n.startswith('Wall water filter')]
# Native source retains architecture. GLB cutaway retains precisely the already
# deployed object's visibility set, plus the authored fitout and menu support.
raw=BG.read_bytes();doc=json.loads(raw[20:20+struct.unpack_from('<I',raw,12)[0]]);webnames={n.get('name') for n in doc['nodes']}
# Copy menu boards from BEFORE, never save or alter BEFORE.
with bpy.data.libraries.load(str(BEFORE.resolve()),link=False) as (src,dst):dst.objects=[n for n in src.objects if n.startswith(('Menu board','Menu category')) or n in filters]
restored=[]
for o in dst.objects:
 if not o:continue
 # Parent is the duplicated source group. Bake original world coordinates before
 # reparenting to the existing original group with its reflected plan frame.
 S.collection.objects.link(o)
bpy.context.view_layer.update()
# Loaded object parents may be unlinked; compute world through their hierarchy.
for o in dst.objects:
 if not o:continue
 # Their original coordinates are plan-positive Y; original frame flips Y.
 local=o.matrix_basis.copy();world=Matrix.Diagonal((1,-1,1,1))@local
 o.parent=None;o.matrix_world=world;restored.append(o.name)
 if o.name in filters:removed.remove(o.name)
# Import the exact public Taquitos model, retain only scoped assets as templates.
pre=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=str(T.resolve()));imported=set(bpy.data.objects)-pre;bpy.context.view_layer.update()
assetnames=['ThreeComp_Regency_01','Front_AG307_01','BoothTable_01','Lineup_02_38002','Lineup_03_RegencyComposite','Lineup_04_SCL2-60-A-HC','Lineup_05_V2500-1353-QS','Lineup_06_9020']
templates={};assetbounds={}
for name in assetnames:
 root=bpy.data.objects[name];obs=[o for o in groupobs(root) if o.type=='MESH'];assetbounds[name]=simple(bounds(obs));templates[name]=[]
 for o in obs:
  mesh=o.data.copy();mesh.transform(o.matrix_world);templates[name].append((o.name,mesh))
for o in imported:bpy.data.objects.remove(o,do_unlink=True)
# Discard unlinked source-group duplicates automatically appended with menu meshes.
for o in list(bpy.data.objects):
 if o.name not in S.objects and o.name not in baseline:bpy.data.objects.remove(o,do_unlink=True)
added=[];inventory={};placements=[]
def empty(name):
 o=bpy.data.objects.new(name,None);S.collection.objects.link(o);added.append(o.name);return o
def instantiate(key,name,angle=0,filterfn=None):
 root=empty(name);root['provenance']='Copied unchanged from immutable Taquitos v036 public GLB';root['source_group']=key
 R=Matrix.Rotation(angle,4,'Z');meshes=[]
 for old,mesh in templates[key]:
  if filterfn and not filterfn(old):continue
  m=mesh.copy();m.transform(R);o=bpy.data.objects.new(name+' | '+old.split('__')[-1],m);S.collection.objects.link(o);o.parent=root;meshes.append(o);added.append(o.name)
 b=bounds(meshes);shift=Vector((-(b[0].x+b[1].x)/2,-(b[0].y+b[1].y)/2,-b[0].z))
 for o in meshes:o.data.transform(Matrix.Translation(shift))
 return root

def locate(root,x,y,z=0):root.location=(x,y,z);bpy.context.view_layer.update();inventory[root.name]=simple(bb(root));return root

def material(name,color,metal=0,rough=.35):
 m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*color,1);p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=rough;return m
steel=material('AFTER stainless design',(.48,.52,.55),.85);black=material('AFTER black mounting hardware',(.025,.028,.03),.4);dark=material('AFTER drain opening',(.025,.03,.035),.3)
def box(name,center,size,mat,parent=None,bevel=0):
 bpy.ops.mesh.primitive_cube_add(size=1,location=center);o=bpy.context.object;o.name=name;o.dimensions=size;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(mat)
 if parent:o.parent=parent
 if bevel:
  m=o.modifiers.new('Manufactured edge design','BEVEL');m.width=bevel;m.segments=3
 added.append(o.name);return o

def cylinder(name,center,radius,depth,mat,parent=None):
 bpy.ops.mesh.primitive_cylinder_add(vertices=24,radius=radius,depth=depth,location=center);o=bpy.context.object;o.name=name;o.data.materials.append(mat);o.parent=parent;added.append(o.name);return o
# Model front direction is +Y toward employee aisle; Taquitos source front is -X.
start=3.52289775;end=8.75529775;customer=-3.23385366;cursor=start+.06;line=[]
def slot(root,width,depth):
 global cursor
 locate(root,cursor+width/2,customer+depth/2,0);line.append(root);cursor+=width+.0508;return root
steam=slot(instantiate('Lineup_02_38002','AFTER Steam well',-math.pi/2),32*I,32*I)
# 30-inch depth worktables derive from AG-307, with end details translated rather
# than globally scaling leg thickness. Whole-foot designed lengths only.
def table(length,name):
 root=instantiate('Front_AG307_01',name,math.pi/2);oldhalf=42*I;newhalf=length*I/2;edge=.14
 for o in root.children:
  for v in o.data.vertices:
   x=v.co.x
   if x<-oldhalf+edge:v.co.x=x+(oldhalf-newhalf)
   elif x>oldhalf-edge:v.co.x=x-(oldhalf-newhalf)
   else:v.co.x=x*(newhalf-edge)/(oldhalf-edge)
 root['dimension_basis']='Explicit design: adapted existing AG-307, not a claimed manufacturer SKU';root['length_inches']=length;root['depth_inches']=30
 return root
# Dip well retains actual bowl/faucet/drain, without Taquitos 36-inch filler table.
diptable=slot(table(12,'AFTER Stainless table 12x30 dip well'),12*I,30*I)
exclude=('304 Stainless top','Four adjustable','Four galvanized','Galvanized steel undershelf','Regency NSF','Undershelf aluminum')
dip=instantiate('Lineup_03_RegencyComposite','AFTER Dip well',-math.pi/2,lambda n:not any(x in n for x in exclude))
rim=next(o for o in dip.children if 'Open bowl with rolled' in o.name);rb=bounds([rim]);deck=35.5*I
# Position bowl at employee side with six-inch tangent setback retained.
locate(dip,diptable.location.x,diptable.location.y+.12,deck+.003-rb[1].z)
rb=bounds([rim]);center=(rb[0]+rb[1])/2;radius=min(rb[1].x-rb[0].x,rb[1].y-rb[0].y)/2-.003
cutter=cylinder('TEMP dip well top opening', (center.x,center.y,deck),radius,.12,dark)
for o in diptable.children:
 if 'Top | 84in width' in o.name:
  mod=o.modifiers.new('Designed dip-well opening','BOOLEAN');mod.object=cutter;mod.operation='DIFFERENCE';bpy.context.view_layer.objects.active=o;bpy.ops.object.modifier_apply(modifier=mod.name)
cuttername=cutter.name;bpy.data.objects.remove(cutter,do_unlink=True);added.remove(cuttername)
cold=slot(instantiate('Lineup_04_SCL2-60-A-HC','AFTER Cold prep well',-math.pi/2),60.25*I,31*I)
reserved=slot(table(48,'AFTER Stainless table 48x30 reserved oven'),48*I,30*I)
reserved['equipment_hold']='Lincoln envelope depth31.25in exceeds30in support by1.25in. Oven intentionally not installed; no scaling or overhang.'
ntable=slot(table(36,'AFTER Stainless table 36x30 finishing'),36*I,30*I)
nemco=locate(instantiate('Lineup_06_9020','AFTER Nemco 9020 chiller',-math.pi/2),ntable.location.x,ntable.location.y,deck)
assert cursor-.0508<=end-.03,(cursor,end)
# Taquitos sink: exact70 x21.5 x43.75 inches, working front toward -Y.
sink=locate(instantiate('ThreeComp_Regency_01','AFTER Three compartment sink',math.pi/2),10.71677017,-.08-21.5*I/2,0)
# Explicit designed large single-basin sink, not inferred existing measurement.
single=empty('AFTER Single basin prep sink DESIGN 30x24');single['dimension_basis']='Explicit design for this revision, not measured as-built or certified product';single['body_envelope_inches']=[30,24,44];single['envelope_inches']=[30,24,48.283465];single['basin_clear_inches']=[26,20,12]
sx=9.282256173587191;sy=-.08-12*I;z=36*I;w=30*I;d=24*I;th=.003
# Open, physically hollow bowl with visible stainless bottom and walls.
box('DESIGN sink bowl bottom',(sx,sy,z-12*I),(26*I,20*I,th),steel,single,.002)
for sign in [-1,1]:
 box('DESIGN sink bowl side',(sx+sign*13*I,sy,z-6*I),(th,20*I,12*I),steel,single,.002)
 box('DESIGN sink bowl end',(sx,sy+sign*10*I,z-6*I),(26*I,th,12*I),steel,single,.002)
 box('DESIGN sink side rim',(sx+sign*14*I,sy,z),(2*I,d,.0254),steel,single,.004)
 box('DESIGN sink front rear rim',(sx,sy+sign*11*I,z),(26*I,2*I,.0254),steel,single,.004)
box('DESIGN sink backsplash',(sx,sy+d/2-.008,z+4*I),(w,.016,8*I),steel,single,.004)
cylinder('DESIGN open drain',(sx,sy,z-12*I+.002),.035,.006,dark,single)
for dx in [-12*I,12*I]:
 for dy in [-9*I,9*I]:cylinder('DESIGN sink round leg',(sx+dx,sy+dy,(z-.02)/2),.022,(z-.02),steel,single)
for dy in [-9*I,9*I]:box('DESIGN sink leg brace',(sx,sy+dy,.25),(24*I,.028,.028),steel,single)
cylinder('DESIGN sink faucet riser',(sx,sy+d/2-.07,z+.15),.012,.30,steel,single)
box('DESIGN sink faucet arm',(sx,sy+d/2-.16,z+.30),(.024,.18,.024),steel,single,.009)
inventory[single.name]=simple(bb(single))
# Existing document-backed header is retained. Reuse its surveyed drawing datum,
# not photo pixel heights. Close the existing small board gap with designed mounts.
header=bpy.data.objects['Menu header actual source line'];hb=bounds([header]);boards=[bpy.data.objects[n] for n in restored if n.startswith('Menu board black frame')]
for index,board in enumerate(boards):
 b=bounds([board]);gap=hb[0].y-b[1].y;assert 0<=gap<.05,(gap,b, hb)
 for dx in [-.3,.3]:box('AFTER Menu mounting spacer %d'%index,((b[0].x+b[1].x)/2+dx,(hb[0].y+b[1].y)/2,(b[0].z+b[1].z)/2),(.04,max(gap,.001),.16),black)
# Copy the exact existing30x48 complete table and black four-legged chair asset.
chairpath=Path('input/chair.glb');url='https://models.ronismacbar.com/equipment-assets/lancaster-table-seating-164cmlbvbkkd/3974abc4421c.glb';chairpath.write_bytes(urllib.request.urlopen(url).read());assert sha(chairpath)=='3974abc4421cc3b10d124a8e2171356b3037bab32edc176ece21a21bfd309ccc'
pre=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=str(chairpath.resolve()));imported=set(bpy.data.objects)-pre;bpy.context.view_layer.update();templates['chair']=[]
for o in imported:
 if o.type=='MESH':m=o.data.copy();m.transform(o.matrix_world);templates['chair'].append((o.name,m))
for o in imported:bpy.data.objects.remove(o,do_unlink=True)
seating=[]
for i,x in enumerate([2.2,5.4,8.6,11.8]):
 tab=locate(instantiate('BoothTable_01','AFTER Dining table %02d 48x30'%(i+1)),x,-5.25,.026);seating.append(tab)
 for side in [-1,1]:
  # Source chair front=-Y; +90 faces+X, -90 faces-X.
  chair=instantiate('chair','AFTER Black four leg chair %02d %s'%(i+1,side),side*-math.pi/2)
  locate(chair,x+side*(24*I+8.25*I+.08),-5.25,.026);seating.append(chair)
# Original unedited native objects must remain bit-identical in semantic geometry.
bpy.context.view_layer.update();changed=[n for n,h in baseline.items() if n not in removed and n not in filters and (n not in bpy.data.objects or fingerprint(bpy.data.objects[n])!=h)];assert not changed,changed
# Geometric checks on independent envelopes (designed support contacts excluded).
checks={};checks['line_end_margin_inches']=(end-(cursor-.0508))/I;checks['line_wall_margin_inches']=(bb(steam)[0].x-start)/I
checks['kitchen_clear_aisle_inches']=(min(bb(r)[0].y for r in line)-(-.4683512))/I # signed, replaced below
checks['kitchen_clear_aisle_inches']=(min(-bb(r)[1].y for r in line)-.4683512)/I
checks['customer_aisle_inches']=(customer-(-5.25+15*I))/I
checks['seating_row_gap_inches']=(3.2-(48*I+2*(16.5*I+.08)))/I
checks['table_depths_inches']={r.name:(bb(r)[1].y-bb(r)[0].y)/I for r in [diptable,reserved,ntable]}
checks['table_lengths_inches']={r.name:(bb(r)[1].x-bb(r)[0].x)/I for r in [diptable,reserved,ntable]}
for n,v in checks['table_depths_inches'].items():assert abs(v-30)<.003,(n,v)
for n,v in checks['table_lengths_inches'].items():assert abs(v/12-round(v/12))<.0003,(n,v)
assert checks['kitchen_clear_aisle_inches']>36 and checks['customer_aisle_inches']>36
independent=line+[sink,single]+seating;overlaps=[]
for i,a in enumerate(independent):
 ba=bb(a)
 for b in independent[i+1:]:
  bc=bb(b);over=[min(ba[1][j],bc[1][j])-max(ba[0][j],bc[0][j]) for j in range(3)]
  if min(over)>.002:overlaps.append([a.name,b.name,over])
assert not overlaps,overlaps
checks['independent_envelope_collisions']=overlaps;checks['unchanged_original_objects']=sourcecount-len(removed);checks['seating_tables']=4;checks['seating_chairs']=8;checks['oven_installed']=False;checks['oven_required_depth_inches']=31.25;checks['oven_support_shortfall_inches']=1.25
checks['soffit_header_bottom_inches']=hb[0].z/I;checks['menu_mount_count']=len(boards)*2
S['revision']='Subway AFTER fitout v002';S['scale_status']='Original calibrated drawing shell; reusable equipment nominal envelopes; explicitly designed placement and custom sink/table adaptations'
bpy.ops.wm.save_as_mainfile(filepath=str((O/'scene.blend').resolve()),compress=True)
# Reopen saved native, verify every retained original object and all dimensions.
bpy.ops.wm.open_mainfile(filepath=str((O/'scene.blend').resolve()));S=bpy.context.scene;bpy.context.view_layer.update()
assert all(fingerprint(bpy.data.objects[n])==h for n,h in baseline.items() if n not in removed and n not in filters)
for p,h in expected.items():assert sha(p)==h,str(p)
# Keep original cutaway topology, and expose only existing menu header/soffit needed
# for attached boards. Other architecture and cutaway behavior stay unchanged.
for o in S.objects:
 if o.type=='MESH':o.hide_render=not (o.name in webnames or o.name in added or o.name in restored or o.name in ['Menu header actual source line','Service front drywall soffit','Beverage drywall soffit'])
bpy.ops.object.select_all(action='DESELECT')
for o in S.objects:
 if o.type=='MESH' and not o.hide_render:
  o.hide_set(False);o.select_set(True);p=o.parent
  while p:p.hide_set(False);p.select_set(True);p=p.parent
bpy.ops.export_scene.gltf(filepath=str(O/'model.glb'),export_format='GLB',use_selection=True,export_extras=False,export_apply=True,export_cameras=False,export_lights=False,export_animations=False)
# Deterministic CPU inspection views; render-only camera additions are not native.
S.render.engine='CYCLES';S.cycles.device='CPU';S.cycles.samples=12;S.cycles.use_denoising=True;S.render.resolution_x=1440;S.render.resolution_y=900;S.render.resolution_percentage=100;S.render.image_settings.file_format='PNG'
def camera(name,loc,target,ortho=None):
 d=bpy.data.cameras.new(name);o=bpy.data.objects.new(name,d);S.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler();d.lens=24;d.clip_start=.03
 if ortho:d.type='ORTHO';d.ortho_scale=ortho
 S.camera=o;S.render.filepath=str(O/(name+'.png'));bpy.ops.render.render(write_still=True)
camera('01-overview',(2,-15,16),(9,-3,0),23)
camera('02-front-plan',(7,-3,18),(7,-3,0),16)
camera('03-service-line',(2.8,-4.6,2.1),(6.3,-2.6,1.2))
camera('04-sinks',(12,-3.0,2.2),(11.6,-.35,.65))
camera('05-seating',(.8,-4.0,2.0),(8,-5.2,.65))
camera('06-menu-support',(3.7,-2.3,1.6),(6.1,-1.45,2.3))
report={'status':'success_with_explicit_equipment_hold','checks':checks,'source_hashes':{str(p):h for p,h in expected.items()},'removed_objects':removed,'restored_objects':restored,'added_objects':added,'inventory':inventory,'source_asset_bounds':assetbounds,'unintended_original_changes':changed,'preserved_groups':['WALL_Service low end wall','WALL_Kitchen furred west face','other HandAndMopSinks fixtures','ASSET_VegetableSink','ASSET_WalkIns','all other architecture/electrical/HVAC/plumbing'],'limits':['Lincoln oven31.25in minimum modeled depth cannot fit requested30in support without1.25in overhang; not installed.48x30 table reserved.','12/48/36x30 worktables are explicit design adaptations of existing AG-307, not manufacturer SKUs.','Single-basin30x24x44in sink is explicit design, not an inferred as-built measurement.','Existing menu header bottom80in and general ceiling120in derive from A-3. Original traced plan extents and approximate5in partition thickness retained. Existing soffit profile remains approximate; access opening/hardware details have no dimensions and are not invented.','Menu boards reused from BEFORE only by copying; their original approximate appearance remains. Mounting spacers close the modeled gap and are explicit design, not measured installed hardware.','No construction, service or health-code clearance certification. Source plan is2013 proposed coordination set.']}
report['files']={p.name:{'bytes':p.stat().st_size,'sha256':sha(p)} for p in O.iterdir() if p.is_file() and p.suffix in ['.blend','.glb','.png']};(O/'revision-manifest.json').write_text(json.dumps(report,indent=2));print('FITOUT_SUCCESS',json.dumps(checks))
