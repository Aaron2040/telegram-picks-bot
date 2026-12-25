"use strict";
let onboarding;
const trialLabels={
  es:["Tiempo restante de prueba","Estás fuera de la comunidad."],
  en:["Trial time left","You’re outside the community."],
  pt:["Tempo de teste restante","Está fora da comunidade."],
  "pt-BR":["Tempo de teste restante","Você está fora da comunidade."],
  fr:["Temps d’essai restant","Vous ne faites pas partie de la communauté."],
  de:["Verbleibende Testzeit","Du bist nicht in der Community."],
  it:["Tempo di prova rimasto","Non fai parte della comunità."],
  ar:["الوقت المتبقي للتجربة","أنت خارج المجتمع."],
  zh:["试用剩余时间","你目前不在社群中。"],
  ja:["無料体験の残り時間","現在コミュニティに参加していません。"],
  ko:["체험 남은 시간","현재 커뮤니티 회원이 아닙니다."],
  ru:["Осталось до конца пробного периода","Вы не состоите в сообществе."],
  cs:["Zbývající čas zkušební doby","Nejste členem komunity."],
  sk:["Zostávajúci čas skúšobnej verzie","Nie ste členom komunity."],
  da:["Resterende prøvetid","Du er ikke med i fællesskabet."],
  fil:["Natitirang oras ng pagsubok","Hindi ka kasali sa komunidad."],
  el:["Χρόνος δοκιμής που απομένει","Δεν είσαι μέλος της κοινότητας."],
  hi:["ट्रायल का बचा समय","आप अभी समुदाय के सदस्य नहीं हैं।"],
  nl:["Resterende proeftijd","Je bent geen lid van de community."],
  pl:["Pozostały czas próbny","Nie należysz do społeczności."],
  ro:["Timp de probă rămas","Nu faci parte din comunitate."],
  sv:["Återstående provtid","Du är inte med i gemenskapen."],
  tr:["Kalan deneme süresi","Toplulukta değilsin."]
};
let trialOffset=0,trialTimer;
function syncTrialTime(data){
  if(data?.now)trialOffset=data.now*1000-Date.now();
}
const secondsLeft=()=>Math.max(0,Math.ceil(((onboarding?.end||0)*1000-Date.now()-trialOffset)/1000));
function showTrialClock(){
  clearInterval(trialTimer);
  $("#trialClock")?.remove();
  if(!secondsLeft())return;
  const clock=document.createElement("div");
  clock.id="trialClock";
  const label=document.createElement("span"),value=document.createElement("strong");
  label.textContent=trialLabels[lang][0];
  value.setAttribute("role","timer");
  value.dir="ltr";
  clock.append(label,value);
  const days=new Intl.NumberFormat(lang,{style:"unit",unit:"day",unitDisplay:"long"});
  if($("#welcomeScreen").hidden)$(".wallet").after(clock);
  else $("#onboard").prepend(clock);
  const tick=()=>{
    const left=secondsLeft();
    if(!left){
      clearInterval(trialTimer);
      clock.remove();
      if(!$("#welcomeScreen").hidden)communityOffer(true);
      else{
        updateAccount();
        if(sheet.open&&$("#communityPanel"))communityOffer(false);
      }
      return;
    }
    const hms=[Math.floor(left/3600)%24,Math.floor(left/60)%60,left%60];
    value.textContent=(left>=86400?days.format(Math.floor(left/86400))+" · ":"")+
      hms.map(n=>String(n).padStart(2,"0")).join(":");
  };
  trialTimer=setInterval(tick,1000);
  tick();
}
function accessTitle(title,subtitle=""){
  if(title.id!=="welcomeTitle"){
    title.textContent=subtitle?"LuckyGuy · "+subtitle:"LuckyGuy";
    return;
  }
  title.replaceChildren($("header .wordmark").cloneNode(true));
  if(subtitle){
    const line=document.createElement("span");
    line.textContent=subtitle;
    title.append(line);
  }
}
function showReturnScreen(){
  $("#welcomeScreen").hidden=false;
  syncBack();
  if(onboarding.membership==="unknown"){
    accessTitle($("#welcomeTitle"));
    const host=$("#onboard");
    host.textContent=words.terms[4];
    actionButton(host,words.retry,()=>location.reload(),true);
    actionButton(host,words.free,exitWelcome);
    return;
  }
  communityOffer(true);
}
function showCountryButton(container,code,choose,allowed,locale=lang){
  container.replaceChildren();
  const b=document.createElement("button");
  b.type="button";b.className="countryPicker chooseCountry";
  b.innerHTML='<span data-code="'+(code||"")+'">'+(code?"":"🌐")+'</span><b></b><i>⌄</i>';
  b.querySelector("b").textContent=countryName(code);
  b.title=countryName(code);
  b.onclick=()=>pickCountry(code,choose,allowed,locale);
  container.append(b);
}
function pickCountry(code,choose,allowed=directory.countries,locale=lang){
  const t=lexicon[locale];
  const dlg=$("#picker");
  dlg.dir=locale==="ar"?"rtl":"ltr";
  dlg.setAttribute("aria-label",t.country);
  dlg.innerHTML='<div class="row"><strong></strong><button type="button">×</button></div><input type="search"><div class="choices countryPicker"></div>';
  dlg.querySelector("strong").textContent=t.country;
  dlg.querySelector("button").onclick=()=>dlg.close();
  dlg.querySelector("button").setAttribute("aria-label",t.close);
  const input=dlg.querySelector("input"), list=dlg.querySelector(".choices");
  input.placeholder=t.find;input.setAttribute("aria-label",t.find);
  const names=new Intl.DisplayNames([locale],{type:"region"});
  const options=allowed.map(c=>[c,names.of(c)]).sort((a,b)=>a[1].localeCompare(b[1],locale));
  const draw=()=>{
    list.replaceChildren();
    for(const [iso,name] of options){
      if(!normalize(name+" "+iso).includes(normalize(input.value)))continue;
      const b=document.createElement("button");
      b.className="place";b.setAttribute("aria-pressed",String(iso===code));
      b.innerHTML='<span data-code="'+iso+'"></span><b></b><i></i>';
      b.querySelector("b").textContent=name;
      b.querySelector("i").textContent=iso===code?"✓":iso;
      b.onclick=()=>{dlg.close();choose(iso)};
      list.append(b);
    }
    if(!list.childElementCount)list.textContent=t.searchEmpty;
  };
  input.oninput=draw;draw();dlg.showModal();
  dlg.querySelector("button").focus({preventScroll:true});
}
async function welcomeRequest(route,signal){
  const res=await fetch("/welcome/"+route,{method:"POST",body:mini.initData,cache:"no-store",referrerPolicy:"no-referrer",signal});
  if(!res.ok)throw Error();
  const json=await res.json();
  if(json.error)throw Error();
  return json;
}

