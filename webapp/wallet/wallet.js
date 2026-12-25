
"use strict";
const $=s=>document.querySelector(s);
const profile=$("#profile"), sheet=$("#sheet");
const products=[[10,25],[25,55],[60,120],[120,220],[0,350]].map(([credits,stars])=>({
  credits,stars,title:""
}));
const picks=["Atlético Norte · Deportivo Sur","Costa Azul · Estrella Roja"];
const results={};
const date=t=>new Date(t).toLocaleString(lang,{dateStyle:"medium",timeStyle:"short"});
const params=new URLSearchParams(location.search);
const demo=params.get("pick")==="live1"||location.protocol==="https:";
let canPreview=!demo||location.protocol!=="https:";
if(demo){
  profile.add(new Option("Mi cuenta","other"));
  profile.value="other";
  profile.disabled=true;
  profile.selectedOptions[0].textContent=location.protocol==="https:"?"Mi cuenta":"Prueba";
}
let scope="";
const direct=demo&&location.protocol==="https:";
const key=()=>(demo?"luckyguy.live.demo.":"luckyguy.demo.1.")+scope+profile.value;
const read=()=>JSON.parse(localStorage.getItem(key()))||{balance:demo?10:0,end:0,orders:[],owned:[]};
const active=s=>s.end>Date.now();
const save=s=>{localStorage.setItem(key(),JSON.stringify(s));render()};
let tab=demo||location.hash==="#picks"||location.protocol==="https:"?"picks":"shop";

const regions={
  other:{country:"Sin región"},
  pe:{country:"Perú"},
  mx:{country:"México"},
  es:{country:"España"}
};
const fixture=i=>({phase:i?t.before:t.live,time:i?"20:30":"63′ · 1–1",market:t.result,tip:i?"X":t.win,price:i?"3,20":"1,87"});
const canSee=(state,i)=>state.owned.includes(i)||active(state);
function pickCard(s,name,i){
  const f=fixture(i);
  const open=canSee(s,i);
  return `<article class="item game">
    <div class="row phase"><span class="${i?"later":"live"}">${i?"◷":"●"} ${f.phase}</span><span>${f.time}</span></div>
    <h3>${name}</h3><small>⚽ · ${f.market}</small>
    ${open?`<div class="forecast"><div><small>${t.forecast}</small><b>${f.tip}</b></div><div><small>${t.price}</small><b>${f.price}</b></div></div>
    <small class="ok">${s.owned.includes(i)?t.unlocked:t.pass}</small>
    <p>${t.testGame} · ${t.sim}</p>
    ${canPreview?`<button class="full primary" data-books="${i}">${t.books}</button>`:""}`:
    `<div class="row muted"><span>${t.forecast} · ${t.price}</span><b>5 ${t.credits}</b></div>
    ${s.balance>=5?`<button class="full primary" data-pick="${i}">${t.unlock} · 5 ${t.credits}</button>`:
    `<button class="full" data-tab="shop">${t.shop}</button>`}`}
    </article>`;
}

