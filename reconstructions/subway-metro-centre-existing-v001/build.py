"""Subway visual reconstruction. GPT-6-authored; procedural geometry only.
Meters; dimension-backed layout, photo-backed finishes, illustrative equipment detail.
No source photographs, private correspondence or source paths are embedded.
"""
import bpy, math, json, os, hashlib, random
from pathlib import Path
from mathutils import Vector
random.seed(106)
OUT=Path(os.environ.get('SUBWAY_OUTPUT','output')); OUT.mkdir(exist_ok=True,parents=True)
FT=.3048; IN=.0254
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
S=bpy.context.scene; S.unit_settings.system='METRIC'; S.unit_settings.scale_length=1
S['project']='Subway | Metro Centre | existing-condition visual reconstruction'
S['source_status']='2013 coordination drawings with current reference photographs; not a field-verified as-built'
S['scale_status']='verified drawing calibration, not field verification'
# A-2 reference raster is 1464x624; normalized coordinates below use a 1200px width.
# Explicit dimension witness endpoints, not printed scale, establish independent axes.
SX=(66*FT+8.75*IN)/(1073-162); SY=27*FT/(461-92)
def xy(px,py): return ((px-162)*SX,(py-92)*SY)
calibration={'sheet':'A-2, 2013 coordination set','raster_size':[1464,624],'normalized_width':1200,'x':{'endpoints':[[162,57],[1073,57]],'dimension_m':66*FT+8.75*IN,'m_per_normalized_pixel':SX},'y':{'endpoints':[[1138,92],[1138,461]],'dimension_m':27*FT,'m_per_normalized_pixel':SY},'check':{'restroom_7ft_pixel_span':97,'derived_m':97*SX,'explicit_m':7*FT,'residual_m':97*SX-7*FT},'trace_tolerance_m':.05,'note':'Witness endpoints manually read on normalized A-2. Primary scale is calibrated; traced coordinates are approximate within raster/line-width tolerance. Explicit component dimensions override raster spans.'}
(OUT/'dimension-ledger.json').write_text(json.dumps(calibration,indent=2))
M={}
def mat(n,c,metal=0,rough=.65,alpha=1,emit=0):
 m=bpy.data.materials.new(n);m.diffuse_color=(*c,alpha);m.use_nodes=True;p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*c,alpha);p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=rough;p.inputs['Alpha'].default_value=alpha
 if emit:p.inputs['Emission Color'].default_value=(*c,1);p.inputs['Emission Strength'].default_value=emit
 if alpha<1:m.surface_render_method='DITHERED'
 M[n]=m;return m
for n,c,metal,rough in [('green',(.58,.64,.30),0,.8),('orange',(.53,.18,.065),0,.75),('wainscot',(.16,.17,.145),0,.8),('oak',(.45,.235,.095),0,.55),('oakLight',(.62,.35,.14),0,.5),('maroon',(.23,.075,.065),0,.8),('white',(.84,.83,.74),0,.7),('frp',(.88,.89,.84),0,.5),('black',(.018,.022,.023),.15,.44),('steel',(.48,.52,.54),.8,.28),('chrome',(.68,.7,.7),.9,.21),('floorDark',(.075,.085,.083),0,.8),('grout',(.14,.12,.09),0,.9),('sand',(.49,.40,.26),0,.85),('red',(.36,.055,.035),0,.7),('yellow',(.58,.48,.17),0,.65),('blue',(.015,.06,.25),.1,.45),('brick',(.42,.32,.19),0,.85)]: mat(n,c,metal,rough)
mat('glass',(.54,.71,.72),.12,.15,.25);mat('amber',(.95,.43,.04),0,.32,1,.35);mat('lamp',(.95,.96,.88),0,.4,1,2);mat('exit',(.03,.48,.12),0,.5,1,.5)
# Native materials retain subtle procedural finish detail; web colors do not need source images.
for n in ['oak','oakLight','sand','frp']:
 m=M[n];nodes=m.node_tree.nodes;links=m.node_tree.links;p=nodes.get('Principled BSDF');tex=nodes.new('ShaderNodeTexNoise');tex.inputs['Scale'].default_value=65 if n=='frp' else 9;tex.inputs['Detail'].default_value=2;b=nodes.new('ShaderNodeBump');b.inputs['Strength'].default_value=.12;b.inputs['Distance'].default_value=.008;links.new(tex.outputs['Fac'],b.inputs['Height']);links.new(b.outputs['Normal'],p.inputs['Normal'])
groups={};current=None;roofs=[];cutwalls=[];ceiling=[];cutlow=[];wall_registry={};mounted=[];cutdevices=[];table_records=[]
def group(n,source,confidence='photo appearance; unmeasured envelope/details approximate'):
 global current
 o=bpy.data.objects.new('ASSET_'+n,None);S.collection.objects.link(o);o['source']=source;o['measurement_class']=confidence;o['editable_component']=True;groups[n]=o;current=o;return o
def tag(o,n,m):
 o.name=n
 if m:o.data.materials.append(M[m])
 if current:o.parent=current
 return o
def box(n,loc,dims,m,bevel=0):
 bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=tag(bpy.context.object,n,m);o.dimensions=dims;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
 if bevel:
  mod=o.modifiers.new('Soft manufactured edge','BEVEL');mod.width=bevel;mod.segments=2;o.modifiers.new('Weighted corner normals','WEIGHTED_NORMAL')
 return o
def cyl(n,loc,r,depth,m,verts=16):
 bpy.ops.mesh.primitive_cylinder_add(vertices=verts,radius=r,depth=depth,location=loc);return tag(bpy.context.object,n,m)
def rod(n,a,b,r,m):
 a,b=Vector(a),Vector(b);o=cyl(n,(a+b)/2,r,(b-a).length,m,12);o.rotation_euler=(b-a).to_track_quat('Z','Y').to_euler();return o
def text(n,body,loc,size,m,rotation=(math.pi/2,0,0)):
 cu=bpy.data.curves.new(n,'FONT');cu.body=body;cu.size=size;cu.extrude=.0008;cu.align_x='CENTER';o=bpy.data.objects.new(n,cu);S.collection.objects.link(o);o.location=loc;o.rotation_euler=rotation;tag(o,n,m);bpy.context.view_layer.objects.active=o;o.select_set(True);bpy.ops.object.convert(target='MESH');o.select_set(False);return bpy.context.view_layer.objects.active
# Floor surface follows the calibrated stepped shell. No invented slab thickness.
group('Floor','A-2 outline; A-4 and dining photographs','calibrated traced plan outline; finish details illustrative')
poly=[xy(*p) for p in [(155,92),(1080,92),(1080,461),(1003,461),(1003,354),(205,354),(205,438),(155,438)]]
me=bpy.data.meshes.new('Floor outline');me.from_pydata([(x,y,0) for x,y in poly],[],[list(range(len(poly)))]);me.update();o=bpy.data.objects.new('Existing floor surface, no assumed structural slab',me);S.collection.objects.link(o);tag(o,o.name,'sand')
box('Front dark tile surface',(1.47,2.92,.012),(3.26,5.84,.018),'floorDark')
box('Front alcove dark tile',(.40,6.78,.012),(.96,1.88,.018),'floorDark')
# Large dark central tile strip, pale inserts; dining wood-look diagonal tile surface.
box('Dining dark tile walkway',(9.05,4.20,.008),(17.9,.86,.016),'floorDark')
for x in [1.4+i*.61 for i in range(27)]:
 box('Dark tile cross joint',(x,4.20,.019),(.006,.85,.004),'grout')
