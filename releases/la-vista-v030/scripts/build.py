import bpy,json,math,hashlib
from pathlib import Path
from mathutils import Vector
P=Path(__file__).resolve().parents[1]
scene=bpy.context.scene
before={o.name:(o.matrix_world.copy(),o.data) for o in scene.objects}
wall=bpy.data.objects['KitchenRestroomSouth-segment-005']
vs=[wall.matrix_world@Vector(c) for c in wall.bound_box];wall_y=min(v.y for v in vs)
assert abs(wall_y-10.7858553)<.00001
# Existing clear central wall lies between the counter soffit edge and beverage partition.
left=3.2898080348968506;right=4.789423942565918;cx=(left+right)/2
height=.0254*8.38;depth=.0254*.75;gap=.0254*3;top=3.50
contours=json.loads((P/'letter-contours.json').read_text());scale=height/62
mat=bpy.data.materials.new('TOTB | painted MDF | Roni yellow satin');mat.use_nodes=True
bs=mat.node_tree.nodes.get('Principled BSDF')
def linear(x):return x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4
color=tuple(linear(v/255) for v in (253,180,49))+(1,)
mat.diffuse_color=color;bs.inputs['Base Color'].default_value=color;bs.inputs['Roughness'].default_value=.4
collection=bpy.data.collections.new('THINK OUTSIDE THE BOX | flush mounted painted MDF');scene.collection.children.link(collection)
added=[];rows=[]
for row,(start,end,label) in enumerate([(0,5,'THINK'),(5,12,'OUTSIDE'),(12,18,'THE BOX')]):
 gs=contours[start:end];x0=min(g['bounds'][0] for g in gs);x1=max(g['bounds'][2] for g in gs);width=(x1-x0)*scale
 # Preserve supplied artwork kerning and THE BOX spacing; all three lines are centered.
 assert width<right-left-.2,(label,width)
 rowtop=top-row*(height+gap)
 for k,g in enumerate(gs):
  cu=bpy.data.curves.new('TOTB contour '+g['char'],'CURVE');cu.dimensions='2D';cu.resolution_u=1;cu.fill_mode='BOTH';cu.extrude=depth/2;cu.bevel_depth=0
  for loop in g['loops']:
   sp=cu.splines.new('POLY');sp.points.add(len(loop)-1)
   for pt,(x,y) in zip(sp.points,loop):pt.co=((x-(x0+x1)/2)*scale,(571-y)*scale,0,1)
   sp.use_cyclic_u=True
  o=bpy.data.objects.new(f'TOTB_R{row+1}_{k+1:02d}_{g["char"]}',cu);collection.objects.link(o);o.location=(cx,wall_y-depth/2-.0005,rowtop-height);o.rotation_euler=(math.pi/2,0,0);cu.materials.append(mat)
  bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o;bpy.ops.object.convert(target='MESH');o=bpy.context.object
  o['material_spec']='Painted MDF, Roni yellow satin, 3/4 inch straight edge';o['reference']='https://www.woodlandmanufacturing.com/ronis-totb.html';added.append(o)
 rows.append({'text':label,'widthMeters':width,'topMeters':rowtop})
bpy.context.view_layer.update()
for name,(matrix,data) in before.items():
 assert bpy.data.objects[name].matrix_world==matrix and bpy.data.objects[name].data==data,name
for o in added:
 v=[o.matrix_world@Vector(c) for c in o.bound_box];assert max(p.y for p in v)<wall_y and abs(max(p.y for p in v)-(wall_y-.0005))<1e-5
# Export only the new geometry; merge with original GLB without re-encoding architecture or textures.
bpy.ops.object.select_all(action='DESELECT')
for o in added:o.select_set(True)
bpy.ops.export_scene.gltf(filepath=str(P/'letters.glb'),export_format='GLB',use_selection=True,export_cameras=False,export_lights=False,export_animations=False,export_extras=False,export_yup=True,export_apply=True)
bpy.ops.wm.save_as_mainfile(filepath=str(P/'scene.blend'),compress=True)
report={'status':'passed','originalObjectsUnchanged':len(before),'addedLetterMeshes':len(added),'rows':rows,'wall':wall.name,'wallFaceYMeters':wall_y,'centerXMeters':cx,'heightMeters':height,'depthMeters':depth,'mountGapMeters':.0005,'referenceMaterial':'MDF, painted Roni yellow, satin, straight edge, flush stud mount','placement':'Existing model coordinates, no screenshot-derived building dimensions','artwork':'Manufacturer raster silhouette traced, terminal period omitted per requested wording'}
(P/'build-report.json').write_text(json.dumps(report,indent=2))
# Render eye-level architecture verification, without persisting inspection cameras into scene source.
camdata=bpy.data.cameras.new('Letter verification camera');cam=bpy.data.objects.new('Letter verification camera',camdata);scene.collection.objects.link(cam);cam.location=(4.05,5.2,2.75);target=Vector((4.04,10.785,3.0));cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();camdata.lens=46;scene.camera=cam
scene.render.engine='CYCLES';scene.cycles.samples=16;scene.cycles.use_denoising=True;scene.render.resolution_x=1200;scene.render.resolution_y=1000;scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG';scene.render.filepath=str(P/'wall-verification.png');bpy.ops.render.render(write_still=True)
print('LETTERS_BUILD_OK',json.dumps(report))
