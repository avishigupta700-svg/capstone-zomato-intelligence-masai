const el=id=>document.getElementById(id);
const months=['January','February','March','April'];
const fmt=new Intl.NumberFormat('en-IN');
const dateLabel=s=>new Date(s.slice(0,10)+'T00:00:00Z').toLocaleDateString('en-GB',{day:'numeric',month:'short',timeZone:'UTC'});
let all=[],selected=[],visible=[],page=0;
const flagged=r=>r[9]>=.56;
function filter(){
  selected=all.filter(r=>(el('city').value==='All cities'||r[1]===el('city').value)&&r[2].startsWith(el('month').value));
  const n=selected.length,avg=fn=>n?selected.reduce((s,r)=>s+fn(r),0)/n:0;
  el('s0').textContent=fmt.format(n);el('s1').innerHTML=avg(r=>r[7]).toFixed(1)+' <em>min</em>';el('s2').innerHTML=avg(r=>Math.abs(r[8]-r[7])).toFixed(2)+' <em>min</em>';el('s3').textContent=fmt.format(selected.filter(flagged).length);
  const cities={};selected.forEach(r=>cities[r[1]]=(cities[r[1]]||0)+1);
  el('bars').innerHTML=Object.entries(cities).sort((a,b)=>b[1]-a[1]).map(([c,v])=>'<div class="barrow"><span>'+c+'</span><div class="track"><div class="fill" style="width:'+100*v/n+'%"></div></div><b>'+Math.round(100*v/n)+'%</b></div>').join('');
  plot();search();
}
function plot(){
  const daily={};selected.forEach(r=>{const key=r[2].slice(0,10);daily[key]=(daily[key]||0)+1});
  const start=el('month').value||'2026-01',end=el('month').value||'2026-04',endTime=Date.UTC(2026,Number(end.slice(-2)),0);
  const points=[];for(let t=Date.parse(start+'-01T00:00:00Z');t<=endTime;t+=86400000){const k=new Date(t).toISOString().slice(0,10);points.push([k,daily[k]||0])}
  let canvas=document.createElement('canvas');canvas.setAttribute('role','img');canvas.setAttribute('aria-label','Daily test orders from '+dateLabel(points[0][0])+' to '+dateLabel(points.at(-1)[0])+', peak '+Math.max(...points.map(p=>p[1]))+' orders.');el('plot').replaceChildren(canvas);
  const w=canvas.clientWidth||480,h=194,z=window.devicePixelRatio||1;canvas.width=w*z;canvas.height=h*z;let g=canvas.getContext('2d');g.scale(z,z);g.font='12px Inter,Arial,sans-serif';g.fillStyle='#696969';
  const l=30,r=w-8,b=h-24,top=10,max=Math.max(4,Math.ceil(Math.max(...points.map(p=>p[1]))/4)*4);
  for(let i=0;i<=4;i++){const y=b-(b-top)*i/4;g.beginPath();g.strokeStyle='#e8e8ec';g.moveTo(l,y);g.lineTo(r,y);g.stroke();g.fillText(String(max*i/4),1,y+4)}
  const x=i=>l+(r-l)*i/(points.length-1),y=v=>b-(b-top)*v/max;
  const path=new Path2D();points.forEach((p,i)=>i?path.lineTo(x(i),y(p[1])):path.moveTo(x(i),y(p[1])));const area=new Path2D(path);area.lineTo(r,b);area.lineTo(l,b);area.closePath();let grad=g.createLinearGradient(0,top,0,b);grad.addColorStop(0,'#E2374433');grad.addColorStop(1,'#E2374400');g.fillStyle=grad;g.fill(area);g.strokeStyle='#E23744';g.lineWidth=2.5;g.lineJoin='round';g.stroke(path);
  g.fillStyle='#696969';[0,.33,.66,1].forEach((f,i)=>{let ix=Math.round(f*(points.length-1));g.textAlign=i===3?'right':i===0?'left':'center';g.fillText(dateLabel(points[ix][0]),x(ix),h-4)});
}
function search(){page=0;let query=el('query').value.trim().replace(/^#/,'');visible=selected.filter(r=>String(r[0]).includes(query)&&(!el('risk').value||flagged(r)===(el('risk').value==='flag')));render();}
function render(){const subset=visible.slice(page*7,page*7+7);el('rows').innerHTML=subset.map(r=>'<tr><td><button data-order="'+r[0]+'">#'+r[0]+'</button></td><td>'+r[1]+'</td><td>'+dateLabel(r[2])+'</td><td>'+r[8].toFixed(1)+' min</td><td>'+(r[9]*100).toFixed(1)+'%</td><td><span class="pill '+(flagged(r)?'hot':'')+'">'+(flagged(r)?'Flagged':'Below threshold')+'</span></td></tr>').join('')||'<tr><td colspan="6">No matching orders. Try another ID or risk filter.</td></tr>';el('prev').disabled=page===0;el('next').disabled=(page+1)*7>=visible.length;el('range').textContent=visible.length?(page*7+1)+'–'+Math.min(visible.length,(page+1)*7)+' of '+fmt.format(visible.length)+' orders':'0 orders';}
function detail(id){const r=all.find(row=>row[0]===id);el('dTitle').textContent='Order #'+id;el('dDate').textContent=r[1]+' · '+r[2].slice(0,16);const fields={'Basket value':'₹'+fmt.format(r[4]),Items:r[5],Distance:r[3]===null?'Missing':r[3]+' km',Weather:r[6]?r[6].replace('_',' '):'Missing','Predicted delivery':r[8].toFixed(1)+' min','Recorded delivery':r[7]+' min','Cancellation risk':(100*r[9]).toFixed(1)+'%','Model decision':flagged(r)?'Flagged for contact':'Below threshold','Recorded outcome':r[10]?'Cancelled':'Completed'};el('dl').innerHTML=Object.entries(fields).map(([a,b])=>'<div><dt>'+a+'</dt><dd>'+b+'</dd></div>').join('');el('detail').showModal();}
async function init(){const res=await fetch('/api/orders');if(!res.ok)throw Error();all=await res.json();for(const city of [...new Set(all.map(r=>r[1]))].sort())el('city').add(new Option(city,city));months.forEach((m,i)=>el('month').add(new Option(m+' 2026','2026-0'+(i+1))));el('city').onchange=el('month').onchange=filter;el('risk').onchange=el('query').oninput=search;el('prev').onclick=()=>{if(page>0){page--;render()}};el('next').onclick=()=>{if((page+1)*7<visible.length){page++;render()}};el('rows').onclick=e=>{const id=e.target.closest('button')?.dataset.order;if(id)detail(Number(id))};el('close').onclick=()=>el('detail').close();el('detail').onclick=e=>{if(e.target===el('detail'))el('detail').close()};el('message').hidden=true;el('dashboard').hidden=false;filter();new ResizeObserver(()=>plot()).observe(el('plot'))}
init().catch(()=>{el('message').hidden=false;el('message').textContent='Could not load the order snapshot. Refresh to try again.'});
