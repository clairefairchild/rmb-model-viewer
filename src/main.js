import * as THREE from 'three';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
import {DRACOLoader} from 'three/addons/loaders/DRACOLoader.js';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
import {RoomEnvironment} from 'three/addons/environments/RoomEnvironment.js';
import {calculateWheelZoom,chooseSnapCandidate,formatInches,initialMeasurementState,measurementMarkerState,reduceMeasurement,screenMarkerWorldSize,snapMarkerAppearance,initialShooterState,reduceShooter,METERS_TO_INCHES,modelLoadPercent,comparisonShortcut} from './viewer-core.js';
import './style.css';
import {CheeseBlaster} from './cheese-blaster.js';

const $=id=>document.getElementById(id);
const script=document.querySelector('script[type="module"]');
const base=new URL('../',script.src);
$('brand').href=base.href;$('models-nav').href=base.href;$('equipment-nav').href=new URL('equipment/',base).href;$('all-projects').href=base.href;
const relative=decodeURIComponent(location.pathname).slice(base.pathname.length).replace(/^\/+|\/+$/g,'');
const route=relative==='index.html'?'':relative.replace(/\/index.html$/,'');
const equipmentPrefix='equipment/';
const equipmentSlug=route.startsWith(equipmentPrefix)?route.slice(equipmentPrefix.length):'';
const pageType=route==='equipment'?'equipment-library':equipmentSlug?'equipment-detail':route?'project':'project-library';
const slug=pageType==='project'?route:'';

let renderer,scene,camera,controls,model,bounds,center,radius,last=0,currentEquipment=null;
let comparison=null;
const ceilingNodes=[];
let ceilingVisible=false;
let walk=false,pointerLocked=false,pointerLockPending=false,yaw=0,pitch=0,walkFloorY=1.65,walkRestore=null,walkOverlayTimer=0;
let navMode='orbit',navDrag=null,measureTap=null,hoverRequest=0,hoverEvent=null,hoverCandidate=null,measurementState=initialMeasurementState(),measurementId=0;
let candidateMarker,draftStartMarker,draftLine,measurementGroup,snapMarkerMaterials;
const measurementVisuals=new Map(),featureCache=new WeakMap(),pressed=new Set(),projectiles=[],splats=[];
let shooterState=initialShooterState(),normalFov=45,blaster;
const raycaster=new THREE.Raycaster(),pointerNdc=new THREE.Vector2();
const markerCameraPoint=new THREE.Vector3();
const state={ready:false,mode:'orbit',frames:0,pageType,meshes:0};

function showModelProgress(percent){$('progress').value=percent;$('load-message').textContent=`Opening 3D model… ${percent}%`;}
function fail(message){$('loading').hidden=true;$('error-message').textContent=message;$('error').hidden=false;}
$('retry').onclick=()=>location.reload();

try{
 if(pageType.startsWith('equipment')){
  $('models-nav').classList.remove('active');$('models-nav').removeAttribute('aria-current');$('equipment-nav').classList.add('active');$('equipment-nav').setAttribute('aria-current','page');
  const response=await fetch(new URL('equipment.json',base),{cache:'no-cache'});
  if(!response.ok)throw new Error('Equipment catalog is temporarily unavailable. Please try again.');
  const manifest=await response.json();
  if(pageType==='equipment-library'){
   $('equipment-library').hidden=false;$('library-footer').hidden=false;$('footer-context').textContent='RMB Suite · Equipment Review';document.title='Equipment | Roni’s Mac Bar';
   for(const item of manifest.equipment){
    const card=document.createElement('a');card.className='card equipment-card';card.href=new URL(`equipment/${item.slug}/`,base).href;
    if(item.thumbnail){const img=document.createElement('img');img.src=new URL(item.thumbnail,base);img.alt=item.name+' 3D model preview';card.append(img);}
    const body=document.createElement('div');body.className='card-body';
    const status=document.createElement('span');status.className='approval-status';status.textContent=item.approvalStatus;
    const heading=document.createElement('h2');heading.textContent=item.name;
    const product=document.createElement('p');product.className='equipment-model';product.textContent=item.productName;
    const dimensions=document.createElement('p');dimensions.className='equipment-dimensions';dimensions.textContent=item.dimensionLabel||`${item.envelope.width} × ${item.envelope.depth} × ${item.envelope.height} ${item.envelope.unit} · W × D × H`;
    const assembly=document.createElement('p');assembly.className='equipment-scope';assembly.textContent=item.assemblyHeightLabel||'';assembly.hidden=!item.assemblyHeightLabel;
    const metadata=document.createElement('p');metadata.className='equipment-meta';metadata.textContent=`Quantity ${item.quantity} · Source row ${item.sourceRow}`;
    const open=document.createElement('span');open.className='open';open.textContent='Review in 3D ↗';
    body.append(status,heading,product,dimensions,assembly,metadata,open);card.append(body);$('equipment-grid').append(card);
   }
  }else{
   currentEquipment=manifest.equipment.find(item=>item.slug===equipmentSlug);
   if(!currentEquipment)throw new Error('This equipment link is not in the catalog. Choose All equipment to find an available asset.');
   document.body.classList.add('equipment-detail');$('viewer').hidden=false;$('library-footer').hidden=true;$('all-projects').href=new URL('equipment/',base).href;$('all-projects').textContent='All equipment';
   document.querySelector('.project-info').hidden=true;$('equipment-details').hidden=false;$('canvas').setAttribute('aria-label',`Interactive 3D model of ${currentEquipment.name}`);
   for(const element of document.querySelectorAll('.project-control'))element.hidden=true;for(const element of document.querySelectorAll('.equipment-control'))element.hidden=false;
   $('approval-status').textContent=currentEquipment.approvalStatus;$('equipment-title').textContent=currentEquipment.name;$('equipment-model').textContent=currentEquipment.productName;
   $('equipment-dimension-heading').textContent=currentEquipment.dimensionHeading||(currentEquipment.dimensionLabel?'Certified dimensions':'Exact envelope');
   $('equipment-envelope').textContent=currentEquipment.dimensionLabel||`${currentEquipment.envelope.width} × ${currentEquipment.envelope.depth} × ${currentEquipment.envelope.height} ${currentEquipment.envelope.unit} (W × D × H)`;
   $('equipment-assembly-height').textContent=currentEquipment.assemblyHeightLabel||'';$('equipment-assembly-row').hidden=!currentEquipment.assemblyHeightLabel;
   $('equipment-source').textContent=currentEquipment.sourceRow;$('equipment-quantity').textContent=String(currentEquipment.quantity);$('equipment-fidelity').textContent=currentEquipment.fidelityNote;
   const limitationNotes=currentEquipment.limitationNotes||[];$('equipment-limitations').hidden=!limitationNotes.length;$('equipment-limitation-notes').replaceChildren(...limitationNotes.map(note=>{const p=document.createElement('p');p.textContent=note;return p;}));
   $('equipment-note-heading').textContent=currentEquipment.visualizationOnly?'Visualization scope':'Fidelity note';$('disclaimer').textContent=currentEquipment.visualizationOnly?'Certified dimensions apply to the body only · Displayed hardware is visualization-only.':'Review asset · Approval required before operational use.';
   document.title=currentEquipment.name+' | Equipment Review';loadViewer(currentEquipment);
  }
 }else{
  const response=await fetch(new URL('projects.json',base),{cache:'no-cache'});if(!response.ok)throw new Error('Project catalog is temporarily unavailable. Please try again.');const manifest=await response.json();
  if(pageType==='project-library'){
   $('library').hidden=false;for(const project of manifest.projects){const card=document.createElement('a');card.className='card';card.href=new URL(`${project.slug}/`,base).href;if(project.thumbnail){const img=document.createElement('img');img.src=new URL(project.thumbnail,base);img.alt=project.title+' architectural preview';card.append(img);}const body=document.createElement('div');body.className='card-body';const eyebrow=document.createElement('div');eyebrow.className='eyebrow';eyebrow.textContent='INTERACTIVE 3D / '+(project.revision||'DESIGN MODEL');const heading=document.createElement('h2');heading.textContent=project.title;const desc=document.createElement('p');desc.textContent=project.description||'Explore this design from every angle.';const open=document.createElement('span');open.className='open';open.textContent='View model ↗';body.append(eyebrow,heading,desc,open);card.append(body);$('projects').append(card);}
  }else{
   $('viewer').hidden=false;$('library-footer').hidden=true;const project=manifest.projects.find(p=>p.slug===slug);if(!project)throw new Error('This project link is not in the catalog. Choose All projects to find an available space.');$('title').textContent=project.title;$('subtitle').textContent=project.revision||'Interactive design model';
  document.body.classList.add('project-detail');document.querySelector('.project-info').hidden=false;
  $('title').title=[project.title,project.revision].filter(Boolean).join(' · ');$('disclaimer').textContent=project.disclaimer||'Explicit-design first pass · Not construction documents or verified as-built.';document.title=project.title+' | Roni’s Mac Bar';loadViewer(project);
  }
 }
}catch(error){$('viewer').hidden=false;$('library-footer').hidden=true;fail(error.message||'This browser could not start the 3D viewer. Try a recent version of Chrome.');}