let detected="",chosen="";
const normalize=s=>s.trim().normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase();
const selectedRegion=()=>chosen||(directory.countries.includes(detected)?detected:"");
function updateCountry(){
  $("#countryControl").hidden=!canPreview;
  $("#ipCredit").hidden=!canPreview||!detected;
  if(canPreview)showCountryButton($("#countryControl"),selectedRegion(),code=>{chosen=code;updateCountry()});
}
function showBooks(i){
  if(!canPreview||!canSee(read(),i)){sheet.close();render();return}
  modal(t.books,'<div id="listCountry"></div><div id="localResults"></div>');
  const root=$("#localResults");
  let request=0;
  async function load(){
    const id=++request;
    const current=()=>id===request&&sheet.open&&root.isConnected&&canSee(read(),i);
    const code=selectedRegion();
    showCountryButton($("#listCountry"),code,next=>{chosen=next;updateCountry();load()});
    root.classList.remove("confirming");
    root.innerHTML='<div role="status"></div>';
    if(!code){
      root.firstChild.textContent=(detected?countryName(detected)+" · "+t.invalid+" · ":"")+t.country+" ↑";
      return;
    }
    root.firstChild.className="catalogSpinner";
    root.firstChild.setAttribute("aria-busy","true");
    root.firstChild.setAttribute("aria-label",t.books+" · "+countryName(code));
    try{
      const res=await fetch("/national/"+code,{method:"POST",body:mini?.initData||"",cache:"no-store",referrerPolicy:"no-referrer"});
      if(res.status===403&&direct&&current()){await refreshMembership();throw Error()}
      if(!res.ok)throw Error();
      const items=await res.json();
      if(!current())return;
      const good=item=>item.sites.some(x=>x.checked);
      const order=(a,b)=>Number(good(b))-Number(good(a))||a.name.localeCompare(b.name,lang);
      items.sort(order);
      root.innerHTML='<input id="findSite" type="search"><div id="places" aria-live="polite"></div><small></small>';
      root.lastChild.textContent="🔞 "+t.age+" · "+t.limit;
      const box=$("#places"),input=$("#findSite");
      input.setAttribute("aria-label",t.find);
      // Swiss coverage is stored as two groups of cantons on the sites.
      const zones=site=>code==="CH"&&site.label?[site.label]:site.zones;
      const areas=new Set(directory.areas?.[code]||[]);
      for(const brand of items)for(const site of brand.sites)for(const zone of zones(site))areas.add(zone);
      let results=items;
      if(areas.size>1){
        const select=document.createElement("select");
        select.id="listArea";
        const all=regionLabels[lang]||regionLabels.en;
        select.setAttribute("aria-label",all+" · "+countryName(code));
        select.add(new Option(all,""));
        for(const zone of [...areas].sort((a,b)=>a.localeCompare(b,lang)))select.add(new Option(zone,zone));
        select.onchange=()=>{
          const region=select.value;
          results=region?items.map(brand=>({...brand,sites:brand.sites.filter(site=>zones(site).includes(region))}))
            .filter(brand=>brand.sites.length).sort(order):items;
          filter();
        };
        root.prepend(select);
      }
      function departure(brand,row){
        if(!current()||!box.isConnected||root.classList.contains("confirming"))return;
        const prompt=document.createElement("div");
        prompt.className="departure";
        const heading=document.createElement("strong");heading.textContent=brand.name;prompt.append(heading);
        const warning=document.createElement("p");warning.textContent=t.external+" "+t.limit;prompt.append(warning);
        for(const site of brand.sites){
          const link=new URL(site.url);
          if(link.protocol!=="https:"||link.username||link.password||link.port||link.search||link.hash)continue;
          const domain=link.hostname.replace(/^www\./,"");
          const open=document.createElement("button");
          open.className="full exitSite";open.title=domain;
          const coverage=document.createElement("b");
          coverage.textContent=[...site.zones,site.label].filter(Boolean).join(" · ")||countryName(code);
          const small=document.createElement("small");
          small.textContent=domain+" ↗"+(site.checked?"":" · "+t.pendingAccess);
          open.append(coverage,small);
          open.setAttribute("aria-label",t.open+" · "+coverage.textContent+" · "+domain);
          open.onclick=()=>{
            if(!current()||!prompt.isConnected)return;
            sheet.close();
            if(mini?.initData)mini.openLink(link.href);
            else window.open(link.href,"_blank","noopener,noreferrer");
          };
          prompt.append(open);
        }
        if(brand.sites.some(x=>x.source==="Operador")){
          const info=document.createElement("small");info.textContent=t.provider+" · "+t.pendingAccess;prompt.append(info);
        }
        const back=document.createElement("button");back.className="full";back.textContent=t.back;
        back.onclick=()=>{prompt.remove();root.classList.remove("confirming");row.focus()};
        prompt.append(back);root.prepend(prompt);root.classList.add("confirming");back.focus({preventScroll:true});
      }
      function filter(){
        box.replaceChildren();box.scrollTop=0;
        input.placeholder=t.find+" · "+results.length;
        let uncertain=false;
        for(const brand of results){
          const {name,icon,sites}=brand;
          if(!normalize(name+" "+sites.map(x=>[...x.zones,x.label,x.url].join(" ")).join(" ")).includes(normalize(input.value)))continue;
          if(!good(brand)&&!uncertain){
            uncertain=true;
            const tag=document.createElement("div");tag.className="unconfirmed";tag.textContent=t.pendingAccess;box.append(tag);
          }
          const row=document.createElement("button");row.className="site";row.type="button";
          row.title=sites.map(x=>new URL(x.url).hostname.replace(/^www\./,"")).join(" · ");
          row.setAttribute("aria-label",name);
          const label=document.createElement("span");label.className="brandName";label.textContent=name;
          const logo=document.createElement("span");logo.className="brandArt";logo.setAttribute("aria-hidden","true");
          row.append(logo,label);
          const initials=name.split(/\s+/).map(w=>w[0]).join("").slice(0,2).toUpperCase();
          logo.textContent=initials;
          if(icon&&/^data:image\/(png|jpeg|webp|x-icon|vnd.microsoft.icon);base64,/.test(icon)){
            const img=new Image();img.alt="";
            logo.style.setProperty("--mark",'url("'+icon+'")');
            img.onerror=()=>{logo.style.removeProperty("--mark");logo.textContent=initials};
            logo.replaceChildren(img);img.src=icon;
          }
          row.onclick=()=>departure(brand,row);box.append(row);
        }
        if(!box.childElementCount)box.textContent=t.searchEmpty;
      }
      input.oninput=filter;filter();
    }catch{
      if(!current())return;
      root.innerHTML='<button class="full" id="retry"></button>';root.firstChild.textContent=words.retry;root.firstChild.onclick=load;
    }
  }
  load();
}