for x in [1.4+i*1.22 for i in range(14)]:box('Small pale walkway inset',(x,4.2,.022),(.25,.25,.004),'white')
# Clip diagonal wood planks to dining band with polygon clipping, so no tile overhang.
def clip(poly,axis,val,keep):
 out=[]
 for a,b in zip(poly,poly[1:]+poly[:1]):
  ia=keep*(a[axis]-val)>=-1e-8;ib=keep*(b[axis]-val)>=-1e-8
  if ia:out.append(a)
  if ia!=ib:
   t=(val-a[axis])/(b[axis]-a[axis]);out.append((a[0]+t*(b[0]-a[0]),a[1]+t*(b[1]-a[1])))
 return out
for i in range(-10,110):
 for j in range(-18,12):
  a=i*.19;b=j*.78+(i%2)*.39;pts=[((u-v)/math.sqrt(2),(u+v)/math.sqrt(2)) for u,v in [(a,b),(a+.183,b),(a+.183,b+.77),(a,b+.77)]]
  for axis,v,k in [(0,.97,1),(0,20.5,-1),(1,4.63,1),(1,5.84,-1)]:
   if pts:pts=clip(pts,axis,v,k)
  if len(pts)>2:
   mesh=bpy.data.meshes.new('Clipped diagonal plank');mesh.from_pydata([(x,y,.024) for x,y in pts],[],[list(range(len(pts)))]);ob=bpy.data.objects.new('Dining diagonal wood-look tile',mesh);S.collection.objects.link(ob);tag(ob,ob.name,'oak' if (i+j)%3 else 'oakLight')
# Wall geometry, genuine openings. Shell depths are raster trace, not certified construction assemblies.
def wall(n,p1,p2,h=10*FT,m='white',th=.127,openings=(),cut=False):
 a=Vector((*p1,0));b=Vector((*p2,0));d=b-a;L=d.length;theta=math.atan2(d.y,d.x);u=d/L
 support=bpy.data.objects.new('WALL_'+n,None);S.collection.objects.link(support);support.parent=current
 support['wall_name']=n;support['start']=list(p1);support['end']=list(p2);support['thickness']=th;support['height']=h;support['openings']=json.dumps(list(openings));support['cutaway']=cut
 wall_registry[n]={'root':support,'a':a,'u':u,'normal':Vector((-u.y,u.x,0)),'L':L,'th':th,'h':h,'openings':list(openings),'cut':cut}

 def seg(s,e,z,H,name):
  if e-s<.001 or H<.001:return
  q=a+u*((s+e)/2);ob=box(n+' '+name,(q.x,q.y,z+H/2),(e-s,th,H),m);ob.rotation_euler.z=theta;ob.parent=support
  if cut and z+H>1.15:cutwalls.append(ob)
  if name=='cutaway lower wall':
   cutlow.append(ob);ob['cutaway_only']=True;ob.hide_render=True;ob.hide_viewport=True
  return ob
 last=0
 for center,width,height in sorted(openings):
  lo=center-width/2;hi=center+width/2;seg(last,lo,0,h,'pier');seg(lo,hi,height,h-height,'door head');last=hi
 seg(last,L,0,h,'wall')
 if cut:
  last=0
  for center,width,height in sorted(openings):
   seg(last,center-width/2,0,1.1,'cutaway lower wall');last=center+width/2
  seg(last,L,0,1.1,'cutaway lower wall')
# World +X is conventional north, world -Y east; entrance is south.
# A-1 / E-2 maps are local registrations to the A-2 divider and common west wall.
def ap(px,py): return (xy(557,92)[0]+(px-532)*SX*((557-162)/(532-135) if px<=532 else (1073-557)/(1054-532)),(py-92)*SY)
def mp(px,py): return (xy(557,92)[0]+(px-525)*SX*((557-162)/(525-135) if px<=525 else (1073-557)/(1048-525)),(py-101)*SY)
def ep(px,py): return (xy(557,92)[0]+(px-547)*SX*((557-162)/(547-151) if px<=547 else (1073-557)/(1065-547)),(py-111)*SY)
REAR=(66*FT+8.75*IN); WEST=0.; TH=.127
# Mount children to a named actual wall, never an annotative symbol center.
def mount(n,wallname,t,aff,side=1,w=.073,d=.016,h=.115,material='steel',kind='duplex',source='E-2'):
 global current
 W=wall_registry[wallname];a=W['a'];u=W['u'];normal=W['normal']*side
 root=bpy.data.objects.new('DEVICE_'+n,None);S.collection.objects.link(root);root.parent=W['root']
 finish=.023 if wallname=='Dining mural wall' and aff*IN<1.1 and side==-1 else 0.
 root['finish_depth_m']=finish
 root.location=a+u*t+normal*(W['th']/2+finish+d/2+.001);root.location.z=aff*IN
 root.rotation_euler.z=math.atan2(-normal.x,normal.y)
 root['support_wall']=wallname;root['along_m']=t;root['AFF_inches']=aff;root['mount_side']=side;root['device_depth']=d;root['device_width']=w;root['device_height']=h;root['normal_local']=list(normal);root['source']=source;root['device_kind']=kind;root['mount_gap_m']=.001
 previous=current;current=root
 ob=box(n+' faceplate',(0,0,0),(w,d,h),material,.003)
 if kind=='duplex':
  for dz in [-.027,.027]:
   for dx in [-.013,.013]:box(n+' socket',(dx,d/2+.002,dz),(.006,.003,.019),'black')
 elif kind=='alarm':
  box(n+' strobe lens',(0,d/2+.01,0),(w*.55,.02,h*.5),'lamp');text(n+' label','FIRE',(0,d/2+.022,h*.29),.023,'white')
 current=previous;mounted.append(root)
 if W['cut'] and aff*IN+h/2>1.1:cutdevices.extend([root]+list(root.children))
 return root

group('Shell','A-2/A-3','10ft ceiling datum; shell wall width traced, not surveyed')
wall('North demising',(-.0635,-.0635),(REAR+.0635,-.0635),m='frp')
wall('Rear exterior',(REAR+.0635,-.0635),(REAR+.0635,27*FT+.0635),openings=[((415-92)*SY,3*FT,80*IN)],m='frp')
wall('Rear return',(REAR+.0635,27*FT+.0635),xy(1003,461),m='green')
wall('Rear step',xy(1003,461),xy(1003,354),m='orange',cut=True)
wall('Dining mural wall',xy(205,354),xy(1003,354),m='orange',cut=True)
wall('Front alcove return',xy(205,354),xy(205,438),h=13*FT+8*IN,m='orange')
wall('Front alcove end',xy(205,438),xy(155,438),h=13*FT+8*IN,m='orange')
# Restroom and BOH divider, coordinates trace; 7ft rooms and 3ft openings override pixel width.
group('InteriorPartitions','A-2, restroom and corridor photographs','5in nominal partitions; drawing traced endpoints, documented door sizes')
x0,y0=xy(557,92);xb,yb=xy(870,201); xr=REAR; rr=7*FT; xb=REAR-2*rr-1.5*TH; yb=(201-92)*SY
wall('Service rear divider',(x0,0),(x0,(261-92)*SY),m='green',openings=[((175-92)*SY,3*FT,80*IN)])
wall('Back room corridor partition',(x0,(261-92)*SY),(xb,(261-92)*SY),m='green',openings=[(xb-x0-1.5*FT,3*FT,80*IN)])
wall('Restroom rear',(xb,yb),(REAR,yb),h=8*FT,m='frp')
wall('Restroom left',(xb,yb),(xb,(288-92)*SY),m='green')
wall('Restroom middle',(xb+rr+.127,yb),(xb+rr+.127,(288-92)*SY),h=8*FT,m='frp')
wall('Restroom front',(xb,(288-92)*SY),(REAR,(288-92)*SY),m='green',openings=[(.0635+19*IN+1.5*FT,3*FT,80*IN),(rr+TH+.0635+3.5*FT+1.5*FT,3*FT,80*IN)])
# Wall finishes/trim repeat only on the photographed public faces.
group('WallFinishes','Dining/corridor photographs','photo appearance, trim heights approximate')
for name,a,b,side in [('Orange dining',xy(205,354),xy(1003,354),-1),('Green corridor',xy(557,261),xy(824,261),1),('Restrooms',xy(870,288),xy(1070,288),1)]:
 length=b[0]-a[0]
 if name=='Restrooms':continue # door apertures retained below
 for z,h,dep,ma in [(.5,1,.025,'wainscot'),(1.06,.1,.06,'oakLight'),(.055,.11,.035,'black'),(2.96,.1,.07,'oak')]:box(name+' trim',(a[0]+length/2,a[1]+side*.074,z),(length,dep,h),'orange' if name=='Orange dining' and ma=='wainscot' else ma)
