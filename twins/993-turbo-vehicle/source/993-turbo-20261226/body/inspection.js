
// Additional review tabs use local data only. Preserve the original drive time when examining the engine.
;(()=>{
 const {slices,projection,spots,intervals,shifts,energy,epa}=__REVIEW__;
 function section(){
   const s=slices[+$('slice').value];
   $('sliceLabel').textContent='X '+s.x;
   $('station').textContent=s.x===0?'Front axle':s.x===-2272?'Rear axle':Math.abs(s.x)+' mm '+(s.x<0?'behind':'ahead of')+' front axle';
   $('span').textContent=Math.round(s.width)+' mm';
   $('peak').textContent=Math.round(s.top)+' mm';
   $('loops').textContent=s.paths.length;
   $('cross').setAttribute('d',s.paths.map(loop=>'M'+loop.join(' L')+'Z').join(' '));
 }
 $('slice').value=slices.findIndex(s=>s.x===-1136);
 $('slice').oninput=section;
 for(const b of document.querySelectorAll('[data-x]'))b.onclick=()=>{
   $('slice').value=slices.findIndex(s=>s.x===+b.dataset.x);section();
 };
 section();
 const makePath=(g,d,attrs={})=>{
    const el=document.createElementNS('http://www.w3.org/2000/svg','path');
    el.setAttribute('d',d);
    for(const [k,v] of Object.entries(attrs))el.setAttribute(k,v);
    $(g).append(el);
 };
 for(const line of projection.contours)makePath('contour','M'+line.join(' L')+'Z');
 for(const r of spots){
   if(r.role!=='check')continue;
   const a=[+r.u_px,+r.v_px],b=[+r.projected_u_px,+r.projected_v_px];
   makePath('marks','M'+a+'L'+b,{stroke:'#ff912f','stroke-width':2});
   makePath('marks','M'+a+'h.01',{stroke:'#ff912f','stroke-width':8,'stroke-linecap':'round'});
   makePath('marks','M'+b+'h.01',{stroke:'white','stroke-width':4,'stroke-linecap':'round'});
 }
 for(const [box,id] of [['showMarks','marks'],['showShape','contour']])
   $(box).onchange=()=>$(id).style.display=$(box).checked?'':'none';
 function row(id,values){
   const tr=$(id).insertRow();
   for(const v of values)tr.insertCell().textContent=v;
 }
 for(const [title,p] of [['7 camera points',projection.camera_px],['17 feature checks',projection.check_px],['41 outline checks',projection.outline_px]])row('resids',[title,p[0].toFixed(2),p[2].toFixed(2)]);
 const slider=$('motorTime'),unit=$('powerUnit');
 slider.max=duration;
 function rpm(){
   const [gear,n]=at(+slider.value);
   $('motorRead').textContent=(+slider.value).toFixed(2)+' s  /  '+(gear?'G'+gear+'  /  '+Math.round(n)+' rpm':'Open clutch');
   unit.contentWindow.postMessage({type:'drive-rpm',rpm:gear?n:null},'*');
 }
 unit.onload=rpm;
 document.querySelector('button[data-page="cycle"]').addEventListener('click',()=>{slider.value=seek.value;rpm()});
 slider.oninput=()=>{seek.value=slider.value;rpm()};
 slider.value=seek.value;rpm();
 for(const [i,j] of [[60,100],[60,130],[130,140],[60,140]]){
   const r=intervals.find(x=>x.test==='MT95'&&+x.from_mph===i&&+x.to_mph===j);
   row('split',[i+'–'+j,(+r.test_s).toFixed(2),(+r.model_s).toFixed(2),(+r.model_minus_test_s>=0?'+':'')+(+r.model_minus_test_s).toFixed(2)]);
 }
 function shift(){
   const r=shifts.find(x=>+x.rpm===+$('atRpm').value&&+x.interruption_s===+$('pause').value);
   $('entry').textContent=(+r.entry_mph).toFixed(1)+' mph';
   $('loTime').textContent=(+r.t120_130_s).toFixed(3)+' s';
   $('hiTime').textContent=(+r.t130_140_s).toFixed(3)+' s';
 }
 $('atRpm').onchange=$('pause').onchange=shift;shift();
 for(const [label,key] of [['Effective kinetic gain','delta_kinetic_kJ'],['Air drag','drag_kJ'],['Rolling resistance','rolling_kJ']]){
   const pct=100*energy[key]/energy.wheel_kJ,block=document.createElement('article');
   const line=document.createElement('i');line.style.width=pct+'%';$('usage').append(line);
   block.style.borderColor=getComputedStyle(line).backgroundColor;
   const tag=document.createElement('small'),num=document.createElement('strong');
   tag.textContent=label+' · '+pct.toFixed(1)+'%';num.textContent=(energy[key]/1000).toFixed(3)+' MJ';
   block.append(tag,num);$('energyRead').append(block);
 }
 $('closure').textContent='Of '+(energy.wheel_kJ/1000).toFixed(3)+' MJ at the wheels, about '+Math.round(100*energy.drag_kJ/energy.wheel_kJ)+'% goes to air drag. The energy balance closes to '+Math.round(+energy.residual_J)+' J. This checks the integration under the assumed loads.';
 $('epaNote').textContent='City '+epa.city_L_per_100km+' L/100 km and '+epa.city_CO2_g_per_km+' g CO₂/km. Highway '+epa.highway_L_per_100km+' L/100 km and '+epa.highway_CO2_g_per_km+' g CO₂/km. Combined '+epa.combined_L_per_100km+' L/100 km.';
})();