// A named group can contain unnamed meshes, including multi-material primitives.
function prepareModel(root){
 let meshes=0;
 function visit(node,inCeiling){
  if(/^ceiling/i.test(node.name)){
   ceilingNodes.push(node);
   node.visible=ceilingVisible;
   inCeiling=true;
  }
  if(node.isMesh){node.castShadow=!inCeiling;node.receiveShadow=true;meshes++;}
  for(const child of node.children)visit(child,inCeiling);
 }
 visit(root,false);
 $('ceiling').hidden=ceilingNodes.length===0;
 return meshes;
}
function setCeiling(visible){
 if(!ceilingNodes.length)return;
 ceilingVisible=visible;
 for(const node of ceilingNodes)node.visible=visible;
 $('ceiling').setAttribute('aria-pressed',String(visible));
}
function toggleCeiling(){setCeiling(!ceilingVisible);}

function loadViewer(record){
 initialize();if(record.comparison?.after?.asset){comparison={active:'before',ready:false,before:null,after:null};$('comparison').hidden=false;$('compare-toggle').disabled=true;}const dracoLoader=new DRACOLoader();dracoLoader.setDecoderPath(new URL('draco/',base).href);const gltfLoader=new GLTFLoader();gltfLoader.setDRACOLoader(dracoLoader);
 gltfLoader.load(new URL(record.asset,base).href,gltf=>{
  model=gltf.scene;scene.add(model);bounds=new THREE.Box3().setFromObject(model);center=bounds.getCenter(new THREE.Vector3());radius=bounds.getSize(new THREE.Vector3()).length()/2;
  if(!Number.isFinite(radius)||radius<=0){fail('The model contains no viewable geometry.');return;}
  const size=bounds.getSize(new THREE.Vector3());const ground=new THREE.Mesh(new THREE.PlaneGeometry(radius*14,radius*14),new THREE.MeshStandardMaterial({color:0xe8e9df,roughness:1}));ground.rotation.x=-Math.PI/2;ground.position.set(center.x,bounds.min.y-.035,center.z);ground.receiveShadow=true;scene.add(ground);
  const sun=scene.getObjectByName('studio-sun');sun.position.copy(center).add(new THREE.Vector3(-radius,radius*2,radius));sun.target.position.copy(center);Object.assign(sun.shadow.camera,{left:-radius*1.4,right:radius*1.4,top:radius*1.4,bottom:-radius*1.4,near:.1,far:radius*6});sun.shadow.camera.updateProjectionMatrix();
  state.meshes=prepareModel(model);controls.minDistance=Math.max(.2,radius*.02);controls.maxDistance=radius*10;camera.near=.025;camera.far=Math.max(1000,radius*40);camera.updateProjectionMatrix();
  state.ready=true;state.bounds={min:bounds.min.toArray(),max:bounds.max.toArray()};state.units=verifyUnitBasis(size,record,gltf.parser?.json?.asset?.extras);home();if(comparison){comparison.before=model;preloadAfter(record.comparison.after,gltfLoader,dracoLoader);}else dracoLoader.dispose();showModelProgress(modelLoadPercent(0,0,true));requestAnimationFrame(()=>requestAnimationFrame(()=>{$('loading').hidden=true;}));
 },event=>{if(state.ready)return;const percent=modelLoadPercent(event.loaded,event.total);if(percent!==null)showModelProgress(percent);},()=>fail('The 3D model could not be downloaded. Check your connection and try again.'));
}
// Variants share their authored coordinate frame and the original model bounds.
// Switching never touches camera, controls, gestures, pointer lock or walk state.
function toggleComparison(){
 if(!comparison?.ready)return;
 comparison.active=comparison.active==='before'?'after':'before';
 comparison.before.visible=comparison.active==='before';comparison.after.visible=comparison.active==='after';
 model=comparison[comparison.active];
 $('compare-toggle').setAttribute('aria-pressed',String(comparison.active==='after'));
 $('compare-toggle').setAttribute('aria-label',`${comparison.active==='after'?'After':'Before'} shown. Show ${comparison.active==='after'?'Before':'After'} (E)`);
 $('compare-before').classList.toggle('selected',comparison.active==='before');$('compare-after').classList.toggle('selected',comparison.active==='after');
}
function preloadAfter(record,loader,decoder){
 loader.load(new URL(record.asset,base).href,gltf=>{
  const candidate=gltf.scene,box=new THREE.Box3().setFromObject(candidate),size=box.getSize(new THREE.Vector3());
  if(!Number.isFinite(size.length())||size.length()<=0){afterUnavailable();decoder.dispose();return;}
  prepareModel(candidate);
  scene.add(candidate);renderer.compile(scene,camera);candidate.visible=false;
  comparison.after=candidate;comparison.ready=true;$('compare-toggle').disabled=false;decoder.dispose();
 },undefined,()=>{afterUnavailable();decoder.dispose();});
}
function afterUnavailable(){
 $('comparison-status').hidden=false;$('comparison-status').textContent='After could not load. Reload to retry. Before is still available.';
}
function verifyUnitBasis(size,record,extras){const result={basis:'meter',inchesPerUnit:METERS_TO_INCHES,evidence:extras?.unit||extras?.units||'Blender/glTF meter pipeline'};if(record.envelope?.unit==='in'){const actual=[size.x,size.y,size.z].sort((a,b)=>a-b).map(value=>value*METERS_TO_INCHES),expected=[record.envelope.width,record.envelope.depth,record.envelope.height].sort((a,b)=>a-b);const matches=actual.filter((value,index)=>Math.abs(value-expected[index])/expected[index]<.08).length;result.evidence=matches>=2?'Catalog envelope agrees with meter conversion':'Pipeline meter basis; catalog scope includes/excludes assembly details';result.envelopeAxesMatched=matches;}return result;}