# Framed wood doors with dark plinth and silver handles, no image textures.
def door(n,center,y,w=3*FT,h=80*IN):
 group(n,'A-2 door schedule and restroom photo','3ft x 6ft8in documented; trim and hardware illustrative')
 box(n+' leaf',(center,y,h/2),(w-.035,.045,h-.025),'oak',.006)
 for x in [center-w/2,center+w/2]:box(n+' black jamb',(x,y,.5*h),(.055,.09,h+.04),'black')
 box(n+' head',(center,y,h+.025),(w+.08,.09,.06),'black')
 cyl(n+' round sign',(center,y+.029,1.57),.05,.004,'steel').rotation_euler.x=math.pi/2
 rod(n+' lever',(center-w*.35,y+.07,1.0),(center-w*.18,y+.07,1.0),.012,'steel')
 box(n+' kickplate',(center,y+.027,.14),(w-.12,.008,.23),'steel')
door('Restroom A',xb+.0635+19*IN+1.5*FT,(288-92)*SY);door('Restroom B',xb+rr+TH+.0635+3.5*FT+1.5*FT,(288-92)*SY)
# Apply finish around the real apertures.
group('RestroomWainscot','Restroom photograph','photo appearance')
for a,b in [(xb,xb+.0635+19*IN+1.5*FT-1.5*FT),(xb+.0635+19*IN+1.5*FT+1.5*FT,xb+rr+TH+.0635+3.5*FT+1.5*FT-1.5*FT),(xb+rr+TH+.0635+3.5*FT+1.5*FT+1.5*FT,REAR)]:
 if b>a:
  box('Restroom gray panel',((a+b)/2,(288-92)*SY+.075,.5),(b-a,.025,1),'wainscot');box('Restroom chair rail',((a+b)/2,(288-92)*SY+.1,1.06),(b-a,.06,.1),'oakLight')
# Service swing door on X-aligned partition, with observation glass.
group('ServiceSwingDoor','A-2 door C; BOH photo','documented opening, illustrative fittings')
y=(175-92)*SY
box('Swing door leaf',(x0,y,1.01),(.045,.87,2.02),'steel');box('Swing door window',(x0-.025,y,1.47),(.008,.2,.5),'black',.045);box('Observation glazing',(x0-.032,y,1.47),(.005,.15,.43),'glass',.025)
# The 48in end wall shown explicitly in A-1 was missing from the old model.
group('ServiceEndWall','A-1 48in HIGH WALL, A-2 x316','48in height;5in nominal partition')
COUNTER_END=x0-TH/2;COUNTER_START=COUNTER_END-206*IN;COUNTER_Y=(217-92)*SY;COUNTER_DEPTH=40*SY
wall('Service low end wall',(COUNTER_START-TH/2,0),(COUNTER_START-TH/2,COUNTER_Y+COUNTER_DEPTH/2),h=48*IN,m='white')
# A-2 keynote5: actual furred wall behind service counter, not a symbol-derived new partition.
FURR=(113-92)*SY
wall('Kitchen furred west face',(COUNTER_START,FURR/2),(x0,FURR/2),th=FURR,m='frp')
# A-3 front ceiling is raised to the13ft8in storefront datum.
FRONT_CH=13*FT+8*IN
for a,b,y in [(-.0635,COUNTER_START,-.0635),(xy(205,354)[0],COUNTER_START,xy(205,354)[1])]:
 ob=box('Raised front shell upper wall',((a+b)/2,y,(3.048+FRONT_CH)/2),(b-a,.127,FRONT_CH-3.048),'frp' if y<0 else 'orange')
 if y>0:cutwalls.append(ob)
# Source B opening terminates at the restroom partition, with no orphan end pier.
door('Back kitchen B',xb-1.5*FT,(261-92)*SY)
group('RearExitDoor','A-2 X2','3ft x6ft8in, existing hollow metal; hardware approximate')
box('Rear X2 leaf',(REAR+.0635,(415-92)*SY,40*IN),(.045,3*FT-.025,80*IN-.025),'steel')
# Storefront full-height glazing and double entrance.
group('Storefront','A-2 entrance; A-3 top 13ft8in; exterior photograph','documented overall top and door sizes, subdivisions photo approximations')
front=-.12; H=13*FT+8*IN; entrance_y=(278-92)*SY
for ya,yb2 in [(0,entrance_y-3*FT),(entrance_y+3*FT,7.72)]:
 box('Storefront sill',(front,(ya+yb2)/2,.3),(.18,yb2-ya,.6),'brick')
 for z,h in [(1.35,1.5),(2.45,.65),(3.5,.85)]:box('Storefront glass',(front,(ya+yb2)/2,z),(.018,yb2-ya,h),'glass')
 for yy in [ya,(ya+yb2)/2,yb2]:box('Aluminum mullion',(front,yy,H/2),(.09,.055,H),'steel')
for z in [.6,2.08,2.83,3.05,H]:box('Storefront transom rail',(front,3.86,z),(.09,7.72,.075),'steel')
for yy in [entrance_y-1.5*FT,entrance_y+1.5*FT]:
 box('Entry leaf glazing',(front,yy,1.02),(.018,3*FT-.07,1.98),'glass')
 for ed in [-1,1]:box('Entry stile',(front,yy+ed*(1.5*FT-.025),1.02),(.07,.05,2.04),'steel')
 box('Entry bottom rail',(front,yy,.1),(.075,3*FT,.16),'steel');rod('Entry pull',(front+.1,yy,.85),(front+.1,yy,1.2),.012,'chrome')
