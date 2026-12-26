'use strict';
const $=id=>document.getElementById(id), tg=window.Telegram?.WebApp;
const stats=['Goles','Remates','Al arco','Córners','Faltas','Amarillas','Expulsiones','F. de juego','Bloqueados','Paradas'];
const players=['Remates','Al arco','Faltas','Amarillas','Asistencias','Faltas recibidas'];
const fmt=x=>x.toFixed(2).replace('.',','), pct=x=>(x*100).toFixed(1).replace('.',',')+' %';
const options=(id,entries)=>$(id).replaceChildren(...entries.map(([value,name])=>new Option(name,value)));
const pending=()=>$('source').value==='1';
const dateText=x=>x.split('-').reverse().join('/');
const TOTAL=2, BY_TEAM=3;
const side=()=>Number($('side').value);
let simSize=10000,all=[],game,tab='forecast',number=1,limit=10000,events=[],generation=0,timer=null,loaded=false;
// Iconos propios de la tabla. El nombre de la acción permanece como texto accesible.
const marks=[
 '<circle cx="12" cy="12" r="9.5"/><path fill="currentColor" d="m12 8 4 3-1.6 4.5H9.6L8 11Z"/><path d="M12 8V5l-3-2m3 2 3-2m1 8 3-1 2.2 2.6M19 10l.2-4M8 11l-3-1-2.2 2.6M5 10l-.2-4m5 9-2 3-3 .5M8 18l2 3m4-6 2 3 3 .5M16 18l-2 3"/>',
 '<path d="M2 10h6M4 6h7M1 14h5m-2 4h4"/><circle cx="15" cy="13" r="7"/><path d="m15 10 3 2-1.3 3.5h-3.4L12 12Z" fill="currentColor"/>',
 '<circle cx="11" cy="13" r="9"/><circle cx="11" cy="13" r="5"/><path d="M11 13 21 3m-1 1h-3l-1 4 4-1 2-3Z" fill="currentColor"/>',
 '<path d="M6 18V3m0 0 13 4-13 4Z" fill="currentColor"/><path d="M2 21l4-3 15 3M10 15q5 .3 5 4"/>',
 '<path d="M13 7H3v4l6 1a6 6 0 1 0 6-5Zm4 0 2-3 2 2-1 3"/><circle cx="15" cy="13" r="2.5"/><path d="M7 3v2m3-2v2"/>',
 '<rect x="5.5" y="3" width="13" height="18" rx="2" transform="rotate(12 12 12)" fill="#ffcb3f" stroke="#b67b00"/>',
 '<rect x="5.5" y="3" width="13" height="18" rx="2" transform="rotate(12 12 12)" fill="#ed4253" stroke="#b62031"/>',
 '<path d="M5 21V3h14v10H5M6 4l12 8M18 4 6 12"/><path d="M5 3h7v5H5zm7 5h7v5h-7z" fill="currentColor"/>',
 '<path d="M20 3v18M3 9h4m-6 6h6m3-8 6-4m-6 14 6 4"/><circle cx="13" cy="12" r="4"/>',
 '<path d="M6 12V5a1.5 1.5 0 0 1 3 0v5-7a1.5 1.5 0 0 1 3 0v7-6a1.5 1.5 0 0 1 3 0v7-5a1.5 1.5 0 0 1 3 0v8l-2 7H8l-5-7q-1-4 3-2l3 3M8 18h8"/>'
];
marks.push('<circle cx="12" cy="4" r="2.75"/><circle cx="12" cy="11" r="2.5"/><path d="M8 22v-7L4 9l4-5m8 18v-7l4-6-4-5M2 22h20"/>');
function statLabel(k){
 const el=document.createElement('span');
 el.className='statLabel';
 el.innerHTML='<svg class="statIcon i'+k+'" viewBox="0 0 24 24" aria-hidden="true">'+marks[k]+'</svg>';
 el.append(k===10?'S. de banda':stats[k]);return el;
}
function rounded(x){
 const span=document.createElement('span');
 span.textContent=String(Math.round(x));
 span.title='Media de '+fmt(x)+' antes de redondear';
 return span;
}
function markHit(el,ok){
 ok=tab==='results'&&!!ok;
 el.classList.toggle('hit',ok);
 if(ok)el.title='Acierto exacto';
 else el.removeAttribute('title');
}
function hitCount(estimate,actual){
 return Number.isFinite(estimate)&&Number.isFinite(actual)&&Math.round(estimate)===actual;
}
let marketOptions=null;
function setupDirectory(conf){
 const panel=$('bookDirectory'),country=$('bookCountry'),area=$('bookArea');
 const info=$('bookStatus'),grid=$('bookGrid'),list=$('bookLinks');
 if(!conf)return;
 const names=new Intl.DisplayNames(['es'],{type:'region'});
 const flag=k=>String.fromCodePoint(...Array.from(k,c=>c.charCodeAt(0)+127397));
 const countries=Object.keys(conf.regions).map(k=>[k,names.of(k)]).sort((a,b)=>a[1].localeCompare(b[1],'es'));
 options('bookCountry',[['','Seleccionar país'],...countries.map(([k,name])=>[k,flag(k)+' '+name])]);
 country.value=conf.country||'';
 panel.hidden=false;
 let version=0;
 function brandCard(brand){
  const btn=node('button',null,'bookCard');
  btn.type='button';
  const logo=node('span',brand.name.slice(0,2).toUpperCase(),'bookBadge');
  if(brand.icon?.startsWith('data:image/')){
   const image=node('img');image.alt='';image.loading='lazy';
   image.onerror=()=>logo.textContent=brand.name.slice(0,2).toUpperCase();
   image.src=brand.icon;logo.replaceChildren(image);
  }
  btn.append(logo,node('span',brand.name));
  btn.setAttribute('aria-expanded','false');
  btn.setAttribute('aria-controls','bookLinks');
  btn.onclick=()=>{
   const open=btn.getAttribute('aria-expanded')==='true';
   grid.querySelectorAll('[aria-expanded=true]').forEach(n=>n.setAttribute('aria-expanded','false'));
   list.hidden=open;list.replaceChildren();
   if(open)return;
   btn.setAttribute('aria-expanded','true');
   list.append(node('strong',brand.name));
   for(const site of brand.sites){
    const link=node('a'),url=new URL(site.url);
    if(url.protocol!=='https:')continue;
    link.href=url.href;link.target='_blank';link.rel='noopener noreferrer';
    link.append(node('span',url.hostname.replace(/^www\./,'')+' ↗'));
    const notes=[site.label,site.zones.join(', '),site.checked?'':'Acceso sin confirmar'].filter(Boolean);
    if(notes.length)link.append(node('small',notes.join(' / ').replaceAll(' · ',', ')));
    list.append(link);
   }
   list.scrollIntoView({block:'nearest'});
  };
  return btn;
 }
 async function loadBooks(){
  const seq=++version;
  list.hidden=true;list.replaceChildren();grid.replaceChildren();
  $('bookRetry').hidden=true;
  const code=country.value;
  $('bookLocation').textContent=code?names.of(code):'';
  if(!code||!panel.open){info.textContent='Elige el país donde quieres consultar las casas.';return}
  info.textContent='Cargando directorio…';
  try{
   const {books,zone}=await request('casas/'+code+'/'+area.value);
   if(seq!==version)return;
   $('bookLocation').textContent=zone||names.of(code);
   info.textContent=books.length?(books.length===1?'Una casa registrada.':books.length+' casas registradas.')+' Pulsa una para ver sus sitios.':'Sin casas registradas para esta región.';
   grid.replaceChildren(...books.map(brandCard));
  }catch(e){
   if(seq===version){info.textContent='No se pudo cargar el directorio.';$('bookRetry').hidden=false}
  }
 }
 function updateArea(){
  const areas=conf.regions[country.value]||[];
  area.hidden=!areas.length;
  options('bookArea',[[0,'Todas las regiones'],...areas.map((z,i)=>[i+1,z.replaceAll(' · ',', ')])]);
  loadBooks();
 }
 country.onchange=updateArea;area.onchange=loadBooks;
 panel.ontoggle=loadBooks;$('bookRetry').onclick=loadBooks;
 updateArea();
}

function renderIndicators(){
 const section=$('likely'),list=$('likelyRows'),picker=$('quantityView');
 section.hidden=tab==='simulation'||game.sinPrevia||!marketOptions?.length;
 if(section.hidden){list.replaceChildren();return}
 const compare=tab==='results',choice=picker.value;
 const featured=choice==='best', allMarkets=choice==='all';
 const items=marketOptions.filter(e=>featured?e.best:allMarkets?e.winner:String(e.stat)===choice);
 const teams=[game.local,game.visita,'Total del partido'];
 const units=['goles','remates','tiros al arco','córners','faltas','amarillas','expulsiones','fueras de juego','remates bloqueados','paradas','saques de banda'];
 const outcomes=['Gana '+game.local,'Empate','Gana '+game.visita];
 const winner=(a,b)=>a>b?0:a===b?1:2;
 let checked=0,hits=0;
 list.replaceChildren(...items.map(e=>{
  const {side,stat,line,prob,over}=e;
  const row=node('li',null,'likelyRow');
  const double=stat==='doble',result=stat==='1x2'||double;
  const badge=result?node('span',double?(side===0?'1X':'2X'):'1X2','outcomeIcon'):statLabel(stat).firstElementChild;
  const copy=node('div',null,'likelyCopy');
  const label=double?'Doble oportunidad':result?'Resultado del partido':teams[side];
  const amount=result?'':line.toFixed(1).replace('.',',')+' '+units[stat];
  const anchored=Number.isInteger(e.target);
  const unit=e.target===1?['gol','remate','tiro al arco','córner','falta','amarilla','expulsión','fuera de juego','remate bloqueado','parada','saque de banda'][stat]:units[stat];
  const text=double?teams[side===0?0:1]+' o empate':result?outcomes[side]:anchored?
    e.target+' '+unit+(e.target===0?'':over?' o más':' o menos'):(over?'+':'−')+amount;
  const phrase=result||anchored?text:(over?'Más de ':'Menos de ')+amount;
  const prediction=node('strong',text,'marketCall');
  prediction.setAttribute('aria-label',phrase);
  copy.append(node('small',label),prediction);
  if(featured&&e.reference)copy.append(node('small','Referencia de la tabla, por debajo del 70 %','smallSample'));
  if(stat===10)copy.append(node('small','Experimental, '+e.sample+' partidos previos','smallSample'));
  if(compare){
   let actual=null,correct=false,review=false;
   if(result){
    const [a,b]=game.real.map(team=>team[0]);
    actual=a+' – '+b;
    correct=winner(a,b)===side||(double&&a===b);
   }else{
    const values=stat===10?game.bandas?.real:game.real.map(team=>team[stat]);
    if(values?.length===2&&values.every(Number.isFinite)){
     actual=side===TOTAL?values[0]+values[1]:values[side];
     review=!!disputed(side,stat);
     correct=over?actual>line:actual<line;
    }
   }
   const scored=actual!=null&&!review;
   if(scored)checked++;
   if(scored&&correct){
    hits++;
    markHit(row,true);
    row.title='Pronóstico acertado';
   }
   copy.append(node('small',actual==null?'Sin dato final':(review?'En revisión, ':'Resultado real ')+actual,'observed'));
  }
  const percent=node('b',pct(prob),'likelyPct');
  percent.title='Probabilidad estimada antes del partido';
  row.append(badge,copy,percent);
  return row;
 }));
 const note=$('likelyNote');
 const rule=featured?(items.some(e=>Number.isInteger(e.target))?'El porcentaje se calcula con la cifra de la tabla e incluye el valor indicado. Son estimaciones del modelo.':'Se prioriza una opción por mercado desde el 70 %. Si hay pocas, se muestra también la mejor alternativa.'):allMarkets?'La mejor opción de cada mercado, de mayor a menor probabilidad.':choice==='doble'?'1X cubre al local y el empate. 2X cubre al visitante y el empate.':choice==='1x2'?'Probabilidad de victoria local, empate o victoria visitante.':'Los umbrales son estimaciones del modelo. El signo + indica más de y el signo − indica menos de.';
 note.textContent=!items.length?'Sin datos suficientes para este mercado.':compare?hits+' de '+checked+' aciertos'+(checked<items.length?' ('+(items.length-checked)+' sin evaluar)':'')+'. Porcentajes previos al partido.':rule;
}
$('quantityView').onchange=renderIndicators;

