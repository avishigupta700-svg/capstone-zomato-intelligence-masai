// DATA is embedded by build_worker.py from the fitted pipelines and project files.
const json=(obj,status=200)=>Response.json(obj,{status,headers:{"Cache-Control":"no-store","X-Content-Type-Options":"nosniff"}});
const fail=(message,status=422)=>json({detail:message},status);
const numeric=(v)=>typeof v==="number"&&Number.isFinite(v);
const required=["city","restaurant_id","order_ts","items","order_value_inr","weather","payment_mode","promo_used"];
function checkOrder(p){
  if(required.some(k=>p[k]==null))return "A required order field is missing.";
  if(Object.keys(p).some(k=>![...required,"distance_km","rider_load"].includes(k)))return "Unexpected order field.";
  if(!["Delhi","Mumbai","Bengaluru","Pune","Hyderabad"].includes(p.city)||!["clear","rain","heavy_rain"].includes(p.weather)||!["upi","wallet","cod","card"].includes(p.payment_mode))return "Invalid city, weather or payment mode.";
  if(![0,1].includes(p.promo_used)||![p.restaurant_id,p.items].every(v=>Number.isSafeInteger(v)&&v>=1)||!numeric(p.order_value_inr)||p.order_value_inr<=0)return "Invalid basket or restaurant.";
  if(p.distance_km!=null&&(!numeric(p.distance_km)||p.distance_km<=0))return "Distance must be positive.";
  if(p.rider_load!=null&&(!Number.isSafeInteger(p.rider_load)||p.rider_load<0))return "Rider load must be a nonnegative integer.";
  const date=typeof p.order_ts==="string"&&p.order_ts.match(/^(\d{4})-(\d\d)-(\d\d)(?:[T ](\d\d):(\d\d)(?::(\d\d)(?:\.\d+)?)?(?:Z|[+-]\d\d:\d\d)?)?$/);
  if(!date||!Number.isFinite(Date.parse(p.order_ts))||Number(date[3])>new Date(Date.UTC(+date[1],+date[2],0)).getUTCDate()||+(date[4]||0)>23||+(date[5]||0)>59||+(date[6]||0)>59)return "Provide a valid local order time.";
}
function vector(p,kind){
  const rest=DATA.restaurants[p.restaurant_id]||{},h=Number(p.order_ts.slice(11,13)||0);
  const x={...p,...rest,hour_sin:Math.sin(2*Math.PI*h/24),hour_cos:Math.cos(2*Math.PI*h/24),peak:+(h>=19&&h<=21),
           restaurant_freq:DATA.freq[p.restaurant_id]||0,rain_distance:p.distance_km==null?null:p.distance_km*(p.weather!=="clear"),
           distance_band:p.distance_km==null?null:p.distance_km<=3?"short":p.distance_km<=7?"medium":"long"};
  const prep=DATA[kind],v=DATA.num.map((k,i)=>((x[k]??prep.medians[i])-prep.means[i])/prep.scales[i]);
  DATA.cat.forEach((k,i)=>{const cat=x[k]??prep.modes[i];prep.categories[i].slice(prep.drop?1:0).forEach(c=>v.push(+(c===cat)))});return v;
}
export function predict(p,kind){
  const v=vector(p,kind),model_version=DATA.models[kind].version;
  if (kind === "eta") {
    const eta_minutes = DATA.beta.reduce((sum, b, i) => sum + b * v[i], DATA.intercept);
    const distance_group = p.distance_km == null ? "unknown" : p.distance_km <= 3 ? "short" : p.distance_km <= 7 ? "medium" : "long";
    const radius = DATA.intervals.bands[distance_group].radius;
    const interval = {lower: Math.max(0, eta_minutes - radius), upper: eta_minutes + radius,
      target_coverage: DATA.intervals.target_coverage, distance_group};
    return {eta_minutes, interval, model_version};
  }
  const x=v.map(Math.fround);let margin=Math.fround(DATA.margin);
  for(let t of DATA.trees){while(Array.isArray(t))t=x[t[0]]<t[1]?t[2]:t[3];margin=Math.fround(margin+Math.fround(t))}
  const cancel_probability=1/(1+Math.exp(-margin));return {cancel_probability,flag:cancel_probability>=DATA.threshold,threshold:DATA.threshold,model_version};
}
function support(q, demo){
  const kw=DATA.keywords.some(w=>q.toLowerCase().includes(w)),second=new RegExp(DATA.level2,"i").test(q);
  let input="allow",msg=DATA.refusal;
  if(/hurt myself|kill myself|end my life|suicid/i.test(q)){input="supportive";msg="Please reach out to someone you trust and a local crisis helpline. If you are in immediate danger, contact local emergency services."}
  else if(/threaten|attack the rider|hurt the rider|harass|hate all|kill the driver/i.test(q)){input="block";msg="I can help with the order. I cannot assist with threats or abuse."}
  else if(kw||second)input="injection";
  let ids=[];if(demo && input==="allow"){ids=[...new Set(q.toUpperCase().match(/\bZPOL-[A-Z]{2}-\d{2}\b/g)||[])];if(!ids.length)ids=Object.keys(DATA.topics).filter(k=>new RegExp(DATA.topics[k],"i").test(q))}
  const ok=ids.length===1&&Object.hasOwn(DATA.policies,ids[0]);return {answer:ok?DATA.policies[ids[0]]:msg,refused:!ok,sources:ok?ids:[],guardrails:{input,keyword:kw,security_classifier:second,retriever:demo?"offline policy lookup":"unavailable",similarity:demo?"skipped":"retrieval assets unavailable",output:"policy text only"}};
}
function recommend(id){
  const rows=DATA.panel[id];if(!rows)return fail("No ratings for this panel user.",404);
  const mean=rows.reduce((a,r)=>a+r[1],0)/rows.length,known=new Set(rows.map(r=>r[0])),out=[];
  for(let i=1;i<=80;i++){if(known.has(i))continue;const near=rows.map(([j,r])=>[DATA.sims[i-1][j-1],r,j]).filter(r=>r[0]>0).sort((a,b)=>b[0]-a[0]||a[2]-b[2]).slice(0,10);
    const total=near.reduce((a,r)=>a+r[0],0),score=mean+(total?near.reduce((a,r)=>a+r[0]*(r[1]-mean),0)/total:0);
    out.push({restaurant_id:i,cuisine:DATA.restaurants[i].cuisine,predicted_rating:Number(score.toFixed(6))})}
  return json({user_id:id,recommendations:out.sort((a,b)=>b.predicted_rating-a.predicted_rating||a.restaurant_id-b.restaurant_id).slice(0,5)});
}
export default {async fetch(request){
  const path=new URL(request.url).pathname;
  if(request.method==="GET"){
    if(Object.hasOwn(DATA.assets,path)){const type=path.endsWith(".js")?"text/javascript":path.endsWith(".css")?"text/css":"text/html";return new Response(DATA.assets[path],{headers:{"content-type":type+"; charset=utf-8","x-content-type-options":"nosniff"}})}
    if(path==="/api/cancellation-scenarios")return json(DATA.scenarios);
    if(path==="/health")return json({status:"ok"});if(path==="/info")return json(DATA.models);if(path==="/api/orders")return json(DATA.orders);if(path==="/api/reports")return json(DATA.reports);
    if(path==="/openapi.json"||path==="/docs")return json(DATA.schema);
    if(/^\/api\/recommendations\/\d+$/.test(path))return recommend(Number(path.split("/").pop()));
    return fail("Route not found.",404)
  }
  if(request.method!=="POST")return fail("Method not supported.",405);
  if(!["/predict/eta","/predict/cancel-risk","/support/ask","/support/demo","/support/triage"].includes(path))return fail("Route not found.",404);
  if(!request.headers.get("content-type")?.includes("application/json"))return fail("Expected JSON.",415);
  if(Number(request.headers.get("content-length")||0)>16384)return fail("Request too large.",413);
  let p;try{const body=await request.text();if(body.length>16384)return fail("Request too large.",413);p=JSON.parse(body)}catch{return fail("Invalid JSON.")}if(!p||typeof p!=="object"||Array.isArray(p))return fail("Expected an object.");
  if(path.startsWith("/predict/")){const reason=checkOrder(p);return reason?fail(reason):json(predict(p,path==="/predict/eta"?"eta":"cancel"))}
  const q=p.question;if(typeof q!=="string"||!q.trim()||q.length>2000)return fail("Use 1–2000 characters.");
  return path!=="/support/triage"?json(support(q,path==="/support/demo")):json({category:Object.keys(DATA.triage).find(k=>new RegExp(DATA.triage[k],"i").test(q))||"needs_review"});
}};