function languageSelector(select,change){
  select.replaceChildren();
  select.setAttribute("aria-label","🌐 "+words.name);
  for(const [key,item] of Object.entries(directory.locales))select.add(new Option(item.name,key));
  select.value=lang;
  select.onchange=async()=>{
    const key=select.value;
    select.disabled=true;
    try{
      await welcomeRequest("language/"+key);
      setLanguage(key);
      if(change)change(key);
      else{updateCountry();render();updateAccount()}
    }catch{
      select.value=lang;
      if(mini?.showAlert)mini.showAlert(words.terms[4]);
    }finally{select.disabled=false}
  };
}
function updateAccount(){
  const menu=$("#accountLanguage");
  menu.hidden=!onboarding;
  if(!onboarding)return;
  languageSelector(menu);
  showTrialClock();
}
function actionButton(host,label,callback,primary=false,retry=null){
  const b=document.createElement("button");
  b.className="full"+(primary?" primary":"");b.textContent=label;
  b.onclick=async()=>{
    if(b.disabled)return;
    b.disabled=true;
    try{await callback()}catch{
      if(host.isConnected){
        b.textContent=words.retry;
        b.onclick=retry||(()=>communityOffer(host.id==="onboard"));
      }
    }finally{b.disabled=false}
  };
  host.append(b);return b;
}
async function markIntro(){
  if(!onboarding.launch)return;
  if(!onboarding.marking){
    onboarding.marking=welcomeRequest("seen").then(()=>{onboarding.launch=false}).catch(()=>{
      onboarding.marking=null;
    });
  }
  await onboarding.marking;
}
function exitWelcome(){
  if(mini?.close)mini.close();
  else location.reload();
}
// Keep the countdown running in its original screen while the mascot is visible.
let joinWait;
function finishJoinWait(){
  if(!joinWait)return;
  clearTimeout(joinWait.timer);
  joinWait.controller.abort();
  joinWait=null;
  $("#welcomeScreen").inert=false;
  $("#sessionStatus").hidden=true;
}
function scheduleJoinReturn(){
  if(!joinWait?.invited)return;
  clearTimeout(joinWait.timer);
  // Telegram may return without a join request. Keep checking membership
  // in the background but give the user their controls back.
  if(!document.hidden)joinWait.timer=setTimeout(finishJoinWait,12000);
}
document.addEventListener("visibilitychange",scheduleJoinReturn);
function withJoinLoading(channel,action){
  return async()=>{
    if(!channel)return action();
    if(joinWait)return;
    const wait=joinWait={controller:new AbortController(),invited:false};
    $("#welcomeScreen").inert=true;
    $("#sessionStatus").hidden=false;
    window.scrollTo(0,0);
    wait.timer=setTimeout(()=>wait.controller.abort(),30000);
    try{
      await action(wait.controller.signal);
    }finally{
      if(joinWait===wait&&!wait.invited)finishJoinWait();
    }
  };
}
function confirmTrialDialog(message){
  $("#welcomeVideo")?.pause();
  const dialog=document.createElement("dialog");
  dialog.id="trialDialog";
  dialog.setAttribute("aria-labelledby","trialDialogTitle");
  dialog.setAttribute("aria-describedby","trialDialogText");
  dialog.innerHTML='<h2 id="trialDialogTitle"></h2><p id="trialDialogText"></p>'+
    '<button type="button" class="full trialOffer" id="acceptTrial"></button>'+
    '<button type="button" class="full" id="cancelTrial" autofocus></button>';
  dialog.querySelector("h2").textContent=words.start;
  dialog.querySelector("p").textContent=message;
  dialog.querySelector("#acceptTrial").textContent=words.terms[1];
  dialog.querySelector("#cancelTrial").textContent=t.back;
  dialog.querySelector("#acceptTrial").onclick=()=>dialog.close("accept");
  dialog.querySelector("#cancelTrial").onclick=()=>dialog.close();
  $("#welcomeScreen").append(dialog);
  return new Promise(resolve=>{
    dialog.onclose=()=>{
      dialog.remove();
      resolve(dialog.returnValue==="accept");
    };
    dialog.showModal();
  });
}
function communityOffer(channel,inline=null){
  if(channel)finishJoinWait();
  if(!channel)modal(words.start,'<section id="communityPanel"></section>');
  const host=inline?.actions||(channel?$("#onboard"):$("#communityPanel"));
  host.replaceChildren();
  const title=$(channel?"#welcomeTitle":"#title");
  const visible=()=>host.isConnected&&(channel?!$("#welcomeScreen").hidden:sheet.open);
  const active=secondsLeft()>0;
  if(!inline)accessTitle(title,active||onboarding.end&&!onboarding.repeat?"":words.start);
  const p=document.createElement("p");
  p.textContent=words.terms[0];
  if(inline){
    // The first sentence in each translation explains when the trial starts.
    p.textContent=p.textContent.match(/^[^.。।]+[.。।]/u)?.[0]||p.textContent;
    p.hidden=true;
  }
  host.append(p);
  if(channel&&active)showTrialClock();
  if(onboarding.end&&!active&&!onboarding.repeat){
    p.textContent=words.terms[3];
  }else{
    if(active)p.textContent=(onboarding.membership==="outside"?trialLabels[lang][1]+" ":"")+
      words.terms[2]+" · "+date(onboarding.end*1000);
    // A user may already have joined from another device. Only open an
    // invitation if the session still requires one.
    async function needsInvitation(){
      if(!channel)return true;
      if(!panelState)panelState="outside";
      const state=await refreshMembership(true);
      return state==="outside"&&visible()&&claim.isConnected&&secondsLeft()>0;
    }
    const redeem=withJoinLoading(channel,async signal=>{
      if(active&&channel&&!await needsInvitation())return;
      const ticket=await welcomeRequest("offer",signal);
      if(!visible()||!claim.isConnected||active&&!secondsLeft())return;
      if(ticket.used){claim.remove();p.hidden=false;p.textContent=words.terms[3];return}
      const result=await welcomeRequest("claim/"+ticket.ticket,signal);
      if(!visible()||!claim.isConnected)return;
      if(result.used){claim.remove();p.hidden=false;p.textContent=words.terms[3];return}
      if(!result.link?.startsWith("https://t.me/"))throw Error();
      onboarding.end=result.end;
      syncTrialTime(result);
      if(inline){
        inline.complete();
        p.hidden=false;
      }
      if(!channel)updateAccount();else showTrialClock();
      accessTitle(title);
      p.textContent=words.terms[2]+" · "+date(result.end*1000);
      claim.textContent=words.join;
      claim.id="enterGeneral";
      claim.classList.remove("trialOffer");
      claim.removeAttribute("aria-haspopup");
      function openInvite(){
        mini.openTelegramLink(result.link);
        if(!channel)sheet.close();
        else if(joinWait){
          joinWait.invited=true;
          scheduleJoinReturn();
          scheduleMembership();
        }
      }
      claim.onclick=withJoinLoading(channel,async()=>{
        if(claim.disabled)return;
        claim.disabled=true;
        try{
          if(await needsInvitation())openInvite();
        }catch{
          claim.textContent=words.retry;
        }finally{claim.disabled=false}
      });
      if(active&&channel)openInvite();
    });
    const claim=actionButton(host,active?words.join:words.start,async()=>{
      if(!active){
        const resume=inline&&!$("#welcomeVideo")?.paused;
        if(!await confirmTrialDialog(p.textContent)){
          if(resume&&visible())await inline.resume();
          return;
        }
        if(inline)void markIntro();
      }
      if(visible()&&claim.isConnected)await redeem();
    },true,inline?()=>communityOffer(true,inline):null);
    claim.id=inline?"tryCommunity":"confirmTrial";
    if(!active){
      claim.classList.add("trialOffer");
      claim.setAttribute("aria-haspopup","dialog");
    }
  }
  if(channel)actionButton(host,words.free,inline?.leave||exitWelcome).id="continueFree";
}
async function videoWelcome(){
  if(!onboarding?.launch||!$("#welcomeScreen").hidden)return;
  const host=$("#onboard");
  $("#welcomeScreen").hidden=false;
  syncBack();
  accessTitle($("#welcomeTitle"));
  host.innerHTML='<div id="introPlayer"><div class="introFrame"><video id="welcomeVideo" playsinline preload="auto" disablepictureinpicture></video><button id="togglePlay" type="button">▶</button></div><div class="introTime" dir="ltr"><span id="introPosition">0:00</span><input type="range" id="introProgress" min="0" max="1" step="0.01" value="0" disabled aria-controls="welcomeVideo"><span id="introDuration">0:00</span></div></div><label class="introLang">🌐<select id="welcomeLanguage"></select></label><div id="introActions"></div><small id="introNotice"></small>';
  const player=$("#welcomeVideo"),play=$("#togglePlay"),box=$("#introPlayer"),actions=$("#introActions"),notice=$("#introNotice");
  const timeline=$("#introProgress"),position=$("#introPosition"),duration=$("#introDuration");
  let sources,ended=false,dragging=false;
  function clock(seconds){
    return Math.floor(seconds/60)+":"+String(Math.floor(seconds%60)).padStart(2,"0");
  }
  function display(seconds){
    timeline.value=seconds;
    position.textContent=clock(seconds);
    timeline.setAttribute("aria-valuetext",position.textContent+" / "+duration.textContent);
  }
  timeline.onpointerdown=()=>{dragging=true};
  timeline.onpointerup=timeline.onpointercancel=timeline.onlostpointercapture=()=>{dragging=false};
  timeline.oninput=()=>{
    if(ended||timeline.disabled)return;
    player.currentTime=timeline.valueAsNumber;
    display(timeline.valueAsNumber);
  };
  timeline.onkeydown=e=>{
    if(e.key==="ArrowLeft"||e.key==="ArrowRight"){
      e.preventDefault();
      timeline.valueAsNumber=Math.max(0,Math.min(player.duration,player.currentTime+(e.key==="ArrowLeft"?-5:5)));
      timeline.oninput();
    }
  };
  const valid=()=>!$("#welcomeScreen").hidden&&host.isConnected;
  function stop(){
    ended=true;player.onerror=null;player.pause();player.removeAttribute("src");player.load();
    box.remove();
  }
  const leave=async()=>{stop();await markIntro();if(valid())exitWelcome()};
  const update=()=>{
    document.title="LuckyGuy";
    actions.replaceChildren();notice.textContent="🔞 "+t.age;
    if(onboarding.end&&onboarding.end<=Date.now()/1000&&!onboarding.repeat){
      notice.textContent=words.terms[3];
    }else if(!secondsLeft()){
      communityOffer(true,{actions,leave,resume:run,complete(){
        stop();
        host.replaceChildren(actions);
      }});
      return;
    }else{
      const offer=actionButton(actions,words.join,async()=>{
        stop();await markIntro();if(valid())communityOffer(true);
      },true);
      offer.id="tryCommunity";
    }
    actionButton(actions,words.free,leave).id="continueFree";
  };
  function showPlay(){
    if(!ended){play.hidden=false;play.textContent="▶";play.setAttribute("aria-label","▶ "+words.name)}
  }
  async function run(){
    if(ended||$("#trialDialog[open]"))return;
    try{await player.play()}catch{showPlay()}
  }
  function loadVideo(key){
    if(ended||!valid()||!sources)return;
    player.pause();showPlay();
    dragging=false;
    timeline.disabled=true;
    timeline.setAttribute("aria-label",words.greet+" · "+words.name);
    duration.textContent=clock(0);
    display(0);
    player.onloadedmetadata=()=>{
      if(ended)return;
      if(Number.isFinite(player.duration)&&player.duration>0){
        timeline.max=player.duration;
        duration.textContent=clock(player.duration);
        timeline.disabled=false;
        display(0);
      }
      run();
    };
    player.src=sources[key];player.load();
  }
  player.oncontextmenu=e=>e.preventDefault();
  player.onloadeddata=()=>{if(!ended&&valid())markIntro()};
  player.onplaying=()=>{play.hidden=true;markIntro()};
  player.onpause=showPlay;
  player.ontimeupdate=()=>{
    if(!ended&&!dragging&&!timeline.disabled)display(player.currentTime);
  };
  player.onended=()=>{stop();markIntro()};
  player.onerror=()=>{if(!ended){showPlay();play.textContent="↻ "+words.retry}};
  function toggle(){if(player.error)loadVideo(lang);else run()}
  play.onclick=toggle;
  player.onclick=()=>{if(player.paused)run();else player.pause()};
  languageSelector($("#welcomeLanguage"),key=>{
    update();loadVideo(key);
  });
  update();
  async function fetchSources(){
    try{
      sources=(await welcomeRequest("video")).sources;
      if(!valid()||ended)return;
      play.onclick=toggle;
      loadVideo(lang);
    }catch{
      if(!valid()||ended)return;
      play.textContent="↻ "+words.retry;play.onclick=()=>fetchSources();
    }
  }
  await fetchSources();
}
