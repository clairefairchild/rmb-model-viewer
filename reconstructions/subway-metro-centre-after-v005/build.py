"""Scoped v005. Source copies, exact end fit, seven-table feasibility test."""
import bpy,json,math,hashlib,struct
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
O=Path('output');O.mkdir(exist_ok=True);I=.0254
N=Path('public/models/subway-metro-centre-after-v004/scene-e096e2988f13.blend');G=N.parent/'66d1ade7dcaa.glb';T=Path('input/taquitos.glb')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
expected={N:'e096e2988f1353478605885b0e033a23535babdb33a39dbab959c319858447ed',G:'66d1ade7dcaa9404b3c9e0b3068c1a52ea8b6a9b3397b8b55c8617e165181a74',T:'aa3ef8536e5f35ccb6b2ba5494852f4bf67b89d17a751fb4b20fd611c9b2a916'}
for p,h in expected.items():assert sha(p)==h

def group(r):return [r]+list(r.children_recursive)
def bounds(obs):
 bpy.context.view_layer.update();ps=[o.matrix_world@Vector(c) for o in obs if o.type=='MESH' for c in o.bound_box]
 return [Vector([min(p[i] for p in ps) for i in range(3)]),Vector([max(p[i] for p in ps) for i in range(3)])]
def bb(r):return bounds(group(r))
def center(r):b=bb(r);return (b[0]+b[1])/2
def simple(b):return {'min':list(b[0]),'max':list(b[1]),'inches':list((b[1]-b[0])/I)}
def hashjson(d):return hashlib.sha256(json.dumps(d,sort_keys=True).encode()).hexdigest()
def meshhash(o):
 return hashjson({'v':[list(v.co) for v in o.data.vertices],'p':[(list(p.vertices),p.material_index,p.use_smooth) for p in o.data.polygons],'uv':[[list(p.uv) for p in u.data] for u in o.data.uv_layers],'m':[m.name if m else None for m in o.data.materials]})
def fingerprint(o):
 return hashjson({'type':o.type,'parent':o.parent.name if o.parent else None,'hide_render':o.hide_render,'hide_viewport':o.hide_viewport,'props':{k:str(v) for k,v in o.items()},'world':[list(r) for r in o.matrix_world],'local':[list(r) for r in o.matrix_local],'mesh':meshhash(o) if o.type=='MESH' else None})
def matfinger(m):
 ns=[]
 if m.use_nodes:
  for n in m.node_tree.nodes:
   vals=[]
   for x in n.inputs:
    if hasattr(x,'default_value'):
     v=x.default_value
     try:v=list(v)
     except: v=str(v)
     vals.append((x.name,v))
   ns.append((n.name,n.bl_idname,vals,n.image.name if n.type=='TEX_IMAGE' and n.image else None))
 return hashjson({'diffuse':list(m.diffuse_color),'nodes':ns,'links':[(x.from_node.name,x.from_socket.name,x.to_node.name,x.to_socket.name) for x in m.node_tree.links] if m.use_nodes else []})
# Extract only exact selected source assets and finish materials. Original never saved.
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(T.resolve()))
sourceNames=['Beverage_Coke_IDC255_01','Beverage_BUNN_Tea_01','Beverage_BUNN_Tea_02','CoolerSouth_Steelton_01','Canvas_cheese-pull_24x36x1.5in','Canvas_cheesecake_24x36x1.5in']
sourceMats=['Reusable smoky graphite stone | single18in UV tile','Graphite tile seam | separate surface detail','Ronis Yellow | exact sRGB FDB431']
assets=set();sourceProof={}
for n in sourceNames:
 r=bpy.data.objects[n];sourceProof[n]={'bounds':simple(bb(r)),'props':{k:str(v) for k,v in r.items()},'meshes':{o.name:meshhash(o) for o in group(r) if o.type=='MESH'}};assets.update(group(r))
for n in sourceMats:assets.add(bpy.data.materials[n])
bpy.data.libraries.write(str((O/'source-assets.blend').resolve()),assets,compress=True)
bpy.ops.wm.open_mainfile(filepath=str(N.resolve()));S=bpy.context.scene;bpy.context.view_layer.update()
baseline={o.name:fingerprint(o) for o in S.objects};geometry={o.name:hashjson([list(v.co) for v in o.data.vertices]) for o in S.objects if o.type=='MESH'};shapes={o.name:meshhash(o) for o in S.objects if o.type=='MESH'};materials={m.name:matfinger(m) for m in bpy.data.materials}
raw=G.read_bytes();doc=json.loads(raw[20:20+struct.unpack_from('<I',raw,12)[0]]);web={n.get('name') for n in doc['nodes']};allowed=set();shapeAllowed=set();added=[];removed=[];checks={};limits=[];sourceCopies=[]
def permit(r,shape=False):
 allowed.update(o.name for o in group(r))
 if shape:shapeAllowed.update(o.name for o in group(r))
