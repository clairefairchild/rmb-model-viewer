import bpy,json,hashlib,math
from pathlib import Path
from mathutils import Vector,Matrix
P=Path(__file__).resolve().parents[1];OLD=P.parent/'la-vista-v032-canvases-20261202';scene=bpy.context.scene
s=(OLD/'scripts/build.py').read_text();ns={'hashlib':hashlib};exec(s[s.index('def fingerprint(o):'):s.index('before={o.name:')],ns);fingerprint=ns['fingerprint']
original=json.loads((OLD/'native-baseline.json').read_text())
for name,fp in original.items():assert fingerprint(bpy.data.objects[name])==fp

def bounds(o):
 vs=[o.matrix_world@Vector(c) for c in o.bound_box];return [[min(v[i] for v in vs) for i in range(3)],[max(v[i] for v in vs) for i in range(3)]]
centerwall=bpy.data.objects['EastMainWall-segment-001'];opposite=bpy.data.objects['BeverageNorthPartition-segment-001'];trim=bpy.data.objects['Customer Roni yellow accent 08'];trimtop=bounds(trim)[1][2]
assert abs(trimtop-.9398)<1e-6
north=bpy.data.objects['KitchenRestroomSouth-segment-006'];doorbounds=bounds(north)
# Existing lintel spans the actual bathroom doorway. The south wall aperture faces this partition.
doorcenter=(doorbounds[0][0]+doorbounds[1][0])/2;doory=doorbounds[0][1];doorheight=doorbounds[0][2]
assert abs(doorcenter-5.4498234)<1e-5 and abs(doory-10.7858553)<1e-5 and abs(doorheight-2.1336)<1e-5
# At door center and normal walking height, ray outward (south) through the real aperture hits the across-hall wall.
hit,loc,n,index,obj,matrix=scene.ray_cast(bpy.context.evaluated_depsgraph_get(),Vector((doorcenter,doory+.02,1.6)),Vector((0,-1,0)),distance=3)
assert hit and obj.name==opposite.name,(obj.name if obj else None,loc[:]);assert n.y>.99
placements=[];canvas_before={}
for art,wall,right,normal in [('cheesecake',centerwall,(0,-1,0),(-1,0,0)),('cheese-pull',opposite,(-1,0,0),(0,1,0))]:
 ob=bpy.data.objects['Canvas_'+art+'_24x36x1.5in'];canvas_before[ob.name]={'matrix':[list(r) for r in ob.matrix_world],'wall':ob['mount_wall']};lo,hi=bounds(wall);height=(hi[2]+trimtop)/2
 if art=='cheesecake':surface=Vector((lo[0],(bounds(opposite)[1][1]+doory)/2,height))
 else:surface=Vector(((lo[0]+hi[0])/2,hi[1],height))
 normalv=Vector(normal);up=Vector((0,0,1));ob.matrix_world=Matrix((Vector(right),up,normalv)).transposed().to_4x4();ob.location=surface+normalv*(.00635+.0381/2);ob['mount_wall']=wall.name;ob['revision']='v033 Mary placement correction';ob['center_height_basis']='Halfway between existing wall top and top edge of its existing yellow strip'
 bpy.context.view_layer.update();h,point,n,idx,hitobj,mat=scene.ray_cast(bpy.context.evaluated_depsgraph_get(),surface+normalv*.003,-normalv,distance=.01);assert h and hitobj.name==wall.name
 dims=[max(v.co[i] for v in ob.data.vertices)-min(v.co[i] for v in ob.data.vertices) for i in range(3)];assert all(abs(x-y)<1e-6 for x,y in zip(dims,[.6096,.9144,.0381]))
 placements.append({'art':art,'object':ob.name,'wall':wall.name,'surface':list(surface),'normal':normal,'centerHeightMeters':height,'centerHeightInches':height/.0254,'wallTopMeters':hi[2],'yellowStripTopMeters':trimtop,'clearGapBelowMeters':height-.9144/2-trimtop,'clearGapAboveMeters':hi[2]-(height+.9144/2),'dimensionsMeters':dims,'dimensionsInches':[24,36,1.5],'wallGapMeters':.00635})
for name,fp in original.items():assert fingerprint(bpy.data.objects[name])==fp,name
bpy.ops.object.select_all(action='DESELECT')
for a in placements:bpy.data.objects[a['object']].select_set(True)
bpy.ops.export_scene.gltf(filepath=str(P/'canvases.glb'),export_format='GLB',use_selection=True,export_cameras=False,export_lights=False,export_animations=False,export_extras=True,export_yup=True,export_apply=True)
bpy.ops.wm.save_as_mainfile(filepath=str(P/'scene.blend'),compress=True)
(P/'native-baseline.json').write_text(json.dumps(original,indent=2));(P/'canvas-before.json').write_text(json.dumps(canvas_before,indent=2))
report={'status':'passed','revision':'v033','request':'Keep cheesecake on correct center wall, move cheese pull across from bathroom; lower both to midpoint between wall top and yellow strip.','preservedOriginalObjects':len(original),'preservedWallLetterMeshes':19,'totalObjects':len(scene.objects),'newObjects':0,'movedCanvases':2,'placements':placements,'bathroomDoor':{'lintel':north.name,'centerX':doorcenter,'southFaceY':doory,'clearHeightMeters':doorheight,'outwardDirection':[0,-1,0],'opposingWallRayHit':obj.name,'opposingWallHitPosition':list(loc),'distanceMeters':doory-loc.y},'sourceScale':'Existing meter coordinates; no new architectural measurements inferred','construction':'Unchanged v032 24x36x1.5-inch closed beveled gallery-wrap volumes, printed returns, cotton backing, matte woven materials and quarter-inch mounting gap'};(P/'build-report.json').write_text(json.dumps(report,indent=2))
camdata=bpy.data.cameras.new('V033 verification');cam=bpy.data.objects.new('V033 verification',camdata);scene.collection.objects.link(cam);scene.camera=cam;scene.render.engine='CYCLES';scene.cycles.samples=12;scene.cycles.use_denoising=True;scene.render.resolution_x=1440;scene.render.resolution_y=1000;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG'
for name,pos,target,lens in [('native-both',(3.7,10.6,3.2),(5.7,9.9,2.9),27),('native-wall-midpoints',(2.9,10.4,3.0),(5.8,9.9,2.7),20),('native-cheese-pull-across-bathroom',(5.45,10.75,3.1),(5.399,9.389,2.9083),27)]:
 cam.location=pos;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler();camdata.lens=lens;scene.render.filepath=str(P/(name+'.png'));bpy.ops.render.render(write_still=True)
print('V033_BUILD_OK',json.dumps(report))