function initialize(){
 renderer=new THREE.WebGLRenderer({canvas:$('canvas'),antialias:true,alpha:false});renderer.setPixelRatio(Math.min(devicePixelRatio,2));renderer.outputColorSpace=THREE.SRGBColorSpace;renderer.toneMapping=THREE.ACESFilmicToneMapping;renderer.toneMappingExposure=.9;renderer.shadowMap.enabled=true;renderer.shadowMap.type=THREE.PCFSoftShadowMap;
 scene=new THREE.Scene();scene.background=new THREE.Color(0xe8e9df);const pmrem=new THREE.PMREMGenerator(renderer);const room=new RoomEnvironment();scene.environment=pmrem.fromScene(room,.04).texture;scene.environmentIntensity=.35;room.dispose();pmrem.dispose();scene.add(new THREE.HemisphereLight(0xfff9e6,0x7b8976,.65));
 const sun=new THREE.DirectionalLight(0xfff4dc,2.1);sun.name='studio-sun';sun.position.set(-8,18,8);sun.castShadow=true;sun.shadow.mapSize.set(2048,2048);sun.shadow.bias=-.00015;sun.shadow.normalBias=.025;scene.add(sun);scene.add(sun.target);
 camera=new THREE.PerspectiveCamera(45,1,.025,1000);controls=new OrbitControls(camera,$('canvas'));controls.enableDamping=true;controls.dampingFactor=.1;controls.maxPolarAngle=Math.PI/2-.01;controls.screenSpacePanning=true;navigation('orbit');
 blaster=new CheeseBlaster(scene.environment);setupMeasurementGraphics();new ResizeObserver(resize).observe($('viewer'));resize();wireControls();renderer.setAnimationLoop(animate);
 Object.defineProperty(window,'modelViewer',{value:()=>({...state,position:camera.position.toArray(),target:controls.target.toArray(),rotation:camera.rotation.toArray().slice(0,3),quaternion:camera.quaternion.toArray(),zoom:camera.zoom,comparison:comparison?{active:comparison.active,ready:comparison.ready,beforeVisible:comparison.before?.visible,afterVisible:comparison.after?.visible}:null,walkState:{yaw,pitch,walkFloorY,pointerLockPending,pressed:[...pressed],restore:walkRestore?{position:walkRestore.position.toArray(),quaternion:walkRestore.quaternion.toArray(),target:walkRestore.target.toArray(),fov:walkRestore.fov}:null},fov:camera.fov,walk,pointerLocked,zoomLimits:{minDistance:controls.minDistance,maxDistance:controls.maxDistance},measure:{active:measurementState.active,draft:!!measurementState.draft,completed:measurementState.measurements.length,selectedId:measurementState.selectedId,hover:!!hoverCandidate,hoverKind:hoverCandidate?.kind||null,markers:measurementMarkerState(measurementState,hoverCandidate?.kind),visuals:{hoverVisible:!!candidateMarker?.visible,draftVisible:!!draftStartMarker?.visible,savedVisible:[...measurementVisuals.values()].reduce((count,visual)=>count+visual.ends.filter(end=>end.visible).length,0)}},shooter:{...shooterState,blaster:blaster.snapshot(),effects:{projectiles:projectiles.length,splats:splats.length}}}),writable:false});
}
function createSnapMarkerMaterial(kind){
 const appearance=snapMarkerAppearance(kind),canvas=document.createElement('canvas');canvas.width=canvas.height=96;const context=canvas.getContext('2d');context.clearRect(0,0,96,96);
 context.fillStyle='rgba(255,255,255,.98)';context.fillRect(5,5,86,86);context.fillStyle='#111';context.fillRect(10,10,76,76);context.fillStyle=appearance.fill;context.fillRect(18,18,60,60);
 context.fillStyle='#111';if(appearance.glyph==='corner'){context.fillRect(36,36,24,24);context.fillStyle='#fff';context.fillRect(42,42,12,12);}else if(appearance.glyph==='edge'){context.fillRect(26,43,44,10);context.fillStyle='#fff';context.fillRect(32,46,32,4);}else{context.beginPath();context.arc(48,48,7,0,Math.PI*2);context.fill();}
 const texture=new THREE.CanvasTexture(canvas);texture.name=`measure-snap-${kind}`;texture.colorSpace=THREE.SRGBColorSpace;texture.minFilter=THREE.LinearFilter;texture.magFilter=THREE.LinearFilter;texture.generateMipmaps=false;
 const material=new THREE.SpriteMaterial({map:texture,transparent:true,depthTest:false,depthWrite:false,toneMapped:false});material.name=`measure-snap-${kind}-material`;return material;
}
function createSnapMarker(role){const marker=new THREE.Sprite(snapMarkerMaterials.surface);marker.name=`measure-${role}-marker`;marker.renderOrder=1001;marker.frustumCulled=false;marker.visible=false;marker.userData={measureMarker:true,role,kind:'surface'};return marker;}
function setSnapMarker(marker,point,kind){const appearance=snapMarkerAppearance(kind);marker.material=snapMarkerMaterials[appearance.kind];marker.position.copy(point);marker.userData.kind=appearance.kind;marker.visible=true;scaleScreenMarker(marker,marker.userData.role==='hover'?appearance.hoverPixels:appearance.endpointPixels);}
function hideSnapMarker(marker){if(marker)marker.visible=false;}
function setupMeasurementGraphics(){measurementGroup=new THREE.Group();measurementGroup.name='viewer-measurements';scene.add(measurementGroup);snapMarkerMaterials={vertex:createSnapMarkerMaterial('vertex'),edge:createSnapMarkerMaterial('edge'),surface:createSnapMarkerMaterial('surface')};candidateMarker=createSnapMarker('hover');draftStartMarker=createSnapMarker('endpoint');measurementGroup.add(candidateMarker,draftStartMarker);draftLine=new THREE.Line(new THREE.BufferGeometry(),new THREE.LineBasicMaterial({color:0xfdb431,depthTest:false,depthWrite:false,transparent:true,opacity:.95}));draftLine.renderOrder=999;draftLine.visible=false;measurementGroup.add(draftLine);}

