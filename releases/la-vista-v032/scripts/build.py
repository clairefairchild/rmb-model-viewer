import bpy,math,json,hashlib
from pathlib import Path
from mathutils import Vector,Matrix
P=Path(__file__).resolve().parents[1];scene=bpy.context.scene

def fingerprint(o):
 h=hashlib.sha256();h.update(str(tuple(v for r in o.matrix_world for v in r)).encode());h.update(o.type.encode())
 if o.type=='MESH':
  for v in o.data.vertices:h.update(str(tuple(v.co)).encode())
  for p in o.data.polygons:h.update(str((tuple(p.vertices),p.material_index,p.use_smooth)).encode())
  for uv in o.data.uv_layers:
   h.update(uv.name.encode())
   for x in uv.data:h.update(str(tuple(x.uv)).encode())
  h.update(str([m.name if m else None for m in o.data.materials]).encode())
 return h.hexdigest()
before={o.name:fingerprint(o) for o in scene.objects};(P/'native-baseline.json').write_text(json.dumps(before,indent=2))
assert len(before)==2946;assert len([n for n in before if n.startswith('TOTB_R')])==19
assert scene.unit_settings.scale_length==1
collection=bpy.data.collections.new('V032 | two 24x36 gallery-wrapped canvas prints');scene.collection.children.link(collection)
normal=bpy.data.images.load(str(P/'textures/canvas-weave-normal.png'));normal.colorspace_settings.name='Non-Color';normal.pack()

def material(name,art=None):
 m=bpy.data.materials.new(name);m.use_nodes=True;bs=m.node_tree.nodes.get('Principled BSDF');bs.inputs['Roughness'].default_value=.82;bs.inputs['Specular IOR Level'].default_value=.25
 if art:
  img=bpy.data.images.load(str(P/'textures'/f'{art}.jpg'));img.pack();tex=m.node_tree.nodes.new('ShaderNodeTexImage');tex.image=img;m.node_tree.links.new(tex.outputs['Color'],bs.inputs['Base Color'])
 else:bs.inputs['Base Color'].default_value=(.63,.57,.46,1)
 uv=m.node_tree.nodes.new('ShaderNodeUVMap');uv.uv_map='CanvasWeave';nt=m.node_tree.nodes.new('ShaderNodeTexImage');nt.image=normal;nt.extension='REPEAT';m.node_tree.links.new(uv.outputs['UV'],nt.inputs['Vector']);nm=m.node_tree.nodes.new('ShaderNodeNormalMap');nm.uv_map='CanvasWeave';nm.inputs['Strength'].default_value=.22;m.node_tree.links.new(nt.outputs['Color'],nm.inputs['Color']);m.node_tree.links.new(nm.outputs['Normal'],bs.inputs['Normal']);return m
