"use strict";
const $=id=>document.getElementById(id);
const pages={overview:"Overview",eta:"Delivery ETA",risk:"Cancellation risk",support:"Support assistant",customers:"Customer intelligence",evaluation:"Evaluation & safety"};
const endpoints={eta:"/predict/eta",risk:"/predict/cancel-risk"};
const defaults={city:"Delhi",restaurant_id:12,order_ts:"2026-04-08T20:30",distance_km:4.8,rider_load:2,items:3,order_value_inr:710,weather:"rain",payment_mode:"upi",promo_used:0};
let draft={...defaults},history=[],results={},userId=1,sequence=0;
function node(tag,text,cls){const n=document.createElement(tag);if(text!==undefined)n.textContent=text;if(cls)n.className=cls;return n}
function add(p,tag,text,cls){const n=node(tag,text,cls);p.append(n);return n}
function card(p,title){const s=add(p,"section",undefined,"card");add(s,"h2",title);return s}
function button(p,name,fn,cls){const b=add(p,"button",name,cls);b.type="button";b.onclick=fn;return b}
function error(p,e){const n=add(p,"p",e.message,"error");n.setAttribute("role","alert")}
async function api(path,payload){const res=await fetch(path,{method:payload===undefined?"GET":"POST",headers:payload===undefined?{}:{"Content-Type":"application/json"},body:payload===undefined?undefined:JSON.stringify(payload),signal:AbortSignal.timeout(45000)});let data=await res.json();if(!res.ok){const msg=Array.isArray(data.detail)?data.detail.map(e=>e.loc.slice(1).join(" ")+": "+e.msg).join(". "):data.detail;throw Error(msg||("HTTP "+res.status))}return data}
function jsonDetails(p,data,title="API response"){const d=add(p,"details");add(d,"summary",title);add(d,"pre",JSON.stringify(data,null,2))}
function formField(grid,k,label,options){let box=add(grid,"div",undefined,"field");let l=add(box,"label",label);l.htmlFor=k;let f=add(box,options?"select":"input");f.id=k;f.name=k;
 if(options){for(const [v,t] of options)f.add(new Option(t,v))}else if(k==="order_ts")f.type="datetime-local";else{f.type="number";f.step=["distance_km","order_value_inr"].includes(k)?"any":"1";f.min=k==="rider_load"?"0":f.step==="1"?"1":"0.000001"}
 f.value=draft[k]??"";f.required=!["distance_km","rider_load"].includes(k);f.oninput=()=>draft[k]=f.value;return f}
const pairs=arr=>arr.map(x=>[x,x]);
async function showCostSimulator(main) {
  const panel = card(main, "Cancellation cost simulator");
  const status = add(panel, "p", "Loading test orders…");
  try {
    const data = await api("/api/cancellation-scenarios");
    status.textContent = "Compare contact rules across " + data.orders.toLocaleString("en-IN") +
      " synthetic test orders. Each false alarm costs ₹" + data.false_alarm_cost +
      " and each missed cancellation costs ₹" + data.missed_cost + " in this scenario.";
    const label = add(panel, "label", "Simulated contact threshold");
    label.htmlFor = "contact-threshold";
    const slider = add(panel, "input");
    Object.assign(slider, {id: label.htmlFor, type: "range", min: 0, max: 100, step: 1, value: data.deployed});
    const controls = add(panel, "div", undefined, "actions");
    for (const percent of new Set([50, data.deployed])) {
      button(controls, percent + "%" + (percent === data.deployed ? " · deployed" : ""), () => {
        slider.value = percent;
        update();
      });
    }
    const result = add(panel, "div", undefined, "wide");
    result.setAttribute("aria-live", "polite");
    function update() {
      const scenario = data.scenarios[Number(slider.value)];
      const baseline = data.scenarios[data.deployed];
      slider.setAttribute("aria-valuetext", scenario.percent + " percent");
      result.replaceChildren();
      const table = add(result, "table");
      const head = add(add(table, "thead"), "tr");
      for (const title of ["Test-set outcome", "Simulated · " + scenario.percent + "%", "Deployed · " + baseline.percent + "%"]) {
        add(head, "th", title).scope = "col";
      }
      const rows = add(table, "tbody");
      for (const [key, title] of [["flagged","Orders flagged"],["false_alarms","False alarms"],
          ["missed","Missed cancellations"],["cost_per_1000","Cost per 1,000 orders"]]) {
        const row = add(rows, "tr");
        add(row, "th", title).scope = "row";
        for (const value of [scenario[key], baseline[key]]) {
          add(row, "td", (key === "cost_per_1000" ? "₹" : "") + value.toLocaleString("en-IN"));
        }
      }
    }
    slider.addEventListener("input", update);
    update();
  } catch (err) {
    status.remove();
    error(panel, err);
  }
}