// Match each release to its own finger, even if it finishes off the pad.
const padPointers=new Map();
function releasePadPointer(id){
 const btn=padPointers.get(id);if(!btn)return;
 padPointers.delete(id);
 if([...padPointers.values()].includes(btn))return;
 pressed.delete(btn.dataset.move);btn.classList.remove('active');
}
function clearWalkPad(){for(const id of padPointers.keys())releasePadPointer(id);}
function wireWalkPad(){
 const pad=$('walk-pad');
 for(const type of ['selectstart','contextmenu'])pad.addEventListener(type,e=>e.preventDefault());
 for(const btn of pad.querySelectorAll('[data-move]')){
  btn.addEventListener('pointerdown',e=>{
   if(!walk||e.button!==0)return;
   e.preventDefault();btn.setPointerCapture(e.pointerId);
   padPointers.set(e.pointerId,btn);pressed.add(btn.dataset.move);btn.classList.add('active');
  });
  // Some mobile browsers interrupt the pointer stream during a long press.
  btn.addEventListener('touchstart',e=>e.preventDefault(),{passive:false});
  for(const type of ['touchend','touchcancel'])btn.addEventListener(type,e=>{
   if(!e.targetTouches.length)for(const [id,target] of padPointers)if(target===btn)releasePadPointer(id);
  });
 }
 for(const type of ['pointerup','pointercancel','lostpointercapture'])addEventListener(type,e=>releasePadPointer(e.pointerId),true);
 addEventListener('pagehide',clearWalkPad);
}

function wireControls(){
 $('compare-toggle').onclick=toggleComparison;
 $('ceiling').onclick=toggleCeiling;
 $('canvas').addEventListener('webglcontextlost',e=>{e.preventDefault();fail('Graphics were interrupted. Reload to reopen this model.');});$('home').onclick=home;$('front').onclick=front;$('rear').onclick=rear;$('bird').onclick=bird;$('measure').onclick=()=>setMeasure(!measurementState.active);$('walk').onclick=enterWalkthrough;$('orbit-mode').onclick=()=>navigation('orbit');$('pan-mode').onclick=()=>navigation('pan');$('zoom-in').onclick=()=>buttonZoom(.8);$('zoom-out').onclick=()=>buttonZoom(1.25);
 $('fullscreen').onclick=async()=>{try{if(document.fullscreenElement)await document.exitFullscreen();else if($('app').requestFullscreen)await $('app').requestFullscreen();else $('help').textContent='Use your browser’s full-screen option for this device.';}catch{$('help').textContent='Fullscreen is unavailable in this browser.';}};document.addEventListener('fullscreenchange',()=>{$('fullscreen').setAttribute('aria-pressed',String(!!document.fullscreenElement));resize();});
 const canvas=$('canvas');canvas.addEventListener('pointerdown',onPointerDown,true);canvas.addEventListener('pointermove',onPointerMove,true);canvas.addEventListener('pointerup',onPointerUp,true);canvas.addEventListener('pointercancel',cancelPointer,true);canvas.addEventListener('lostpointercapture',cancelPointer,true);canvas.addEventListener('pointerleave',()=>{if(measurementState.active&&!measureTap)clearHoverCandidate();},true);canvas.addEventListener('wheel',onWheel,{capture:true,passive:false});canvas.addEventListener('contextmenu',e=>{if(shooterState.enabled)e.preventDefault();});
 wireWalkPad();
 addEventListener('keydown',onKeyDown);addEventListener('keyup',onKeyUp);addEventListener('blur',onBlur);document.addEventListener('visibilitychange',()=>{if(document.hidden)onBlur();});document.addEventListener('pointerlockchange',onPointerLockChange);document.addEventListener('pointerlockerror',onPointerLockError);document.addEventListener('mousemove',onLockedMouseMove);document.addEventListener('mousedown',onShooterMouseDown);document.addEventListener('mouseup',onShooterMouseUp);
}

function consumePointer(event){event.preventDefault();event.stopImmediatePropagation();}
function onPointerDown(event){
 if(!state.ready)return;
 if(walk){if(!pointerLocked&&event.pointerType!=='mouse'){consumePointer(event);navDrag={kind:'look',id:event.pointerId,x:event.clientX,y:event.clientY};event.currentTarget.setPointerCapture(event.pointerId);}return;}
 if(measurementState.active){consumePointer(event);measureTap={id:event.pointerId,x:event.clientX,y:event.clientY,moved:false};event.currentTarget.setPointerCapture(event.pointerId);updateHoverFromEvent(event,true);return;}
 if(event.pointerType!=='mouse')return;
 if(event.button!==0)return;consumePointer(event);const mode=effectiveDragMode(event.shiftKey);navDrag={kind:'navigate',id:event.pointerId,x:event.clientX,y:event.clientY,mode,shift:event.shiftKey};event.currentTarget.setPointerCapture(event.pointerId);document.body.dataset.dragMode=mode;
}
function onPointerMove(event){
 if(measurementState.active){consumePointer(event);if(measureTap?.id===event.pointerId&&Math.hypot(event.clientX-measureTap.x,event.clientY-measureTap.y)>5)measureTap.moved=true;updateHoverFromEvent(event);return;}
 if(!navDrag||navDrag.id!==event.pointerId)return;consumePointer(event);
 if(navDrag.kind==='look'){yaw-=(event.clientX-navDrag.x)*.004;pitch-=(event.clientY-navDrag.y)*.004;pitch=THREE.MathUtils.clamp(pitch,-1.45,1.45);navDrag.x=event.clientX;navDrag.y=event.clientY;orient();return;}
 const mode=effectiveDragMode(event.shiftKey);if(mode!==navDrag.mode||navDrag.x===undefined){navDrag.mode=mode;navDrag.x=event.clientX;navDrag.y=event.clientY;navDrag.shift=event.shiftKey;document.body.dataset.dragMode=mode;return;}
 const dx=event.clientX-navDrag.x,dy=event.clientY-navDrag.y;navDrag.x=event.clientX;navDrag.y=event.clientY;if(mode==='pan')applyPan(dx,dy);else applyOrbit(dx,dy);
}
function onPointerUp(event){if(measurementState.active&&measureTap?.id===event.pointerId){consumePointer(event);updateHoverFromEvent(event,true);if(!measureTap.moved&&hoverCandidate)placeMeasurementOrSelect(event.clientX,event.clientY);measureTap=null;releaseCapture(event);return;}if(navDrag?.id===event.pointerId){consumePointer(event);navDrag=null;delete document.body.dataset.dragMode;releaseCapture(event);}}
function cancelPointer(event){if(measureTap?.id===event.pointerId)measureTap=null;if(navDrag?.id===event.pointerId)navDrag=null;delete document.body.dataset.dragMode;}
function releaseCapture(event){try{if(event.currentTarget.hasPointerCapture(event.pointerId))event.currentTarget.releasePointerCapture(event.pointerId);}catch{}}
function effectiveDragMode(shift){return navMode==='pan'?(shift?'orbit':'pan'):(shift?'pan':'orbit');}
function applyOrbit(dx,dy){const offset=camera.position.clone().sub(controls.target),spherical=new THREE.Spherical().setFromVector3(offset);spherical.theta-=dx*.006;spherical.phi=THREE.MathUtils.clamp(spherical.phi-dy*.006,.01,Math.PI/2-.01);camera.position.copy(controls.target).add(offset.setFromSpherical(spherical));camera.lookAt(controls.target);camera.updateMatrixWorld();}
function applyPan(dx,dy){const distance=camera.position.distanceTo(controls.target),worldPerPixel=2*distance*Math.tan(THREE.MathUtils.degToRad(camera.fov/2))/$('canvas').clientHeight;const right=new THREE.Vector3(1,0,0).applyQuaternion(camera.quaternion),up=new THREE.Vector3(0,1,0).applyQuaternion(camera.quaternion),delta=right.multiplyScalar(-dx*worldPerPixel).add(up.multiplyScalar(dy*worldPerPixel));camera.position.add(delta);controls.target.add(delta);}