# Service line dimensions 60+60+25+61 inches; calibrated front service location.
group('ServiceLine','A-1 item19; service photograph','206in documented total; depth/guard detail photo-approximate')
start=COUNTER_START;sy=COUNTER_Y;depth=COUNTER_DEPTH
for i,(length,kind) in enumerate([(61*IN,'Cash'),(60*IN,'Cold prep 1'),(60*IN,'Cold prep 2'),(25*IN,'Hot prep')]):
 cx=start+length/2
 box(kind+' oak cabinet',(cx,sy,.48),(length-.015,depth,.96),'oak',.008)
 box(kind+' stainless top',(cx,sy,1.0),(length,depth+.05,.055),'steel',.008)
 for z in [.2,.53,.85]:box(kind+' brushed horizontal strip',(cx,sy+depth/2+.009,z),(length-.03,.012,.024),'steel')
 for xx in [start+.06,start+length-.06]:box(kind+' edge trim',(xx,sy+depth/2+.012,.5),(.025,.012,.91),'steel')
 if i in [1,2,3]:
  for k in range(5 if i<3 else 2):
   px=start+.13+k*.27;box('Ingredient pan rim',(px,sy,1.036),(.24,.56,.018),'steel',.018);box('Ingredient pan contents',(px,sy,1.047),(.2,.5,.01),'green' if k%2 else 'sand',.015)
  for xx in [start+.04,start+length-.04]:rod('Sneeze guard support',(xx,sy+.25,1.02),(xx,sy+.34,1.52),.014,'steel')
  pane=box('Angled clear sneeze guard',(cx,sy+.36,1.31),(length-.02,.015,.5),'glass');pane.rotation_euler.x=math.radians(-20)
  box('Guard upper rail',(cx,sy+.45,1.55),(length,.025,.025),'steel')
 else:
  box('POS base',(cx,sy,1.08),(.25,.2,.12),'black',.02);screen=box('POS screen',(cx,sy,1.3),(.35,.055,.25),'black',.015);screen.rotation_euler.x=.25
 start+=length
# Maroon soffit follows drawn service bulkhead area. Native complete; roof export omitted.
group('MenuBulkhead','A-3 section, service photograph','bottom 6ft8in documented; profile traced/appearance approximate')
header_y=(156-92)*SY
bulk=[]
bulk.append(box('Menu header actual source line',((COUNTER_START+COUNTER_END)/2,header_y,(80*IN+3.048)/2),(206*IN,.127,3.048-80*IN),'maroon'))
bulk.append(box('Service front drywall soffit',((COUNTER_START+COUNTER_END)/2,(225-92)*SY,3.0),(206*IN,(252-195)*SY,.096),'maroon'))
bulk.append(box('Beverage drywall soffit',(1.7,.65,3.0),(3.4,1.3,.096),'maroon'))
for k in range(5):
 cx=COUNTER_START+.55+k*1.02
 bulk.append(box('Menu board black frame',(cx,header_y+.11,2.3),(.96,.06,.48),'black',.008))
 bulk.append(box('Menu board cream face',(cx,header_y+.145,2.3),(.90,.008,.43),'white'))
 bulk.append(text('Menu category',['FRESH','CLASSICS','SUBS','MEALS','DRINKS'][k],(cx,header_y+.153,2.42),.07,'green'))
ceiling.extend(bulk)
# Two 60in back counters and baking/warming equipment as visible reference volumes.
group('BackCounters','A-1 items31/33; service photograph','two 60in tops documented; small equipment visual approximations')
for cx in [COUNTER_START+30*IN,COUNTER_START+90*IN]:
 box('Back counter cabinet',(cx,FURR+.35,.45),(60*IN,.7,.9),'steel');box('Back counter top',(cx,FURR+.37,.93),(60*IN,.74,.04),'steel')
for cx in [ap(449,120)[0],ap(482,120)[0],ap(514,120)[0]]:
 box('Baking appliance body',(cx,FURR+.35,1.0),(.58,.70,2.0),'steel',.02)
 for z in [.85,1.45]:box('Oven dark window',(cx,FURR+.708,z),(.44,.012,.21),'black',.018);rod('Oven pull',(cx-.19,FURR+.75,z+.14),(cx+.19,FURR+.75,z+.14),.012,'chrome')
# Beverage station: photo establishes Pepsi, not the outdated scheduled Coke.
group('BeverageStation','A-1 item10; beverage photograph','96x24in base documented; installed machine envelopes illustrative')
L=96*IN;cx=ap(193,120)[0];cy=12*IN
box('96in beverage cabinet',(cx,cy,.46),(L,24*IN,.92),'oak',.01);box('Stainless beverage worktop',(cx,cy,.945),(L+.035,24*IN+.05,.05),'steel',.008)
for i in range(4):
 xx=cx-L/2+(i+.5)*L/4;box('Beverage oak door',(xx,cy+.312,.46),(L/4-.025,.025,.8),'oakLight',.008);rod('Beverage handle',(xx+.18,cy+.35,.72),(xx+.18,cy+.35,.82),.008,'steel')
mx=2.06
box('Pepsi fountain body',(mx,.44,1.52),(.78,.61,1.12),'steel',.035);box('Pepsi illuminated face',(mx,.756,1.73),(.69,.014,.46),'blue',.02)
text('Pepsi logo','PEPSI',(mx,.77,1.71),.13,'white')
box('Ice head stainless',(mx,.39,2.25),(.8,.62,.43),'steel',.018)
box('Drip tray',(mx,.8,1.01),(.8,.25,.06),'black')
for i in range(8):
 xx=mx-.32+i*.09;box('Fountain selection',(xx,.77,1.44),(.065,.015,.09),'red' if i%3==0 else 'blue');rod('Fountain nozzle',(xx,.79,1.32),(xx,.79,1.25),.012,'black')
box('Tea brewer',(1.08,.43,1.3),(.3,.4,.68),'steel',.025);box('Tea controls',(1.08,.64,1.58),(.27,.015,.12),'black');rod('Tea spout',(1.08,.66,1.5),(1.08,.7,1.38),.009,'black')
for xx in [.62,.77]:cyl('Cup stack',(xx,.62,1.08),.055,.23,'white')
group('BottleCooler','Beverage/service photographs','photo appearance; envelope approximate')
box('Cooler back',(2.95,.14,1.05),(.65,.04,2.1),'black');box('Cooler base',(2.95,.5,.14),(.65,.76,.28),'black');box('Cooler header',(2.95,.5,2.025),(.65,.76,.15),'black');
for xx in [2.65,3.25]:box('Cooler side',(xx,.5,1.05),(.05,.76,2.1),'black')
box('Cooler glazed door',(2.95,.891,1.2),(.58,.018,1.63),'glass')
for z in [.5,.85,1.2,1.55,1.9]:
 box('Cooler shelf',(2.95,.51,z),(.56,.66,.015),'steel')
 for xx in [2.73,2.84,2.95,3.06,3.17]:
  cyl('Bottle',(xx,.68,z+.13),.035,.24,'blue' if z<1 else 'red',12);cyl('Bottle cap',(xx,.68,z+.265),.023,.03,'white',12)
text('Cooler header','PEPSI',(2.95,.895,2.0),.07,'white')
# Freestanding wire chip rack in the photo, without copied photographic packaging.
group('ChipsRack','Service photograph','appearance, not surveyed')
for xx in [COUNTER_START-.85,COUNTER_START-.25]:rod('Rack upright',(xx,COUNTER_Y,.1),(xx,COUNTER_Y,1.55),.012,'black')
for z in [.25,.55,.85,1.15,1.45]:
 box('Wire shelf',(COUNTER_START-.55,COUNTER_Y,z),(.75,.4,.018),'black')
 for i in range(7):box('Illustrative snack packet',(COUNTER_START-.85+i*.1,COUNTER_Y,z+.12),(.085,.08,.2),['red','blue','yellow'][i%3],.015)
# Dining schedule with documented table envelopes. Arrangement is A-1, finishes photo-based.
def chair(n,x,y,angle,seat):
 group(n,'A-1 seating; dining photographs','chair appearance and envelope illustrative')
 # Generate in local orientation through parent transform, retaining independent named parts.
 root=current;root.location=(x,y,0);root.rotation_euler.z=angle
 for dx in [-.19,.19]:
  for dy in [-.19,.19]:rod('Chair leg',(dx,dy,.03),(dx,dy,.46),.012,'black')
 box('Seat rim',(0,0,.46),(.43,.44,.055),'black',.03);box('Upholstered seat',(0,0,.49),(.39,.4,.045),seat,.03)
 for dx in [-.2,.2]:rod('Chair back post',(dx,.2,.43),(dx,.22,.91),.013,'black')
 for z in [.61,.73,.85]:box('Chair horizontal back slat',(0,.22,z),(.42,.025,.05),'black',.01)