function predictPage(m,id){const grid=add(m,"div",undefined,"grid"),s=card(grid,"Order details"),out=card(grid,"Prediction result");
 if (id === "risk") showCostSimulator(m);
 const form=add(s,"form"),g=add(form,"div",undefined,"fields");
 const fields=[["city","City",pairs(["Delhi","Bengaluru","Mumbai","Hyderabad","Pune"])],["restaurant_id","Restaurant ID"],["order_ts","Local order time"],["distance_km","Distance (km)"],["rider_load","Current rider load"],["items","Basket items"],["order_value_inr","Basket value (₹)"],["weather","Weather",[["clear","Clear"],["rain","Rain"],["heavy_rain","Heavy rain"]]],["payment_mode","Payment",[["upi","UPI"],["card","Card"],["cod","Cash on delivery"],["wallet","Wallet"]]],["promo_used","Promotion",[["0","No promotion"],["1","Promotion applied"]]]];
 const inputs=Object.fromEntries(fields.map(([k,l,o])=>[k,formField(g,k,l,o)]));
 const raw=add(form,"details");add(raw,"summary","Edit request as JSON");const wrap=add(raw,"label");const use=add(wrap,"input");use.type="checkbox";wrap.append(" Use JSON input");const text=add(raw,"textarea");text.setAttribute("aria-label","Order request JSON");text.value=JSON.stringify(draft,null,2);use.onchange=()=>{for(const f of Object.values(inputs))f.disabled=use.checked;if(use.checked)text.value=JSON.stringify(read(),null,2)};
 function read(){return Object.fromEntries(fields.map(([k])=>[k,inputs[k].value===""?null:(["city","order_ts","weather","payment_mode"].includes(k)?inputs[k].value:Number(inputs[k].value))]))}
 const actions=add(form,"div",undefined,"actions");const submit=add(actions,"button","Run prediction","primary");button(actions,"Reset example",()=>{draft={...defaults};delete results[id];render()});out.setAttribute("aria-live","polite");
 function show(r){out.replaceChildren();add(out,"h2","Prediction result");if(!r){add(out,"p","Run the example or change the order details.");return}add(out,"div",id==="eta"?r.eta_minutes.toFixed(1)+" min":(100*r.cancel_probability).toFixed(1)+"%","big accent");add(out,"p",id==="eta"?"Estimated time from checkout to delivery.":(r.flag?"Flagged for proactive contact.":"Below the contact threshold.")+" Threshold: "+(100*r.threshold).toFixed(0)+"%.");if (id === "eta" && r.interval) {
   const range = r.interval;
   add(out, "h3", "Estimated delivery range");
   add(out, "p", Math.floor(range.lower) + "–" + Math.ceil(range.upper) + " min · " +
     Math.round(range.target_coverage * 100) + "% target coverage");
   if (range.distance_group === "unknown") add(out, "small", "Distance is missing, so this estimate has a wider range.");
 }add(out,"small","Model version "+r.model_version);jsonDetails(out,r)}
 show(results[id]);form.onsubmit=async e=>{e.preventDefault();submit.disabled=true;submit.textContent="Predicting…";try{const payload=use.checked?JSON.parse(text.value):read();const r=await api(endpoints[id],payload);results[id]=r;show(r)}catch(e){show(null);error(out,e)}finally{submit.disabled=false;submit.textContent="Run prediction"}}}