function exactScores(){
 const scores=[...(game.marcadores||[]),...(game.alternativas||[])].slice(0,5);
 $('exact').hidden=tab==='simulation'||!scores.length;
 if($('exact').hidden)return;
 const match=s=>tab==='results'&&game.real&&s.local===game.real[0][0]&&s.visita===game.real[1][0];
 const rank=scores.findIndex(match);
 const button=s=>{
  const btn=document.createElement('button');
  btn.type='button';
  const primary=s===scores[0];
  btn.classList.toggle('primaryScore',primary);
  markHit(btn,match(s));
  const score=document.createElement('strong'),prob=document.createElement('span');
  score.textContent=s.local+' – '+s.visita;
  prob.textContent=pct(s.probabilidad??(s.veces/limit));
  btn.setAttribute('aria-label',(match(s)?'Acierto exacto. ':'')+(primary?'Marcador más probable. ':'')+game.local+' '+s.local+', '+game.visita+' '+s.visita+', '+prob.textContent+'. Abrir simulación');
  btn.append(score,prob);
  if(!s.escenario)btn.disabled=true;
  btn.onclick=()=>{number=s.escenario;openTab('simulation');$('simulation').scrollIntoView({block:'nearest'})};
  return btn;
 };
 const display=scores.length===5?[scores[3],scores[1],scores[0],scores[2],scores[4]]:scores;
 $('exactList').replaceChildren(...display.map(button));
 $('exactNote').textContent=tab==='results'?(rank<0?'El resultado quedó fuera de los cinco marcadores.':rank===0?'Acertó el marcador principal.':'El resultado está entre los cinco marcadores.'):'El marcador central es el más probable. Pulsa uno para simularlo.';
}
function writeTable(id,rows,tag='td'){
 $(id).replaceChildren(...rows.map(values=>{
  const tr=document.createElement('tr');
  for(const text of values){
   const td=document.createElement(tag);
   if(Array.isArray(text)){
    const small=document.createElement('small');small.textContent=text[1];td.append(text[0],small);
   }else if(text instanceof Node)td.append(text);
   else td.textContent=text;
   tr.append(td);
  }
  return tr;
 }));
}
function stop(){
 clearInterval(timer);timer=null;$('play').textContent=+$('time').value===90?'Repetir':'Reproducir';
}
function failure(text,retry=false){
 stop();generation++;$('content').hidden=true;$('message').hidden=false;$('message').replaceChildren(text);
 if(retry){const b=document.createElement('button');b.textContent='Reintentar';b.onclick=()=>location.reload();$('message').append(b)}
}
async function request(route,capture=null){
 const ctrl=new AbortController(), h=setTimeout(()=>ctrl.abort(),15000);
 try{
  const r=await fetch('/modelo/'+route,{method:'POST',body:capture?JSON.stringify({init:tg.initData,capture}):tg.initData,cache:'no-store',signal:ctrl.signal,headers:{'Content-Type':'text/plain','ngrok-skip-browser-warning':'1'}});
  if(r.status===403)throw Error('auth');
  if(!r.ok)throw Error('service');
  return await r.json();
 }finally{clearTimeout(h)}
}
function error(e){
 if(e.message==='auth')failure('Acceso exclusivo del administrador. Vuelve a abrir la Mini App desde tu cuenta de Telegram.');
 else failure('No se pudo cargar el análisis. Comprueba la conexión.',true)
}
// Data keys stay stable when a sponsor or the public name of a competition changes.
const badges={
 'Premier League':{country:'Inglaterra',code:'ENG',title:'Premier League',asset:'ENG-26.svg',color:'#37003c'},
 'LaLiga':{country:'España',code:'ESP',title:'LALIGA EA SPORTS',asset:'ESP.png',color:'#ff4b44'},
 'Serie A':{country:'Italia',code:'ITA',title:'Serie A Enilive',asset:'ITA-26.png',color:'#0033a0'},
 'Bundesliga':{country:'Alemania',code:'GER',title:'Bundesliga',asset:'GER-26.svg',color:'#191919'},
 'Ligue 1':{country:'Francia',code:'FRA',title:'Ligue 1 McDonald’s',asset:'FRA.webp',color:'#101941'},
 'Eredivisie':{country:'Países Bajos',code:'NED',title:'VriendenLoterij Eredivisie',asset:'NED-26.svg',color:'#003884'},
 'Primeira Liga':{country:'Portugal',code:'POR',title:'Liga Portugal Betclic',asset:'POR-26.png',color:'#e10014'},
 'Bélgica':{country:'Bélgica',code:'BEL',title:'Jupiler Pro League',asset:'BEL-26.png',color:'#e42249'},
 'Süper Lig':{country:'Turquía',code:'TUR',title:'Trendyol Süper Lig',asset:'TUR-26.png',color:'#cf122a'},
 'Superliga':{country:'Dinamarca',code:'DEN',title:'3F Superliga',asset:'DEN.webp',color:'#c9f363'}
};
function node(tag,label,cls){
 const el=document.createElement(tag);
 if(cls)el.className=cls;
 if(label!=null)el.textContent=label;
 return el;
}
function leagueBrand(button,name,heading=false,count=0,brand=badges[name]){
 const {code,country,title,asset,color}=brand;
 const details=heading?country:country+', '+count+(count===1?' partido':' partidos');
 button.setAttribute('aria-label',(heading?'Explorar ligas por país, ':'')+title+', '+details);
 button.dataset.brand=code;
 button.style.setProperty('--teamInk',color);
 const logo=node('span',null,'leagueLogo'),img=node('img');
 img.alt='';img.draggable=false;
 img.onerror=()=>{if(logo.parentNode===button)button.classList.add('noLogo')};
 img.src='/modelo/leagues/'+asset;
 logo.append(img);
 // Los torneos UEFA usan el emblema y el texto de la misma imagen en formato apaisado.
 if(brand.horizontal)logo.append(img.cloneNode(false));
 const copy=node('span',null,'leagueCopy');
 copy.append(node('b',title),node('small',details));
 button.classList.remove('noLogo','touchPreview');
 // Telegram WebViews do not always apply :active while a finger is held.
 button.onpointerdown=e=>{
  if(e.pointerType==='touch'||e.pointerType==='pen')button.classList.add('touchPreview');
 };
 button.onpointerup=button.onpointercancel=button.onlostpointercapture=button.onpointerleave=()=>button.classList.remove('touchPreview');
 button.replaceChildren(logo,copy);
 if(heading){
  const globe=node('span',null,'globeMark');globe.setAttribute('aria-hidden','true');
  globe.innerHTML='<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="9.5"/><ellipse cx="12" cy="12" rx="4.3" ry="9.5"/><path d="M3 12h18M5 6.5q7 3 14 0M5 17.5q7-3 14 0"/></svg>';
  button.append(globe);
 }else if(name===$('league').value){
  const check=node('span','✓','checkLeague');check.setAttribute('aria-hidden','true');button.append(check);
 }
}
let openExplorer;
if(window.Torneos){
 window.Torneos.init(request);
 $('mapTabs').hidden=false;
 $('standingsBtn').hidden=false;
}
if(window.LeagueGlobe){
 openExplorer=window.LeagueGlobe.attach({
  select:$('league'),brand:leagueBrand,catalog:badges,change:changeLeague,
  count:name=>all.filter(g=>(!g.real)===pending() && g.liga===name).length
 });
}else{
 // A failed map download must not prevent changing competitions.
 $('leagueButton').hidden=true;$('league').hidden=false;
}
function showContext(base){
 const box=$('matchContext'),teams=game.contexto;
 box.hidden=!teams;
 if(!teams)return;
 if(teams.some(t=>t.previos===0)){$('contextRows').replaceChildren();$('contextTeams').replaceChildren();$('contextNote').textContent='Aún falta historial de uno de los equipos.';return}
 const rows=[
  ['xG a favor',p=>p.n?fmt(p.xg):'—'],['xG en contra',p=>p.n?fmt(p.xga):'—'],
  ['Partidos con xG',p=>p.n||'—'],['Lesionados',p=>p.injured??'Sin informe'],
  ['Titulares que repiten',p=>p.retained==null?'—':fmt(p.retained)],
  ['Posesión',p=>fmt(p.possession)+' %'],['Precisión de pase',p=>fmt(p.accuracy)+' %'],
  ['Tiros / 100 pases',p=>fmt(p.pace)],['Centros / 100 pases',p=>p.crosses==null?'—':fmt(p.crosses)]
 ];
 $('contextRows').replaceChildren(...rows.map(([key,value])=>{
   const tr=node('tr');tr.append(node('td',key),...teams.map(p=>node('td',value(p))));return tr;
 }));
 $('contextTeams').replaceChildren(...teams.map((p,i)=>{
   const area=node('div');area.append(node('strong',i?game.visita:game.local));
   const extra=game.externos?.[i];
   if(extra){
    area.append(node('p',extra.n?Object.entries(extra.torneos).map(([t,n])=>t+' ('+n+')').join(', '):'Sin partidos de copa registrados antes de este encuentro.','cupDetails'));
    if(extra.fecha)area.append(node('p','Último partido de copa el '+dateText(extra.fecha)+' ante '+extra.rival+'.'));
   }
   if(p.formDate)area.append(node('p',(p.estimated?'Líneas estimadas del ':'Sistema del ')+dateText(p.formDate)+' ('+p.formation+')'));
   if(p.through)area.append(node('p','xG hasta el '+dateText(p.through)+(p.xgSources?.length?' según '+p.xgSources.join(', '):'')));
   if(p.report)area.append(node('p','Parte de lesiones del '+dateText(p.report)));
   if(!game.previaXI&&p.usual.length)area.append(node('p','Once habitual con '+p.usual.join(', ')));
   if(!game.previaXI&&p.cambios?.length){
    area.append(node('p','Rotaciones en el '+pct(p.rotacion)+' de los escenarios','rotateTag'));
    p.cambios.forEach(([out,sub])=>area.append(node('p',out+' → '+sub,'swap')));
   }
   return area;
 }));
 $('contextNote').textContent=(game.externos?(game.corteMovil?'Ajustado desde la segunda jornada. ':game.historico?'Base histórica de Estilo y once. ':'Base de Ajustado. ')+(game.entrenamiento>=80?'Ajuste con '+game.entrenamiento+' partidos de liga previos, carga de partidos y rendimiento en copas. ':'Aún no hay suficientes partidos para aplicar el ajuste de copas. '):'')+(game.intervaloGoles?'Duelo combina fuerza de ataque y defensa, localía, remates y xG disponibles. Usa '+game.previos+' partidos anteriores de esta liga. Las demás estadísticas se basan en Estilo y once. ':'')+(game.mezcla?'La rotación representa un escenario alternativo según minutos, puestos y descanso. Los porcentajes son pesos de simulación. ':'')+(base?'El modelo original utiliza un conjunto reducido de señales. ':'')+
 'Estilo y once habitual de los últimos cinco partidos, sin confirmar la titularidad. xG medio de hasta ocho partidos con datos en 65 días. Lesiones según el último informe previo de hasta diez días. Un guion indica que falta el dato.';
}