function setPointer(event){const rect=$('canvas').getBoundingClientRect();pointerNdc.set((event.clientX-rect.left)/rect.width*2-1,-(event.clientY-rect.top)/rect.height*2+1);raycaster.setFromCamera(pointerNdc,camera);return rect;}
function visibleIntersections(){if(!model)return[];return raycaster.intersectObject(model,true).filter(hit=>{for(let object=hit.object;object;object=object.parent)if(object.visible===false)return false;return true;});}
function hitAt(event){setPointer(event);return visibleIntersections()[0]||null;}
function onWheel(event){
 if(!state.ready||walk)return;consumePointer(event);const rect=setPointer(event),hit=visibleIntersections()[0],focus=hit?.point?.toArray();
 const next=calculateWheelZoom({position:camera.position.toArray(),target:controls.target.toArray(),focus,hasModelHit:!!hit,bounds:{min:bounds.min.toArray(),max:bounds.max.toArray()},minDistance:controls.minDistance,maxDistance:controls.maxDistance,deltaY:event.deltaY,deltaMode:event.deltaMode,pagePixels:rect.height,envelopeExpansion:radius});
 if(!next)return;
 camera.position.fromArray(next.position);controls.target.fromArray(next.target);controls.update();state.lastZoom={kind:hit?'model':'target',focus:next.focus,normalizedDelta:next.normalizedDelta,factor:next.factor,distanceBefore:next.distanceBefore,distanceAfter:next.distanceAfter,targetWasClamped:next.targetWasClamped,envelope:next.envelope};
}

function updateHoverFromEvent(event,immediate=false){hoverEvent={clientX:event.clientX,clientY:event.clientY};if(immediate){updateMeasurementHover(hoverEvent);return;}if(hoverRequest)return;hoverRequest=requestAnimationFrame(()=>{hoverRequest=0;if(hoverEvent)updateMeasurementHover(hoverEvent);});}
function updateMeasurementHover(event){
 if(!measurementState.active||!state.ready)return;const hit=hitAt(event);hoverCandidate=hit?snappedCandidate(hit,event):null;$('canvas').classList.toggle('snap-vertex',hoverCandidate?.kind==='vertex');$('canvas').classList.toggle('snap-edge',hoverCandidate?.kind==='edge');$('canvas').classList.toggle('snap-surface',hoverCandidate?.kind==='surface');if(hoverCandidate)setSnapMarker(candidateMarker,hoverCandidate.point,hoverCandidate.kind);else hideSnapMarker(candidateMarker);
 if(measurementState.draft&&hoverCandidate){const a=new THREE.Vector3().fromArray(measurementState.draft);draftLine.geometry.setFromPoints([a,hoverCandidate.point]);draftLine.visible=true;const live=$('measure-live-label');live.hidden=false;live.textContent=formatInches(a.distanceTo(hoverCandidate.point));live.style.left=`${event.clientX+14}px`;live.style.top=`${event.clientY-18}px`;}else{draftLine.visible=false;$('measure-live-label').hidden=true;}
}
function clearHoverCandidate(){hoverCandidate=null;hideSnapMarker(candidateMarker);$('canvas').classList.remove('snap-vertex','snap-edge','snap-surface');draftLine.visible=false;$('measure-live-label').hidden=true;}
function featureIndex(geometry){
 if(featureCache.has(geometry))return featureCache.get(geometry);const position=geometry.attributes.position,index=geometry.index,triangles=(index?index.count:position.count)/3,edges=new Map(),vertexKey=[];
 const keyFor=i=>{if(index)return String(i);if(vertexKey[i])return vertexKey[i];const x=position.getX(i),y=position.getY(i),z=position.getZ(i);return vertexKey[i]=`${Math.round(x*1e5)},${Math.round(y*1e5)},${Math.round(z*1e5)}`;};
 for(let face=0;face<triangles;face++){const ids=index?[index.getX(face*3),index.getX(face*3+1),index.getX(face*3+2)]:[face*3,face*3+1,face*3+2],a=new THREE.Vector3().fromBufferAttribute(position,ids[0]),b=new THREE.Vector3().fromBufferAttribute(position,ids[1]),c=new THREE.Vector3().fromBufferAttribute(position,ids[2]),normal=b.clone().sub(a).cross(c.clone().sub(a)).normalize();for(const [u,v] of [[0,1],[1,2],[2,0]]){const ka=keyFor(ids[u]),kb=keyFor(ids[v]),key=ka<kb?`${ka}|${kb}`:`${kb}|${ka}`,entry=edges.get(key);if(entry)entry.normals.push(normal);else edges.set(key,{normals:[normal]});}}
 const hardEdges=new Set(),hardVertices=new Set(),cosThreshold=Math.cos(THREE.MathUtils.degToRad(30));for(const [key,entry] of edges){if(entry.normals.length===1||entry.normals.some((normal,i)=>entry.normals.some((other,j)=>j>i&&normal.dot(other)<cosThreshold))){hardEdges.add(key);for(const part of key.split('|'))hardVertices.add(part);}}const result={keyFor,hardEdges,hardVertices};featureCache.set(geometry,result);return result;
}
function snappedCandidate(hit,event){
 if(!hit.face)return{point:hit.point.clone(),normal:worldNormal(hit),kind:'surface'};const geometry=hit.object.geometry,position=geometry.attributes.position,features=featureIndex(geometry),ids=[hit.face.a,hit.face.b,hit.face.c],rect=$('canvas').getBoundingClientRect(),allVertices=ids.map(id=>{const local=new THREE.Vector3().fromBufferAttribute(position,id),world=local.clone().applyMatrix4(hit.object.matrixWorld),projected=world.clone().project(camera);return{id,key:features.keyFor(id),point:world,screen:{x:rect.left+(projected.x+1)*rect.width/2,y:rect.top+(1-projected.y)*rect.height/2}};}),vertices=allVertices.filter(vertex=>features.hardVertices.has(vertex.key));
 const edges=[];for(const [i,j] of [[0,1],[1,2],[2,0]]){const a=allVertices[i],b=allVertices[j],key=a.key<b.key?`${a.key}|${b.key}`:`${b.key}|${a.key}`;if(features.hardEdges.has(key))edges.push({a,b,key});}const chosen=chooseSnapCandidate({x:event.clientX,y:event.clientY},vertices,edges);if(chosen?.kind==='vertex')return{point:chosen.point.clone(),normal:worldNormal(hit),kind:'vertex'};if(chosen?.kind==='edge')return{point:chosen.a.point.clone().lerp(chosen.b.point,chosen.t),normal:worldNormal(hit),kind:'edge'};return{point:hit.point.clone(),normal:worldNormal(hit),kind:'surface'};
}
function worldNormal(hit){if(!hit.face)return new THREE.Vector3(0,1,0);return hit.face.normal.clone().applyMatrix3(new THREE.Matrix3().getNormalMatrix(hit.object.matrixWorld)).normalize();}