def table(n,x,y,w,d):
 table_records.append({'name':n,'center_m':[x,y],'width_m':w,'depth_m':d,'height_m':30*IN})
 group(n,'A-1 items4A/4B; dining photographs','scheduled width/depth and 30in height; base detailing illustrative')
 box('Black table edge',(x,y,30*IN-.025),(w,d,.05),'black',.028);box('Wood laminate table top',(x,y,30*IN+.003),(w-.035,d-.035,.012),'oakLight',.02)
 cyl('Table pedestal',(x,y,.38),.035,.7,'black');box('Table foot',(x,y,.045),(.5,.38,.045),'black',.018)
# A-1 two 30x42 tables and ten 20x24 paired tables. Twenty-eight scheduled chairs.
for i,x in enumerate([ap(228,320)[0],ap(321,320)[0]]):
 table('Large dining table '+str(i+1),x,5.22,30*IN,42*IN)
 for side in [-1,1]:chair('Large table chair '+str(i)+' '+str(side),x+side*.65,5.22,side*math.pi/2,'yellow' if i%2 else 'red')
for i,x in enumerate([ap(px,320)[0] for px in [390,460,529,598,667]]):
 for j,y in enumerate([(315.5-92)*SY,(338.3-92)*SY]):
  table('Paired table '+str(i)+' '+str(j),x,y,24*IN,20*IN)
  for side in [-1,1]:chair('Dining chair '+str(i)+' '+str(j)+' '+str(side),x+side*.53,y,side*math.pi/2,'yellow' if (i+j+side)%2 else 'red')
# Back-of-house walk-ins: documented 6x6ft footprint, height is illustrative.
group('WalkIns','A-1 items47/48; BOH photograph','each 6ft x 6ft documented footprint; height approximate')
for i,x in enumerate([ap(661,216)[0],ap(744,216)[0]]):
 box('Walk-in '+str(i+1)+' enclosure',(x,(261-92)*SY-TH/2-3*FT,1.28),(6*FT,6*FT,2.56),'steel',.018)
 box('Walk-in '+str(i+1)+' door',(x,(261-92)*SY-TH/2-6*FT-.0275,1.15),(.83,.055,2.18),'steel',.018)
 for xx in [x-.48,x+.48]:box('Walk-in door jamb',(xx,(261-92)*SY-TH/2-6*FT-.067,1.2),(.05,.08,2.35),'chrome')
 rod('Walk-in latch',(x+.3,(261-92)*SY-TH/2-6*FT-.127,.98),(x+.3,(261-92)*SY-TH/2-6*FT-.127,1.23),.022,'black')
# Sink bank and filters, plumbing shown only where visible.
group('SinkBank','A-1/P-1; BOH photograph','layout traced; detailed sink envelope illustrative')
for i,x in enumerate([ap(618,118)[0]-.50,ap(618,118)[0],ap(618,118)[0]+.50]):
 box('Sink bowl outer',(x,.5,.72),(.58,.62,.35),'steel',.04);box('Sink bowl dark interior',(x,.5,.906),(.48,.5,.02),'floorDark',.04)
box('Sink front rim',(ap(618,118)[0],.83,.94),(2.1,.04,.04),'steel');box('Sink back rim',(ap(618,118)[0],.17,.94),(2.1,.04,.04),'steel');box('Sink rear splash',(ap(618,118)[0],.16,1.06),(2.1,.025,.22),'steel')
for x in [ap(618,118)[0]-1,ap(618,118)[0]+1]:
 for y in [.25,.75]:rod('Sink legs',(x,y,.06),(x,y,.91),.022,'steel')
rod('Faucet riser',(ap(618,118)[0],.24,.95),(ap(618,118)[0],.24,1.3),.014,'chrome');rod('Faucet arm',(ap(618,118)[0],.24,1.3),(ap(618,118)[0],.55,1.3),.014,'chrome')
for x in [12.75,12.92,13.09]:cyl('Wall water filter',(x,.056,1.65),.055,.45,'white')
# Documented worktable and six shelving units.
group('Worktable','A-1 item39','72x30in documented top; height approximate')
box('Worktable top',(ap(575,242)[0],(261-92)*SY-TH/2-15*IN,.92),(72*IN,30*IN,.04),'steel')
for x in [ap(575,242)[0]-33*IN,ap(575,242)[0]+33*IN]:
 for y in [(261-92)*SY-TH/2-28*IN,(261-92)*SY-TH/2-2*IN]:rod('Worktable leg',(x,y,.06),(x,y,.9),.022,'steel')
def shelf(n,x,y,angle=0):
 group(n,'A-1 item49; storage/BOH photographs','18x48in footprint documented; levels and stock illustrative');root=current;root.location=(x,y,0);root.rotation_euler.z=angle
 for xx in [-.59,.59]:
  for yy in [-.21,.21]:rod('Wire shelf post',(xx,yy,.05),(xx,yy,1.85),.012,'steel')
 for z in [.18,.62,1.06,1.5,1.84]:
  box('Wire shelf rim',(0,0,z),(48*IN,18*IN,.025),'steel')
  for xx in [-.45,-.15,.15,.45]:box('Stock container',(xx,0,z+.13),(.23,.34,.23),'white' if z<1 else 'sand',.012)
for i,(x,y,a) in enumerate([(ap(x,y)[0],ap(x,y)[1],0) for x,y in [(784,123),(847,123),(912,105),(875,186),(930,186),(986,186)]]):shelf('Storage rack '+str(i+1),x,y,a)
group('WaterHeater','Storage photograph; P-1','observed cylinder, unmeasured envelope')
cyl('Water heater cylinder',(ap(1035,184)[0],ap(1035,184)[1],6*FT+1.5*IN+28*IN),11*IN,56*IN,'white',32);cyl('Water heater cap',(ap(1035,184)[0],ap(1035,184)[1],6*FT+1.5*IN+56*IN),11*IN,.05,'steel',32)
box('Water heater source platform',(ap(1035,184)[0],ap(1035,184)[1],6*FT+.75*IN),(2*FT,2*FT,1.5*IN),'frp')
for xx in [ap(1035,184)[0]-FT,ap(1035,184)[0]+FT]:box('Water heater platform side support',(xx,ap(1035,184)[1],3*FT),(.10,2*FT,6*FT),'frp')
group('BackSafetyFixtures','BOH photograph','visible equipment only, unmeasured detail')
cyl('Fire extinguisher',(13.5,.071,1.15),.07,.42,'red');cyl('Gas cylinder',(13.7,.4,.65),.14,1.1,'black',24)
# Supported individual sinks and rear power panels, no invented concealed services.
group('HandAndMopSinks','A-1/P-1/E-2','plan-supported fixtures; detailed envelope illustrative')
for x,y in [ap(553,110),(COUNTER_START+.22,FURR+.22)]:
 box('Wall hand sink',(x,y,.85),(.38,.38,.18),'steel',.035)
 box('Hand sink basin',(x,y,.946),(.28,.28,.012),'floorDark',.025)
 rod('Hand wash faucet',(x,y-.13,.94),(x,y,1.09),.012,'chrome')
