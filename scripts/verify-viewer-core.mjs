import assert from 'node:assert/strict';
import {
  METERS_TO_INCHES,metersToInches,formatInches,closestPointOnSegment2D,chooseSnapCandidate,
  initialMeasurementState,measurementMarkerState,normalizeSnapKind,reduceMeasurement,screenMarkerWorldSize,snapMarkerAppearance,initialShooterState,reduceShooter,
  normalizeWheelDelta,calculateWheelZoom,MAX_WHEEL_DELTA_PIXELS,modelLoadPercent,
} from '../src/viewer-core.js';

assert.equal(METERS_TO_INCHES,39.37007874015748);
assert.equal(metersToInches(1),39.37007874015748);
assert.equal(formatInches(.3048),'12.0 in');
assert.throws(()=>metersToInches(Number.NaN),/finite/);

const closest=closestPointOnSegment2D({x:5,y:4},{x:0,y:0},{x:10,y:0});
assert.deepEqual(closest,{x:5,y:0,t:.5,distance:4});
const vertex={screen:{x:6,y:3},point:[1,2,3]};
const edge={a:{screen:{x:0,y:0}},b:{screen:{x:20,y:0}}};
assert.equal(chooseSnapCandidate({x:5,y:2},[vertex],[edge]).kind,'vertex','hard vertex wins inside tolerance');
const edgeSnap=chooseSnapCandidate({x:10,y:6},[],[edge]);
assert.equal(edgeSnap.kind,'edge');assert.equal(edgeSnap.t,.5);
assert.equal(chooseSnapCandidate({x:10,y:20},[],[edge]),null,'surface fallback is used outside snap tolerance');
assert.equal(normalizeSnapKind('vertex'),'vertex');assert.equal(normalizeSnapKind('edge'),'edge');assert.equal(normalizeSnapKind('surface'),'surface');assert.equal(normalizeSnapKind('unknown'),'surface');
assert.deepEqual(['vertex','edge','surface'].map(kind=>snapMarkerAppearance(kind).kind),['vertex','edge','surface'],'corner, edge, and surface markers have deterministic appearances');
assert(snapMarkerAppearance('vertex').hoverPixels>snapMarkerAppearance('vertex').endpointPixels,'hover marker is prominent while endpoints remain compact');
for(const depth of [1,8,100]){const pixels=28,viewportHeight=900,fovDegrees=45,worldSize=screenMarkerWorldSize({depth,fovDegrees,viewportHeight,pixels}),projectedPixels=worldSize/(2*depth*Math.tan(fovDegrees*Math.PI/360))*viewportHeight;assert(Math.abs(projectedPixels-pixels)<1e-10,'perspective marker remains constant in screen pixels across zoom/depth');}
assert.equal(screenMarkerWorldSize({depth:1,fovDegrees:45,viewportHeight:0,pixels:28}),null);