def empty(n):
 r=bpy.data.objects.new(n,None);S.collection.objects.link(r);added.append(r.name);return r
def remove(o):
 removed.append(o.name);allowed.add(o.name);bpy.data.objects.remove(o,do_unlink=True)
def box(n,lo,hi,m,parent=None):
 lo=Vector(lo);hi=Vector(hi);bpy.ops.mesh.primitive_cube_add(size=1,location=(lo+hi)/2);o=bpy.context.object;o.name=n;o.dimensions=hi-lo;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(m if not isinstance(m,str) else bpy.data.materials[m]);o.parent=parent;added.append(o.name);return o
def clone(r,n):
 bpy.context.view_layer.update();root=empty(n)
 for k,v in r.items():root[k]=v
 for old in group(r):
  if old.type!='MESH':continue
  cp=old.copy();cp.data=old.data.copy();cp.name=n+' | '+old.name;S.collection.objects.link(cp);cp.parent=root;cp.matrix_parent_inverse=Matrix.Identity(4);cp.matrix_world=old.matrix_world.copy();added.append(cp.name)
  assert meshhash(cp)==meshhash(old);sourceCopies.append((old.name,cp.name,meshhash(cp)))
 return root
# Retain source names as private unlinked objects; copied assets only enter scene.
with bpy.data.libraries.load(str((O/'source-assets.blend').resolve()),link=False) as (a,b):
 b.objects=list(a.objects);b.materials=[n for n in a.materials if n in sourceMats]
src={o.name:o for o in b.objects}
for o in src.values():S.collection.objects.link(o)
bpy.context.view_layer.update()
sm={m.name:m for m in b.materials if m};tile=sm[sourceMats[0]];seam=sm[sourceMats[1]];yellow=sm[sourceMats[2]]
# 1. Exact original service-rear-divider front face is food-line back boundary.
ot=bpy.data.objects['AFTER Stainless table 60x30 oven and Nemco'];oven=bpy.data.objects['AFTER Lincoln V2500 1353 QS oven'];nemco=bpy.data.objects['AFTER Nemco 9020 chiller'];cold=bpy.data.objects['AFTER Cold prep well'];dt=bpy.data.objects['AFTER Stainless table 12x30 dip well'];dip=bpy.data.objects['AFTER Dip well'];steam=bpy.data.objects['AFTER Steam well'];screen=bpy.data.objects['AFTER Original Subway customer screen 206in x 4in'];endwall=bpy.data.objects['Service low end wall wall'];divider=bpy.data.objects['Service rear divider wall']
for r in [ot,oven,nemco,cold,dt,dip,steam]:permit(r)
rear=bounds([divider])[0].x;screenFront=bb(screen)[0].x;front=bounds([endwall])[1].x;shift=rear-bb(steam)[1].x
for r in [ot,oven,nemco,cold,dt,dip,steam]:r.location.x+=shift
# Preserve full36in kitchen doorway: offset only steam depth toward screen so
# its front clears the fixed doorway jamb. Contiguous X-edge contact remains.
steamDepthShift=bounds([divider])[1].y-bb(steam)[1].y
steam.location.y+=min(0,steamDepthShift)
checks['steam_depth_offset_to_preserve_door_inches']=min(0,steamDepthShift)/I
checks['steam_to_screen_inches']=(bb(steam)[0].y-bb(screen)[1].y)/I
assert checks['steam_to_screen_inches']>=0
# Extend front end to the pony-screen edge; fixed wall and screen do not move.
old=bb(ot);L=old[1].x-front;oldL=old[1].x-old[0].x;extension=L-oldL
for o in group(ot):
 if o.type!='MESH':continue
 shapeAllowed.add(o.name);o.data=o.data.copy();inv=o.matrix_world.inverted()
 for v in o.data.vertices:
  w=o.matrix_world@v.co;t=(w.x-old[0].x)/oldL
  if w.x<old[0].x+.14:w.x-=extension
  elif w.x<old[1].x-.14:w.x-=extension*(old[1].x-.14-w.x)/(oldL-.28)
  v.co=inv@w
 ot['length_inches']=L/I;ot['depth_inches']=30;ot['dimension_basis']='Exact fitted custom length between fixed perpendicular pony-wall employee face and contiguous cold prep. Not a manufacturer SKU.'
# Two extra midspan legs and collars, copied from existing structural geometry.
for o in list(ot.children):
 if o.type=='MESH' and any(k in o.name.lower() for k in ['leg ','foot ','gusset ','shelf clamp']):
  ob=bounds([o])
  if (ob[0].x+ob[1].x)/2<front+.15:
   cp=o.copy();cp.data=o.data.copy();cp.name='AFTER Midspan support | '+o.name.split(' | ')[-1];S.collection.objects.link(cp);cp.parent=ot;cp.matrix_world=o.matrix_world.copy();mt=cp.matrix_world.copy();mt.translation.x+=(L/2-.06);cp.matrix_world=mt;added.append(cp.name)
