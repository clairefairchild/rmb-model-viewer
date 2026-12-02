import bpy,json
from mathutils import Vector
from pathlib import Path
P=Path(__file__).resolve().parents[1]
a=[]
for o in bpy.context.scene.objects:
 if o.type!='MESH':continue
 vs=[o.matrix_world@Vector(c) for c in o.bound_box];lo=[min(v[i] for v in vs) for i in range(3)];hi=[max(v[i] for v in vs) for i in range(3)]
 if hi[2]>2.7 and hi[0]>3.2 and lo[0]<6.2 and hi[1]>7 and lo[1]<11:a.append({'name':o.name,'min':lo,'max':hi,'materials':[m.name for m in o.data.materials]})
(P/'wall-inspection.json').write_text(json.dumps(a,indent=2));print(json.dumps(a));print('UNITS',bpy.context.scene.unit_settings.system,bpy.context.scene.unit_settings.scale_length)

scene=bpy.context.scene
camdata=bpy.data.cameras.new('Mapping');cam=bpy.data.objects.new('Mapping',camdata);scene.collection.objects.link(cam)
cam.location=(1.7,10.74,3.5);target=Vector((6.0,9.5,3.25));cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();camdata.lens=27;scene.camera=cam
scene.render.engine='CYCLES';scene.cycles.samples=8;scene.cycles.use_denoising=True;scene.render.resolution_x=1200;scene.render.resolution_y=750;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG';scene.render.filepath=str(P/'mapping-source-angle.png');bpy.ops.render.render(write_still=True)