function changeSource(keep,unchanged=false){
 const prev=$('league').value;
 const leagues=[...new Set(all.filter(g=>(!g.real)===pending()).map(g=>g.liga))].sort();
 options('league',leagues.map(x=>[x,x]));
 if(leagues.includes(prev))$('league').value=prev;
 else if(leagues.includes('Premier League'))$('league').value='Premier League';
 changeLeague(keep,unchanged);
}
let leagueGames=[], ticket=0;
const earlier=(a,b)=>a.fecha.localeCompare(b.fecha)||a.local.localeCompare(b.local);
const weekOf=g=>g.jornada??g.estilo?.jornada;
const fold=s=>s.toLocaleLowerCase('es').normalize('NFD').replace(/[\u0300-\u036f]/g,'').trim();
const clubLabel=n=>n==='RCD Espanyol de Barcelona'?'RCD Espanyol':n;
const dayLabel=new Intl.DateTimeFormat('es-ES',{weekday:'short',day:'numeric',month:'short',timeZone:'UTC'});
function changeLeague(keep,unchanged=false){
 const name=$('league').value;
 leagueBrand($('leagueButton'),name,true);
 leagueGames=all.filter(g=>(!g.real)===pending()&&g.liga===name).sort((a,b)=>(weekOf(a)-weekOf(b))||earlier(a,b));
 options('match',leagueGames.map(g=>[g.key,'J'+weekOf(g)+' / '+g.local+' – '+g.visita]));
 const days=leagueGames.map(g=>g.fecha).sort();
 const retained=leagueGames.find(g=>g.key===keep);
 $('match').value=(retained||leagueGames.find(g=>g.fecha===(pending()?days[0]:days.at(-1)))).key;
 if(!retained||!unchanged)changeGame();
}
function miniCrest(name){
 const slot=node('span',null,'miniCrest'), id=window.CLUBS?.[name]?.[0]||(typeof CLUBS!=='undefined'&&CLUBS[name]?.[0]);
 const fallback=()=>{slot.textContent=name.split(/\s+/).map(w=>w[0]).join('').slice(0,3)};
 if(!id){fallback();return slot}
 const image=new Image();
 image.alt='';image.decoding='async';image.draggable=false;
 image.onerror=fallback;image.src='/modelo/crests/'+id+'.png';
 slot.append(image);
 return slot;
}
function fixtureButton(g){
 const btn=node('button',null,'fixtureRow'),active=g.key===$('match').value;
 btn.type='button';
 btn.dataset.key=g.key;
 if(active)btn.setAttribute('aria-current','true');
 const centre=node('span',null,'fixtureCentre');
 const final=g.real?g.real[0][0]+' – '+g.real[1][0]:'VS';
 centre.append(node('b',final,g.real?'resultChip':'vsChip'));
 btn.append(node('span',clubLabel(g.local),'localName'),miniCrest(g.local),centre,miniCrest(g.visita),node('span',clubLabel(g.visita),'visitorName'));
 btn.setAttribute('aria-label','Jornada '+weekOf(g)+', '+dateText(g.fecha)+', '+g.local+' '+final+' '+g.visita);
 btn.onclick=()=>{
  $('matchDialog').close();
  if(!active){$('match').value=g.key;changeGame()}
 };
 return btn;
}
function listFixtures(){
 const menu=$('roundSelect'),query=fold($('clubQuery').value);
 const entries=leagueGames.filter(g=>query?[g.local,g.visita].some(n=>fold(clubLabel(n)).includes(query)||fold(n)===query):String(weekOf(g))===menu.value);
 $('prevRound').disabled=menu.selectedIndex<=0;
 $('nextRound').disabled=menu.selectedIndex===menu.options.length-1;
 $('fixtureCaption').textContent=query?'Todas las jornadas':pending()?'Programados':'Finalizados';
 $('fixtureCount').textContent=entries.length+(entries.length===1?' encuentro':' encuentros');
 const list=$('roundList'),fragment=document.createDocumentFragment();
 let last='';
 for(const g of entries){
  const stamp=(query?'J'+weekOf(g)+' / ':'')+dayLabel.format(new Date(g.fecha+'T12:00:00Z'));
  if(stamp!==last)fragment.append(node('div',stamp,'fixtureDay'));
  last=stamp;
  fragment.append(fixtureButton(g));
 }
 if(!entries.length)fragment.append(node('p','Sin partidos para ese equipo.','noFixtures'));
 list.replaceChildren(fragment);list.scrollTop=0;
}
function changeRound(){
 $('clubQuery').value='';
 listFixtures();
}
$('clubQuery').oninput=listFixtures;
$('roundSelect').onchange=changeRound;
for(const [id,d] of [['prevRound',-1],['nextRound',1]]){
 $(id).onclick=()=>{$('roundSelect').selectedIndex+=d;changeRound()};
}
$('matchTrigger').onclick=()=>{
 const selected=leagueGames.find(g=>g.key===$('match').value);
 const {asset,title,color,code}=badges[selected.liga];
 $('miniLeague').parentNode.dataset.brand=code;
 $('matchesTitle').textContent=title;
 $('miniLeague').src='/modelo/leagues/'+asset;
 $('miniLeague').parentNode.style.background=color;
 $('matchSeason').textContent=$('season').textContent;
 options('roundSelect',[...new Set(leagueGames.map(weekOf))].map(n=>[n,'Jornada '+n]));
 $('roundSelect').value=String(weekOf(selected));
 changeRound();
 $('matchTrigger').setAttribute('aria-expanded','true');
 $('matchDialog').showModal();
 $('roundList').querySelector('[aria-current]')?.scrollIntoView({block:'nearest'});
};
$('closeMatches').onclick=()=>$('matchDialog').close();
$('matchDialog').onclick=e=>{if(e.target===$('matchDialog'))$('matchDialog').close()};
$('matchDialog').onclose=()=>$('matchTrigger').setAttribute('aria-expanded','false');
function teamColors(home,away){
 const rgb=hex=>hex.slice(1).match(/../g).map(pair=>parseInt(pair,16));
 const distance=(x,y)=>Math.hypot(...rgb(x).map((v,i)=>v-rgb(y)[i]));
 // Prioridad a los tonos principales. Ante un cruce similar, usar un color del mismo club.
 for(const [a,b] of [[1,1],[1,2],[2,1],[2,2]]){
  if(distance(home[a],away[b])>=48)return [home[a],away[b]];
 }
 return [home[1],away[1]];
}
function paintClub(side,name,id,color){
 const box=$(side+'Team'),slot=box.querySelector('.crest');
 box.style.setProperty('--team',color);
 box.setAttribute('aria-label',name);
 box.setAttribute('role','img');
  const initials=name.split(/\s+/).map(x=>x[0]).join('').slice(0,3).toUpperCase();
 if(!id){slot.textContent=initials;return}
 const badge=new Image();
 badge.alt='';
 badge.onerror=()=>{if(slot.firstChild===badge)slot.textContent=initials};
 const dark=[111,364,393,2250,997].includes(id)&&color===CLUBS[name][1];
 if([367,133,2950,7860].includes(id)&&color===CLUBS[name][2])badge.style.filter='brightness(0) invert(1)';
 badge.src='/modelo/crests/'+id+(dark?'-dark':'')+'.png';
 slot.replaceChildren(badge);
}
function renderClubs(local,visita){
 const clubs=typeof CLUBS==='undefined'?{}:CLUBS;
 const home=clubs[local]||[0,'#13284c','#217481'];
 const away=clubs[visita]||[0,'#861435','#353540'];
 const [left,right]=teamColors(home,away);
 paintClub('home',local,home[0],left);
 paintClub('away',visita,away[0],right);
 $('homeName').textContent=local;
 $('awayName').textContent=visita;
 $('stats').style.setProperty('--homeColor',left);
 $('stats').style.setProperty('--awayColor',right);
}
function renderProjectedXI(panel){
 panel.hidden=tab==='simulation';
 if(panel.hidden)return;
 $('xiStatus').textContent=game.combinada?'V2 combinada':'V2 experimental';
 $('xiSummary').textContent='Once previsto y bajas';
 $('xiModel').textContent='Los goles se estiman con el ataque, la defensa, la localía, los remates y el Híbrido J2. El once y las bajas se usan para las demás estadísticas.';
 $('xiNote').textContent='Los partes son anteriores al partido. Las bajas pueden cambiar y los relevos indican quién podría ocupar la plaza en el once.';
 $('xiTeams').replaceChildren(...game.equiposV2.map((team,i)=>{
  const club=i?game.visita:game.local, block=node('div'),head=node('div',null,'xiTeam');
  head.append(miniCrest(club),node('b',clubLabel(club)));
  block.append(head,node('small',team.partidos+' partidos previos'),
   node('small',team.parteNombres?'Parte del '+dateText(team.parteNombres):team.parte?'Recuento del '+dateText(team.parte):'Sin parte reciente','v2Availability'));
  if(!team.parteNombres&&team.parte)block.append(node('small',team.bajas+' bajas informadas sin identificación'));
  if(team.ausentes?.length || team.soloParte?.length){
   const group=node('div',null,'absences');
   for(const person of team.ausentes||[]){
    const line=node('div'),note=node('small',person.motivo+' ('+dateText(person.fecha)+')');
    line.append(node('b',person.jugador),note);
    if(person.relevo)line.append(node('small','Posible relevo: '+person.relevo,'replacement'));
    else if(person.habitual)line.append(node('small','Relevo por confirmar'));
    group.append(line);
   }
   for(const person of team.soloParte||[]){
    const line=node('div');
    line.append(node('b',person.jugador),node('small',person.motivo+' ('+dateText(person.fecha)+')'),
      node('small','Según el parte, sin historial suficiente para estimar un relevo.'));
    group.append(line);
   }
   block.append(group);
  }else if(team.parteNombres)block.append(node('small','Sin bajas identificadas en el plantel previo.'));
  if(team.titulares.length)block.append(node('b',team.titulares.length===11?'Once previsto':'Alineación parcial','elevenTitle'));
  const list=node('ul');
  for(const name of team.titulares)list.append(node('li',name));
  block.append(team.titulares.length?list:node('p','Sin once previo suficiente.'));
  return block;
 }));
}
function renderXI(){
 const panel=$('hybridInfo'),data=game.previaXI;
 for(const el of [panel.querySelector('.xiToggle'),$('xiCompare'),$('xiEffects'),$('xiHistory')])el.hidden=!!game.perfilV2;
 if(game.perfilV2){renderProjectedXI(panel);return}
 panel.hidden=!data||tab==='simulation';
 if(panel.hidden)return;
 const ref=data.referencia, names=[game.local,game.visita];
 const trial=$('testXI').checked;
 const reconstructed=data.equipos.every(x=>x.origen==='reconstruido');
 $('xiStatus').textContent=data.captura?'Once publicado':reconstructed?'Titulares reconstruidos':'Once probable';
 $('xiSummary').textContent=(trial?'Ensayo activo':'Alineaciones')+' y '+(ref.tipo==='directo'?'cruces directos':ref.tipo==='comunes'?'rivales comunes':'antecedentes');
 $('xiModel').textContent=trial?'Ensayo experimental con 500.000 simulaciones. Usa el historial de los titulares y pondera los antecedentes por antigüedad.':game.corteMovil?'Híbrido desde la jornada 2. Partidos previos del local y visitante en esta liga, respectivamente, '+game.corteMovil.equipo.join(' y ')+'. Se ponderan los modelos con sus errores anteriores.':game.historico?'Cálculo histórico con Estilo y once y el ajuste de copas. Ajustado aún no estaba disponible.':'Ajustado + copas estima los marcadores con 500.000 simulaciones. Las estadísticas conservan las 100.000 simulaciones de Ajustado.';
 $('xiNote').textContent=data.captura?'Titulares registrados antes del inicio, a las '+new Date(data.captura).toISOString().slice(11,16)+' UTC.':reconstructed?'Se usaron los nombres de los titulares del acta. No consta la hora del anuncio.':'El once se estima con las últimas titularidades. Aún no hay una alineación confirmada para ambos equipos.';
 $('xiTeams').replaceChildren(...data.equipos.map((team,i)=>{
  const block=node('div'),head=node('div',null,'xiTeam');
  head.append(miniCrest(names[i]),node('b',clubLabel(names[i])));
  block.append(head,node('small',team.partidos+' partidos previos'),node('small',team.repiten==null?'Sin once anterior':team.repiten+' repiten titularidad'));
  const list=node('ul');
  for(const name of team.titulares)list.append(node('li',name));
  block.append(list);
  return block;
 }));
 const direct=ref.tipo==='directo';
 const heading=!ref.n?'Sin referencias comparables':ref.n+(direct?(ref.n===1?' cruce directo':' cruces directos'):(ref.n===1?' rival común':' rivales comunes'));
 $('xiHistory').replaceChildren(node('b',heading+' en los últimos 365 días'));
 if(ref.n){
  for(const r of ref.casos.slice(0,3)){
   const row=node('div',null,'xiResult');
   if(direct){
    const swap=r.sede===-1;
    row.append(node('small',dateText(r.fecha)),node('span',clubLabel(names[+swap])+' '+(swap?r.visita:r.local)+' – '+(swap?r.local:r.visita)+' '+clubLabel(names[+!swap])));
   }else{
    row.append(node('small','Ante '+r.rival));
    for(const [i,key] of ['local','visita'].entries())row.append(node('span',clubLabel(names[i])+' '+r[key].join(' – ')+' ('+dateText(r.fechas[i])+')'));
   }
   $('xiHistory').append(row);
  }
 }
 const effect=!ref.ventaja?'Sin ventaja en los antecedentes.':'Ligera ventaja para '+names[ref.ventaja>0?0:1]+' según '+(direct?'los cruces directos.':'los rivales comunes.');
 $('xiEffects').textContent=effect+' '+(trial?'El ensayo ajusta ambas estimaciones con el once y los antecedentes.':'Los antecedentes y el once solo modifican el cálculo al activar el ensayo.');
 const [base,now]=[game.hibrido,game.hibrido.ensayo];
 $('xiCompare').replaceChildren(...[base,now].map((p,i)=>{
  const row=node('div');
  row.append(node('span',i?'Con ajuste':'Híbrido'),node('b',p.marcadores.map(m=>m.local+'–'+m.visita).join('     ')));
  row.classList.toggle('chosen',Boolean(i)===trial);
  return row;
 }));
}
$('testXI').onchange=changeGame;
let observing=false;
async function checkXI(){
 if(observing||document.hidden||!game||game.real||tab!=='forecast'||!game.previaXI?.inicio)return;
 const left=Date.parse(game.previaXI.inicio)-Date.now();
 if(left<=0){
  $('cutoff').textContent='Partido iniciado. Se conserva la última previsión previa al inicio.';
  return;
 }
 if(left>7200000)return;
 const current=ticket,item=leagueGames.find(g=>g.key===$('match').value);
 if(!item)return;
 observing=true;
 try{
  const {hibrido,movil}=await request('once/'+item.key);
  if(current!==ticket||tab!=='forecast'||!hibrido?.previaXI.captura||item.hibrido?.previaXI.captura===hibrido.previaXI.captura)return;
  item.hibrido=hibrido;
  if(movil)item.movil=movil;
  await changeGame();
 }catch{ /* Mantener el último pronóstico si se interrumpe la conexión. */ }
 finally{observing=false}
}
setInterval(checkXI,90000);
document.addEventListener('visibilitychange',checkXI);
async function changeGame(){
 const current=++ticket;
 generation++;stop();
 const item=leagueGames.find(g=>g.key===$('match').value);
 $('roundTag').textContent='Jornada '+weekOf(item);
 $('date').textContent=dateText(item.fecha);
 $('matchTrigger').setAttribute('aria-label','Elegir partido. Jornada '+weekOf(item)+' / '+dateText(item.fecha));
 const detail=item.historico&&!item.details;
 $('content').classList.toggle('fetchingGame',!!detail);
 $('gameLoading').hidden=!detail;
 if(detail){
  try{
   const data=await request('partido/'+item.key);
   if(current!==ticket)return;
   if(data.key!==item.key)throw Error('service');
   item.details=data;
  }catch(e){
   if(current===ticket)error(e);
   return;
  }finally{
   if(current===ticket){
    $('content').classList.remove('fetchingGame');
    $('gameLoading').hidden=true;
   }
  }
 }
 const original=item.details||item;
 const picker=$('variant');
 const duel=!!original.duelo,cups=!!original.copas,hybrid=!!original.hibrido,rolling=!!original.movil;
 picker.querySelector('[value=cups]').textContent=(original.historico?'Estilo':'Ajustado')+' + copas (100.000 simulaciones)';
 const style=!!original.mezcla||!!original.estilo;
 const paired=(hybrid||rolling||!!original.v2)&&!original.sinPrevia;
 const v2Available=!!original.v2;
 const hybridAvailable=hybrid||rolling;
 const hybridKey=(original.historico||!hybrid)&&rolling?'rolling':'hybrid';
 for(const o of picker.options){
  if(paired){o.hidden=o.disabled=!((v2Available&&o.value==='v2')||(hybridAvailable&&o.value===hybridKey));continue}
  o.hidden=o.disabled=o.value==='v2'||!(o.value==='rolling'?rolling:o.value==='hybrid'?hybrid:o.value==='cups'?cups:o.value==='duel'?duel:o.value==='style'?style:original.base);
 }
 const initial=paired?(v2Available&&original.v2.combinada?'v2':hybridAvailable?hybridKey:'v2'):original.real&&rolling?'rolling':hybrid?'hybrid':original.base?'new':cups?'cups':'style';
 const requested=paired&&['hybrid','rolling'].includes(picker.dataset.preference)?hybridKey:picker.dataset.preference;
 const preferred=Array.from(picker.options).find(o=>o.value===requested&&!o.disabled);
 if(!original.sinPrevia)picker.value=preferred?.value||initial;
 const base=!!original.base&&picker.value==='base', isStyle=style&&picker.value==='style';
 const useV2=paired&&picker.value==='v2';
 $('modelPair').hidden=!paired;
 if(paired){
  $('useHybrid').disabled=!hybridAvailable;
  $('useV2').disabled=!v2Available;
  $('useV2').querySelector('strong').textContent=original.v2?.combinada?'V2 combinada':'V2';
  $('useV2').querySelector('small').textContent=v2Available?(original.v2.combinada?(original.v2.calibrada?'1X2 calibrado':'1X2 con UEFA'):'Goles y plantel'):'Sin datos';
  $('useHybrid').dataset.key=hybridKey;
  $('useHybrid').querySelector('strong').textContent=hybridKey==='rolling'?'Híbrido J2':'Híbrido';
  $('useHybrid').querySelector('small').textContent=!hybridAvailable?'Sin datos':hybridKey==='rolling'?'Por jornada':'Con alineación';
  $('useHybrid').setAttribute('aria-pressed',String(!useV2));
  $('useV2').setAttribute('aria-pressed',String(useV2));
 }
 const useRolling=rolling&&picker.value==='rolling';
 const useHybrid=useRolling||(hybrid&&picker.value==='hybrid');
 const useCups=cups&&picker.value==='cups';
 const useDuel=duel&&picker.value==='duel';
 game=isStyle&&original.estilo?{...original,...original.estilo}:base?{...original,...original.base}:original;
 if(useCups)game={...original,...original.copas,mezcla:null,previa:null,previaEstilo:null,frecuentes:null,contexto:original.estilo?.contexto||original.contexto};
 if(useHybrid){
  const p=useRolling?original.movil:original.hibrido,trial=$('testXI').checked;
  game={...original,...p,hibrido:p,...(trial?p.ensayo:{}),medias:trial?null:p.medias,mezcla:null,previa:null,previaEstilo:null,frecuentes:null,
        externos:original.copas.externos,contexto:original.estilo?.contexto||original.contexto};
 }
 if(useV2){
  game={...original,...original.v2,medias:null,mezcla:null,previa:null,previaXI:null,
    previaEstilo:null,frecuentes:null,forma:null,contexto:null,externos:null,intervalo:null};
 }
 if(useDuel){
  game={...original,...original.duelo,mezcla:null,previa:null,previaEstilo:null,frecuentes:null,contexto:original.estilo?.contexto||original.contexto};
  if(original.intervalo){
   game.intervalo=original.intervalo.map((bounds,i)=>[game.intervaloGoles[i],...bounds.slice(1)]);
  }
 }
 $('matchContext').querySelector('summary').textContent=useCups?'Partidos de copa y contexto previo':isStyle?'Estilo y rotaciones de los equipos':useDuel?'Duelo de ataque y defensa':'Claves previas al partido';
 limit=(useHybrid||useV2)?game.size:base?10000:simSize;
 showContext(base);
 $('variantBox').hidden=true;
 options('side',[[BY_TEAM,'Por equipo'],[TOTAL,'Total'],[0,game.local],[1,game.visita]]);
 renderClubs(game.local,game.visita);
 pricePanel(original,useV2?'V2':useRolling?'H':'H_habitual');
 const final=$('finalScore');
 final.hidden=!game.real;
 final.textContent=game.real?game.real[0][0]+' – '+game.real[1][0]:'';
 final.setAttribute('aria-label','Marcador final '+final.textContent);
 $('cutoff').textContent=useV2?(game.combinada?'Marcadores de V2 y 1X2 de V2 con UEFA. '+(game.real?'Pronóstico reconstruido antes del partido.':'Datos hasta el '+dateText(game.generado_con)+'.'):(game.real?'V2 reconstruida con datos previos al partido':'V2 con datos hasta el '+dateText(game.generado_con))):game.sinPrevia?'La primera jornada aún no tiene partidos previos para pronosticar.':
  (game.historico&&!useDuel&&!useCups&&!useHybrid?'Estilo y once. ':'')+(game.real?'Pronóstico reconstruido con datos hasta el ':'Datos hasta el ')+dateText(game.hasta);
 if(game.finalESPN)$('cutoff').textContent='Resultado final y estadísticas de ESPN. Previsión conservada antes del inicio.';
 document.querySelector('[data-tab="results"]').disabled=!game.real;
 document.querySelector('[data-tab="forecast"]').disabled=!!game.sinPrevia;
 document.querySelector('[data-tab="simulation"]').disabled=!!game.sinPrevia;
 if(!game.real&&tab==='results')tab='forecast';
 number=1;events=[];loaded=false;marketOptions=null;cards=null;

 openTab(game.sinPrevia?'results':tab);
}
function selection(){
 const g=game,probs=g.probabilidad;
 return [g.local,'Empate',g.visita][probs.indexOf(Math.max(...probs))];
}
function renderOutcomes(){
 const list=$('odds'),probs=game.probabilidad;
 list.replaceChildren();
 list.hidden=tab==='simulation'||!!game.sinPrevia||!Array.isArray(probs)||probs.length!==3||!probs.every(Number.isFinite);
 if(list.hidden)return;
 $(tab).append(list);
 const favorite=probs.indexOf(Math.max(...probs));
 const actual=game.real&&Math.sign(game.real[1][0]-game.real[0][0])+1;
 const names=[game.local,'Empate',game.visita];
 probs.forEach((p,i)=>{
  const card=node('div',null,'signCard'),primary=i===favorite;
  const symbol=['1','X','2'][i],label=['Local, '+game.local,'Empate','Visita, '+game.visita][i];
  const hit=tab==='results'&&primary&&i===actual;
  card.setAttribute('role','listitem');
  card.setAttribute('aria-label',symbol+'. '+label+', '+pct(p)+(primary?', pronóstico del modelo':'')+(hit?', acierto':''));
  card.classList.toggle('favorite',primary);
  markHit(card,hit);
  card.append(node('span',symbol,'signKey'),node('span',names[i],'signName'),node('strong',pct(p)));
  list.append(card);
 });
}
function forecast(){
 const band=$('confidenceBox'),level=game.confianza;
 band.hidden=!(game.perfilV2&&level);
 if(!band.hidden){
  band.dataset.level=level.nivel;
  $('confidenceName').textContent='Confianza '+level.nivel.toLowerCase();
  $('confidenceRate').textContent=level.n?(level.aciertos+' de '+level.n+' partidos previos ('+pct(level.aciertos/level.n)+')'):'Sin partidos previos de este nivel';
  $('confidenceBase').textContent='Probabilidad original del favorito '+pct(Math.max(...game.probabilidadOriginal));
 }

 const [a,b]=[...game.probabilidad].sort((u,v)=>v-u);
 $('score').textContent='';$('subtitle').textContent=a-b<.01?'Pronóstico muy parejo':(selection()==='Empate'?'El empate es el resultado más probable':selection()+' tiene mayor probabilidad de ganar');
}
function sealedView(){
 const area=$('sealed');
 area.hidden=!game.sellados;
 area.replaceChildren();
 if(area.hidden)return;
 const models=Object.entries(game.sellados);
 const [a,b]=game.real.map(v=>v[0]);
 const sign=a>b?0:a===b?1:2;
 const labels=['1','X','2'];
 const result=a+'–'+b;
 const header=node('div',null,'sealed-head');
 header.append(node('strong','Pronósticos sellados'),node('b','Final  '+result));
 area.append(header,node('div',game.local+'  /  '+game.visita,'sealed-match'));
 const row=(box,values,kind='td')=>{
   const tr=node('tr');
   values.forEach(x=>{const cell=node(kind);cell.append(x);tr.append(cell)});
   box.append(tr);
 };
 const outcome=node('table');
 row(outcome,['Modelo','1X2','Principal','Top 3'],'th');
 const badge=(text,hit)=>node('span',text,hit?'sealed-hit':'');
 for(const [name,m] of models){
   const pick=m.probabilidad.indexOf(Math.max(...m.probabilidad));
   const scores=m.top.map(p=>p.join('–'));
   const label=node('b',name);
   label.append(node('small',m.utc.slice(8,10)+'/'+m.utc.slice(5,7)+' '+m.utc.slice(11,16)));
   const market=node('div');
   market.append(badge(labels[pick],pick===sign),node('small',pct(m.probabilidad[pick])));
   const trio=node('div',null,'sealed-top');
   trio.append(...scores.map(s=>badge(s,s===result)));
   row(outcome,[label,market,badge(scores[0],scores[0]===result),trio]);
 }
 area.append(outcome,node('small','Hora UTC de emisión. El verde indica un acierto.','sealed-note'));
 const tabs=node('div',null,'sealed-teams'), table=node('table');
 const select=i=>{
   [...tabs.children].forEach((btn,k)=>btn.setAttribute('aria-pressed',String(i===k)));
   table.replaceChildren();
   row(table,['Estadística','V2','Híbrido J2','Real'],'th');
   stats.forEach((name,k)=>{
      const real=game.real[i][k];
      const predicted=models.map(([,m])=>{
        const v=m.estimacion[i][k];
        const span=badge(Number.isFinite(v)?String(Math.round(v)):'—',hitCount(v,real));
        if(Number.isFinite(v))span.title='Media sellada '+fmt(v);
        return span;
      });
      row(table,[statLabel(k),...predicted,node('b',Number.isFinite(real)?real:'—')]);
   });
 };
 [game.local,game.visita].forEach((name,i)=>{
    const button=node('button',name);button.type='button';button.onclick=()=>select(i);tabs.append(button);
 });
 area.append(tabs,table);
 select(0);
}
function results(){
 sealedView();
 const [a,b]=game.real.map(v=>v[0]);
 $('verdict').hidden=!!game.sinPrevia;
 if(game.sinPrevia){
  $('score').textContent='';
  $('prior').hidden=true;
  $('subtitle').textContent=a===b?'Empate':'Victoria de '+(a>b?game.local:game.visita);
  return;
 }
 const saved=game.mezcla?game.previaEstilo:game.previa;
 const earlier=saved?.fecha<game.fecha?saved:null;
 $('prior').hidden=!earlier;
 if(earlier){
  const hit=earlier.top.some(s=>s.local===a&&s.visita===b);
  markHit($('prior'),hit);
  $('prior').textContent=(game.mezcla?'Estilo y once guardó ':'Se guardaron ')+earlier.top.map(s=>s.local+'–'+s.visita).join(', ')+(hit?'. El marcador estaba entre los tres.':'. El marcador quedó fuera de los tres.');
 }
 const outcome=a===b?'Empate':a>b?game.local:game.visita;
 $('score').textContent='';
 $('subtitle').textContent=outcome===selection()?'El pronóstico coincidió con el resultado':'El resultado fue distinto al previsto';
 markHit($('verdict'),outcome===selection());
 const forecastCell=node('span'),actualCell=node('span');
 forecastCell.append(node('small','Pronóstico 1X2'),node('b',selection()),node('small',pct(Math.max(...game.probabilidad))));
 actualCell.append(node('small','Resultado final'),node('b',outcome),node('small',a+' – '+b));
 $('verdict').replaceChildren(forecastCell,actualCell);
}
let cards=null;
const playerMetrics=[...players,'Goles'];
const valueOrDash=v=>Number.isFinite(v)?String(v):'—';
function shirt(c,compare){
 const num=compare&&c.matchShirt||c.shirt;
 const icon=node('span',null,'jersey'+(num?'':' missingNumber'));
 const color=$('stats').style.getPropertyValue(c.club?'--awayColor':'--homeColor')||'#253871';
 icon.style.setProperty('--kit',color);
 icon.innerHTML='<svg viewBox="0 0 48 46" aria-hidden="true"><path d="M16 3 9 6 2 16l7 5 3-4v25h24V17l3 4 7-5-7-10-7-3q-8 10-16 0Z" fill="currentColor" stroke="#15203b" stroke-opacity=".24" stroke-linejoin="round"/><path d="M16 3q8 14 16 0M3 14l7 5m28 0 7-5M12 39h24" fill="none" stroke="white" stroke-width="1.6" opacity=".75"/></svg>';
 icon.append(node('b',num||'–'));
 icon.title=num?(compare&&c.matchShirt?'Dorsal del partido':'Último dorsal registrado el '+dateText(c.shirtDate)):'Dorsal sin confirmar';
 return icon;
}
function prediction(c,i){
 const r=c.stats[i],basic=game.historico||$('variant').value==='base';
 const count=i===6?(r[4]==null?null:r[0]):basic?(r[2]??r[0]):(r[3]??r[0]);
 const chance=i===6||!basic?r[4]:null;
 return {count:Number.isFinite(count)?Math.round(count):null,chance,actual:r[1]};
}
function openPlayer(c){
 const compare=tab==='results',club=[game.local,game.visita][c.club];
 const icon=shirt(c,compare);
 $('playerBadge').replaceChildren(icon);
 $('playerName').textContent=compare&&c.actualName||c.name;
 $('playerClub').textContent=club+(compare?(c.starter?' (titular)':' (suplente que jugó)'):'');
 $('playerIdentity').textContent=icon.title;
 if(compare&&c.own)$('playerIdentity').textContent+=' | '+c.own+(c.own===1?' autogol':' autogoles');
 $('playerMetrics').replaceChildren();
 const header=node('tr');
 for(const t of ['Acción','Prev.','1 o más',...(compare?['Real']:[])])header.append(node('th',t));
 $('playerHead').replaceChildren(header);
 for(const i of [6,0,1,2,5,3,4]){
  const {count,chance,actual}=prediction(c,i);
  const tr=node('tr'),caption=node('td'),symbol=statLabel([1,2,4,5,0,4,0][i]).firstElementChild;
  const label=node('span',null,'statLabel');
  label.append(symbol,node('span',playerMetrics[i]));
  caption.append(label);
  tr.append(caption,node('td',valueOrDash(count)),node('td',Number.isFinite(chance)?pct(chance):'—'));
  if(compare){
   const real=node('td',valueOrDash(actual));
   markHit(real,hitCount(count,actual));
   tr.append(real);
  }
  $('playerMetrics').append(tr);
 }
 $('playerFoot').textContent=(c.before?'El porcentaje indica la probabilidad de una o más acciones si juega. La previsión es el conteo redondeado.':'Sin previsión individual anterior al partido.')+
  (compare?' El verde señala un conteo exacto.':'')+' El guion indica que falta el dato.';
 $('playerDialog').showModal();
}
$('closePlayer').onclick=()=>$('playerDialog').close();
$('playerDialog').onclick=e=>{if(e.target===$('playerDialog'))$('playerDialog').close()};
function lineup(){
 const section=$('individual'),out=$('plist');
 section.hidden=tab==='simulation'||!game.full;
 out.replaceChildren();
 if(section.hidden)return;
 const k=+$('metric').value, compare=tab==='results';
 const visible=(cards||[]).filter(c=>compare?c.played:c.before);
 $('playerNote').textContent=cards===null?'Cargando jugadores…':!visible.length?'Sin fichas individuales para esta fecha.':
  (compare?'Jugadores que participaron. ':'Posibles participantes según los últimos cinco encuentros. ')+
  (game.sinPrevia?'Solo datos del partido. ':k===6?'Ordenados por probabilidad de marcar si juegan. ':'Ordenados por previsión. ')+
  'Pulsa una camiseta para ver la ficha. Los dorsales sin confirmar se muestran con un guion.';
 if(game.perfilV2&&cards?.length)$('playerNote').textContent+=' Las fichas individuales se comparten con el Híbrido.';
 const by=c=>{const v=prediction(c,k);return k===6?(v.chance??-1):(v.count??-1)};
 for(const [i,club] of [game.local,game.visita].entries()){
  const rows=visible.filter(c=>c.club===i).sort((a,b)=>by(b)-by(a)||(compare?(b.stats[k][1]??-1)-(a.stats[k][1]??-1):0)||a.name.localeCompare(b.name));
  if(!rows.length)continue;
  const group=node('div',null,'squadGroup'),heading=node('h3');
  heading.append(miniCrest(club),node('span',club),node('small',String(rows.length)));
  group.append(heading);
  const table=node('table'),thead=node('thead'),header=node('tr'),body=node('tbody');
  for(const title of ['Jugador',...(game.sinPrevia?[]:[k===6?'Marca':'Prev.']),...(compare?['Real']:[])])header.append(node('th',title));
  thead.append(header);table.append(thead,body);
  for(const c of rows){
   const {count,chance,actual}=prediction(c,k);
   const tr=node('tr'),cell=node('td'),button=node('button',null,'playerBtn');
   button.type='button';
   const name=compare&&c.actualName||c.name;
   button.setAttribute('aria-label','Ficha de '+name+', '+club);
   const kit=shirt(c,compare);
   const caption=node('span',name);
   if(compare&&c.shirt&&!c.matchShirt)caption.append(node('small','Dorsal anterior','priorKit'));
   button.append(kit,caption);
   button.onclick=()=>openPlayer(c);
   cell.append(button);tr.append(cell);
   if(!game.sinPrevia)tr.append(node('td',k===6?(Number.isFinite(chance)?pct(chance):'—'):valueOrDash(count),'playerForecast'));
   if(compare){
    const real=node('td',valueOrDash(actual));
    if(k===6&&count!=null)real.append(node('small','Prev. '+count));
    markHit(real,hitCount(count,actual));
    tr.append(real);
   }
   body.append(tr);
  }
  const box=node('div',null,'squadScroll');box.append(table);group.append(box);out.append(group);
 }
}
function disputed(i,k){
 return game.acta?.differences?.some(([s,j])=>j===k&&(i===TOTAL||s===i));
}
function showAudit(){
 const panel=$('reviewSource'),doc=game.acta;
 panel.hidden=tab!=='results'||!doc?.id;
 panel.replaceChildren();
 if(panel.hidden)return;
 const link=node('a','Ver ficha de ESPN');
 link.href='https://www.espn.com/soccer/match/_/gameId/'+doc.id;
 link.target='_blank';link.rel='noopener noreferrer';
 panel.append(node('span',doc.full?'Datos contrastados con la ficha de ESPN. ':'Marcador, remates, faltas y córners contrastados con ESPN. '),link);
 (game.autogoles||[]).forEach((n,i)=>{
  if(n)panel.append(node('p','El marcador de '+[game.local,game.visita][i]+' incluye '+n+(n===1?' autogol del rival.':' autogoles del rival.')));
 });
 if(doc.correction)panel.append(node('p','Córners locales corregidos a 6 según '+doc.correction+' y Sports Data Vault.'));
 for(const [i,j,n,source] of doc.differences||[]){
  panel.append(node('p',[game.local,game.visita][i]+' registra '+game.real[i][j]+' en '+stats[j].toLowerCase()+'. '+source+' registra '+n+'. Cifra en revisión.','dataWarning'));
 }
}
function showRuns(){
 const section=$('formBox'),info=game.forma;
 section.hidden=!info||tab==='simulation';
 if(section.hidden)return;
 const [home,away]=info.rachas;
 writeTable('streakHead',[[game.local,'Racha previa',game.visita]],'th');
 const fields=[['sin_marcar','Sin marcar'],['derrotas','Derrotas'],['victorias','Victorias'],['invicto','Sin perder']];
 writeTable('streakRows',fields.map(([k,label])=>[home[k],label,away[k]]));
 $('formSample').textContent='Partidos consecutivos de liga antes de esta jornada. '+info.ajustes+' encuentros anteriores para calibrar los perfiles.';
 const compare=tab==='results';
 writeTable('conditionalScores',info.comparacion.map(m=>[
  m.perfil,...[1,0,2].map(i=>[m.marcadores[i].join('–'),pct(m.pesos[i])])
 ]));
 Array.from($('conditionalScores').rows).forEach((row,k)=>{
  const model=info.comparacion[k];
  [1,0,2].forEach((i,j)=>{
   const p=model.marcadores[i];
   markHit(row.cells[j+1],compare&&p[0]===game.real[0][0]&&p[1]===game.real[1][0]);
  });
 });
}
function comparisonHeader(){
 const teams=node('tr'),columns=node('tr');
 for(const [i,club] of [game.local,game.visita].entries()){
  const group=node('th'),title=node('span',null,'clubTitle');
  group.colSpan=2;
  group.scope='colgroup';
  title.append(miniCrest(club),node('span',club));
  group.append(title);
  teams.append(group);
  if(i===0){
   const middle=node('th','Acción','actionColumn');
   middle.rowSpan=2;
   middle.scope='col';
   teams.append(middle);
  }
  for(const name of ['Previsto','Real']){
   const th=node('th',name);
   th.scope='col';
   columns.append(th);
  }
 }
 $('cols').replaceChildren(teams,columns);
}