back=material('V032 | unprinted cotton canvas rear')
W=.0254*24;H=.0254*36;D=.0254*1.5;gap=.0254*.25
# Geometric face mapping verified with the original scene and native camera raycasts.
placements=[{'art':'cheesecake','wall':'EastMainWall-segment-001','face':'west face (-X), recessed center wall between north return and beverage partition in supplied screenshot','surface':(6.008624076843262,(9.388855934143066+10.785855293273926)/2,3.5),'right':(0,-1,0),'normal':(-1,0,0)}, {'art':'cheese-pull','wall':'Soffit_PlainWhite_30in_AboveDrinkStation','face':'west face (-X), wall to screenshot right above beverage station','surface':(5.246623992919922,(7.44219970703125+9.261855125427246)/2,3.5),'right':(0,-1,0),'normal':(-1,0,0)}]
added=[];report=[]
for a in placements:
 w=W/2;h=H/2;d=D/2
 verts=[(-w,-h,-d),(w,-h,-d),(w,h,-d),(-w,h,-d),(-w,-h,d),(w,-h,d),(w,h,d),(-w,h,d)]
 faces=[(4,5,6,7),(0,4,7,3),(5,1,2,6),(3,7,6,2),(0,1,5,4),(3,2,1,0)]
 # Mirror image edge strips onto sides, preserving full artwork on portrait face.
 u=D/W;v=D/H
 uvfaces=[[(0,0),(1,0),(1,1),(0,1)],[(u,0),(0,0),(0,1),(u,1)],[(1,0),(1-u,0),(1-u,1),(1,1)],[(0,1-v),(0,1),(1,1),(1,1-v)],[(0,v),(1,v),(1,0),(0,0)],[(0,1),(1,1),(1,0),(0,0)]]
 me=bpy.data.meshes.new('V032 '+a['art']+' stretched canvas shell');me.from_pydata(verts,[],faces);me.update();ob=bpy.data.objects.new('Canvas_'+a['art']+'_24x36x1.5in',me);collection.objects.link(ob)
 artmat=material('V032 | '+a['art']+' | printed matte woven gallery wrap',a['art']);me.materials.append(artmat);me.materials.append(back);me.polygons[-1].material_index=1
 artuv=me.uv_layers.new(name='Artwork');weave=me.uv_layers.new(name='CanvasWeave')
 for poly,uvs in zip(me.polygons,uvfaces):
  for li,uv in zip(poly.loop_indices,uvs):artuv.data[li].uv=uv;weave.data[li].uv=(uv[0]*24,uv[1]*36)
 me.uv_layers.active_index=0
 normalv=Vector(a['normal']);up=Vector((0,0,1));right=Vector(a['right']);rot=Matrix((right,up,normalv)).transposed().to_4x4();ob.matrix_world=rot;ob.location=Vector(a['surface'])+normalv*(gap+D/2)
 bevel=ob.modifiers.new('Soft tensioned fabric corners 0.8mm','BEVEL');bevel.width=.0008;bevel.segments=3;bevel.affect='EDGES'
 bpy.context.view_layer.objects.active=ob;ob.select_set(True);bpy.ops.object.modifier_apply(modifier=bevel.name);ob.select_set(False)
 ob['width_inches']=24;ob['height_inches']=36;ob['depth_inches']=1.5;ob['wall_gap_inches']=.25;ob['art_assignment']=a['art'];ob['mount_wall']=a['wall'];ob['construction']='Closed beveled gallery-wrap volume with front image, mirrored printed edge returns, cotton backing, matte woven normal detail and 1/4-inch stand-off.'
 added.append(ob);bpy.context.view_layer.update()
 localdims=[max(v.co[i] for v in ob.data.vertices)-min(v.co[i] for v in ob.data.vertices) for i in range(3)];assert all(abs(x-y)<1e-6 for x,y in zip(localdims,[W,H,D])),localdims
 surf=Vector(a['surface']);assert bpy.data.objects.get(a['wall'])
 # Surface position comes from existing geometry, with an outward mounting gap.
 hit,loc,n,index,obj,matrix=scene.ray_cast(bpy.context.evaluated_depsgraph_get(),surf+normalv*.003,-normalv,distance=.01);assert hit and obj.name==a['wall'],(hit,obj.name if obj else None,a)
 report.append({**a,'object':ob.name,'dimensionsMeters':localdims,'dimensionsInches':[x/.0254 for x in localdims],'wallGapMeters':gap,'vertices':len(ob.data.vertices),'polygons':len(ob.data.polygons),'closedVolume':True,'softCornerRadiusMeters':.0008,'verifiedWallHit':obj.name})
for name,fp in before.items():assert fingerprint(bpy.data.objects[name])==fp,name
bpy.ops.object.select_all(action='DESELECT')
for ob in added:ob.select_set(True)
bpy.ops.export_scene.gltf(filepath=str(P/'canvases.glb'),export_format='GLB',use_selection=True,export_cameras=False,export_lights=False,export_animations=False,export_extras=True,export_yup=True,export_apply=True)
bpy.ops.wm.save_as_mainfile(filepath=str(P/'scene.blend'),compress=True)
result={'status':'passed','preservedOriginalObjects':len(before),'preservedWallLetterMeshes':19,'addedObjects':len(added),'sourceScale':'Existing native meter geometry, unit scale 1; canvas dimensions explicitly requested','placements':report,'placementAssumption':'Canvas centers aligned at existing lettering top elevation 3.5m; no architectural dimensions inferred','artProvenance':json.loads((P/'art-provenance.json').read_text())};(P/'build-report.json').write_text(json.dumps(result,indent=2))
# Temporary verification cameras only, not saved in deliverable or exported.
camdata=bpy.data.cameras.new('V032 verification');cam=bpy.data.objects.new('V032 verification',camdata);scene.collection.objects.link(cam);scene.camera=cam
scene.render.engine='CYCLES';scene.cycles.samples=16;scene.cycles.use_denoising=True;scene.render.resolution_x=1440;scene.render.resolution_y=1000;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG'
for name,pos,target,lens in [('native-comparable',(1.7,10.74,3.5),(6.0,9.5,3.25),27),('native-both',(2.8,10.3,3.7),(5.8,9.45,3.4),27),('native-cheesecake-oblique',(4.4,10.6,3.65),(6.0086,10.0874,3.5),48),('native-cheese-pull-oblique',(3.5,8.9,3.65),(5.2466,8.35,3.5),48)]:
 cam.location=pos;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler();camdata.lens=lens;scene.render.filepath=str(P/(name+'.png'));bpy.ops.render.render(write_still=True)
print('CANVASES_BUILD_OK',json.dumps(result))