function setMeasure(value){if(!state.ready)return;if(value&&walk)exitWalk(true);measurementState=reduceMeasurement(measurementState,{type:value?'ENTER':'EXIT'});$('measure').setAttribute('aria-pressed',String(value));document.body.classList.toggle('measuring',value);controls.enabled=!value&&!walk;clearHoverCandidate();hideSnapMarker(draftStartMarker);if(!value)applyMeasurementSelection();$('help').textContent=value?'Hover to snap · Click two points · Select a line + Delete · Esc cancels, Esc again exits':'Drag to orbit · Shift while dragging to pan · Right-drag / two fingers to pan · Scroll / pinch to zoom';$('mode-label').textContent=value?'MEASURE · INCHES':'ORBIT VIEW';state.mode=value?'measure':'orbit';}
function placeMeasurementOrSelect(clientX,clientY){const selected=measurementAtScreen(clientX,clientY);if(selected){selectMeasurement(selected.id);return;}if(!hoverCandidate)return;const id=`measurement-${++measurementId}`,wasDraft=!!measurementState.draft,a=measurementState.draft&&new THREE.Vector3().fromArray(measurementState.draft),aKind=measurementState.draftKind,point=hoverCandidate.point.clone(),bKind=hoverCandidate.kind;measurementState=reduceMeasurement(measurementState,{type:'PLACE',point:point.toArray(),kind:bKind,id});if(!wasDraft){setSnapMarker(draftStartMarker,point,bKind);$('help').textContent='Point A set · Move to point B and click · Esc cancels';return;}createMeasurementVisual({id,a,b:point,aKind,bKind});selectMeasurement(id);hideSnapMarker(draftStartMarker);draftLine.visible=false;$('measure-live-label').hidden=true;$('help').textContent='Measurement saved · Click another two points, or select a line and press Delete';}
function createMeasurementVisual(item){const material=new THREE.LineBasicMaterial({color:0x1a1a1a,depthTest:false,depthWrite:false}),line=new THREE.Line(new THREE.BufferGeometry().setFromPoints([item.a,item.b]),material);line.renderOrder=998;line.userData.measurementId=item.id;const ends=[[item.a,item.aKind],[item.b,item.bKind]].map(([position,kind],index)=>{const marker=createSnapMarker(index?'endpoint-b':'endpoint-a');setSnapMarker(marker,position,kind);marker.userData.measurementId=item.id;return marker;});measurementGroup.add(line,...ends);const label=document.createElement('button');label.type='button';label.className='measurement-label measurement-saved';label.textContent=formatInches(item.a.distanceTo(item.b));label.setAttribute('aria-label',`Measurement ${label.textContent}. Select to delete.`);label.onclick=()=>selectMeasurement(item.id);$('measurement-labels').append(label);measurementVisuals.set(item.id,{...item,line,ends,label,material,midpoint:item.a.clone().add(item.b).multiplyScalar(.5),projected:new THREE.Vector3(),occlusionDirection:new THREE.Vector3()});}
function measurementAtScreen(x,y){let best=null;const rect=$('canvas').getBoundingClientRect();for(const visual of measurementVisuals.values()){const a=worldToScreen(visual.a,rect),b=worldToScreen(visual.b,rect),candidate=chooseSnapCandidate({x,y},[],[{a:{screen:a},b:{screen:b}}],0,10);if(candidate&&(!best||candidate.distance<best.distance))best={id:visual.id,distance:candidate.distance};}return best;}
function applyMeasurementSelection(){for(const visual of measurementVisuals.values()){const selected=visual.id===measurementState.selectedId;visual.material.color.setHex(selected?0xfdb431:0x1a1a1a);visual.label.classList.toggle('selected',selected);}}
function selectMeasurement(id){measurementState=reduceMeasurement(measurementState,{type:'SELECT',id});applyMeasurementSelection();}
function deleteSelectedMeasurement(){const id=measurementState.selectedId;if(!id)return;const visual=measurementVisuals.get(id);if(visual){measurementGroup.remove(visual.line,...visual.ends);visual.line.geometry.dispose();visual.material.dispose();visual.label.remove();measurementVisuals.delete(id);}measurementState=reduceMeasurement(measurementState,{type:'DELETE_SELECTED'});}
function cancelDraft(){measurementState=reduceMeasurement(measurementState,{type:'CANCEL'});hideSnapMarker(draftStartMarker);draftLine.visible=false;$('measure-live-label').hidden=true;$('help').textContent='Measurement cancelled · Click to set point A · Esc again exits';}
function scaleScreenMarker(marker,pixels){if(!camera||!marker||!renderer)return;const viewportHeight=Math.max(1,renderer.domElement.clientHeight),scale=screenMarkerWorldSize(camera.isPerspectiveCamera?{depth:Math.abs(markerCameraPoint.copy(marker.position).applyMatrix4(camera.matrixWorldInverse).z),fovDegrees:camera.fov,viewportHeight,pixels}:{depth:1,fovDegrees:camera.fov,viewportHeight,pixels,orthographicHeight:(camera.top-camera.bottom)/camera.zoom});marker.scale.setScalar(Math.max(scale||0,.0001));}
function worldToScreen(point,rect=$('canvas').getBoundingClientRect(),projected=new THREE.Vector3()){const p=projected.copy(point).project(camera);return{x:rect.left+(p.x+1)*rect.width/2,y:rect.top+(1-p.y)*rect.height/2,z:p.z};}
function updateMeasurementLabels(){const rect=$('canvas').getBoundingClientRect();for(const visual of measurementVisuals.values()){const screen=worldToScreen(visual.midpoint,rect,visual.projected);visual.label.style.left=`${screen.x}px`;visual.label.style.top=`${screen.y}px`;visual.label.hidden=screen.z<-1||screen.z>1;for(const end of visual.ends)scaleScreenMarker(end,snapMarkerAppearance(end.userData.kind).endpointPixels);if(state.frames%12===0&&!visual.label.hidden){const direction=visual.occlusionDirection.copy(visual.midpoint).sub(camera.position),distance=direction.length();raycaster.set(camera.position,direction.normalize());raycaster.far=distance-.01;visual.label.classList.toggle('occluded',visibleIntersections().length>0);raycaster.far=Infinity;}}}