function compareStat(predCell,realCell,forecast,observed,team,stat){
 if(tab!=='results'||!Number.isFinite(forecast)||!Number.isFinite(observed)||
    (stat!=null&&disputed(team,stat)))return;
 // La posesión se presenta con un decimal, los demás conteos se muestran enteros.
 const visible=x=>stat==null?Number(x.toFixed(1)):Math.round(x);
 const difference=visible(observed)-visible(forecast);
 if(difference===0){
  markHit(predCell,true);markHit(realCell,true);
  return;
 }
 const up=difference>0;
 const ns='http://www.w3.org/2000/svg';
 const arrow=document.createElementNS(ns,'svg'),path=document.createElementNS(ns,'path');
 arrow.setAttribute('class','delta');
 arrow.setAttribute('viewBox','0 0 14 16');
 arrow.dataset.direction=up?'up':'down';
 arrow.setAttribute('role','img');
 arrow.setAttribute('aria-label',up?'Por encima de lo previsto':'Por debajo de lo previsto');
 path.setAttribute('d',up?'M7 14V2M2 7l5-5 5 5':'M7 2v12M2 9l5 5 5-5');
 arrow.append(path);
 realCell.append(arrow);
}
function comparisonRow(label,expected,observed,format,stat){
 const row=node('tr');
 for(const i of [0,1]){
  const forecast=expected?.[i],actual=observed?.[i];
  for(const v of [forecast,actual]){
   const cell=node('td');
   cell.append(Number.isFinite(v)?format(v):'—');
   row.append(cell);
  }
  compareStat(row.cells[i*3],row.cells[i*3+1],forecast,actual,i,stat);
  if(i===0){
   const action=node('th');
   action.scope='row';
   action.append(label);
   row.append(action);
  }
 }
 return row;
}
function extraStatRow(team,compare,pair,label,data,format,stat){
 const expected=data.previsto,actual=data.real;
 if(pair&&compare&&!game.sinPrevia)return comparisonRow(label,expected,actual,format,stat);
 const row=node('tr');
 const add=content=>{
  const td=node('td');
  td.append(content);
  row.append(td);
  return td;
 };
 if(pair){
  const values=compare?actual:expected;
  add(format(values?.[0]));add(label);add(format(values?.[1]));
 }else{
  const value=v=>team===TOTAL?(v?.every(Number.isFinite)?v[0]+v[1]:null):v?.[team];
  const forecast=value(expected),observed=value(actual);
  add(label);
  const pred=game.sinPrevia?null:add(format(forecast));
  if(compare){
   const real=add(format(observed));
   if(pred)compareStat(pred,real,forecast,observed,team,stat);
  }
 }
 return row;
}
function actionThrowIns(team,compare,pair){
 $('throwNote').hidden=true;
 if(tab==='simulation')return;
 if(game.posesion&&team!==TOTAL){
  const label=node('span',null,'statLabel');
  label.append(statLabel(0).querySelector('svg'),'Posesión');
  const percent=n=>Number.isFinite(n)?n.toFixed(1).replace('.',',')+' %':'—';
  const tr=extraStatRow(team,compare,pair,label,game.posesion,percent);
  tr.className='possession';
  tr.title='Porcentaje de posesión. La comparación usa un decimal.';
  $('numbers').append(tr);
 }
 const b=game.bandas;
 if(!b||(!b.previsto&&(!compare||!b.real)))return;
 const label=statLabel(10);
 label.title='Saques de banda';
 const fmt=v=>Number.isFinite(v)?String(Math.round(v)):'—';
 const tr=extraStatRow(team,compare,pair,label,b,fmt,10);
 tr.className='throwIns';
 $('numbers').append(tr);
 $('throwNote').hidden=false;
 $('throwNote').textContent=(b.previsto?'Estimación de saques de banda basada en '+b.muestra+' partidos de varias ligas.':'Saques de banda registrados. Sin muestra previa suficiente para pronosticarlos.')+(compare&&!b.real?' Sin registro del partido.':'');
}
function numbers(){
 $('throwNote').hidden=true;

 const team=side(),compare=tab==='results',sim=tab==='simulation';
 const selectable=game.frecuentes&&team!==TOTAL&&!sim;
 $('countMode').hidden=!selectable;
 const mode=selectable&&$('countMode').value==='mode';
 const calibrated=selectable&&game.forma&&$('countMode').value==='learned';
 $('learnedCounts').disabled=$('learnedCounts').hidden=!game.forma;
 const forecastCounts=calibrated?game.forma.conteos:mode?game.frecuentes:(game.medias||game.estimacion);
 const value=x=>mode||calibrated?String(x):rounded(x);

 $('side').hidden=sim;
 $('statsTitle').textContent=sim?'Acumulado simulado':'Estadísticas';
 const pair=team===BY_TEAM||sim;
 const pairedResult=pair&&compare&&!game.sinPrevia;
 $('stats').classList.toggle('paired',pair&&!pairedResult);
 $('stats').classList.toggle('teamComparison',pairedResult);
 if(game.sinPrevia){
  $('statsTitle').textContent='Estadísticas finales';
  $('help').textContent='Datos reales de la primera jornada.';
  writeTable('cols',[pair?[game.local,'Acción',game.visita]:['Acción','Real']],'th');
  writeTable('numbers',game.real[0].map((v,k)=>pair?[v,statLabel(k),game.real[1][k]]:
    [statLabel(k),team===TOTAL?v+game.real[1][k]:game.real[team][k]]));
  actionThrowIns(team,true,pair);
  return;
 }
 if(pairedResult)comparisonHeader();
 else writeTable('cols',[pair?[game.local,'Acción',game.visita]:compare?['Acción','Previsto','Real']:['Acción','Previsto']],'th');
 $('help').textContent=sim?'Las acciones se suman hasta el minuto seleccionado.':compare?'Las previsiones se redondean al entero más cercano.':team===TOTAL?'Total previsto para los dos equipos, redondeado al entero más cercano.':'Media redondeada del equipo seleccionado.';
 if(sim){replay();return}
 if(pair){
  if(compare){
   $('numbers').replaceChildren(...forecastCounts[0].map((_,k)=>
    comparisonRow(statLabel(k),forecastCounts.map(t=>t[k]),game.real.map(t=>t[k]),Math.round,k)));
  }else{
   writeTable('numbers',forecastCounts[0].map((_,k)=>[value(forecastCounts[0][k]),statLabel(k),value(forecastCounts[1][k])]));
  }
  $('help').textContent=compare?'El verde de fondo indica un acierto. Las flechas comparan el dato real con el previsto.':'Medias redondeadas por equipo. Elige «Total» para ver la suma prevista del partido.';
  if(mode)$('help').textContent='Conteos enteros según frecuencias previas de la liga. Cada indicador se estima por separado.';
  if(calibrated)$('help').textContent='Cada indicador se ajusta según sus aciertos y errores en jornadas anteriores.';
  actionThrowIns(team,compare,true);
  lineup();
  return;
 }
 const val=(a,j)=>team===TOTAL?(a.every(t=>Number.isFinite(t[j]))?a[0][j]+a[1][j]:null):a[team][j];
 writeTable('numbers',forecastCounts[0].map((_,k)=>[statLabel(k),Number.isFinite(val(forecastCounts,k))?value(val(forecastCounts,k)):'—',...(compare?[val(game.real,k)??'—']:[])]));
 if(compare)Array.from($('numbers').rows).forEach((tr,k)=>{
  compareStat(tr.cells[1],tr.cells[2],val(forecastCounts,k),val(game.real,k),team,k);
 });
 if(mode)$('help').textContent='Frecuencia estimada con partidos anteriores del mismo campeonato.';
 if(calibrated)$('help').textContent='Ajuste experimental con errores de jornadas anteriores.';
 actionThrowIns(team,compare,false);
 lineup();
}
async function openTab(next){
 stop();const version=++generation;tab=next;
 document.querySelectorAll('#content .hit').forEach(el=>markHit(el,false));
 $('results').querySelector('h2').textContent=game.sinPrevia?'Resultado final':'Comparación con el partido real';
 const subtitle=$('subtitle');subtitle.hidden=false;
 if(next==='simulation')$('simulation').querySelector('.row').after(subtitle);
 else $(next).querySelector('h2').after(subtitle);
 $('versusMark').toggleAttribute('hidden',tab==='simulation'&&!game.real);
 document.querySelectorAll('nav button').forEach(b=>{
  b.setAttribute('aria-pressed',String(b.dataset.tab===tab));$(b.dataset.tab).hidden=b.dataset.tab!==tab;
 });
 $('individual').hidden=tab==='simulation'||!game.full;
 $('stats').hidden=false;
 $('confidenceBox').hidden=true;
 renderOutcomes();
 exactScores();
 renderXI();
 showRuns();
 showAudit();
 if($('playerDialog').open)$('playerDialog').close();
 $('playerMetrics').replaceChildren();
 renderIndicators();
 try{
  if(tab==='simulation'){
   loaded=false;events=[];$('time').value=0;
   $('play').disabled=$('time').disabled=$('next').disabled=true;
   $('simnote').textContent=(game.simulacionAlineada?'Escenario V2 con el 1X2 del panel. ':game.full?'Escenario del modelo detallado. ':'Modelo de goles. Solo se simula el marcador. ')+'Los tiempos y las posiciones son ilustrativos. El local ataca a la derecha.';
   $('run').textContent=number.toLocaleString('es-ES')+' / '+limit.toLocaleString('es-ES');
   numbers();
   const {counts,rotation}=await request('escena/'+game.key+'/'+number);
   if(version!==generation)return;
   if(rotation)$('simnote').textContent=rotation.map((v,i)=>(i?game.visita:game.local)+(v?' con rotaciones':' con once habitual')).join(', ')+'. Minutos y posiciones ilustrativos.';
   events=schedule(counts);loaded=true;
   $('play').disabled=$('time').disabled=$('next').disabled=false;
   replay();
  }else{
   if(tab==='forecast')forecast();else results();
   numbers();
   if(game.sinPrevia)lineup();
   if(!marketOptions&&(!game.sinPrevia||game.full)){
    const response=await request('jugadores/'+game.key);
    if(version!==generation)return;
    cards=response.cards||[];marketOptions=response.markets||[];lineup();renderIndicators();
   }
  }
 }catch(e){if(version===generation)error(e)}
}
function schedule(counts){
 const ev=[];let seed=number+Number(game.key.slice(1))*10001;
 const rand=()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296};
 counts.forEach((arr,team)=>{
  const [goals,shots=goals,on=goals,c=0,f=0,y=0,r=0,off=0,blocked=0]=arr;
  [goals,shots-on-blocked,on-goals,c,f,y,r,off,blocked].forEach((count,k)=>{
   for(let j=0;j<count;j++){
    const x=k===3?347:k<3?261+rand()*70:35+rand()*290;
    const pos=k===3?(rand()<.5?11:187):k<3?54+rand()*90:20+rand()*158;
    ev.push({minute:1+Math.floor(90*rand()),team,k,x:team?360-x:x,y:pos});
   }
  });
 });
 return ev.sort((a,b)=>a.minute-b.minute)
}
function replay(){
 const t=+$('time').value, values=[Array(10).fill(0),Array(10).fill(0)];
 let last;
 for(const e of events){
  if(e.minute>t)break;
  last=e;const s=values[e.team];s[e.k]++;if(e.k===0)s[2]++;if(e.k===0||e.k===2||e.k===8)s[1]++;if(e.k===2)values[1-e.team][9]++;
 }
 const score=loaded?values[0][0]+' – '+values[1][0]:'–';
 $('clock').textContent=t+'′';
 $('score').textContent=game.real?'':score;
 $('subtitle').textContent=loaded?'Minuto '+t+(game.real?' ('+score+')':''):'Cargando escenario…';
 $('mark').setAttribute('transform',last?'translate('+last.x+' '+last.y+')':'translate(180 99)');
 $('action').textContent=!loaded?'Cargando…':!last?(t?'Sin acciones registradas':'Inicio del partido'):last.minute+'′ '+[game.local,game.visita][last.team]+' — '+['Gol','Remate','Tiro al arco','Córner','Falta','Amarilla','Expulsión','Fuera de juego','Remate bloqueado'][last.k];
 writeTable('numbers',game.estimacion[0].map((_,j)=>[loaded?values[0][j]:'–',statLabel(j),loaded?values[1][j]:'–']));
}
$('play').onclick=()=>{
 if(timer!==null){stop();return}
 if(+$('time').value===90)$('time').value=0;
 $('play').textContent='Pausar';replay();
 timer=setInterval(()=>{ $('time').value=+$('time').value+1;replay();if(+$('time').value>=90)stop() },330);
};
$('time').oninput=()=>{stop();replay()};
$('next').onclick=()=>{number=number%limit+1;openTab('simulation')};
function stepMatch(delta){
 const select=$('match'),n=select.options.length;
 if(n<2)return;
 select.selectedIndex=(select.selectedIndex+delta+n)%n;
 changeGame();
}
$('prevMatch').onclick=()=>stepMatch(-1);
$('nextMatch').onclick=()=>stepMatch(1);
for(const b of [$('useHybrid'),$('useV2')])b.onclick=()=>{
 if($('content').classList.contains('fetchingGame'))return;
 const dest=b.id==='useV2'?'v2':b.dataset.key;
 if($('variant').value===dest)return;
 $('variant').value=dest;
 $('variant').dispatchEvent(new Event('change'));
};
$('variant').onchange=()=>{$('variant').dataset.preference=$('variant').value;changeGame()};$('source').onchange=changeSource;$('league').onchange=changeLeague;$('match').onchange=changeGame;$('side').onchange=$('countMode').onchange=numbers;$('metric').onchange=lineup;
document.querySelectorAll('nav button').forEach(b=>b.onclick=()=>{if(tab!==b.dataset.tab)openTab(b.dataset.tab)});
document.addEventListener('visibilitychange',()=>{if(document.hidden)stop()});
function seasonReport(data){
 const panel=$('seasonReport');
 panel.hidden=!data;
 if(!data)return;
 $('accuracy').hidden=false;
 const optionsList=[['all','Toda la temporada'],...Object.keys(data.ligas).map(k=>['l'+k,k]),
  ...Object.keys(data.jornadas).map(k=>['j'+k,'Jornada '+k])];
 if(data.anteriores)optionsList.push(['initial','Muestra anterior ('+data.anteriores.n+')']);
 options('reportSlice',optionsList);
 const count=(a,b)=>b?[pct(a/b),a.toLocaleString('es-ES')+' de '+b.toLocaleString('es-ES')]:'—';
 function update(){
  const chosen=$('reportSlice').value;
  const r=chosen==='all'?data.temporada:chosen==='initial'?data.anteriores:chosen[0]==='l'?data.ligas[chosen.slice(1)]:data.jornadas[chosen.slice(1)];
  $('reportTitle').textContent=r.n.toLocaleString('es-ES')+' partidos finalizados. Cada predicción se reconstruye con la información anterior al encuentro.';
  const summary=$('featuredScore');
  summary.hidden=!r.principales;
  if(r.principales){
   const [hits,total,pending]=r.principales;
   summary.replaceChildren(node('span','Predicciones principales'),node('strong',total?pct(hits/total):'—'),
    node('small',hits.toLocaleString('es-ES')+' de '+total.toLocaleString('es-ES')+' aciertos evaluables'+(pending?'. Sin evaluar '+pending+'.':'.')));
  }
  const labels=['Goles','Remates','Al arco','Córners','Faltas','Amarillas',null,'Fueras de juego','Bloqueados','Paradas','Saques de banda'];
  const rows=Object.entries(r.porMercado||{}).sort((a,b)=>b[1][1]-a[1][1]);
  $('featuredBreakdown').hidden=!rows.length;
  writeTable('featuredRows',rows.map(([k,[hits,total,pending]])=>[labels[k]||k.toUpperCase(),count(hits,total),String(pending)]));
  writeTable('seasonScores',[[count(r.top1,r.n),count(r.top3,r.n),count(r.top5,r.n),count(r.signo,r.n)]]);
  const stat=(label,[n,exact,line])=>[label,count(exact,n),count(line,n)];
  writeTable('seasonRates',[stat('Todos los datos',r.celdas),...r.porDato.map((v,i)=>stat(data.campos[i],v))]);
 }
 $('reportSlice').onchange=update;
 update();
}
function renderModelReport(info){
 if(!info?.comparacion)return;
 const data=info.comparacion;
 $('v2Results').hidden=false;
 options('v2Scope',Object.entries(data).map(([name,row])=>[name,name+' ('+row.n+')']));
 const show=()=>{
  const r=data[$('v2Scope').value];
  writeTable('v2Rows',[r.ref,'V2'].map(name=>[name,...r.modelos[name].map(n=>[pct(n/r.n),n+' de '+r.n])]));
  const interval=r.diferencia;
  const points=x=>(x>0?'+':'')+fmt(100*x);
  $('v2Foot').textContent='Del '+dateText(r.inicio)+' al '+dateText(r.fin)+'. '+(r.ref==='Híbrido'?'Híbrido habitual. ':'Híbrido J2 reconstruido por jornadas. ')+
    (interval?'Diferencia de la V2 en el top 3 de '+points(interval[0])+' puntos. Intervalo del 95 % de '+points(interval[1])+' a '+points(interval[2])+' puntos.':'');
  $('v2Detail').hidden=!r.estadisticas;
  if(!r.estadisticas)return;
  $('v2Base').textContent=r.ref;
  const total=$('v2Unit').value==='total',n=total?r.n:2*r.n;
  writeTable('v2Stats',Object.keys(r.estadisticas.V2).map(k=>[k,...[r.ref,'V2'].map(name=>{
    const stat=r.estadisticas[name][k],hits=total?stat.total_exacto:stat.exactos;
    return [pct(hits/n),hits+' de '+n];
  })]));
  const more=info.extraStats?.[$('v2Scope').value];
  const extra=$('pairedExtra');
  extra.hidden=!more;
  if(more)extra.textContent=['posesion','bandas'].map(k=>{
   const d=more[k];
   return (k==='posesion'?'Posesión':'Saques de banda')+' en '+d.n+' partidos'+(d.n?', error medio por equipo de '+fmt(d.mae)+(k==='posesion'?' puntos porcentuales':' saques')+'.':'.');
  }).join(' ')+' Son estimaciones compartidas por los dos modelos.';
  $('v2Hint').textContent='Porcentaje de cantidades exactas tras redondear '+(total?'la suma de ambos equipos.':'la previsión de cada equipo.')+' Las rojas suelen ser cero en ambos modelos.';
 };
 $('v2Scope').onchange=$('v2Unit').onchange=show;
 show();
}
function compareStyles(revision,coverage,hybrid){
 const played=all.filter(g=>g.real&&!g.finalESPN&&g.estilo&&g.base&&g.duelo&&g.copas);
 $('styleCheck').hidden=!played.length;
 if(!played.length)return;
 $('styleSample').textContent=played.length+' finalizados en común. Comparación retrospectiva sobre los mismos partidos.';
 if(played.every(g=>g.v2&&g.hibrido)){$('styleCheck').hidden=true;return}
 const profiles=played.every(g=>g.hibrido)?[['Híbrido','hibrido']]:[];
 if(played.every(g=>g.movil))profiles.push(['Híbrido J2','movil']);
 const rows=[...profiles,['Con copas','copas'],['Duelo','duelo'],['Original','base'],['Ajustado',''],['Estilo y once','estilo']].map(([name,key])=>{
  const hits=[0,0,0,0];
  for(const g of played){
   const est=key?g[key]:g;
   const [a,b]=g.real.map(v=>v[0]);
   const rank=[...est.marcadores,...(est.alternativas||[])].findIndex(s=>s.local===a&&s.visita===b);
   [1,3,5].forEach((k,i)=>{if(rank>=0&&rank<k)hits[i]++});
   if(est.probabilidad.indexOf(Math.max(...est.probabilidad))===(a===b?1:a>b?0:2))hits[3]++;
  }
  return [name,...hits.map(v=>[pct(v/played.length),v+' de '+played.length])];
 });
 writeTable('styleRows',rows);
 $('countAccuracy').hidden=!revision||!coverage;
 if(revision&&coverage){
  $('xiTrialScore').hidden=!hybrid?.ensayo;
  if(hybrid?.ensayo){
   const m=hybrid.ensayo;
   $('xiTrialScore').textContent='Ensayo con once y rivales. Acertó el marcador en sus tres opciones en '+m.top3+' de '+m.n+' partidos y acertó '+m.aciertos+' de '+m.cantidad+' cantidades.';
  }
  const names={movil:'Híbrido J2',hibrido:'Híbrido',ajustado:'Ajustado',copas:'Con copas',base:'Original',duelo:'Duelo',estilo:'Estilo y once'};
  const rows=Object.entries(revision).sort((a,b)=>b[1].aciertos-a[1].aciertos);
  const value=(v,n)=>n?[pct(v/n),v+' de '+n]:'—';
  writeTable('countRows',rows.map(([key,r])=>[names[key],value(r.primero,r.n),value(r.aciertos,r.cantidad)]));
  $('coverageNote').textContent='El ajuste de copas incorpora '+Object.values(coverage.partidos).reduce((a,b)=>a+b,0)+' partidos externos de '+coverage.clubes+' clubes. Solo se usa lo conocido antes del encuentro.';
 }
}
function accuracy(report,live){
 const panel=$('accuracy');
 panel.hidden=!report;
 if(!report)return;
 const row=(txt,fields)=>[txt,...fields];
 const update=()=>{
  const subset=$('period').value,observed=subset==='live';
  const set=observed?live:report[subset];
  const current=report.ajuste_goles?'Ajustado':'Experimental';
  const metrics=[['Original',set.original],[current,set.nuevo]];
  if(!observed)metrics.splice(1,0,['Original (100 mil)',set.base100k]);
 
  const percent=(k,n)=>n?pct(k/n):'—';
  $('sample').textContent=observed?(set.guardados+' encuentros con pronóstico previo guardado. '+set.n+' finalizados.'):
       set.n+' partidos, '+(subset==='fijos'?'5 al 20 de diciembre de 2026':subset==='ultimos'?'Última aparición de cada club, sin duplicar encuentros':'5 de diciembre al '+dateText(report.actualizado));
  writeTable('success',metrics.map(([name,rec])=>row(name,[percent(rec.top1,rec.n??set.n),percent(rec.top3,rec.n??set.n),percent(rec.signo,rec.n??set.n)])));
  const modelN=set.nuevo.n??set.n;
  $('outcome').textContent=modelN?'El modelo '+current+' acertó '+set.nuevo.top1+' marcadores principales y '+set.nuevo.top3+' entre las tres opciones en '+modelN+' partidos.'+(set.nuevo.uno_uno!=null?' Predijo 1–1 en '+set.nuevo.uno_uno+' partidos. Terminaron así '+set.uno_uno+'.':''):'Se evaluarán al recibir el resultado oficial.';
  $('errors').hidden=observed;
  if(observed)return;
  const playersMode=$('errorsMode').value==='players';
  const list=playersMode?set.jugadores:set.stats;
  $('errorHint').textContent=playersMode?'Solo jugadores con registro e historial. Mediana frente a la media redondeada de cinco partidos.':'Totales de ambos equipos. El guion indica que falta la comparación original.';
  writeTable('predictionErrors',list.map(s=>{
    const cur=playersMode?s:s.total,old=playersMode?s.anterior:s.original;
    return [s.indicador,old?fmt(old.mae):'—',fmt(cur.mae),pct(cur.exactos/cur.n)];
  }));
 };
 $('period').onchange=update;$('errorsMode').onchange=update;update();
 writeTable('coverageRows',report.cobertura.map(d=>[d.liga,d.finales,d.xG,d.onces,d.partesAmbos]));
}