# 2. Oven envelope flush with back-kitchen end of shared table, native front +Y.
oven.location.x+=bb(ot)[1].x-bb(oven)[1].x
# Old manual requires24in from any equipment on right (-X); not broad both-side rule.
nemco.location.x+=bb(oven)[0].x-24*I-bb(nemco)[1].x
oven['support_placement']='v005 oven back-kitchen X edge flush shared table edge; exact source four feet supported; Nemco on front/right with24in clear.'
oven['clearance_basis']='Lincoln spec7854A08/24:6in combustibles,24in other cooking equipment both sides; older manualp6:24in any equipment on RIGHT. Controls/front+Y; right-X. Rear24in obtainable for service.'
checks['front_table_boundary']='Service low end wall wall, employee-facing X='+str(front);checks['long_screen_start_offset_inches']=(screenFront-front)/I;checks['food_line_shift_inches']=shift/I;checks['fixed_boundary']='Service rear divider wall, front X='+str(rear);checks['custom_table_inches']=simple(bb(ot))['inches'];checks['food_line_boundary_contact_inches']=(rear-bb(steam)[1].x)/I;checks['table_front_pony_edge_gap_inches']=(bb(ot)[0].x-front)/I;checks['oven_table_back_edge_gap_inches']=(bb(ot)[1].x-bb(oven)[1].x)/I
line=[ot,cold,dt,steam];checks['support_edge_gaps_inches']=[(bb(b)[0].x-bb(a)[1].x)/I for a,b in zip(line,line[1:])]
assert max(abs(x) for x in checks['support_edge_gaps_inches']+[checks['food_line_boundary_contact_inches'],checks['table_front_pony_edge_gap_inches'],checks['oven_table_back_edge_gap_inches']])<.001
checks['nemco_on_oven_right_clearance_inches']=(bb(oven)[0].x-bb(nemco)[1].x)/I;assert checks['nemco_on_oven_right_clearance_inches']>=24-.001
checks['oven_to_steam_inches']=(bb(steam)[0].x-bb(oven)[1].x)/I;assert checks['oven_to_steam_inches']>=24
checks['oven_to_customer_screen_inches']=(bb(oven)[0].y-bb(screen)[1].y)/I;assert checks['oven_to_customer_screen_inches']>=6-.001
checks['employee_aisle_inches']=(-.4683512151-max(bb(r)[1].y for r in line+[oven,nemco]))/I;checks['service_aisle_inches']=checks['employee_aisle_inches']-18;assert checks['service_aisle_inches']>=36
feet={};topmesh=[o for o in ot.children if o.type=='MESH' and 'Top |' in o.name];tb=bb(ot)
for r,prefix in [(oven,'Foot'),(nemco,'Qualitative rubber foot')]:
 ff=[o for o in r.children if o.name.split(' | ')[-1].startswith(prefix)];assert len(ff)==4;records=[]
 for f in ff:
  fb=bounds([f]);assert abs(fb[0].z-tb[1].z)<.00002
  margins=[fb[0].x-tb[0].x,tb[1].x-fb[1].x,fb[0].y-tb[0].y,tb[1].y-fb[1].y];assert min(margins)>.001
  for x in [fb[0].x,fb[1].x]:
   for y in [fb[0].y,fb[1].y]:
    hits=[]
    for top in topmesh:
     inv=top.matrix_world.inverted();hit,pt,_,_=top.ray_cast(inv@Vector((x,y,fb[0].z+.002)),inv.to_3x3()@Vector((0,0,-1)),distance=.01)
     if hit:hits.append((top.matrix_world@pt).z)
    assert hits and abs(max(hits)-fb[0].z)<.00002
  records.append({'foot':f.name,'margins_inches':[x/I for x in margins],'four_corner_hits':4})
 feet[r.name]=records
checks['foot_support']=feet;checks['four_feet_fully_supported']=True
for r in [oven,nemco]:
 for o in group(r):
  if o.type=='MESH':assert meshhash(o)==shapes[o.name]
# 3. Reproduce source actual18x18in smoky graphite,36in wainscot,36..37in stripe.
# No32in dimension exists in source. Same exact packed image and material copied.
white=bpy.data.materials['white'].copy();white.name='AFTER White customer paint v005'
finishInventory=[]
def surface(n,a,b,z0,z1,mat,uv=True):
 a=Vector(a);b=Vector(b);verts=[(a.x,a.y,z0),(b.x,b.y,z0),(b.x,b.y,z1),(a.x,a.y,z1)];mesh=bpy.data.meshes.new(n);mesh.from_pydata(verts,[],[(0,1,2,3)]);mesh.update();o=bpy.data.objects.new(n,mesh);S.collection.objects.link(o);mesh.materials.append(mat);added.append(o.name)
 if uv:
  u=mesh.uv_layers.new(name='Source18inPhysicalUV');length=(b-a).length
  for loop,val in zip(u.data,[(0,z0/(18*I)),(length/(18*I),z0/(18*I)),(length/(18*I),z1/(18*I)),(0,z1/(18*I))]):loop.uv=val
 return o