document.addEventListener("visibilitychange",()=>{
  if(document.hidden&&sheet.open&&$("#localResults"))sheet.close();
});

let mini,panelState="",checkTimer,activeCheck;
function restrictPanel(state){
  finishJoinWait();
  panelState=state;
  canPreview=false;
  scope="";
  $("main").inert=true;
  $("main").hidden=true;
  for(const dialog of [$("#picker"),sheet]){
    if(dialog.open)dialog.close();
    dialog.replaceChildren();
  }
  $("#view").replaceChildren();
  $("#balance").textContent="";
  $("#access").textContent="";
  clearInterval(trialTimer);
  $("#trialClock")?.remove();
  if(!onboarding){
    $("#sessionStatus").textContent=words.terms[4];
    $("#sessionStatus").hidden=false;
    return;
  }
  onboarding.membership=state;
  showReturnScreen();
  window.scrollTo(0,0);
}
function scheduleMembership(){
  clearTimeout(checkTimer);
  if(direct&&panelState&&!document.hidden)checkTimer=setTimeout(refreshMembership,4000);
}
async function sessionData(app,signal){
  const res=await fetch("/session",{method:"POST",body:app.initData,cache:"no-store",signal});
  if(!res.ok)throw Object.assign(Error("Session"),{status:res.status});
  return res.json();
}
async function initialSession(app){
  const controller=new AbortController();
  const timeout=setTimeout(()=>controller.abort(),12000);
  try{
    try{
      return await sessionData(app,controller.signal);
    }catch(error){
      // One retry for a dropped connection or a gateway failure only.
      if(controller.signal.aborted||!(error instanceof TypeError||error.status>=500))throw error;
      await new Promise(resolve=>setTimeout(resolve,400));
      return await sessionData(app,controller.signal);
    }
  }finally{clearTimeout(timeout)}
}
async function refreshMembership(fresh=false){
  if(!direct||!panelState||document.hidden)return;
  clearTimeout(checkTimer);
  activeCheck?.abort();
  const check=activeCheck=new AbortController();
  const timeout=setTimeout(()=>check.abort(),12000);
  let next="unknown",session;
  try{
    if(fresh===true&&panelState==="outside"){
      session=await sessionData(mini,check.signal);
    }else{
      const response=await fetch("/panel/status",{method:"POST",body:mini.initData,
        cache:"no-store",referrerPolicy:"no-referrer",signal:check.signal});
      if(!response.ok)throw Error();
      const state=await response.json();
      if(activeCheck!==check)return;
      syncTrialTime(state);
      if(state.membership==="member"&&panelState!=="member"){
        session=await sessionData(mini,check.signal);
      }else if(["member","outside"].includes(state.membership))next=state.membership;
    }
    if(session){
      if(session.membership==="member"&&session.scope)next="member";
      else if(session.membership==="outside")next="outside";
    }
  }catch{
    // A failed verification must not leave a previously authorized panel open.
  }finally{clearTimeout(timeout)}
  if(activeCheck!==check)return;
  activeCheck=null;
  if(next==="member"&&panelState!=="member"){
    showMemberPanel(session);
    return next;
  }
  if(next!==panelState)restrictPanel(next);
  if(next==="member")$("main").inert=false;
  scheduleMembership();
  return next;
}
document.addEventListener("visibilitychange",()=>{
  if(!direct||!panelState)return;
  if(document.hidden){
    clearTimeout(checkTimer);
    activeCheck?.abort();
    activeCheck=null;
    $("main").inert=true;
  }else refreshMembership(true);
});
function showMemberPanel(data){
    finishJoinWait();
    $("#welcomeScreen").hidden=true;
    $("#onboard").replaceChildren();
    $("#sessionStatus").hidden=true;
    clearInterval(trialTimer);
    onboarding=data.welcome;
    syncTrialTime(onboarding);
    canPreview=data.tester===true;
    detected=/^[A-Z]{2}$/.test(data.ipCountry)?data.ipCountry:"";
    chosen="";
    setLanguage(data.language||"es");
    panelState="member";
    tab="picks";
    updateAccount();
    updateCountry();
    scope=data.scope+".";
    profile.value=data.region;
    profile.selectedOptions[0].textContent=t.account;
    render();
    $("main").inert=false;
    $("main").hidden=false;
    window.scrollTo(0,0);
    scheduleMembership();
}
async function loadProfile(app){
  walletBoot.finish();
  walletBoot.wait();
  try{
    const data=await initialSession(app);
    walletBoot.finish();
    if(!data.welcome?.launch&&data.membership==="member"&&data.scope){
      showMemberPanel(data);
      return;
    }
    setLanguage(data.language||"es");
    onboarding=data.welcome;
    syncTrialTime(onboarding);
    $("#sessionStatus").hidden=true;
    if(onboarding?.launch){
      await videoWelcome();
      return;
    }
    restrictPanel(data.membership==="outside"?"outside":"unknown");
    scheduleMembership();
  }catch(error){
    $("main").hidden=true;
    $("main").inert=true;
    $("#welcomeScreen").hidden=true;
    $("#sessionStatus").hidden=false;
    walletBoot.fail(error.status===403?"Telegram · "+t.invalid:undefined,words.retry);
  }
}
function syncBack(){
  if(!mini?.BackButton)return;
  if(!$("#welcomeScreen").hidden){mini.BackButton.hide();return}
  if($("#picker").open||sheet.open||tab!=="picks")mini.BackButton.show();
  else mini.BackButton.hide();
}
function connectTelegram(){
  const app=window.Telegram?.WebApp;
  if(!app||mini)return;
  mini=app;
  if(direct)loadProfile(app);
  app.ready();
  app.expand();
  app.onEvent?.("activated",()=>refreshMembership(true));
  app.BackButton?.onClick(()=>{
    if(!$("#welcomeScreen").hidden)return;
    if($("#picker").open)$("#picker").close();
    else if(sheet.open)$("#close")?.click();
    else{tab="picks";render()}
  });
  syncBack();
}
sheet.addEventListener("close",syncBack);
window.addEventListener("telegram-ready",connectTelegram);