// Layout follows the available width. Only desktop offers an explicit window toggle.
const client=(tg?.platform||'').toLowerCase();
const desktopClient=['tdesktop','macos','desktop'].includes(client);
const mobileClient=['ios','android','android_x'].includes(client) ||
 (!desktopClient && (navigator.userAgentData?.mobile || /Android|iPhone|iPad|iPod/i.test(navigator.userAgent)));
document.documentElement.classList.toggle('tgMobile',!!mobileClient);

function enableWindowControls(){
 if(typeof tg.requestFullscreen!=='function'||typeof tg.exitFullscreen!=='function'||tg.isVersionAtLeast?.('8.0')===false)return;
 const buttons=document.querySelectorAll('.windowToggle');
 function sync(){
  const full=tg.isFullscreen;
  for(const button of buttons){
   button.hidden=false;
   button.title=full?'Salir de pantalla completa':'Pantalla completa';
   button.setAttribute('aria-label',button.title);
   button.querySelector('span').textContent=full?'Reducir':'Ampliar';
   button.querySelector('path').setAttribute('d',full?
    'M9 3v6H3m12-6v6h6M3 15h6v6m12-6h-6v6':
    'M3 9V3h6m6 0h6v6M3 15v6h6m6 0h6v-6');
  }
 }
 function failed(event){
  if(event?.error==='ALREADY_FULLSCREEN'){sync();return}
  for(const button of buttons)button.hidden=true;
 }
 for(const button of buttons)button.onclick=()=>{
  try{
   const request=tg.isFullscreen?tg.exitFullscreen():tg.requestFullscreen();
   request?.catch?.(failed);
  }catch{failed()}
 };
 tg.onEvent('fullscreenChanged',sync);
 tg.onEvent('fullscreenFailed',failed);
 sync();
}