def finish(n,a,b,h=36*I,stripe=True):
 # Source0.036in seam dimension, actual physical18in course, no enlarged texture.
 surface('AFTER Tile '+n,a,b,0,h,tile);aa=Vector(a);bbv=Vector(b);length=(bbv-aa).length;t=(bbv-aa).normalized()
 normal=Vector((0,1,0)) if n in ['Dining wall','Front alcove end','Rear return'] else Vector((1,0,0)) if n in ['Rear step','Front storefront west','Front storefront east'] else Vector((-1,0,0)) if n in ['Front alcove return','Front pony end','Bathroom return','Service divider exposed front'] else Vector((0,-1,0))
 a=aa+normal*.00005;b=bbv+normal*.00005;aa=Vector(a);bbv=Vector(b)
 for z in [18*I]:
  if z<h:surface('AFTER Seam horizontal '+n,a,b,z-.018*I,z+.018*I,seam,False)
 for j in range(1,math.ceil(length/(18*I))):
  pos=aa+t*j*18*I;surface('AFTER Seam vertical '+n,pos-t*.018*I,pos+t*.018*I,0,h,seam,False)
 if stripe:
  normal=Vector((-(Vector(b)-Vector(a)).y,(Vector(b)-Vector(a)).x,0)).normalized() if n=='Rear return' else normal
  pts=[Vector(a),Vector(b),Vector(b)+normal*.25*I,Vector(a)+normal*.25*I];stripeZ=[36,37] if h>=36*I else [h/I-1,h/I];verts=[(p.x,p.y,z*I) for z in stripeZ for p in pts];me=bpy.data.meshes.new('Source quarter-inch stripe');me.from_pydata(verts,[],[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]);me.materials.append(yellow);o=bpy.data.objects.new('AFTER Yellow stripe '+n,me);S.collection.objects.link(o);added.append(o.name)
 finishInventory.append({'section':n,'start':list(a),'end':list(b),'height_inches':h/I,'stripe':stripe,'source_module_inches':18,'stripe_bottom_inches':(36 if h>=36*I else h/I-1) if stripe else None})
# Existing decorative trim panels are finishes, not fixed shell geometry.
for o in list(S.objects):
 if o.parent and o.parent.name in ['ASSET_WallFinishes','ASSET_RestroomWainscot']:remove(o)
# Face-local white on only customer-facing green surfaces; existing shared green stays unchanged.
whiteFaces=[]
for o in list(S.objects):
 if o.type!='MESH' or not any(m and m.name=='green' for m in o.data.materials):continue
 if o.name.startswith(('Back room corridor partition','Restroom front','Rear return','Service rear divider')):
  permit(o,True);o.data=o.data.copy();idx=len(o.data.materials);o.data.materials.append(white);count=0
  for p in o.data.polygons:
   norm=o.matrix_world.to_3x3()@p.normal
   if (o.name.startswith('Service rear divider') and (norm.x<-.9 or norm.y<-.9)) or (o.name.startswith('Rear return') and norm.y>.9) or (not o.name.startswith(('Service rear divider','Rear return')) and (norm.y<-.9 or abs(norm.x)>.9)):p.material_index=idx;count+=1
  whiteFaces.append({'object':o.name,'faces':count})
finish('Dining wall',(0.960021,-5.7545,0),(18.776226,-5.7545,0))
finish('Front alcove end',(-.15628,-7.650,0),(.89652,-7.650,0))
finish('Front alcove return',(.89352,-7.65,0),(.89352,-5.84324,0))
# Existing storefront sills are lower than source wainscot. Clip source tiles to
# actual sill height and retain one-inch stripe at its top, never cover glazing.
for name,obj in [('Front storefront west','Storefront sill'),('Front storefront east','Storefront sill.001')]:
 sb=bounds([bpy.data.objects[obj]]);finish(name,(sb[1].x+.0003,sb[0].y,0),(sb[1].x+.0003,sb[1].y,0),h=sb[1].z)