const pending=(s,i)=>s.orders.find(o=>o.i===i&&o.status==="pending");
const renew=s=>active(s)?`${t.until} ${date(s.end)}`:t.offer;
function render(){
  if(direct&&!scope)return;
  const s=read();
  Object.assign(results,{paid:t.paid,pending:t.pending,cancel:t.cancel});
  for(const p of products)p.title=p.credits?p.credits+" "+t.credits:t.pass+" · 30 "+t.days;
  $("#balance").textContent=s.balance;
  $("#access").textContent=renew(s);
  document.querySelectorAll("nav button").forEach(b=>b.setAttribute("aria-pressed",b.dataset.tab===tab));
  const price=i=>pending(s,i)?t.pending:`★ ${products[i].stars} Stars`;
  let html="";
  if(tab==="shop"){
    html=`<h2>${t.shop} · ${t.credits}</h2><p>${t.sim}</p>
    <div class="grid">${products.slice(0,4).map((p,i)=>`<button data-buy="${i}"><b>${p.title}</b><i>${price(i)}</i></button>`).join("")}</div>
    <section class="pass"><div class="row"><b>✦ ${t.pass}</b><b>30 ${t.days}</b></div>
    <p>${t.oneTime}</p>
    ${active(s)?`<b>${renew(s)}</b>`:`<button class="full primary" data-buy="4">${t.pass} · ${price(4)}</button>`}</section>`;
  }else if(tab==="picks"){
    html=`<div class="row"><h2>${demo?"Live Bets":t.picks}</h2><span class="region">◎ ${demo?t.testGame:countryName(profile.value.toUpperCase())}</span></div>
      <p>${t.sim}</p>`+(demo?picks.slice(0,1):picks).map((name,i)=>pickCard(s,name,i)).join("");
  }else{
    html=`<h2>${t.history}</h2>`+(s.orders.length?"":`<p>${t.empty}</p>`);
    s.orders.forEach((o,n)=>{
      const product=products[o.i];
      html+=`<article class="item"><div class="row"><b>${product?product.title:picks[o.pick]}</b><i>${product?`★ ${product.stars}`:"−5 "+t.credits}</i></div><small>${date(o.at)} · ${results[o.status]}</small>
      <button class="full" data-order="${n}">${o.status==="pending"?t.review:t.detail}</button></article>`;
    });
  }
  $("#view").innerHTML=html;
  syncBack();
}
function modal(title,body,action,label=t.pay){
  sheet.innerHTML=`<h2 id="title">${title}</h2><p>${t.sim}</p>${body}
    ${action?`<button class="primary full" id="confirm">${label}</button>`:""}
    <button class="full" id="close">${action?t.back:t.close}</button>`;
  $("#close").onclick=()=>sheet.close();
  if(action)$("#confirm").onclick=action;
  if(!sheet.open)sheet.showModal();
  syncBack();
}
const line=(k,v)=>`<div class="line">${k}<b>${v}</b></div>`;
function detail(o){
  const p=products[o.i];
  const body=line(t.account,profile.selectedOptions[0].textContent)+line(t.shop,p?p.title:picks[o.pick])+
    line(p?"Telegram Stars":t.cost,p?`★ ${p.stars}`:"5 "+t.credits)+line(t.date,date(o.at));
  if(o.status==="paid"||o.status==="cancel"){
    modal(`${t.sim} · ${results[o.status]}`,body+line(t.balance,`${o.after} ${t.credits}`)+(o.until?line(t.until,date(o.until)):""));
    return;
  }
  modal(o.status?t.pending:t.review,body+
    `<label>${t.sim}<select id="result"><option value="paid">${t.paid}</option>${o.status?"":'<option value="pending">'+t.pending+'</option>'}<option value="cancel">${t.cancel}</option></select></label>`,()=>{
      const s=read();
      const old=s.orders.find(row=>row.id===o.id);
      if((old&&old.status!=="pending")||(!old&&pending(s,o.i))||(!p.credits&&active(s))){
        sheet.close();render();return;
      }
      o.status=$("#result").value;
      if(o.status==="paid"){
        if(p.credits)s.balance+=p.credits;
        else o.until=s.end=Date.now()+30*86400000;
      }
      o.after=s.balance;
      if(old)Object.assign(old,o);
      else s.orders.unshift(o);
      save(s);
      if(o.status==="pending")modal(t.pending,t.history+" · "+t.review);
      else detail(o);
    });
}
$("main").onclick=e=>{
  const b=e.target.closest("button");
  if(!b)return;
  const d=b.dataset,s=read();
  if(d.books!==undefined)showBooks(Number(d.books));
  if(d.tab){tab=d.tab;render()}
  if(d.buy!==undefined){
    const i=Number(d.buy);
    detail(pending(s,i)||{i,id:crypto.randomUUID(),at:Date.now()});
  }
  if(d.order!==undefined)detail(s.orders[Number(d.order)]);
  if(d.pick!==undefined){
    const pick=Number(d.pick);
    modal(t.unlock,line(t.testGame,picks[pick])+line(t.cost,"5 "+t.credits)+`<p>${t.forecast} · ${t.price}. ${t.limit}</p>`,()=>{
      const state=read();
      if(!active(state)&&state.balance>=5&&!state.owned.includes(pick)){
        state.balance-=5;
        state.owned.push(pick);
        state.orders.unshift({pick,status:"paid",at:Date.now(),after:state.balance});
        save(state);
      }
      sheet.close();render();
    },t.unlock+" · 5 "+t.credits);
  }
};
if(direct){
  setLanguage((navigator.language||"en").split("-")[0]);
  $("main").inert=true;
  $("#sessionStatus").hidden=false;
}
if(!direct){$("#sessionStatus").hidden=true;setLanguage("es");updateCountry();$("main").hidden=false}
connectTelegram();
profile.onchange=()=>{sheet.close();chosen="";updateCountry();render()};
window.addEventListener("storage",()=>{sheet.close();render()});
setInterval(()=>{if(!$("main").hidden&&!sheet.open&&read().end&& !active(read())&&$("#access").textContent!==t.offer)render()},1000);
render();