let scoreRevision='',checkingFinals=false;
function installGames(data,keep=''){
 const today=new Date().toISOString().slice(0,10);
 const next=data.games.filter(g=>g.real||g.key===keep||
  (g.hibrido?.previaXI?.inicio?Date.parse(g.hibrido.previaXI.inicio)>Date.now():g.fecha>today));
 const list=[...next,...(data.calendario||[])];
 if(!list.length)return false;
 const selected=list.find(g=>g.key===keep);
 const finished=selected?.real&&pending();
 const mode=selected?Number(!selected.real):keep?Number(pending()):1;
 all=list;
 options('source',[[1,'Programados'],[0,'Finalizados']].filter(([v])=>all.some(g=>Number(!g.real)===v)));
 if(Array.from($('source').options).some(o=>o.value===String(mode)))$('source').value=String(mode);
 if(finished)tab='results';
 scoreRevision=data.revisionFinales||'';
 const recent=next.filter(g=>g.finalESPN);
 $('espnUpdate').textContent=recent.length?'Resultados de ESPN hasta el '+dateText(recent.map(g=>g.fecha).sort().at(-1))+'. ':'';
 return true;
}
async function refreshFinals(){
 if(!scoreRevision||checkingFinals||document.hidden)return;
 checkingFinals=true;
 try{
  const status=await request('finales');
  if(status.revisionFinales===scoreRevision)return;
  const data=await request('datos');
  const key=$('match').value;
  const same=scoreRevision.split('-')[0]===data.revisionFinales?.split('-')[0];
  const old=leagueGames.find(g=>g.key===key);
  if(!installGames(data,key))return;
  const current=all.find(g=>g.key===key);
  const unchanged=same&&current&&old&&JSON.stringify(old.real)===JSON.stringify(current.real)&&!current.finalESPN;
  changeSource(key,unchanged);
  if($('matchDialog').open){
   const previous=$('roundSelect').value;
   options('roundSelect',[...new Set(leagueGames.map(weekOf))].map(n=>[n,'Jornada '+n]));
   if(leagueGames.some(g=>String(weekOf(g))===previous))$('roundSelect').value=previous;
   listFixtures();
  }
 }catch(e){
  if(e.message==='auth')$('espnUpdate').textContent='Vuelve a abrir la Mini App para renovar la sesión. ';
 }finally{checkingFinals=false}
}
setInterval(refreshFinals,60000);
document.addEventListener('visibilitychange',refreshFinals);