finish('Back kitchen corridor',(8.818798,-3.856,0),(14.92695,-3.856,0))
for j,(a,b) in enumerate([(15.92135,16.38745),(17.38185,19.23225),(20.22665,20.33905)]):finish('Bathroom approach '+str(j),(a,-4.459,0),(b,-4.459,0))
rw=bpy.data.objects['Rear return wall'];poly=max(rw.data.polygons,key=lambda p:(rw.matrix_world.to_3x3()@p.normal).y);pts=[rw.matrix_world@rw.data.vertices[k].co for k in poly.vertices];low=sorted([p for p in pts if p.z<.001],key=lambda p:p.x);assert len(low)==2
finish('Rear return',low[0]+Vector((0,.0003,0)),low[1]+Vector((0,.0003,0)))
finish('Bathroom return',(15.81755,-4.37128,0),(15.81755,-3.83261,0))
surface('AFTER White bathroom return',(15.81755,-4.37128,0),(15.81755,-3.83261,0),37*I,3.048,white,False)
whiteFaces.append({'object':'AFTER White bathroom return','faces':1})
finish('Service divider exposed front',(8.75499,-3.76911,0),(8.75499,-3.2591,0))
finish('Service divider end',(8.75529,-3.7694,0),(8.88229,-3.7694,0))
finish('Rear step',(18.8429,-8.16615,0),(18.8429,-5.84324,0))
# Front beverage wall is public; preserve countertop contact, expose finish to sides.
finish('Beverage front side',(2.5251,-.0032,0),(3.39589,-.0032,0))
# Pony screen and perpendicular low end wall: same treatment, expressly no stripe.
for o in group(screen):
 if o.type=='MESH':
  permit(o,True);o.data=o.data.copy();o.data.materials.clear();o.data.materials.append(white)
finish('Long pony screen',(screenFront,-3.2591,0),(rear,-3.2591,0),stripe=False)
wallb=bounds([endwall]);finish('Front pony end',(wallb[0].x-.0003,wallb[0].y,0),(wallb[0].x-.0003,wallb[1].y,0),stripe=False)
checks['finishes']=finishInventory;checks['white_customer_wall_objects']=whiteFaces;checks['white_wall_section_count']=len(whiteFaces);checks['source_tile_interpretation']='Source is18x18in UV tiles, two courses to36in AFF, yellow36..37in.32in is not source tile or source wainscot dimension; exact source treatment followed.'
# 4. Exact source Coke and TWO exact source tea urns, preserve existing96in base.
# Cabinet/worktop is only25.97in deep, so add a reversible supported steel adapter,
# not an unsupported source-machine overhang or unapproved copied ice head.
coke=clone(src['Beverage_Coke_IDC255_01'],'AFTER Source Coke IDC255');teas=[clone(src['Beverage_BUNN_Tea_01'],'AFTER Source BUNN tea 01'),clone(src['Beverage_BUNN_Tea_02'],'AFTER Source BUNN tea 02')]
R=Matrix.Rotation(math.pi/2,4,'Z')
for r in [coke]+teas:r.matrix_world=R@r.matrix_world
bpy.context.view_layer.update();top=bpy.data.objects['Stainless beverage worktop'];bt=bounds([top]);adapter=empty('AFTER Coke supported adapter DESIGN')
# Support plate stays clear of wall, added front legs reach original floor.
lo=Vector((1.58,-.800,bt[1].z));hi=Vector((2.40,-.010,bt[1].z+.0127));plate=box('AFTER Coke adapter full support plate',lo,hi,'steel',adapter)
for x in [1.61,2.37]:
 box('AFTER Coke adapter front square leg',(x-.02,-.795,.021),(x+.02,-.755,lo.z),'steel',adapter)
 box('AFTER Coke adapter anti-slip foot',(x-.025,-.800,.021),(x+.025,-.750,.031),'black',adapter)
 # Diagonal-looking brace represented as actual square steel strut via orientated cube.
 p=Vector((x,-.77,.55));q=Vector((x,-.60,.94));o=box('AFTER Coke adapter brace',(-.012,-.012,-(q-p).length/2),(.012,.012,(q-p).length/2),'steel',adapter);o.location=(p+q)/2;o.rotation_euler=(q-p).to_track_quat('Z','Y').to_euler()
b=bb(coke);coke.location+=Vector((1.61-b[0].x,-.795-b[0].y,hi.z-b[0].z))
for r,x in zip(teas,[.75,1.0]):
 b=bb(r);r.location+=Vector((x-b[0].x,-.59-b[0].y,bt[1].z-b[0].z))
for r in teas:
 b=bb(r);assert abs((b[1].x-b[0].x)/I-6.2)<.001,(r.name,simple(b));assert b[0].x>=bt[0].x and b[1].x<=bt[1].x and b[0].y>=bt[0].y and b[1].y<=bt[1].y;assert abs(b[0].z-bt[1].z)<.00002