box('Rear mop receptor',(ap(1035,184)[0],ap(1035,184)[1],.16),(.61,.61,.3),'white',.03)
box('Mop basin interior',(ap(1035,184)[0],ap(1035,184)[1],.317),(.5,.5,.008),'floorDark',.025)
rod('Mop wall faucet',(REAR,ap(1035,184)[1],.6),(ap(1035,184)[0],ap(1035,184)[1],.6),.015,'chrome')
mount('Existing H panel','Rear exterior',.63,60,1,.45,.08,.65,'steel','panel','E-2 H panel; AFF illustrative')
mount('New L panel','Rear exterior',1.45,60,1,.45,.08,.65,'steel','panel','E-2 L panel; AFF illustrative')
group('VegetableSink','A-1 item41/P-1 P12','source footprint trace; envelope illustrative')
vx,vy=ap(700,120)
box('Vegetable sink cabinet',(vx,.35,.45),(.65,.7,.9),'steel')
box('Vegetable sink basin',(vx,.35,.906),(.5,.55,.012),'floorDark',.03)
# Restroom fixtures from plan. No hidden drainage routing.
for i,(tx,lx) in enumerate([(xb+rr-.35,xb+.35),(xb+rr+TH+.35,REAR-.35)]):
 group('RestroomFixtures'+str(i+1),'A-1/P-1','registered sanitaryware arrangement; forms illustrative')
 box('Toilet cistern',(tx,yb+.20,.78),(.42,.2,.45),'white',.05);cyl('Toilet bowl',(tx,yb+.52,.42),.23,.27,'white',24);cyl('Toilet seat opening',(tx,yb+.52,.565),.145,.01,'black',24)
 box('Lavatory',(lx,yb+.28,.84),(.43,.42,.16),'white',.06);rod('Lavatory faucet',(lx,yb+.15,.91),(lx,yb+.25,1.04),.012,'chrome')
# Wall art is procedural: map-like linework and simple vegetable silhouettes, never photo textures.
group('SignsAndArt','Dining and storefront photographs','recognizable visual motifs only; not source-photo reproductions')
for i,x in enumerate([2,4.4,6.8,9.2,11.6,14]):
 box('Mural panel frame',(x,5.77,2.05),(1.75,.035,1.35),'sand')
 for j in range(9):
  xx=x-.8+j*.19;rod('Map line',(xx,5.742,1.43),(xx+.09*math.sin(j),5.742,2.66),.003,'white')
 for j in range(7):rod('Map cross line',(x-.82,5.742,1.47+j*.19),(x+.82,5.742,1.5+j*.19),.003,'white')
for x in [9.5,11.5,13.4]:
 box('Vegetable print canvas',(x,3.83,1.92),(.55,.025,.64),'white')
 ob=cyl('Stylized pepper print',(x,3.85,1.9),.16,.009,'red',20);ob.rotation_euler.x=math.pi/2
text('Front brand lettering','SUBWAY',(front+.05,3.85,4.08),.36,'yellow',(math.pi/2,0,math.pi/2))
# E-2 symbols are annotation positions. Project along-axis positions to named support faces.
group('ElectricalFixtures','E-2 legend and power plan','source device type/AFF, wall-derived normal and face')
for i,(px,aff) in enumerate([(170,44),(186,44),(216,44),(236,20),(256,44),(296,20),(367,44),(383,44),(400,20),(420,44),(429,26)]):
 x,y=ep(px,118)
 if i<6:mount('West receptacle %02d'%(i+1),'North demising',x+.0635,aff)
 else:mount('Kitchen receptacle %02d'%(i-5),'Kitchen furred west face',x-COUNTER_START,aff)
# Paired symbol stacks at12in AFF are separate adjacent outlets, not44in high plates.
for name,wallname,px,py,side in [('Low wall','Service low end wall',313,232,-1),('Divider lower','Service rear divider',538,245,1),('Divider upper','Service rear divider',538,228,1)]:
 x,y=ep(px,py)
 for j in [-1,1]:mount(name+str(j),wallname,y+j*.055,12,side)
for i,(px,aff) in enumerate([(559,44),(600,60),(626,44)]):
 x,y=ep(px,270);mount('Worktable receptacle '+str(i+1),'Back room corridor partition',x-x0,aff,-1)
for i,px in enumerate([212,424,597]):
 x,y=ep(px,363);mount('Dining receptacle '+str(i+1),'Dining mural wall',x-xy(205,354)[0],20,-1)
# A numeral15 or30 at a boxed F is CANDELA, not inches. Legend requires80in AFF.
for name,wn,t,side,cd in [
 ('Dining strobe','Dining mural wall',ep(701,363)[0]-xy(205,354)[0],-1,15),
 ('Kitchen strobe','North demising',ep(826,124)[0]+.0635,1,15),
 ('Restroom A strobe','Restroom front',ep(934,299)[0]-xb,-1,15),
 ('Restroom B strobe','Restroom front',ep(1004,299)[0]-xb,-1,15),
 ('Rear strobe','Rear exterior',(402-111)*SY+.0635,1,15),
 ('Entrance strobe','Front alcove return',.20,1,30)]:
 root=mount(name,wn,t,80,side,.10,.035,.16,'red','alarm','E-2 fire alarm legend:80in AFF');root['candela']=cd
# M-1 thermostat location, photo controls appearance only.
mount('Thermostat','Dining mural wall',mp(395,357)[0]-xy(205,354)[0],58,-1,.16,.04,.13,'white','thermostat','M-1 position; photo approximate58in AFF')
# A-3 ceiling grid and documented lighting categories. Native ceiling is complete, export roof omitted.
def ch(x):return FRONT_CH if x<COUNTER_START else 3.048
group('CeilingGrid','A-3 2x2 grid; photographs','2ft module, 10ft general ceiling; front rise 13ft8in, rear toilets8ft')
for x in [i*2*FT for i in range(35)]:
 if x>20.4:continue
 ylimit=5.84 if x>.95 and x<18.78 else (7.72 if x<.95 else 8.23)
 ceiling.append(box('Ceiling grid runner',(x,ylimit/2,ch(x)),(.012,ylimit,.018),'white'))
for j in range(14):
 y=j*2*FT
 if y<5.84:
  ceiling.append(box('Main ceiling cross tee',((COUNTER_START+REAR)/2,y,3.048),(REAR-COUNTER_START,.012,.018),'white'))
  ceiling.append(box('Raised front ceiling cross tee',(COUNTER_START/2,y,FRONT_CH),(COUNTER_START,.012,.018),'white'))
# Panels are excluded from all cutaway renders and web export, available in native file.
for x,y,w,d,h in [((COUNTER_START+REAR)/2,2.92,REAR-COUNTER_START,5.84,3.07),(COUNTER_START/2,2.92,COUNTER_START,5.84,4.18),(.42,6.78,.85,1.88,4.18),(19.6,7.03,1.6,2.4,3.07),(18.25,3.39,4.4,1.8,2.46)]:roofs.append(box('Native ceiling surface',(x,y,h),(w,d,.018),'white'))
group('Lighting','A-3/E-1 fixture schedule and photographs','2013 scheduled positions/counts; photo appearance, not lighting engineering')
# E-1/A-3 traced 23 recessed fixtures.
lights=[(341,145),(423,145),(341,188),(423,188),(506,188),(588,145),(669,145),(752,145),(834,145),(916,145),(998,145),(588,226),(834,226),(206,201),(206,309),(287,282),(397,282),(506,282),(615,310),(725,310),(834,337),(943,337),(1025,391)]
def lp(px,py):return (x0+(px-539)*SX*((557-162)/(539-140) if px<=539 else (1073-557)/(1064-539)),(py-101)*SY)
for i,(px,py) in enumerate(lights):
 x,y=lp(px,py);o=box('Recessed 2ft LED '+str(i+1),(x,y,ch(x)-.023),(.60,.60,.035),'steel');ceiling.append(o);ceiling.append(box('Luminous panel '+str(i+1),(x,y,ch(x)-.046),(.55,.55,.012),'lamp'))