async function init(){
 if(!tg?.initData){failure('Abre este panel desde LuckyBot con tu cuenta de administrador.');return}
 tg.ready();
 if(!desktopClient)tg.expand();
 try{
  const data=await request('datos');
  const {v2Info,actualizacionV2,size,season,updated,count,evaluacion,seguimiento,ajuste_marcador,directory,revisionCantidades,coberturaCopas,revisionHibrido,validacionMovil}=data;
  if(!season){failure('Actualizando los datos de la temporada. Inténtalo de nuevo en un momento.',true);return}
  if(!ajuste_marcador?.goles){
   $('variant').querySelector('[value=new]').textContent='Experimental (100.000 simulaciones)';
   $('variant').value='base';
  }
  setupDirectory(directory);
  accuracy(evaluacion,seguimiento);
  $('season').textContent='Temporada '+season;
   const update=$('update');
   update.textContent=count.toLocaleString('es-ES')+' partidos calculados el '+dateText(updated);
   if(actualizacionV2?.utc){
    const last=new Date(actualizacionV2.utc);
    if(Number.isFinite(+last)){
     const when=last.toLocaleString('es-ES',{day:'2-digit',month:'short',year:'numeric',hour:'2-digit',minute:'2-digit',timeZoneName:'short'});
     update.textContent='Última actualización correcta de V2 el '+when+'. Base nacional hasta el '+dateText(actualizacionV2.resultadosHasta)+'.';
     update.title=last.toISOString();
    }
   }
  installGames(data);simSize=size;
  compareStyles(revisionCantidades,coberturaCopas,revisionHibrido);
  seasonReport(validacionMovil);renderModelReport(v2Info);
  if(!all.length){failure('Aún no hay partidos disponibles para esta temporada.',true);return}
  options('metric',[6,0,1,2,3,4,5].map(i=>[i,playerMetrics[i]]));changeSource();
  $('message').hidden=true;$('content').hidden=false;
  if(desktopClient){
   enableWindowControls();
   openExplorer?.();
  }
 }catch(e){error(e)}
}
init();