cb=bb(coke);assert cb[0].x>=lo.x and cb[1].x<=hi.x and cb[0].y>=lo.y and cb[1].y<=hi.y and abs(cb[0].z-hi.z)<.00002
checks['drinks']={'coke':simple(cb),'tea_count':2,'tea':[simple(bb(r)) for r in teas],'existing_top_inches':simple(bt)['inches'],'adapter_inches':simple(bounds([plate]))['inches'],'support':'Full native base footprint on new half-inch steel adapter, two front legs and braces. Original96in cabinet and top unchanged. Design support, not certified fabrication. No ice head copied.','front_direction':'-Y customer approach'}
# 5. Seven-table proposal at native size, same90deg orientation. Back hallway is
# too narrow for a comfortable route even before adding table count. Label test.
tables=[];chairs=[];centers=[2.0,4.3,6.6,8.9,11.2,13.5,15.8]
for j,x in enumerate(centers,1):
 if j<=4:
  t=bpy.data.objects[f'AFTER Dining table {j:02d} 48x30'];cs=[bpy.data.objects[f'AFTER Black four leg chair {j:02d} {side}'+suffix] for side in [-1,1] for suffix in ['', ' second']]
  for r in [t]+cs:permit(r)
 else:
  t=clone(tables[0],f'AFTER Dining table {j:02d} 48x30');cs=[clone(c,f'AFTER Black four leg chair {j:02d} {k}') for k,c in enumerate(chairs[:4])]
 dx=x-center(t).x
 for r in [t]+cs:r.location.x+=dx
 tables.append(t);chairs.extend(cs)
checks['seating_tables']=7;checks['seating_chairs']=28;checks['seating_status']='PROPOSAL ONLY, not usable with current rear corridor. Seven shown exactly as requested, no furniture scaling.'
checks['table_dimensions_inches']=[simple(bb(t))['inches'] for t in tables]
checks['between_chair_backs_inches']=[(bb(chairs[(j+1)*4])[0].x-bb(chairs[j*4+2])[1].x)/I for j in range(6)]
checks['rear_corridor_aisle_inches']=(-3.8624-max(bb(t)[1].y for t in tables))/I;checks['bathroom_approach_aisle_inches']=(-4.4654-max(bb(t)[1].y for t in tables))/I
checks['front_customer_aisle_inches']=(-3.2591-max(bb(t)[1].y for t in tables))/I
checks['best_verified_layout']={'between_chair_backs_inches':(2.7-1.7018)/I,'front_customer_aisle_inches':checks['front_customer_aisle_inches'],'tables':3,'seats':12,'table_centers_x_m':[2.2,4.9,7.6],'rule':'36in clear circulation route and36in between chair backs with same side/orientation, fixed walls. Best verified, not code certification. Rear corridor width~75.6in cannot hold48in table depth plus36in aisle.'}
# A visible geometric annotation prevents live seven-seat test being mistaken for
# a comfortable installation. It is a nonphysical planning tag above front floor.
bpy.ops.object.text_add(location=(.6,-2.2,.035));tag=bpy.context.object;tag.name='AFTER Seven table proposal label';tag.data.body='7 TABLE / 28 SEAT FIT TEST\nREAR AISLES TOO NARROW';tag.data.size=.12;tag.data.extrude=0;tag.data.materials.append(yellow);bpy.ops.object.convert(target='MESH');added.append(tag.name)
# 6. Source audit: no trash-bin object in Taquitos native or live GLB. Do not invent.
checks['trash_bins']=0;checks['trash_source_blocker']='No trash-bin assets exist in exact Taquitos v036 native object inventory or live GLB; only unrelated Waukee library bins found. No substitute copied.';checks['west_basis']='PLAN_COORDINATE_FRAME owner convention North=+X, East=-Y, West=+Y; not surveyed geographic north. Requested zone west of entry isY>-3.23385.'
# 7. Exact Steelton source47.25x17.71875x72in, chrome wire (not stainless).
shelves=[]
for j,(x,y) in enumerate([(14.05,-.51),(15.30,-.51),(16.55,-.51),(17.80,-.51),(15.35,-2.32),(16.60,-2.32),(17.85,-2.32)],1):
 r=clone(src['CoolerSouth_Steelton_01'],f'AFTER Source Steelton rack {j:02d}');b=bb(r);r.location+=Vector((x-b[0].x,y-b[0].y,-b[0].z));shelves.append(r)
checks['shelves']={'count':len(shelves),'bounds':[simple(bb(r)) for r in shelves],'minimum_cross_aisle_inches':(bb(shelves[0])[0].y-bb(shelves[-1])[1].y)/I,'utility_side_gap_inches':(19.5649318695-bb(shelves[-1])[1].x)/I,'finish':'Exact source chrome-plated wire, not solid stainless. Native47.25in length, no4ft scaling.'}
assert checks['shelves']['minimum_cross_aisle_inches']>=36
# 8. Three24x36 canvases, exact source2 designs repeated intentionally.
for o in list(S.objects):
 if o.name.startswith(('Vegetable print canvas','Stylized pepper print')):remove(o)
