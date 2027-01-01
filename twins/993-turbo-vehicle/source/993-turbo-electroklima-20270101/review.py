"""Build the offline comparison from measured exports and solver tables."""
import csv, json
from pathlib import Path
with open('coupled_defrost.csv',newline='') as file: data=list(csv.DictReader(file))
flow=json.loads(Path('operation.json').read_text())['flow']
assert len(data)==432
page="""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>993 Turbo · Electric climate study</title>
<style>
*{box-sizing:border-box}body{font:16px/1.45 -apple-system,BlinkMacSystemFont,Arial,sans-serif;color:#172932;background:#f4f5f2;margin:0}main{max-width:1140px;margin:auto;padding:32px}
header,nav,figure,section{display:flex;gap:24px;align-items:center;justify-content:space-between}header{border-top:4px solid;padding:12px 0 26px}h1{margin:0;font-size:clamp(24px,3vw,40px);letter-spacing:-.04em}h2{font-size:23px;margin:0 0 10px}small,label,summary,th{font-size:13px;font-weight:600}small{letter-spacing:.12em;color:#32606c}a{color:#185963;text-underline-offset:4px}figure{margin:0;background:#142933;color:white;gap:0}figure img{width:55%}figcaption{padding:26px;width:45%}figcaption small{color:#8fced6}b{font-size:clamp(24px,3.2vw,43px);display:block;line-height:1.2;margin:6px 0 12px}button,select{font:inherit;padding:9px 11px;border:1px solid #a5b4b5;background:white;border-radius:4px;color:#163340}button{cursor:pointer;color:white;background:none}section{align-items:start;padding:26px 0;gap:32px}form{width:36%;display:grid;gap:12px}select{display:block;width:100%;font-size:15px;font-weight:400;margin-top:3px}article{flex:1;min-width:0}
table{font-variant-numeric:tabular-nums;border-collapse:collapse;width:100%}th,td{padding:12px 3px;border-bottom:1px solid #c5cece;text-align:right}th:first-child,td:first-child{text-align:left}td.fail{color:#9d370d;font-weight:600}p{margin:10px 0 18px}aside{padding:16px 20px;border-left:4px solid #bf5c24;background:#fff1e6}nav{justify-content:start;flex-wrap:wrap;margin-top:20px}summary{cursor:pointer}details{margin-top:12px}#key{font-size:14px;color:#405962}
@media(max-width:760px){main{padding:15px}section,header,figure{display:block}form,figure img,figcaption{width:100%}form{margin-bottom:24px}header nav{margin:8px 0 0}td,th{font-size:12px}nav{gap:14px}figcaption{padding:20px}}
</style><main><header><div><small>993 TURBO &nbsp; / &nbsp; GTS240 &nbsp; / &nbsp; PRIVATE STUDY</small><h1>Electric climate at idle</h1></div><nav><a href="Vehicle.usdz">Full twin</a><a href="Frunk.usdz">Cutaway</a><a href="README.md">Report</a></nav></header>
<figure><img id="image" src="Placement.png" alt="Frunk layout with the blue inlet at the front and the coil on the vehicle left"><figcaption>
<small>OUTDOOR AIR &nbsp; / &nbsp; OPEN PORT SCENARIO</small><div id="air" aria-live="polite"></div>
<button id="switch">Isolate the ducts</button></figcaption></figure>
<section><form id="controls">
<label>Outdoor fan curve<select id="fan"><option value="VA15">VA15 · higher pressure</option><option value="VA11">VA11 · comparison</option></select></label>
<label>Pressure loss<select id="loss"><option>central</option><option>low</option><option>high</option></select></label>
<label>Heating scenario<select id="cycle"><option value="reference">45% to glass</option><option value="screen">65% to glass</option><option value="screen_frost">65% · lower COP and pauses</option></select></label>
<label>Air cooling across the outdoor coil<select id="drop_K"><option value="10">10 K</option><option value="5">5 K</option></select></label>
<label>Charging reserve<select id="reserve_A"><option value="0">0 A</option><option value="10">10 A</option></select></label></form>
<article><h2>Windscreen clearing time</h2><div id="results" aria-live="polite"></div>
<p id="key">Each row gives available alternator output and other vehicle loads. Pump current is limited by both the electrical budget and outdoor heat transfer. Times cover ice melt and interior drying on a 0.9 m² patch. “Over 1 h” means the test ended without clearing.</p>
<aside>Keep independent windscreen heat. Hot-idle output is unknown. The original belt geometry aligns in the model. The replacement drive still needs measured offsets.</aside>
<details><summary>Model boundaries</summary><p>The picture shows the VA15 reservation. Changing fan curves tests the same ducts. Assume open, sealed ports. Both ducts intersect the 964 comparison scan. No openings were cut. The 240 A rating does not establish hot-idle output. Reference COP is 2.4. Frost stress uses COP 1.8 and three minutes without heat every twenty minutes.</p></details></article></section>
<nav><a href="idle_targets.csv">20-minute targets</a><a href="coupled_defrost.csv">Winter runs</a><a href="loads.csv">Electrical loads</a><a href="drive.md">Belt checks</a><a href="donor.csv">Scan checks</a></nav>
</main><script>
const points=WINTERS, curves=FANS, el=id=>document.getElementById(id);
function update(){
 const rows=points.filter(r=>Array.from(document.querySelectorAll('select')).every(s=>r[s.id]===s.value));
 const f=curves[el('fan').value][el('loss').value];
 el('air').innerHTML='<b>'+Math.round(f.air_m3h)+' m³/h</b>'+Math.round(f.pressure_Pa)+' Pa at the operating point · '+f.fan_A.toFixed(1)+' A fan current<p>Full cooling calls for 758 m³/h. This scenario is '+Math.abs(Math.round(f.air_m3h-757.81))+' m³/h '+(f.air_m3h>=757.81?'above':'below')+' that target.</p>';
 let out='<table><thead><tr><th>Output / loads</th><th>Pump</th><th>−5 °C</th><th>−12 °C</th></tr></thead><tbody>';
 for(const run of ['idle','loaded_idle','driving']){
   const [a,b]=rows.filter(r=>r.operation===run);
   out+='<tr><td>'+a.source_A+' / '+a.other_A+' A</td><td>'+Number(a.pump_ceiling_A).toFixed(1)+' A</td>';
   for(const r of [a,b])out+=r.both_s?'<td>'+(r.both_s/60).toFixed(1)+' min</td>':'<td class="fail">Over 1 h</td>';
   out+='</tr>';
 }
 const aux=Number(rows[0].aux_A);
 el('results').innerHTML=out+'</tbody></table><p>At full compressor power, the car needs <strong>'+(115+aux)+' A</strong> under normal loads and <strong>'+(140+aux)+' A</strong> under heavy loads, before any reserve. Includes '+aux+' A for HVAC auxiliaries.</p>';
}
el('controls').onchange=update;
el('switch').onclick=()=>{const solo=el('image').src.endsWith('Placement.png');
 el('image').src=solo?'Ducts.png':'Placement.png';
 el('image').alt=solo?'Blue intake, grey fan, orange coil and coral downward discharge':'Front luggage compartment layout';
 el('switch').textContent=solo?'Show in the car':'Isolate the ducts';};
update()</script></html>"""
Path('index.html').write_text(page.replace('WINTERS',json.dumps(data)).replace('FANS',json.dumps(flow)))