let measure=initialMeasurementState();
measure=reduceMeasurement(measure,{type:'ENTER'});assert.equal(measure.active,true);
let markers=measurementMarkerState(measure,'vertex');assert.deepEqual(markers.hover,{role:'hover',kind:'vertex'});assert.equal(markers.draft,null);assert.deepEqual(markers.saved,[],'pre-click hover has exactly one transient marker');
measure=reduceMeasurement(measure,{type:'PLACE',point:[0,0,0],kind:'vertex',id:'m1'});assert.deepEqual(measure.draft,[0,0,0]);assert.equal(measure.draftKind,'vertex');
markers=measurementMarkerState(measure,'edge');assert.deepEqual(markers.draft,{role:'endpoint-a',kind:'vertex'});assert.deepEqual(markers.hover,{role:'hover',kind:'edge'},'locked A remains while B follows the current candidate');
measure=reduceMeasurement(measure,{type:'PLACE',point:[1,0,0],kind:'edge',id:'m1'});assert.equal(measure.measurements.length,1);assert.equal(measure.selectedId,'m1');assert.equal(measure.draft,null);
markers=measurementMarkerState(measure,'surface');assert.equal(markers.saved.length,2);assert.deepEqual(markers.saved.map(marker=>marker.kind),['vertex','edge'],'completed measurements retain both endpoint snap states');
measure=reduceMeasurement(measure,{type:'EXIT'});markers=measurementMarkerState(measure,'edge');assert.equal(markers.hover,null);assert.equal(markers.draft,null);assert.equal(markers.saved.length,2,'mode exit keeps completed endpoint markers for the session');
measure=reduceMeasurement(measure,{type:'ENTER'});measure=reduceMeasurement(measure,{type:'SELECT',id:'m1'});measure=reduceMeasurement(measure,{type:'DELETE_SELECTED'});assert.equal(measure.measurements.length,0);assert.equal(measure.selectedId,null);assert.deepEqual(measurementMarkerState(measure,'surface').saved,[],'Delete removes both endpoint markers with the measurement');
measure=reduceMeasurement(measure,{type:'PLACE',point:[0,0,0],id:'m2'});measure=reduceMeasurement(measure,{type:'CANCEL'});assert.equal(measure.draft,null);
measure=reduceMeasurement(measure,{type:'EXIT'});assert.equal(measure.active,false);
measure=reduceMeasurement(measure,{type:'RESET'});assert.deepEqual(measure,initialMeasurementState(),'reload/reset semantics clear every in-memory measurement');

let shooter=initialShooterState();
shooter=reduceShooter(shooter,{type:'FIRE'});assert.equal(shooter.projectiles,0,'cannot fire outside Cheesy Experience');
shooter=reduceShooter(shooter,{type:'TOGGLE'});assert.equal(shooter.enabled,true);
shooter=reduceShooter(shooter,{type:'AIM',value:true});assert.equal(shooter.aiming,true);
for(let i=0;i<30;i++)shooter=reduceShooter(shooter,{type:'FIRE'});assert.equal(shooter.projectiles,24,'projectile lifecycle is capped');
for(let i=0;i<50;i++)shooter=reduceShooter(shooter,{type:'IMPACT'});assert.equal(shooter.projectiles,0);assert.equal(shooter.splats,40,'splat lifecycle is capped');
shooter=reduceShooter(shooter,{type:'CLEAR'});assert.deepEqual(shooter,initialShooterState(),'exit cleanup resets shooter, ADS, and effect counters');

