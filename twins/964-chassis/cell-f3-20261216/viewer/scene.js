import * as T from 'three';
import {OrbitControls} from 'orbit';
const $=id=>document.getElementById(id), canvas=$('view'), data=JSON.parse($('buffers').textContent);
const renderer=new T.WebGLRenderer({canvas, antialias:true, alpha:true});
renderer.setPixelRatio(Math.min(devicePixelRatio,2));
const scene=new T.Scene(), cam=new T.OrthographicCamera(-1,1,1,-1,1,30000);
cam.up.set(0,0,1);cam.position.set(5000,-6000,5500);
const orbit=new OrbitControls(cam,canvas);
orbit.minZoom=.15;orbit.maxZoom=24;orbit.zoomToCursor=true;
const colour={Cell:0x384657,Cover:0x596e7c,Transmission:0xf36412,Gearshift:0xf36412,Guide:0xfcab1c,Services:0x00a6ad,Tooling:0x1883b4};
const hemi=new T.HemisphereLight(0xf8fbff,0xc5d6e6,1.65);hemi.position.set(0,0,1);scene.add(hemi);
for(const [x,y,z,b] of [[2,-4,5,2],[-5,2,1,1.4],[1,4,3,1.5],[0,0,-1,.8]]){
 const sun=new T.DirectionalLight(0xffffff,b);sun.position.set(x,y,z);scene.add(sun);
}
const parts=[], edge=new T.LineBasicMaterial({color:0x0e2234,transparent:true,opacity:.48});
for(const [path,source] of Object.entries(data.meshes)){
 const [, ,group,name]=path.split('/');
 const g=new T.BufferGeometry();
 g.setAttribute('position',new T.Float32BufferAttribute(source.points.flat(),3));
 g.setIndex(source.indices);g.computeVertexNormals();g.computeBoundingBox();
 const mat=new T.MeshStandardMaterial({color:colour[name]??colour[group]??colour.Cell,metalness:.16,roughness:.44,side:T.DoubleSide});
 if(name==='Tube'){mat.transparent=true;mat.opacity=.42;mat.depthWrite=false}
 const obj=new T.Mesh(g,mat);obj.name=path;
 obj.userData={name,group,travel:new T.Vector3(...source.travel)};
 obj.add(new T.LineSegments(new T.EdgesGeometry(g,20),edge));
 scene.add(obj);parts.push(obj);
}
$('hash').textContent='OpenUSD · '+data.stage.slice(0,10);
$('hash').title='F3.usdc SHA-256 · '+data.stage;
let active=[],variant='c2',scope=new T.Box3(),over=null;
const dims=box=>box.getSize(new T.Vector3()).toArray().map(Math.round).join(' × ')+' mm';
function position(){
 const pct=+$('slide').value;
 $('percent').textContent=pct+'%';scope.makeEmpty();
 const box=new T.Box3();
 for(const obj of active){
   obj.position.copy(obj.userData.travel).multiplyScalar(pct/100);
   scope.union(box.copy(obj.geometry.boundingBox).translate(obj.position));
 }
 $('extent').textContent='Visible XYZ  '+dims(scope);
}
function draw(){
 const px=canvas.clientWidth*cam.zoom/(cam.right-cam.left),max=110/px;
 const base=10**Math.floor(Math.log10(max)), size=base*[5,2,1].find(v=>base*v<=max);
 $('size').textContent=+size.toPrecision(4)+' mm';
 $('scale').style.width=(px*size)+'px';
 renderer.render(scene,cam);
}
function fit(view){
 const width=canvas.clientWidth,height=canvas.clientHeight;
 renderer.setSize(width,height,false);
 const angles=variant==='tool'?[-62,20]:$('open').checked?(variant==='c4'?[-142,41]:[-99,61]):[-55,31];
 const [az,el]=angles.map(T.MathUtils.degToRad);
 const facing={iso:new T.Vector3(Math.cos(az)*Math.cos(el),Math.sin(az)*Math.cos(el),Math.sin(el)),
               top:new T.Vector3(0,-.000001,1),under:new T.Vector3(0,-.000001,-1),
               side:new T.Vector3(0,-1,0)}[view]||cam.position.clone().sub(orbit.target).normalize();
 scope.getCenter(orbit.target);
 cam.position.copy(orbit.target).addScaledVector(facing,9000);
 cam.lookAt(orbit.target);
 cam.updateMatrixWorld();
 const v=new T.Vector3(),bounds=new T.Box3(),inverse=cam.quaternion.clone().invert();
 for(const obj of active){
   const pos=obj.geometry.attributes.position;
   for(let i=0;i<pos.count;i++){
     v.fromBufferAttribute(pos,i).sub(orbit.target);
     for(const factor of (variant==='tool'?[0,1]:[0])){
       bounds.expandByPoint(v.clone().addScaledVector(obj.userData.travel,factor).applyQuaternion(inverse));
     }
   }
 }
 const centre=bounds.getCenter(new T.Vector3());centre.z=0;centre.applyQuaternion(cam.quaternion);
 orbit.target.add(centre);cam.position.add(centre);
 const span=bounds.getSize(new T.Vector3()),aspect=width/height;
 const half=Math.max(span.x/aspect/(width<700?.9:.83),span.y/(width<700?.68:.81))/2;
 cam.zoom=1;cam.left=-half*aspect;cam.right=-cam.left;cam.top=half;cam.bottom=-half;
 cam.updateProjectionMatrix();orbit.update();draw();
}
function select(id){
 variant=id;
 const tool=id==='tool', c4=id==='c4', open=$('open').checked;
 const key=tool?'ToolRelease':open?(c4?'C4open':'C2open'):(c4?'Carrera4':'Carrera2');
 for(const v of ['c2','c4','tool'])$(v).setAttribute('aria-pressed',String(v===id));
 $('toggle').hidden=tool;$('tools').hidden=!tool;$('drive').hidden=$('lines').hidden=tool;
 $('pull').hidden=!tool;$('guide').hidden=!c4;
 $('drive').textContent=c4?'Driveline':'Gearshift';
 $('status').textContent=tool?'C2 · Motion study':c4?'C4 · Hypothesis':'C2 · Lead study';
 $('mode').textContent=tool?'Four tool movements':open?'Tunnel exposed':'Closed assembly';
 active=parts.filter(obj=>(obj.visible=data.scenes[key].includes(obj.name)));
 canvas.dataset.configuration=key;canvas.dataset.meshes=active.length;
 position();fit('iso');
}
for(const id of ['c2','c4','tool'])$(id).onclick=()=>select(id);
for(const id of ['iso','top','side','under','fit'])$(id).onclick=()=>fit(id);
$('open').onchange=()=>select(variant);
$('slide').oninput=()=>{position();draw()};
const ray=new T.Raycaster(),pointer=new T.Vector2();
function clear(){
 if(over)over.material.emissive.setHex(0);
 $('hover').hidden=true;over=null;
}
canvas.onpointermove=e=>{
 if(e.buttons||e.pointerType!=='mouse')return;
 const rect=canvas.getBoundingClientRect(),x=e.clientX-rect.left,y=e.clientY-rect.top;
 pointer.set(x/rect.width*2-1,1-y/rect.height*2);
 ray.setFromCamera(pointer,cam);const obj=ray.intersectObjects(active,false)[0]?.object;
 if(obj!==over){clear();if(obj){over=obj;obj.material.emissive.setHex(0x0a2733)}draw()}
 if(!over)return;
 const tip=$('hover');
 $('name').textContent=over.name.slice(4).split('/').join(' · ').replaceAll('_',' ');
 $('dims').textContent='XYZ  '+dims(over.geometry.boundingBox);
 tip.hidden=false;tip.style.left=Math.min(x+14,rect.width-tip.offsetWidth-10)+'px';
 tip.style.top=Math.max(10,y-tip.offsetHeight-8)+'px';
};
canvas.onpointerleave=canvas.onpointerdown=()=>{clear();draw()};
orbit.addEventListener('change',()=>{clear();draw()});
new ResizeObserver(()=>fit('fit')).observe(canvas.parentElement);
select('c2');$('help').hidden=true;