function supportPage(m){const g=add(m,"div",undefined,"grid"),s=card(g,"Ask support"),out=card(g,"Conversation");const f=add(s,"form");const field=add(f,"div",undefined,"field");const lab=add(field,"label","Request type");lab.htmlFor="mode";const mode=add(field,"select");mode.id="mode";mode.add(new Option("Ask about policy","ask"));mode.add(new Option("Offline policy lookup (demo)","demo"));mode.add(new Option("Classify a ticket","triage"));const label=add(field,"label","Question or ticket");label.htmlFor="question";const q=add(field,"textarea");q.id="question";q.required=true;q.maxLength=2000;q.placeholder="How long is a gift card valid?";const chips=add(f,"div",undefined,"chips");function suggested(){chips.replaceChildren();for(const t of mode.value!=="triage"?["How long is a gift card valid?","Can I combine two promo codes?"]:["My order is late","I was charged two times"])button(chips,t,()=>{q.value=t;q.focus()})}mode.onchange=suggested;suggested();const send=add(add(f,"div",undefined,"actions"),"button","Send","primary");out.setAttribute("aria-live","polite");function draw(){out.replaceChildren();add(out,"h2","Conversation");if(!history.length)add(out,"p","Ask a question to see the answer and its policy source.");for(const item of [...history].reverse()){let c=add(out,"article",undefined,"chat");add(c,"h3",item.q);add(c,"p",item.r.answer??("Ticket category: "+item.r.category.replaceAll("_"," ")));add(c,"small",item.r.sources?.length?"Source · "+item.r.sources.join(", "):item.r.refused?"Escalated to support":"Ticket triage");jsonDetails(c,item.r)}}draw();f.onsubmit=async e=>{e.preventDefault();if(!q.value.trim())return;send.disabled=true;try{let t=q.value.trim();const r=await api("/support/"+mode.value,{question:t});results.support=r;history.push({q:t,r});q.value="";draw()}catch(e){error(out,e)}finally{send.disabled=false}}}
function customersPage(m){const s=card(m,"Restaurant recommendations");add(s,"p","Choose a synthetic ratings-panel user to see five restaurants they have not rated.");const f=add(s,"form",undefined,"actions");const l=add(f,"label","Panel user ID");l.htmlFor="user";const inp=add(f,"input");inp.id="user";inp.type="number";inp.min=1;inp.max=3000;inp.required=true;inp.value=userId;const b=add(f,"button","Find restaurants","primary"),out=add(s,"div");out.setAttribute("aria-live","polite");f.onsubmit=async e=>{e.preventDefault();b.disabled=true;out.replaceChildren();try{const r=await api("/api/recommendations/"+Number(inp.value));userId=r.user_id;for(const item of r.recommendations){const row=add(out,"div",undefined,"line");add(row,"span","#"+item.restaurant_id+" · "+item.cuisine);add(row,"strong",item.predicted_rating.toFixed(2)+" / 5")}}catch(e){error(out,e)}finally{b.disabled=false}};f.requestSubmit();add(s,"p","Scores use item-based collaborative filtering on the separate restaurant ratings panel.","note");const c=card(m,"Customer segments and unusual baskets");add(c,"p","Review the three customer profiles and compare basket anomaly detectors on the injected anomalies.");const a=add(c,"a","Open customer intelligence report");a.href="#evaluation/partC_customer_intelligence"}
function drawReport(parent,source){
  parent.replaceChildren();const lines=source.split("\n");
  for(let i=0;i<lines.length;i++){const line=lines[i].trim();
    if(!line)continue;
    if(line.startsWith("```")){let code=[];while(++i<lines.length&&!lines[i].trim().startsWith("```"))code.push(lines[i]);add(parent,"pre",code.join("\n"));continue}
    if(line.startsWith("|")){const wide=add(parent,"div",undefined,"wide"),t=add(wide,"table");let first=true;
      for(;i<lines.length&&lines[i].trim().startsWith("|");i++){let cells=lines[i].trim().replace(/^\||\|$/g,"").split("|").map(s=>s.trim());if(cells.every(s=>/^:?-+:?$/.test(s)))continue;let row=add(t,"tr");for(let cell of cells)add(row,first?"th":"td",cell);first=false}i--;continue}
    if(/^#+ /.test(line)){add(parent,"h3",line.replace(/^#+ /,""));continue}
    add(parent,"p",line);
  }
}

async function evalPage(m,which){const token=sequence;const g=add(m,"div",undefined,"grid");const c=card(g,"Evaluation reports");const status=card(g,"Session evidence");add(status,"p","Latest successful responses from this browser session.");const docs=add(status,"a","API schema","api-link");docs.href="/openapi.json";docs.target="_blank";docs.rel="noopener";if(Object.keys(results).length)jsonDetails(status,results,"View session responses");else add(status,"small","Run a prediction or ask a support question to record a response.");try{let reports=await api("/api/reports");if(token!==sequence)return;const names=Object.keys(reports);const label=add(c,"label","Report");label.htmlFor="report";const select=add(c,"select");select.id="report";for(let id of names)select.add(new Option(reports[id].split("\n")[0].replace(/^# /,""),id));select.value=names.includes(which)?which:names[0];const body=add(c,"div",undefined,"report");select.onchange=()=>drawReport(body,reports[select.value]);select.onchange()}catch(e){error(c,e)}}
function render(){sequence++;let [id,which]=location.hash.slice(1).split("/");if(!Object.hasOwn(pages,id))id="overview";const m=$("main");m.replaceChildren();m.className=id==="overview"?"overview":"";const nav=$("nav");nav.replaceChildren();for(const [k,name] of Object.entries(pages)){const a=add(nav,"a",name);a.href="#"+k;if(k===id)a.setAttribute("aria-current","page")}if(id==="overview"){const frame=add(m,"iframe");frame.title="Operations overview and order explorer";frame.src="/ui/explorer/index.html";frame.onload=()=>{try{const root=frame.contentDocument.body;new ResizeObserver(()=>frame.style.height=(root.offsetHeight+12)+"px").observe(root)}catch{}};return}
add(m,"h1",pages[id]);const desc={eta:"Estimate how long an order will take to arrive.",risk:"Score the likelihood of cancellation at checkout.",support:"Retrieve a fictional help-centre policy or route a customer ticket.",customers:"Explore customer behaviour and restaurant preferences.",evaluation:"Inspect held-out model results, fairness checks and support evaluations."};add(m,"p",desc[id]);if(endpoints[id])predictPage(m,id);else if(id==="support")supportPage(m);else if(id==="customers")customersPage(m);else evalPage(m,which)}
window.addEventListener("hashchange",render);render();api("/health").then(r=>{const ok=r.status==="ok";$("health").dataset.state=ok?"ok":"down";$("health").textContent=ok?"Service online":"Check service"}).catch(()=>{$("health").dataset.state="down";$("health").textContent="Service unavailable"});