arts=[]
for j,(n,x) in enumerate(zip([sourceNames[4],sourceNames[5],sourceNames[4]],[9.5,11.5,13.4]),1):
 r=clone(src[n],f'AFTER Roni canvas {j:02d}')
 r.matrix_world=Matrix.Rotation(math.pi/2 if 'cheesecake' in n else math.pi,4,'Z')@r.matrix_world
 b=bb(r);r.location+=Vector((x-center(r).x,-3.842612-b[1].y,1.48-b[0].z));arts.append(r)
checks['artwork']={'count':3,'source_designs':['cheese-pull','cheesecake','cheese-pull'],'dimensions_inches':[simple(bb(r))['inches'] for r in arts],'spacing_center_inches':[(center(arts[j+1]).x-center(arts[j]).x)/I for j in range(2)]}
# Scope assertions and native reopen.
for r in line+[oven,nemco]+tables+chairs+[coke]+teas+shelves+arts:
 assert all(o.matrix_world.to_3x3().determinant()>0 for o in group(r)),r.name
independent=line+[oven,nemco]+tables+chairs+shelves+[coke]+teas;collisions=[]
for j,a in enumerate(independent):
 for b in independent[j+1:]:
  if ot in [a,b] and (a in [oven,nemco] or b in [oven,nemco]):continue
  ba=bb(a);bc=bb(b);over=[min(ba[1][k],bc[1][k])-max(ba[0][k],bc[0][k]) for k in range(3)]
  if min(over)>.0001:collisions.append([a.name,b.name,over])
assert not collisions,collisions;checks['independent_fixture_intersections']=collisions
# Exact visible fixed mesh architecture checks (shelving source wires have no fake box collisions).
arch=[o for o in S.objects if o.type=='MESH' and o.name in web and not o.name.startswith('AFTER') and any(k in o.name.lower() for k in ['wall','door','walk-in','soffit','header'])]
ac=[];aabbResolved=[];bvhCache={}
def tree(o):
 if o.name not in bvhCache:
  dep=bpy.context.evaluated_depsgraph_get();ev=o.evaluated_get(dep);me=ev.to_mesh();verts=[ev.matrix_world@v.co for v in me.vertices];faces=[list(p.vertices) for p in me.polygons];bvhCache[o.name]=BVHTree.FromPolygons(verts,faces);ev.to_mesh_clear()
 return bvhCache[o.name]
for r in independent:
 a=bb(r)
 for o in arch:
  b=bounds([o]);over=[min(a[1][k],b[1][k])-max(a[0][k],b[0][k]) for k in range(3)]
  if min(over)>.002:
   actual=[]
   for part in group(r):
    if part.type=='MESH' and tree(part).overlap(tree(o)):actual.append(part.name)
   if actual:ac.append([r.name,o.name,actual])
   else:aabbResolved.append([r.name,o.name,'No evaluated mesh intersections; open table volume is not solid.'])
assert not ac,ac;checks['architecture_intersections']=ac;checks['architecture_aabb_resolved']=aabbResolved
changed=[n for n,h in baseline.items() if n not in removed and fingerprint(bpy.data.objects[n])!=h];assert set(changed)<=allowed,set(changed)-allowed
shapeChanges=[n for n,h in shapes.items() if n not in removed and meshhash(bpy.data.objects[n])!=h];assert set(shapeChanges)<=shapeAllowed,set(shapeChanges)-shapeAllowed
geometryChanges=[n for n,h in geometry.items() if n not in removed and hashjson([list(v.co) for v in bpy.data.objects[n].data.vertices])!=h];assert all(n.startswith('AFTER Stainless table 60x30 oven and Nemco') for n in geometryChanges),geometryChanges
checks['original_vertex_geometry_changes']=geometryChanges
assert all(matfinger(bpy.data.materials[n])==h for n,h in materials.items()),'existing shared material changed'
S['revision']='Subway AFTER v005, seven-table feasibility proposal with source finishes and equipment';S['seating_status']=checks['seating_status'];S['trash_source_status']=checks['trash_source_blocker']
# Remove the unlinked extraction source datablocks from the deliverable; copies retain data.
for r in list(src.values()):
 if r.name in bpy.data.objects:bpy.data.objects.remove(r,do_unlink=True)
chairNames=[r.name for r in chairs];bpy.ops.file.pack_all();saved={o.name:fingerprint(o) for o in S.objects};bpy.ops.wm.save_as_mainfile(filepath=str((O/'scene.blend').resolve()),compress=True);bpy.ops.wm.open_mainfile(filepath=str((O/'scene.blend').resolve()));S=bpy.context.scene;bpy.context.view_layer.update();assert all(fingerprint(bpy.data.objects[n])==h for n,h in saved.items());assert all(sha(p)==h for p,h in expected.items())
newWeb=(web-set(removed))|set(added)
for o in S.objects:
 if o.type=='MESH':o.hide_render=o.name not in newWeb