for i,(px,py) in enumerate([(179,128),(220,128),(282,128),(324,237),(385,237),(447,237),(508,237)]):
 x,y=lp(px,py);cyl('Service downlight '+str(i+1),(x,y,2.944),.055,.02,'lamp')
for i,(px,py) in enumerate([(236,337),(331,337),(400,347),(469,347),(537,347),(606,347),(675,347)]):
 x,fy=lp(px,py)
 rod('Pendant cord '+str(i+1),(x,fy,ch(x)-.008),(x,fy,2.13),.004,'black');cyl('Amber pendant shade '+str(i+1),(x,fy,2.08),.065,.20,'amber',24)
# A-3 individually registered track runs, no uniform guessed strip.
trackpoints=[(285,326),(353,326),(422,326),(490,326),(558,299),(626,299),(694,299),(762,299)]
for i,(px,py) in enumerate(trackpoints):
 x,y=lp(px,py);box('48in track '+str(i+1),(x,y,ch(x)-.03),(48*IN,.025,.025),'white')
for i,(px,py) in enumerate([(267,326),(302,326),(335,326),(370,326),(404,326),(439,326),(472,326),(507,326),(551,299),(580,299),(634,299),(702,299),(770,299)]):
 x,y=lp(px,py);rod('Track stem',(x,y,ch(x)-.03),(x,y,ch(x)-.188),.008,'steel');ob=cyl('Track spotlight '+str(i+1),(x,y,ch(x)-.228),.035,.1,'white');ob.rotation_euler.x=.5
for i,(px,py) in enumerate([(233,255),(452,288),(797,309)]):
 x,fy=lp(px,py)
 rod('Fan downrod',(x,fy,ch(x)-.008),(x,fy,ch(x)-.278),.013,'steel');cyl('Fan motor '+str(i+1),(x,fy,ch(x)-.308),.105,.12,'steel')
 for k in range(5):
  a=k*2*math.pi/5;ob=box('Fan blade',(x+.3*math.cos(a),fy+.3*math.sin(a),ch(x)-.298),(.46,.095,.018),'oak');ob.rotation_euler.z=a
for px in [894,998]:
 x,y=lp(px,251);box('Restroom 2x4 surface light',(x,y,8*FT-.035),(24*IN,48*IN,.05),'lamp')
for px in [938,1043]:
 x,y=lp(px,251);cyl('Restroom exhaust fan',(x,y,8*FT-.03),.14,.04,'white')
group('HVAC','A-3/M-1 and photographs','visible grille positions approximate; no hidden ducts/hood claim')
for px,py in [(192,173),(356,189),(466,189),(600,173),(765,173),(930,173),(219,310),(383,310),(548,310),(739,310),(984,337)]:
 x,y=x0+(px-525)*SX*((557-162)/(525-135) if px<=525 else (1073-557)/(1048-525)),(py-101)*SY
 box('Supply grille',(x,y,ch(x)-.048),(.58,.58,.05),'white')
 for j in range(8):box('Grille slat',(x-.245+j*.07,y,ch(x)-.081),(.018,.49,.006),'steel')
for px,py in [(819,173),(479,310)]:
 x,y=x0+(px-525)*SX*((557-162)/(525-135) if px<=525 else (1073-557)/(1048-525)),(py-101)*SY
 box('Source ceiling return grille',(x,y,ch(x)-.048),(.76,.36,.04),'steel')
 for j in range(10):box('Ceiling return louver',(x-.33+j*.074,y,ch(x)-.074),(.018,.32,.012),'black')
group('ExitSigns','E-1 and corridor photographs','schedule/photographic location; illustrative fixture details')
for x,y in [(.2,4.1),(19.5,6.5)]:
 rod('Exit sign ceiling mount',(x,y,2.43),(x,y,ch(x)-.01),.012,'white')
 box('Exit housing',(x,y,2.35),(.31,.06,.16),'white');text('Exit lettering','EXIT',(x,y+.035,2.31),.085,'exit')
# Attach remaining wall-supported visible appearance details, with source labels.
for ob in list(groups['SignsAndArt'].children):
 if ob.name.startswith(('Mural','Map')):
  cutdevices.append(ob);ob['support_wall']='Dining mural wall'
for ob in groups['WallFinishes'].children:
 if ob.name.startswith('Orange dining') and ob.location.z>1.1:cutdevices.append(ob)
# The source's plumbing/safety cylinders have actual wall contact, not symbol offsets.
for ob in S.objects:
 if ob.name.startswith('Wall water filter') or ob.name.startswith('Fire extinguisher'):
  ob.parent=wall_registry['North demising']['root'];ob['support_wall']='North demising'
 if ob.name.startswith('Vegetable print canvas'):ob.location.y=(261-92)*SY+TH/2+.0135
 if ob.name.startswith('Stylized pepper print'):ob.location.y=(261-92)*SY+TH/2+.03
# All ceiling-mounted units stay in full native scene; none levitate in furniture cutaway.
for gn in ['Lighting','HVAC','ExitSigns']:
 ceiling.extend([o for o in groups[gn].children if o not in ceiling])
# Numerical support checks operate in the calibrated raster frame before world reflection.
def assert_mounts():
 result=[]
 for ob in mounted:
  W=wall_registry[ob['support_wall']];t=ob['along_m'];aff=ob['AFF_inches']*IN;w=ob['device_width'];h=ob['device_height'];d=ob['device_depth'];n=W['normal']*ob['mount_side']
  distance=(ob.location-W['a']).dot(n)-W['th']/2-ob.get('finish_depth_m',0)-d/2
  assert abs(distance-.001)<1e-6,(ob.name,'wall offset',distance)
  assert 0<=t-w/2 and t+w/2<=W['L'],(ob.name,'bounds',t,W['L'])
  assert aff-h/2>=0 and aff+h/2<=W['h']+.001,(ob.name,'AFF',aff)
  assert (ob.rotation_euler.to_matrix()@Vector((0,1,0))).dot(n)>.999999,(ob.name,'normal')
  for center,width,height in W['openings']:
   assert not(t+w/2>center-width/2 and t-w/2<center+width/2 and aff-h/2<height),(ob.name,'door void')
  result.append({'name':ob.name,'wall':ob['support_wall'],'AFF_inches':ob['AFF_inches'],'type':ob['device_kind'],'normal':list(n),'plane_gap_m':distance,'finished_face_offset_m':ob.get('finish_depth_m',0),'along_m':t,'cutaway_visible':ob not in cutdevices})
 return result
checks=assert_mounts()
assert len(table_records)==12
for table_record in table_records:
 assert table_record['center_m'][1]+table_record['depth_m']/2<xy(205,354)[1]-TH/2