function navigation(mode){navMode=mode;if(!controls)return;controls.mouseButtons.LEFT=mode==='pan'?THREE.MOUSE.PAN:THREE.MOUSE.ROTATE;controls.touches.ONE=mode==='pan'?THREE.TOUCH.PAN:THREE.TOUCH.ROTATE;$('orbit-mode').setAttribute('aria-pressed',String(mode==='orbit'));$('pan-mode').setAttribute('aria-pressed',String(mode==='pan'));}
function fit(direction){controls.target.copy(center);camera.position.copy(center).add(direction.clone().normalize().multiplyScalar(radius*4));camera.lookAt(center);camera.updateMatrixWorld();const inverse=camera.quaternion.clone().invert(),tanY=Math.tan(THREE.MathUtils.degToRad(camera.fov/2)),tanX=tanY*camera.aspect;let distance=0;for(const x of [bounds.min.x,bounds.max.x])for(const y of [bounds.min.y,bounds.max.y])for(const z of [bounds.min.z,bounds.max.z]){const v=new THREE.Vector3(x,y,z).sub(center).applyQuaternion(inverse);distance=Math.max(distance,v.z+Math.max(Math.abs(v.x)/tanX,Math.abs(v.y)/tanY));}camera.position.copy(center).add(direction.normalize().multiplyScalar(distance*1.35));controls.update();}
function home(){if(!state.ready)return;setCeiling(false);exitWalk(false);setMeasure(false);controls.reset();navigation('orbit');fit(new THREE.Vector3(camera.aspect<.8?.8:.25,1.05,1.25));state.mode='home';$('mode-label').textContent='ORBIT VIEW';}
function front(){if(!state.ready||!currentEquipment)return;exitWalk(false);setMeasure(false);fit(new THREE.Vector3(0,.08,1));navigation('orbit');state.mode='front';$('mode-label').textContent='FRONT VIEW';}
function rear(){if(!state.ready||!currentEquipment)return;exitWalk(false);setMeasure(false);fit(new THREE.Vector3(0,.08,-1));navigation('orbit');state.mode='rear';$('mode-label').textContent='REAR VIEW';}
function bird(){if(!state.ready)return;setCeiling(false);exitWalk(false);setMeasure(false);fit(new THREE.Vector3(0,1,.0001));navigation('orbit');state.mode='bird';$('mode-label').textContent='BIRD’S-EYE VIEW';}
function buttonZoom(factor){if(!state.ready||walk)return;const offset=camera.position.clone().sub(controls.target);offset.multiplyScalar(factor).clampLength(controls.minDistance,controls.maxDistance);camera.position.copy(controls.target).add(offset);controls.update();}
function resize(){if(!renderer)return;const rect=$('viewer').getBoundingClientRect();renderer.setSize(rect.width,rect.height,false);camera.aspect=rect.width/rect.height;camera.updateProjectionMatrix();}
function orient(){camera.rotation.order='YXZ';camera.rotation.set(pitch,yaw,0);camera.updateMatrixWorld();}

function isDesktopPointerLock(){return matchMedia('(pointer:fine)').matches&&typeof $('canvas').requestPointerLock==='function';}
function setWalk(value){if(value&&!walk)enterWalkthrough();else if(!value&&walk)exitWalk(true);}
function enterWalkthrough(){
 if(!state.ready)return;if(walk){exitWalk(true);return;}setMeasure(false);walkRestore={position:camera.position.clone(),quaternion:camera.quaternion.clone(),target:controls.target.clone(),fov:camera.fov};walk=true;controls.enabled=false;pressed.clear();document.body.classList.add('walking');$('walk-pad').hidden=isDesktopPointerLock();$('walk').setAttribute('aria-pressed','true');$('mode-label').textContent='WALKTHROUGH';state.mode='walk';const size=bounds.getSize(new THREE.Vector3());camera.position.set(bounds.min.x+size.x*.62,Math.max(0,bounds.min.y)+1.65,center.z);walkFloorY=camera.position.y;yaw=Math.PI/2;pitch=0;orient();showWalkOverlay();
 if(isDesktopPointerLock()){try{pointerLockPending=true;const request=$('canvas').requestPointerLock({unadjustedMovement:false});if(request?.catch)request.catch(()=>onPointerLockError());}catch{onPointerLockError();}}else $('help').textContent='Drag to look · Movement pad · Tap Walk through again to exit · Desktop pointer lock unavailable';
}
function showWalkOverlay(){clearTimeout(walkOverlayTimer);$('walk-entry').hidden=false;walkOverlayTimer=setTimeout(()=>{$('walk-entry').hidden=true;},3600);}
function onPointerLockChange(){const locked=document.pointerLockElement===$('canvas');pointerLockPending=false;if(locked){pointerLocked=true;$('help').textContent='Mouse to look · WASD to move · Shift faster · Esc to exit · Press R for a Cheesy Experience';showWalkOverlay();}else if(pointerLocked){pointerLocked=false;if(walk)exitWalk(true);}}
function onPointerLockError(){pointerLockPending=false;pointerLocked=false;if(walk){$('help').textContent='Pointer lock was denied. Click Walk through to try again.';exitWalk(true);}}
function onLockedMouseMove(event){if(!walk||!pointerLocked)return;yaw-=event.movementX*.0022;pitch-=event.movementY*.0022;pitch=THREE.MathUtils.clamp(pitch,-1.45,1.45);orient();}
function exitWalk(restore=true){if(!walk&&!pointerLocked)return;walk=false;pointerLocked=false;pointerLockPending=false;clearWalkPad();pressed.clear();navDrag=null;document.body.classList.remove('walking');$('walk-pad').hidden=true;$('walk-entry').hidden=true;$('walk').setAttribute('aria-pressed','false');clearShooter();if(document.pointerLockElement===$('canvas'))document.exitPointerLock();if(restore&&walkRestore){camera.position.copy(walkRestore.position);camera.quaternion.copy(walkRestore.quaternion);controls.target.copy(walkRestore.target);camera.fov=walkRestore.fov;camera.updateProjectionMatrix();}else if(walkRestore){controls.target.copy(camera.position).add(new THREE.Vector3(0,0,-1).applyQuaternion(camera.quaternion).multiplyScalar(3));}walkRestore=null;controls.enabled=!measurementState.active;controls.update();$('help').textContent='Drag to orbit · Shift while dragging to pan · Right-drag / two fingers to pan · Scroll / pinch to zoom';$('mode-label').textContent='ORBIT VIEW';state.mode='orbit';}

