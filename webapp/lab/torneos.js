'use strict';
// Datos servidos solo al administrador con la misma firma de Telegram que el pronóstico.
window.Torneos=(()=>{
 const id=x=>document.getElementById(x);
 const names={champions:'Champions League',europa:'Europa League',conference:'Conference League',amistosos:'Amistosos internacionales'};
 const palette={champions:'#102f9d',europa:'#ab3905',conference:'#006244',amistosos:'#0a233c'};
 const marks={champions:['UCL','#10199b'],europa:['UEL','#261719'],conference:['UECL','#023e32'],amistosos:['FRI','#083696']};
 const cameras={'Europa':[15,48,1.32],'América del Sur':[-60,-16,1.65],'América del Norte':[-93,31,1.76],'África':[16,1,1.8],'Asia':[91,29,2.25],'Oceanía':[153,-22,1.88],'Mundo':[22,21,6]};
 const el=(tag,cls='',text='')=>{const n=document.createElement(tag);n.className=cls;n.textContent=text;return n};
 const pct=x=>(100*x).toLocaleString('es-ES',{maximumFractionDigits:1})+' %';
 const fixed=x=>x.toLocaleString('es-ES',{minimumFractionDigits:1,maximumFractionDigits:1});
 const date=x=>x.split('-').reverse().join('/');
 const btn=(label,fn,cls='')=>{const b=el('button',cls,label);b.type='button';b.onclick=fn;return b};
 let request,cache,waiting;
 const modal=id('tournamentDialog'),body=id('competitionBody'),tabs=id('competitionViews');
 function init(fetcher){
  request=fetcher;
  id('standingsBtn').onclick=()=>show(id('league').value);
  id('competitionClose').onclick=()=>modal.close();
  modal.onclick=e=>{if(e.target===modal)modal.close()};
 }
 async function load(){
  if(cache)return cache;
  if(!waiting)waiting=request('competiciones').then(d=>cache=d).finally(()=>waiting=null);
  return waiting;
 }
 function countries(group,fold){
  const items=new Map();
  for(const [code,p] of Object.entries(cache.paises)){
   if(group!=='Mundo'&&p.grupo!==group)continue;
   const leagues=p.torneos.filter(k=>group==='Europa'||group==='Mundo'||k==='amistosos');
   if(!leagues.length)continue;
   const terms=[p.nombre,code,...leagues.map(k=>names[k])].map(fold);
   items.set(code,{group:p.grupo,name:p.nombre,id:p.id,leagues,terms,color:leagues.some(k=>k!=='amistosos')?[30,194,165]:[75,151,239]});
  }
  return items;
 }
 function internationalRows(matches,only,globe,dialog,query,fold,brand,region){
  const direct=Object.keys(names).filter(k=>query&&fold(names[k]).includes(query));
  return Object.keys(names).filter(k=>matches.some(([,p])=>p.leagues.includes(k))&&(!direct.length||direct.includes(k))).map(k=>{
   const b=btn('',()=>{dialog.close();show(k,only,region)},'leagueRow cupCard');
   b.dataset.tournament=k;
   const [code,color]=marks[k];
   const games=cache.copas[k].partidos.filter(g=>only?g.paises.includes(only):
    k!=='amistosos'||region==='Mundo'||g.paises.some(c=>cache.paises[c].grupo===region));
   brand(b,k,false,games.length,{code,color,horizontal:k!=='amistosos',title:names[k],asset:code+(k==='conference'?'-26.svg':'-26.png'),
     country:k==='amistosos'?'Selecciones':'UEFA'});
   const showCountries=()=>globe.highlight(k);
   b.onmouseenter=b.onfocus=showCountries;
   b.onmouseleave=b.onblur=()=>globe.highlight(query&&direct.length===1?direct[0]:null);
   return b;
  });
 }
 let serial=0;
 function show(key,country=null,group='Mundo'){
  const ticket=++serial;
  const cup=!!names[key],friendly=key==='amistosos';
  const title=names[key]||key;
  modal.style.setProperty('--accent',palette[key]||'#142b4e');
  id('competitionName').textContent=title;
  id('competitionKicker').textContent=friendly?'SELECCIONES':cup?'UEFA   /   2026–27':'CLASIFICACIÓN   /   2026–27';
  id('competitionBack').onclick=()=>{modal.close();id('leagueButton').click()};
  tabs.replaceChildren();body.replaceChildren(el('p','tNote','Cargando competición…'));
  if(!modal.open)modal.showModal();
  load().then(data=>{
   if(ticket!==serial||!modal.open)return;
   const info=(cup?data.copas:data.ligas)[key];
   if(!info)throw Error('Sin cobertura');
   const views=cup?['Partidos']:[];
   if(!friendly)views.push('Actual',info.prevista.length?'Pronóstico final':'Tabla final');
   const selectView=i=>{
    for(const [j,b] of Array.from(tabs.children).entries())b.setAttribute('aria-pressed',String(i===j));
    body.replaceChildren();body.scrollTop=0;
    if(cup&&i===0)fixtures(info,country,group,friendly);
    else standings(info,i===views.length-1,cup,key);
   };
   tabs.replaceChildren(...views.map((v,i)=>btn(v,()=>selectView(i))));
   if(cup&&!friendly)tabs.children[1].textContent='Clasificación';
   selectView(0);
  }).catch(()=>{if(ticket===serial)body.replaceChildren(el('p','tNote','No se pudo cargar la competición.'),btn('Reintentar',()=>show(key,country,group)))});
 }
 function standings(info,projected,cup,key){
  const final=info.prevista.length===0;
  const forecast=projected&&!final;
  const rows=forecast?info.prevista:info.tabla;
  const lead=el('div','tLead');
  lead.append(el('b','',cup?'Fase de liga':'Liga nacional'),el('span','',date(info.corte)));
  const note=final?'Clasificación definitiva tras '+info.jornadas+' jornadas. Las eliminatorias no cambian la tabla.':
    forecast?'Jornada '+info.jornadas+' estimada con 10.000 simulaciones. Orden por posición media. '+(cup?'Se proyecta el cierre de la fase de liga.':'')+(key==='Superliga'?' Incluye los dos grupos finales de seis equipos.':''):
     rows.length+' equipos. Resultados hasta el último partido registrado.';
  const wrap=el('div','standingsScroll'),table=el('table','standingsTable'+(forecast?' forecastTable':''));
  wrap.tabIndex=0;
  table.setAttribute('aria-label',(forecast?'Proyección de cierre':'Clasificación actual')+' de '+id('competitionName').textContent);
  const tr=table.createTHead().insertRow();
  const cols=forecast?['#','Equipo','Pts','Pos. media',...(cup?['Top 8','Top 24']:['1.º'])]:['#','Equipo','Pts','PJ','G','E','P','GF','GC','DG'];
  for(const c of cols)tr.append(el('th','',c));
  const tbody=table.createTBody();
  for(const t of rows){
   const row=tbody.insertRow();
   if(cup)row.className=t.pos<=8?'rank8':t.pos<=24?'rank24':'';
   const cells=forecast?[t.pos,t.equipo,fixed(t.pts),fixed(t.puesto),...(cup?[pct(t.ocho),pct(t.veinticuatro)]:[pct(t.primero)])]:
       [t.pos,t.equipo,t.pts,t.pj,t.g,t.e,t.p,t.gf,t.gc,t.dg];
   cells.forEach((v,i)=>{
    const cell=row.insertCell();
    if(i===1){
     const team=el('div','tTeam');
     if(!cup){
      const im=new Image(22,22);im.alt='';im.src='/modelo/crests/'+t.id+'.png';im.onerror=()=>im.remove();team.append(im);
     }
     team.append(el('span','',v));cell.append(team);
    }else cell.textContent=v;
   });
  }
  wrap.append(table);
  body.append(lead,el('p','tNote',note),wrap);
  if(cup)body.append(el('div','tLegend','1–8  Octavos      9–24  Play-off      25–36  Eliminados'));
  if(!forecast)for(const r of rows.filter(t=>t.ajuste))body.append(el('p','tNote',r.equipo+' tiene un ajuste de '+r.ajuste+' en la tabla publicada.'));
  if(forecast&&!cup)body.append(el('p','tNote','Modelo de ataque y defensa entrenado con '+cache.clubes.toLocaleString('es-ES')+' partidos de liga y competiciones UEFA. Los rivales pendientes se calculan por cruces de ida y vuelta.'));
  if(forecast)body.append(el('p','tNote','Puntos medios, con desempates simulados por diferencia de goles y goles a favor. '+(cup?'Los porcentajes indican la probabilidad de terminar entre los 8 o los 24 primeros.':'El porcentaje indica la probabilidad de acabar primero.')));
  body.append(el('p','tNote',cup?'Clasificación y calendario de la fase de liga según ESPN.':'Fuente de la tabla actual, ESPN. Se conservan los puntos oficiales publicados.'));
 }
 function fixtures(info,country,group,friendly){
  const filters=el('div','tFilters');
  const tab=el('select'),round=el('select'),match=el('select','tMatch'),detail=el('div','tDetail');
  tab.setAttribute('aria-label','Estado del partido');
  round.setAttribute('aria-label',friendly?'Mes':'Jornada');
  match.setAttribute('aria-label','Encuentro');
  const games=info.partidos.filter(g=>country?g.paises.includes(country):
   !friendly||group==='Mundo'||g.paises.some(c=>cache.paises[c].grupo===group));
  if(country||(friendly&&group!=='Mundo')){
   const filter=el('div','tLead');
   filter.append(el('b','',country?cache.paises[country].nombre:group),btn('Ver todos',()=>{body.replaceChildren();fixtures(info,null,'Mundo',friendly)},'tClear'));
   body.append(filter);
  }
  for(const status of ['Programados','Finalizados']){
   const n=games.filter(g=>!!g.goles===(status==='Finalizados')).length;
   if(n)tab.add(new Option(status+' ('+n+')',status));
  }
  filters.append(tab,round,match);body.append(filters,detail);
  const bucket=g=>friendly?g.fecha.slice(0,7):String(g.jornada);
  const subset=()=>games.filter(g=>!!g.goles===(tab.value==='Finalizados'));
  function fill(){
   const keys=[...new Set(subset().map(bucket))].sort((a,b)=>a.localeCompare(b,'es',{numeric:true}));
   if(tab.value==='Finalizados')keys.reverse();
   round.replaceChildren(...keys.map(k=>new Option(friendly?
    new Date(k+'-02').toLocaleString('es',{month:'long',year:'numeric'}):'Jornada '+k,k)));
   pick();
  }
  function pick(){
   const items=subset().filter(g=>bucket(g)===round.value);
   match.replaceChildren(...items.map(g=>new Option(date(g.fecha).slice(0,5)+'   '+g.equipos.join(' vs. '),g.id)));
   draw();
  }
  function draw(){
   const g=games.find(g=>g.id===match.value);
   if(!g)return;
   const pane=el('div','tFacing');
   const time=new Date(g.utc);
   const summary=el('p','tStamp',date(g.fecha)+'   /   '+(g.goles?'Finalizado':time.toISOString().slice(11,16)+' UTC'));
   for(let i=0;i<2;i++){
    if(i)pane.append(el('b','tScore',g.goles?g.goles.join(' – '):'VS'));
    const team=el('div','tClub');
    team.append(el('small','',cache.paises[g.paises[i]].nombre),el('strong','',g.equipos[i]));
    pane.append(team);
   }
   detail.replaceChildren(summary,pane);
   const prev=g.previa;
   if(!prev){detail.append(el('p','tNote','Sin pronóstico previo disponible.'));return}
   const probs=el('div','tNumbers');
   const realSign=g.goles?1-Math.sign(g.goles[0]-g.goles[1]):-1;
   const best=prev.probabilidad.indexOf(Math.max(...prev.probabilidad));
   prev.probabilidad.forEach((p,i)=>{
    const box=el('div',i===best?'tBest':'');
    box.append(el('small','',['Local','Empate','Visitante'][i]),el('b','',pct(p)));
    probs.append(box);
   });
   const scores=el('div','tNumbers');
   for(const [i,item] of prev.marcadores.slice(0,3).entries()){
    const box=el('div',i===0?'tBest':'');
    box.append(el('b','',item.local+' – '+item.visita),el('small','',pct(item.probabilidad)));
    scores.append(box);
   }
   detail.append(el('h3','',g.goles?'Pronóstico reconstruido':'Pronóstico'),probs,el('h3','','Marcadores más probables'),scores);
   const fields=['Goles','Remates','Al arco','Córneres','Faltas','Amarillas','Rojas','Fuera de juego','Bloqueados','Atajadas','Posesión'];
   const table=el('table','tCompare'),header=table.createTHead().insertRow();
   const cols=g.goles?['Prev.','Real','Estadística','Real','Prev.']:['Local','Estadística','Visitante'];
   cols.forEach(c=>header.append(el('th','',c)));
   const tb=table.createTBody();
   const item=(r,side,k,actual=false)=>{
    const val=prev.estimacion?.[side]?.[k];
    const real=k===0?g.goles?.[side]:g.stats?.[side]?.[k-1];
    const cell=r.insertCell();
    const num=actual?real:val;
    cell.textContent=num==null?'—':(actual?String(num).replace('.',','):k===0?fixed(val):Math.round(val))+(k===10?' %':'');
    if(actual&&val!=null&&real!=null&&real===Math.round(val)&&k!==0)cell.className='tHit';
   };
   for(let k=0;k<(friendly?1:fields.length);k++){
    if(k&&prev.estimacion?.[0]?.[k]==null&&!g.stats)continue;
    const r=tb.insertRow();
    item(r,0,k);if(g.goles)item(r,0,k,true);
    r.insertCell().textContent=fields[k];if(g.goles)item(r,1,k,true);item(r,1,k);
   }
   detail.append(table);
   if(g.goles){
    const hit=prev.marcadores.slice(0,3).some(s=>s.local===g.goles[0]&&s.visita===g.goles[1]);
    const results=el('div','tChecks');
    results.append(el('span',realSign===best?'tHit':'',realSign===best?'1X2 acertado':'1X2 fallado'),
      el('span',hit?'tHit':'',hit?'Marcador en el top 3':'Fuera del top 3'));
    detail.append(results);
   }
   detail.append(el('p','tNote',(friendly?'Selecciones. Solo se usan goles de amistosos anteriores, sin ventaja de local. '+(prev.debut?'Sin historial para una selección, se aplica la media. ':''):prev.modelo==='clubes'?'Modelo de clubes. ':'Modelo de fase de liga. ')+
    'Los goles previstos son una media. '+(prev.corte?'Datos anteriores al '+date(prev.corte)+'. ':'')+'Fuente de resultados y calendario, ESPN.'));
  }
  tab.onchange=fill;round.onchange=pick;match.onchange=draw;fill();
 }
 return {init,load,countries,internationalRows,cameras,show};
})();
