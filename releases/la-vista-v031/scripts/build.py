import bpy,json,math
from pathlib import Path
from mathutils import Vector
P=Path(__file__).resolve().parents[1];scene=bpy.context.scene
before={o.name:(o.matrix_world.copy(),o.data) for o in scene.objects}
x=bpy.data.objects['TOTB_R3_06_X'];assert len([o for o in scene.objects if o.name.startswith('TOTB_R')])==18
scale=.0254*8.38/62;depth=.0254*.75
g=json.loads((P/'letter-contours.json').read_text())[0];assert g['char']=='.'
cu=bpy.data.curves.new('TOTB manufacturer period contour','CURVE');cu.dimensions='2D';cu.resolution_u=1;cu.fill_mode='BOTH';cu.extrude=depth/2
for loop in g['loops']:
 sp=cu.splines.new('POLY');sp.points.add(len(loop)-1)
 for pt,(px,py) in zip(sp.points,loop):pt.co=((px-(667+1002)/2)*scale,(571-py)*scale,0,1)
 sp.use_cyclic_u=True
o=bpy.data.objects.new('TOTB_R3_07_PERIOD',cu);x.users_collection[0].objects.link(o);o.matrix_world=x.matrix_world.copy();cu.materials.append(x.data.materials[0]);bpy.context.view_layer.update()
bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o;bpy.ops.object.convert(target='MESH');o=bpy.context.object
for name,(matrix,data) in before.items():assert bpy.data.objects[name].matrix_world==matrix and bpy.data.objects[name].data==data,name
vs=[o.matrix_world@Vector(c) for c in o.bound_box];bounds=[[min(v[i] for v in vs) for i in range(3)],[max(v[i] for v in vs) for i in range(3)]]
assert abs((bounds[1][1]-bounds[0][1])-depth)<1e-5
bpy.ops.object.select_all(action='DESELECT');o.select_set(True)
bpy.ops.export_scene.gltf(filepath=str(P/'letters.glb'),export_format='GLB',use_selection=True,export_cameras=False,export_lights=False,export_animations=False,export_extras=False,export_yup=True,export_apply=True)
bpy.ops.wm.save_as_mainfile(filepath=str(P/'scene.blend'),compress=True)
report={'status':'passed','preservedOriginalObjects':len(before),'existingLettersUnchanged':18,'addedMeshes':1,'thirdLine':'THE BOX.','periodBoundsMeters':bounds,'material':'Existing identical yellow satin-painted MDF','reference':'Manufacturer artwork visibly ends THINK OUTSIDE THE BOX.','placement':'Reference punctuation coordinates appended to existing third line, no original letters moved'};(P/'build-report.json').write_text(json.dumps(report,indent=2))
camdata=bpy.data.cameras.new('Period verification camera');cam=bpy.data.objects.new('Period verification camera',camdata);scene.collection.objects.link(cam);cam.location=(4.05,5.2,2.75);target=Vector((4.04,10.785,3.0));cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();camdata.lens=46;scene.camera=cam
scene.render.engine='CYCLES';scene.cycles.samples=16;scene.cycles.use_denoising=True;scene.render.resolution_x=1200;scene.render.resolution_y=1000;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG';scene.render.filepath=str(P/'period-verification.png');bpy.ops.render.render(write_still=True)
print('PERIOD_BUILD_OK',json.dumps(report))