function toggleShooter(){if(!walk||!pointerLocked)return;if(shooterState.enabled){clearShooter();return;}shooterState=reduceShooter(shooterState,{type:'TOGGLE'});normalFov=camera.fov;blaster.setEnabled(true);$('shooter-hud').hidden=false;$('shooter-hud').setAttribute('aria-hidden','false');document.body.classList.add('cheesy');$('help').textContent='Cheesy Experience · Left click fire · Hold right click aim · R toggle · Esc exit';}
function onShooterMouseDown(event){if(!walk||!pointerLocked||!shooterState.enabled)return;if(event.button===0){event.preventDefault();fireMacaroni();}else if(event.button===2){event.preventDefault();shooterState=reduceShooter(shooterState,{type:'AIM',value:true});document.body.classList.add('aiming');}}
function onShooterMouseUp(event){if(event.button===2&&shooterState.aiming){event.preventDefault();shooterState=reduceShooter(shooterState,{type:'AIM',value:false});document.body.classList.remove('aiming');}}
function fireMacaroni(){while(projectiles.length>=24)removeProjectile(projectiles[0],false);const forward=camera.getWorldDirection(new THREE.Vector3());raycaster.set(camera.position,forward);raycaster.near=0;raycaster.far=100;const target=visibleIntersections()[0]?.point.clone()||camera.position.clone().addScaledVector(forward,50);raycaster.far=Infinity;const position=blaster.shot(camera),direction=target.sub(position).normalize();const mesh=new THREE.Mesh(new THREE.TorusGeometry(.055,.018,7,12,Math.PI*1.35),new THREE.MeshStandardMaterial({color:0xf3c36b,roughness:.7,emissive:0x5b2b00,emissiveIntensity:.1}));mesh.position.copy(position);mesh.quaternion.copy(camera.quaternion);scene.add(mesh);projectiles.push({mesh,direction,ttl:3});shooterState=reduceShooter(shooterState,{type:'FIRE'});}
function updateProjectiles(dt){for(const projectile of [...projectiles]){const distance=Math.min(22*dt,1),origin=projectile.mesh.position.clone();raycaster.set(origin,projectile.direction);raycaster.near=0;raycaster.far=distance;const hit=visibleIntersections()[0];raycaster.far=Infinity;if(hit){createSplat(hit.point,worldNormal(hit));removeProjectile(projectile,true);continue;}projectile.mesh.position.addScaledVector(projectile.direction,distance);projectile.mesh.rotation.z+=dt*9;projectile.ttl-=dt;if(projectile.ttl<=0)removeProjectile(projectile,false);}}
function removeProjectile(projectile,impact){const index=projectiles.indexOf(projectile);if(index>=0)projectiles.splice(index,1);scene.remove(projectile.mesh);projectile.mesh.geometry.dispose();projectile.mesh.material.dispose();shooterState=reduceShooter(shooterState,{type:impact?'IMPACT':'EXPIRE'});}
function createSplat(point,normal){while(splats.length>=40)removeSplat(splats[0]);const mesh=new THREE.Mesh(new THREE.CircleGeometry(.14,12),new THREE.MeshBasicMaterial({color:0xffc928,transparent:true,opacity:.9,side:THREE.DoubleSide,polygonOffset:true,polygonOffsetFactor:-2}));mesh.position.copy(point).addScaledVector(normal,.006);mesh.quaternion.setFromUnitVectors(new THREE.Vector3(0,0,1),normal);mesh.rotateZ(Math.random()*Math.PI*2);mesh.scale.set(1.2,.75+Math.random()*.4,1);scene.add(mesh);splats.push(mesh);}
function removeSplat(mesh){const index=splats.indexOf(mesh);if(index>=0)splats.splice(index,1);scene.remove(mesh);mesh.geometry.dispose();mesh.material.dispose();}
function clearShooter(){blaster?.setEnabled(false);for(const projectile of [...projectiles])removeProjectile(projectile,false);for(const splat of [...splats])removeSplat(splat);shooterState=reduceShooter(shooterState,{type:'CLEAR'});$('shooter-hud').hidden=true;$('shooter-hud').setAttribute('aria-hidden','true');document.body.classList.remove('cheesy','aiming');if(camera){camera.fov=walkRestore?.fov||normalFov||45;camera.updateProjectionMatrix();}}

function onKeyDown(event){
 if(comparisonShortcut(event,comparison?.ready)){event.preventDefault();toggleComparison();return;}
 if(event.isComposing||event.target.isContentEditable||['INPUT','TEXTAREA','SELECT'].includes(event.target.tagName)||event.ctrlKey||event.metaKey||event.altKey)return;const key=event.key.toLowerCase();if(key==='shift'&&navDrag?.kind==='navigate'){navDrag.shift=true;navDrag.mode=effectiveDragMode(true);delete navDrag.x;delete navDrag.y;return;}
 if(measurementState.active&&(key==='delete'||key==='backspace')){event.preventDefault();deleteSelectedMeasurement();return;}if(key==='escape'){if(measurementState.active){event.preventDefault();if(measurementState.draft)cancelDraft();else setMeasure(false);return;}if(walk){event.preventDefault();exitWalk(true);return;}}
 if(walk&&pointerLocked&&key==='r'){event.preventDefault();toggleShooter();return;}if(walk&&['w','a','s','d','arrowup','arrowdown','arrowleft','arrowright','shift'].includes(key)){event.preventDefault();pressed.add(key);return;}
 if(key==='c'&&!event.repeat&&ceilingNodes.length){event.preventDefault();toggleCeiling();return;}
 if(key==='m')setMeasure(!measurementState.active);else if(key==='h')home();else if(currentEquipment&&key==='f')front();else if(currentEquipment&&key==='r')rear();else if(!currentEquipment&&key==='b')bird();else if(!currentEquipment&&key==='w')enterWalkthrough();
}
function onKeyUp(event){const key=event.key.toLowerCase();pressed.delete(key);if(key==='shift'&&navDrag?.kind==='navigate'){navDrag.shift=false;navDrag.mode=effectiveDragMode(false);delete navDrag.x;delete navDrag.y;}}
function onBlur(){pressed.clear();navDrag=null;measureTap=null;delete document.body.dataset.dragMode;if(pointerLocked&&document.pointerLockElement===$('canvas'))document.exitPointerLock();if(walk&&!pointerLocked)exitWalk(true);}
function updateWalk(dt){let forward=0,side=0;if(['w','arrowup','forward'].some(k=>pressed.has(k)))forward++;if(['s','arrowdown','backward'].some(k=>pressed.has(k)))forward--;if(['a','arrowleft','left'].some(k=>pressed.has(k)))side--;if(['d','arrowright','right'].some(k=>pressed.has(k)))side++;const movement=new THREE.Vector3(side,0,-forward);if(!movement.lengthSq())return;movement.normalize().applyAxisAngle(new THREE.Vector3(0,1,0),yaw).multiplyScalar(dt*(pressed.has('shift')?5:2));const candidate=camera.position.clone().add(movement);candidate.x=THREE.MathUtils.clamp(candidate.x,bounds.min.x-radius,bounds.max.x+radius);candidate.z=THREE.MathUtils.clamp(candidate.z,bounds.min.z-radius,bounds.max.z+radius);candidate.y=walkFloorY;camera.position.copy(candidate);}
function animate(time){const dt=Math.min(Math.max((time-last)/1000,0),.05);last=time;if(walk)updateWalk(dt);else if(!measurementState.active)controls.update();if(shooterState.enabled){const targetFov=shooterState.aiming?normalFov*.62:normalFov;camera.fov=THREE.MathUtils.lerp(camera.fov,targetFov,Math.min(1,dt*10));camera.updateProjectionMatrix();updateProjectiles(dt);}if(measurementState.active){if(candidateMarker.visible)scaleScreenMarker(candidateMarker,snapMarkerAppearance(candidateMarker.userData.kind).hoverPixels);if(draftStartMarker.visible)scaleScreenMarker(draftStartMarker,snapMarkerAppearance(draftStartMarker.userData.kind).endpointPixels);}updateMeasurementLabels();renderer.render(scene,camera);blaster.render(renderer,camera.aspect,dt,time,shooterState.aiming);state.frames++;}
