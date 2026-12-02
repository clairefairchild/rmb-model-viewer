import bpy
from mathutils import Vector
scene=bpy.context.scene
camdata=bpy.data.cameras.new('Mapping');cam=bpy.data.objects.new('Mapping',camdata);scene.collection.objects.link(cam);cam.location=(3.3,10.45,3.5);target=Vector((5.1,9.1,3.25));cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();camdata.lens=27;scene.camera=cam
scene.render.resolution_x=1200;scene.render.resolution_y=750;scene.render.resolution_percentage=100
bpy.context.view_layer.update();frame=cam.data.view_frame(scene=scene);print('FRAME',frame)
for u,v in [(0.1,.5),(.38,.5),(.6,.5),(.8,.5)]:
 local=Vector(((u-.5)*36/27,(v-.5)*(36/27)*750/1200,-1));direction=cam.matrix_world.to_quaternion()@local;hit,loc,normal,index,obj,mat=scene.ray_cast(bpy.context.evaluated_depsgraph_get(),cam.location,direction)
 print('RAY',u,v,obj.name if hit else None,loc[:],normal[:])