assert COUNTER_START-.55+.75/2 < COUNTER_START-TH
(OUT/'furniture-audit.json').write_text(json.dumps({'tables':table_records,'plan_chairs':24,'source':'A-1 plan,4A30x42,4B24x20 orientation,24 seats;28 is schedule count not added loose chairs'},indent=2))
assert abs(COUNTER_START+206*IN-(x0-TH/2))<1e-8
measurements={'frame':'north=+X,east=-Y,Z up;entrance=south,conventional not geographic','counter_start_m':COUNTER_START,'counter_end_m':COUNTER_END,'counter_east_m':COUNTER_Y,'counter_depth_m':COUNTER_DEPTH,'counter_length_m':206*IN,'counter_west_shift_m':3.16-COUNTER_Y,'counter_north_shift_m':COUNTER_START-3.22,'divider_gap_before_m':COUNTER_END-(3.22+206*IN),'divider_gap_after_m':0,'service_aisle_cabinet_clear_m':COUNTER_Y-COUNTER_DEPTH/2-(FURR+.74),'service_aisle_clear_m':COUNTER_Y-(COUNTER_DEPTH+.05)/2-(FURR+.74),'devices':checks,'counts':{k:sum(o['device_kind']==k for o in mounted) for k in ['duplex','alarm','panel','thermostat']},'source_tolerance_m':.05}
(OUT/'alignment-audit.json').write_text(json.dumps(measurements,indent=2))
# Private PDF overlay can consume this derived geometry without publishing source raster.
plan={'walls':[{k:([*v] if k in ['a','u','normal'] else v) for k,v in W.items() if k!='root'} for W in wall_registry.values()], 'counter':[COUNTER_START,COUNTER_Y-COUNTER_DEPTH/2,COUNTER_END,COUNTER_Y+COUNTER_DEPTH/2]}
(OUT/'plan-geometry.json').write_text(json.dumps(plan,indent=2))
# Convert raster-down plan coordinates to right-handed architectural world coordinates.
# Keeping raster +Y as world +Y would mirror the photographed left/right relationship.
frame=bpy.data.objects.new('PLAN_COORDINATE_FRAME',None);S.collection.objects.link(frame)
frame['basis']='North=+X east=-Y Z up, entrance=south by owner convention, not geographic; calibrated A-2 meters'
for ob in list(S.objects):
 if ob!=frame and ob.parent is None:ob.parent=frame
frame.scale.y=-1
# Render rig, never confused with measured luminaires.
current=None
world=bpy.data.worlds.new('Studio environment');S.world=world;world.use_nodes=True;world.node_tree.nodes['Background'].inputs[0].default_value=(.76,.8,.86,1);world.node_tree.nodes['Background'].inputs[1].default_value=.65
for name,loc,power,size in [('Softbox key',(6,4,13),2300,12),('Rear fill',(17,5,10),1700,9),('Front fill',(-3,-2,7),1300,8)]:
 d=bpy.data.lights.new(name,'AREA');d.energy=power;d.shape='DISK';d.size=size;o=bpy.data.objects.new(name,d);S.collection.objects.link(o);o.location=(loc[0],-loc[1],loc[2])
# Fill illumination for interior views, not an electrical simulation.
for x in [1.5,5,9,13,17,19]:
 d=bpy.data.lights.new('Preview indoor fill','AREA');d.energy=95;d.size=3;o=bpy.data.objects.new('Preview indoor fill',d);S.collection.objects.link(o);o.location=(x,-3.8,2.97)
S.render.engine='CYCLES';S.cycles.device='CPU';S.cycles.samples=12;S.cycles.use_denoising=True;S.render.resolution_x=1200;S.render.resolution_y=760;S.render.resolution_percentage=100;S.render.image_settings.file_format='PNG';S.view_settings.view_transform='AgX'
def camera(n,loc,target,ortho=None,lens=24):
 loc=(loc[0],-loc[1],loc[2]);target=(target[0],-target[1],target[2])
 d=bpy.data.cameras.new(n);o=bpy.data.objects.new(n,d);S.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler();d.lens=lens;d.clip_start=.03;d.clip_end=200
 if ortho:d.type='ORTHO';d.ortho_scale=ortho
 return o
cams=[camera('01-cutaway',(-4,21,23),(10.1,3.6,.7),26),camera('02-plan',(10.2,4.1,30),(10.2,4.1,0),23),camera('03-entrance-service',(.75,4.3,1.65),(8.5,2.7,1.25),lens=20),camera('04-beverage',(3.2,3.1,1.7),(1.6,.4,1.25),lens=24),camera('05-dining',(15,4.7,1.65),(.5,5,1.4),lens=22),camera('06-back-room',(18.9,1.65,1.65),(8.4,1.2,1.4),lens=22),camera('07-restrooms',(15.6,5.4,1.65),(18.7,4.35,1.25),lens=22),camera('08-lighting-electrical',(5.8,2.1,1.65),(5.8,0,1.15),lens=24),camera('09-divider-closeup',(7.3,2.0,1.4),(8.7,2.8,.7),lens=25),camera('10-counter-wall',(4.9,2.0,1.6),(7.5,.47,1.2),lens=24),camera('11-divider-devices',(7.7,2.0,.6),(8.75,2.8,.30),lens=22)]
S.camera=cams[0]
# Save full native scene before render-only cutaways. Ceiling collection is native editable.
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'scene.blend'),compress=True)
# Web cutaway intentionally omits ceiling panels/grid and selected upper exterior wall.
for o in roofs+ceiling+cutwalls+cutdevices:o.hide_render=True
for o in cutlow:o.hide_render=False;o.hide_viewport=False
bpy.ops.object.select_all(action='DESELECT')
for o in S.objects:
 if o.type in {'MESH','EMPTY'} and not o.hide_render:o.select_set(True)
bpy.ops.export_scene.gltf(filepath=str(OUT/'model.glb'),export_format='GLB',use_selection=True,export_extras=True,export_cameras=False,export_lights=False,export_animations=False,export_materials='EXPORT')
# Native complete scene is never overwritten by render visibility changes.
for cam in cams:
 for o in cutdevices:o.hide_render=cam.name in ['01-cutaway','02-plan']
 interior=cam.name not in ['01-cutaway','02-plan']
 for o in groups['ServiceLine'].children:o.hide_render=cam.name=='11-divider-devices'
 for o in cutlow:o.hide_render=interior
 for o in cutwalls:o.hide_render=not interior
 for o in ceiling:o.hide_render=not interior
 for o in roofs:o.hide_render=not interior
 S.camera=cam;S.render.filepath=str(OUT/(cam.name+'.png'));bpy.ops.render.render(write_still=True)
preview=bpy.data.images.load(str(OUT/'01-cutaway.png'));preview.scale(640,405);preview.file_format='JPEG';preview.filepath_raw=str(OUT/'preview.jpg');preview.save();bpy.data.images.remove(preview)
manifest={'status':'success','blender':bpy.app.version_string,'units':'meters','nativeObjects':len(S.objects),'editableGroups':len(groups),'scale':calibration,'renders':[c.name+'.png' for c in cams],'limits':['2013 proposed coordination set is not a current field survey.','Explicit schedule dimensions are preserved; raster traced locations have about 50mm graphical tolerance.','Photo-based equipment envelopes, finishes, storefront subdivisions, art and hardware are visual approximations, not installation dimensions.','Scheduled lighting/outlets and furniture counts are not a verified current inventory.','PDF-aligned correction:23 duplexes,6 alarm strobes,2 panels,1 thermostat, all wall-attached; 24 plan chairs. Native scene contains full walls and ceiling; GLB and plan/cutaway previews omit ceiling and selected upper exterior walls.','No hidden services, people, photographic textures or unsupported installed hood are represented.']}
manifest['files']={p.name:{'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in OUT.iterdir() if p.is_file()}
(OUT/'manifest.json').write_text(json.dumps(manifest,indent=2))
print('SUBWAY_BUILD_SUCCESS',json.dumps({'objects':len(S.objects),'groups':len(groups),'blender':bpy.app.version_string}))