// El formulario solo se ofrece para previas congeladas autorizadas.
function pricePanel(item,model){
 const box=$('quotesBox'),form=$('quotesForm'),info=$('quotesInfo'),audit=$('quotesAudit'),list=$('quotesList');
 const key=item.priceKey;
 box.dataset.request='';
 box.hidden=!key;box.open=false;form.hidden=true;list.replaceChildren();audit.replaceChildren();
 $('quotesTitle').textContent='';info.textContent='';
 if(!key)return;
 const route='cuotas/'+key;
 const active=()=>box.dataset.request===key+':'+model;
 box.dataset.request=key+':'+model;
 const local=d=>new Date(d).toLocaleString('es-ES',{dateStyle:'short',timeStyle:'short'});
 const clock=()=>{const d=new Date();return new Date(+d-d.getTimezoneOffset()*60000).toISOString().slice(0,16)};
 let loaded=false;
 function paint(response){
  if(!active())return;
  loaded=true;
  const mode=model==='V2'&&response.modelos.V2_cal?'V2_cal':model;
  const m=response.evaluacion[mode];
  const label=({V2:'V2 original',V2_cal:'V2 calibrada',H:'Híbrido J2',H_habitual:'Híbrido'})[mode];
  form.reset();form.hidden=!response.abierto;
  form.elements.at.max=form.elements.at.value=clock();
  $('quotesTitle').textContent=response.capturas.length+' capturas';
  info.textContent='Inicio '+local(response.inicio)+'. '+(response.abierto?'Admite capturas hasta el inicio del partido.':'Capturas cerradas.')+' EV calculado con la versión congelada de '+label+'.';
  audit.replaceChildren(node('b','Comparación de '+label+' con el mercado'));
  audit.append(node('p',m.n?m.n+' partidos comparables. Modelo y cuotas sin margen, respectivamente.':'Aún no hay partidos finalizados con cuotas comparables.'));
  if(m.n)audit.append(node('p','Log loss '+m.logloss.toFixed(4)+' / '+m.loglossCuotas.toFixed(4)+' / RPS '+m.rps.toFixed(4)+' / '+m.rpsCuotas.toFixed(4)));
  if(response.mercado)audit.append(node('p',(response.cierre?'Cierre':'Mediana provisional')+' de '+response.casas+' casas sin margen. '+response.mercado.map((v,i)=>'1X2'[i]+' '+pct(v)).join(' / ')));
  const sim=response.evaluacion.V2_cal;
  audit.append(node('small','Solo en papel con V2 calibrada y bet365. Un signo por partido, una unidad y EV superior al 5 %.'));
  if(sim?.n)audit.append(node('p',sim.apuestas+' entradas. Saldo simulado de '+fmt(sim.neto)+' u.'));
  list.replaceChildren();
  for(const capture of response.capturas){
   const card=node('article'),cols=node('div');cols.className='priceGrid';
   card.append(node('b',capture.casa),node('small',capture.origen+' / '+local(capture.hora)));
   capture.cuotas.forEach((o,i)=>{
     const cell=node('div');
     cell.append(node('b','1X2'[i]+'   '+o.toLocaleString('es-ES',{minimumFractionDigits:2,maximumFractionDigits:5})),node('br'),pct(capture.q[i]),node('br'),'EV '+pct(capture.ev[mode][i]));
     cols.append(cell);
   });
   card.append(cols);list.append(card);
  }
  if(response.capturas.length)audit.append(node('p','Cada columna indica la cuota decimal, su probabilidad sin margen y el valor esperado (EV).'));
 }
 box.ontoggle=async()=>{
  if(!box.open||loaded)return;
  info.textContent='Consultando capturas…';
  try{paint(await request(route))}catch{if(active())info.textContent='No se pudieron consultar las cuotas. Cierra y vuelve a abrir la sección.'}
 };
 form.onsubmit=async e=>{
  e.preventDefault();
  const f=new FormData(form),button=form.querySelector('button');
  if(button.disabled||!active())return;
  button.disabled=true;
  try{
   const at=new Date(f.get('at')).toISOString();
   const saved=await request(route,{at,book:f.get('book').trim(),odds:['home','draw','away'].map(k=>Number(f.get(k)))});
   paint(saved);
   if(active())info.textContent='Captura guardada. '+info.textContent;
  }catch{if(active())info.textContent='No se pudo confirmar el guardado. Revisa la hora y las cuotas. Consulta las capturas antes de repetir.'}
  finally{button.disabled=false}
 };
}

$('luckOpen').onclick=async()=>{
 const pop=$('luckDialog'), text=$('luckIntro'), totals=$('luckTotals'), entries=$('luckRows');
 totals.replaceChildren();entries.replaceChildren();text.textContent='Consultando el registro…';
 pop.showModal();pop.scrollTop=0;
 try{
  const data=await request('suerte'), a=data.resumen;
  text.textContent='V2 calibrada con '+data.casa+'. Cuota desde '+fmt(data.minimo)+', EV positivo y una unidad ficticia por encuentro. La muestra es independiente del saldo principal.';
  for(const [title,value] of [['Cerradas',a.liquidadas+' de '+a.entradas],['Aciertos',a.liquidadas?String(a.aciertos):'—'],['Esperados',a.liquidadas?fmt(a.esperados):'—'],['Saldo',a.liquidadas?fmt(a.saldo)+' u':'—']]){
   const cell=node('div');cell.append(node('small',title),node('strong',value));totals.append(cell);
  }
  if(!a.liquidadas)entries.append(node('p','El primer resultado permitirá comparar aciertos y expectativa.'));
  if(!data.lista.length)entries.append(node('p','No hay entradas con los criterios fijados.'));
  for(const x of data.lista){
   const card=node('article'), line=node('div'), meta=node('div');
   const sign=x.signo==='1'?x.local:x.signo==='2'?x.visita:'Empate';
   const date=new Date(x.inicio).toLocaleString('es-ES',{day:'numeric',month:'short',hour:'2-digit',minute:'2-digit'});
   line.append(node('small',x.liga+' / '+date),node('small',x.estado));
   meta.append(node('span',sign+' a '+fmt(x.cuota)),node('span','Prob. '+pct(x.probabilidad)),node('span','EV +'+pct(x.ev)));
   card.append(line,node('b',x.local+' – '+x.visita),meta);
   if(x.saldo!=null)card.append(node('small','Resultado en papel de '+fmt(x.saldo)+' u'));
   entries.append(card);
  }
 }catch{text.textContent='El registro no está disponible. Vuelve a abrir esta vista para reintentar.'}
};
$('luckClose').onclick=()=>$('luckDialog').close();