bpy.ops.object.select_all(action='DESELECT')
for o in S.objects:
 if o.type=='MESH' and not o.hide_render:
  o.hide_set(False);o.select_set(True);par=o.parent
  while par:par.hide_set(False);par.select_set(True);par=par.parent
bpy.ops.export_scene.gltf(filepath=str(O/'model.glb'),export_format='GLB',use_selection=True,export_extras=False,export_apply=True,export_cameras=False,export_lights=False,export_animations=False)
report={'status':'success','checks':checks,'source_hashes':{str(p):h for p,h in expected.items()},'source_assets':sourceProof,'changed_v004_objects':changed,'removed_objects':removed,'added_objects':added,'shape_changes':shapeChanges,'unintended_original_changes':[],'existing_materials_unchanged':True,'native_reopen_fingerprint_match':True,'source_copy_mesh_proof':sourceCopies,'limitations':['Seven-table layout is a fit test, not a usable seating recommendation. Rear aisle and bathroom approach too narrow. Three-table12seat alternative verified separately.','Exact Taquitos source has no trash bins; no unrelated substitute invented.','Source tile18x18in to36in, not32in. Three pictures use2exact source designs, one repeated.','Coke station retains existing cabinet/top with a new reversible full-depth adapter and2front supports. No copied incompatible ice head. Adapter is design geometry, not structural certification.','Steelton racks are source47.25in chrome wire, not48in solid stainless.','Original soffit/access geometry limitations and unmodeled manufacturer mounting/vent/service details persist.'], 'files':{}}
(O/'revision-manifest.json').write_text(json.dumps(report,indent=2))
# Inspection images only, overhead soffit cutaway after native/export.
S.render.engine='CYCLES';S.cycles.device='CPU';S.cycles.samples=16;S.cycles.use_denoising=True;S.render.resolution_x=1440;S.render.resolution_y=900;S.render.resolution_percentage=100
views=[('01-customer',(2.2,-4.15,1.7),(6.3,-2.7,.9),22,None),('02-employee',(6.4,-.85,1.8),(5.8,-2.65,1),22,None),('03-seven-table-proposal',(10,-3.5,22),(10,-3.5,0),24,22.5),('04-oven-support',(4.4,-1.4,1.6),(5.0,-2.6,1),26,None),('05-drinks',(1.3,-2.5,1.7),(1.6,-.3,1.3),30,None),('06-rear-shelves',(15.4,-1.2,2.2),(18,-1.4,1),23,None),('07-art-finishes',(11.5,-5.65,1.95),(11.5,-3.85,1.95),12,None),('08-entry',(2.9,-2.2,2.0),(.2,-2.8,1),22,None),('09-dining-proposal',(1,-4.2,1.75),(12,-5.1,.7),22,None),('11-shelves-overhead',(16.8,-1.8,10),(16.8,-1.8,0),24,7.8)]
for name,loc,target,lens,ortho in views:
 d=bpy.data.cameras.new(name);o=bpy.data.objects.new(name,d);S.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler();d.lens=lens;d.clip_start=.02
 if ortho:d.type='ORTHO';d.ortho_scale=ortho
 for n in ['Service front drywall soffit','Menu header actual source line','Beverage drywall soffit']:bpy.data.objects[n].hide_render=bool(ortho)
 S.camera=o;S.render.filepath=str(O/(name+'.png'));bpy.ops.render.render(write_still=True)
# Alternative screenshot, no publication of silently reduced furniture count.
for j in range(7):
 t=bpy.data.objects[f'AFTER Dining table {j+1:02d} 48x30'];cs=[bpy.data.objects[n] for n in chairNames[j*4:j*4+4]]
 if j>=3:
  for r in [t]+cs:
   for o in group(r):o.hide_render=True
 else:
  dx=[2.2,4.9,7.6][j]-center(t).x
  for r in [t]+cs:r.location.x+=dx
bpy.data.objects['AFTER Seven table proposal label'].hide_render=True
for n in ['Service front drywall soffit','Menu header actual source line','Beverage drywall soffit']:bpy.data.objects[n].hide_render=True
S.camera=bpy.data.objects['03-seven-table-proposal'];S.render.filepath=str(O/'10-three-table-feasible-alternative.png');bpy.ops.render.render(write_still=True)
report['files']={p.name:{'bytes':p.stat().st_size,'sha256':sha(p)} for p in O.iterdir() if p.name in ['scene.blend','model.glb'] or p.suffix=='.png'};(O/'revision-manifest.json').write_text(json.dumps(report,indent=2));print('REVISION_SUCCESS',json.dumps(checks))
