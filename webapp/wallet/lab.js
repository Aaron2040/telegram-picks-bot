
"use strict";
const $=id=>document.getElementById(id);
const text=(id,t)=>$(id).textContent=t;
const teams={live:"Atlético Norte · Deportivo Sur",pre:"Costa Azul · Estrella Roja"};
const statusNames={other:"Mercado distinto",suspended:"Suspendido",missing:"Sin cobertura",stale:"Sin confirmar"};
let eventId="live",snapshot,busy=false;
async function request(action,extra={}){
  const response=await fetch("/simulate",{method:"POST",headers:{"Content-Type":"application/json"},
    body:JSON.stringify({uid:$("uid").value,event:eventId,action,...extra})});
  if(!response.ok)throw Error();
  return response.json();
}
function display(s){
  snapshot=s;
  text("balance",s.balance+" créditos");
  text("access",s.full?"Pase activo":"Por jugada");
  document.querySelectorAll("nav button").forEach(b=>b.setAttribute("aria-pressed",b.dataset.event===eventId));
  text("teams",teams[eventId]);
  text("match",eventId==="live"?"● EN VIVO · 63′ · 1–1":"PREPARTIDO · En 2 horas");
  text("market",eventId==="live"?"Fútbol · Total de goles":"Fútbol · Resultado final");
  $("books").innerHTML=s.rows.map(r=>`<div class="line">${r.name}<b class="${r.odds?"ok":""}">${r.odds?"Activa · "+r.odds.toFixed(2):statusNames[r.status]}</b></div>`).join("");
  s.received=Date.now();
  stamp(s.age);
  text("tip",s.tip||"");
  $("scenario").value=s.scenario;
  $("buy").disabled=!!s.tip||!s.available||s.balance<5;
  text("buy",s.tip?(s.full?"Incluida en el pase":"Ya desbloqueada"):!s.available?"Sin oferta confirmada":s.balance<5?"Saldo insuficiente":"Revisar · 5 créditos");
  text("notice",s.note);
  $("history").innerHTML=s.history.map(([id,cost,price,at])=>`<div class="line">${teams[id]}<br>${new Date(at*1000).toLocaleString("es")} · ${price.toFixed(2)}<b>−${cost}</b></div>`).join("")||"<p>Sin movimientos.</p>";
}
function stamp(age){
  text("stamp",`Lectura de hace ${age} s · Ventana de ${snapshot.ttl} s · Versión ${snapshot.version}`);
}
setInterval(()=>{
  if(!snapshot||busy||$("sheet").open||document.hidden)return;
  const age=snapshot.age+Math.floor((Date.now()-snapshot.received)/1000);
  stamp(age);
  if(age>=snapshot.ttl&&snapshot.scenario!=="stale")load("poll");
},1000);
async function load(action="view",scenario){
  if(busy)return;
  busy=true;
  const controls=document.querySelectorAll("button:not(#buy),select");
  controls.forEach(el=>el.disabled=true);
  $("buy").disabled=true;
  try{
    if(action==="buy"&&scenario)await request("change",{scenario});
    const result=await request(action==="poll"?"view":action,{scenario,version:snapshot?.version});
    if(action==="poll")result.note=snapshot.note;
    display(result);
  }catch{
    snapshot=null;
    text("notice","No se pudo consultar el servidor local. Vuelve a consultar antes de continuar.");
  }finally{controls.forEach(el=>el.disabled=false);busy=false}
}
$("uid").onchange=()=>load();
$("refresh").onclick=()=>load();
$("reset").onclick=()=>load("reset");
$("scenario").onchange=e=>load("change",e.target.value);
document.querySelectorAll("nav button").forEach(b=>b.onclick=()=>{eventId=b.dataset.event;load()});
$("buy").onclick=()=>{
  const row=snapshot.rows.find(r=>r.odds);
  text("summary",`${teams[eventId]} · ${row.name} · Cuota ${row.odds.toFixed(2)}. Se verificará de nuevo antes del descuento.`);
  $("race").value="";
  $("race").options[2].value=snapshot.scenario==="changed"?"open":"changed";
  $("sheet").showModal();
};
$("cancel").onclick=()=>$("sheet").close();
$("confirm").onclick=()=>{$("sheet").close();load("buy",$("race").value)};
const sliders=[["leagues","Ligas",1,12,1],["markets","Mercados",1,8,3],["regions","Regiones",1,6,2],["live","Horas en vivo",0,24,4],["pre","Horas de previa",0,24,0]];
$("ranges").innerHTML=sliders.map(([id,label,min,max,v])=>`<label>${label}<output id="${id}Out"></output><input id="${id}" type="range" min="${min}" max="${max}" value="${v}"></label>`).join("");
function estimate(){
  const [l,m,r,live,pre]=sliders.map(([id])=>{text(id+"Out",$(id).value);return Number($(id).value)});
  const units=l*m*r*(90*live+60*pre)*30;
  const plan=[[500,0],[20000,30],[100000,59],[5000000,119],[15000000,249]].find(([limit])=>limit>=units);
  text("units",units.toLocaleString("es-PE"));
  text("plan",plan?`US$${plan[1]}`:"Consultar");
  text("price",plan?`US$${plan[1]+12}`:"Consultar");
}
$("ranges").oninput=estimate;
estimate();
load();