assert.equal(modelLoadPercent(0,100),0);
assert.equal(modelLoadPercent(50,100),50);
assert.equal(modelLoadPercent(100,100),99,'network completion waits for a usable model');
assert.equal(modelLoadPercent(267,100),99,'misreported 267% is capped');
assert.equal(modelLoadPercent(272,100),99,'misreported 272% is capped');
assert.equal(modelLoadPercent(-1,100),0);
assert.equal(modelLoadPercent(1,0),null,'unknown total stays indeterminate');
assert.equal(modelLoadPercent(NaN,100),null);
assert.equal(modelLoadPercent(0,0,true),100,'only successful model setup reaches 100%');
assert.equal(MAX_WHEEL_DELTA_PIXELS,240);
assert.equal(normalizeWheelDelta(120,0,800),120);
assert.equal(normalizeWheelDelta(120,1,800),240,'line deltas are converted then capped');
assert.equal(normalizeWheelDelta(-2,2,800),-240,'page deltas preserve direction and are capped');
assert.equal(normalizeWheelDelta(Number.NaN,0,800),null);
const zoomBase={position:[4,8,14],target:[4,1,-7],bounds:{min:[0,0,-18],max:[8,4,0]},minDistance:1,maxDistance:80,pagePixels:806};
let camera={position:[...zoomBase.position],target:[...zoomBase.target]};
for(const corner of ['top-left','top-right','bottom-left','bottom-right']) {
  camera={position:[...zoomBase.position],target:[...zoomBase.target]};
  for(let i=0;i<100;i++) {
    const mode=i%3,deltaY=i%2?-1000:1000;
    const next=calculateWheelZoom({...zoomBase,...camera,hasModelHit:false,deltaY,deltaMode:mode});
    assert(next,`${corner} wheel event ${i} stays valid`);camera={position:next.position,target:next.target};
    assert.deepEqual(camera.target,zoomBase.target,`${corner} empty-canvas zoom keeps target fixed`);
    const distance=Math.hypot(...camera.position.map((value,index)=>value-camera.target[index]));assert(distance>=zoomBase.minDistance-1e-8&&distance<=zoomBase.maxDistance+1e-8);
    assert([...camera.position,...camera.target].every(Number.isFinite));
  }
}
const hit=[7,2,-12],toward=calculateWheelZoom({...zoomBase,focus:hit,hasModelHit:true,deltaY:-120,deltaMode:0});
assert(toward.factor<1);assert(Math.hypot(...toward.target.map((value,index)=>value-hit[index]))<Math.hypot(...zoomBase.target.map((value,index)=>value-hit[index])),'model-hit target moves toward cursor focus');
assert(Math.hypot(...toward.position.map((value,index)=>value-toward.target[index]))>=zoomBase.minDistance);
let saturated=calculateWheelZoom({...zoomBase,hasModelHit:false,deltaY:-1e9,deltaMode:2,minDistance:25,maxDistance:25});assert(Math.abs(saturated.distanceAfter-25)<1e-8,'minimum/maximum saturation is exact');
const boundedZoom=calculateWheelZoom({...zoomBase,target:[4,1,-7],focus:[8,4,0],hasModelHit:true,deltaY:1e9,deltaMode:2,envelopeExpansion:0});assert(boundedZoom.targetWasClamped);assert(boundedZoom.target.every((value,index)=>value>=zoomBase.bounds.min[index]&&value<=zoomBase.bounds.max[index]),'target is clamped to the allowed scene envelope');assert(Math.abs(Math.hypot(...boundedZoom.position.map((value,index)=>value-boundedZoom.target[index]))-boundedZoom.distanceAfter)<1e-8,'envelope correction preserves camera-target offset');
for(const invalid of [{position:[NaN,0,0]},{target:[0,0,Infinity]},{focus:[0,NaN,0],hasModelHit:true},{minDistance:0},{maxDistance:0},{deltaY:NaN}])assert.equal(calculateWheelZoom({...zoomBase,hasModelHit:false,deltaY:1,...invalid}),null,'invalid math is rejected without a candidate state');

console.log(JSON.stringify({passed:true,checks:['exact meter-to-inch conversion','vertex/edge/surface snap precedence and marker appearance','hover marker and locked A/live B lifecycle','completed endpoint marker persistence and selection/Delete cleanup','measurement cancel and reload reset','shooter state, caps, and cleanup lifecycle','wheel delta mode normalization and event cap','four-corner 100-event empty-canvas stability','model-hit cursor focus','distance saturation and target envelope','invalid wheel math leaves state untouched','download progress is bounded and 100% requires model completion']},null,2));

const {comparisonShortcut}=await import('../src/viewer-core.js');
const keyEvent={key:'e',target:{tagName:'CANVAS'}};
assert.equal(comparisonShortcut(keyEvent,true),true);
assert.equal(comparisonShortcut({...keyEvent,key:'E'},true),true);
assert.equal(comparisonShortcut(keyEvent,false),false);
for(const field of ['repeat','isComposing','ctrlKey','metaKey','altKey'])assert.equal(comparisonShortcut({...keyEvent,[field]:true},true),false);
for(const tagName of ['INPUT','TEXTAREA','SELECT'])assert.equal(comparisonShortcut({...keyEvent,target:{tagName}},true),false);
assert.equal(comparisonShortcut({...keyEvent,target:{isContentEditable:true}},true),false);
for(const key of ['w','r','m','h'])assert.equal(comparisonShortcut({...keyEvent,key},true),false);
console.log('Comparison shortcut guards passed');
