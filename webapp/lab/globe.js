'use strict';
// The map never needs a third-party tiles service or the user's location.
window.LeagueGlobe = (() => {
 const rad=Math.PI/180, clamp=(n,a,b)=>Math.min(b,Math.max(a,n));
 // Longitude, latitude, atlas index and additional search names.
 const places={
  ENG:[-1.5,52.6,1,'England Reino Unido Gran Bretaña UK United Kingdom'],
  ESP:[-3.6,40.4,2,'Spain'],
  ITA:[12.5,42.8,3,'Italy'],
  GER:[10.5,51,4,'Germany Deutschland'],
  FRA:[2,46.5,5,'France'],
  NED:[5.7,52.1,6,'Holanda Netherlands Nederland'],
  POR:[-8,39.8,7,'Portugal'],
  BEL:[4.5,50.6,8,'Belgium Belgique Pro League'],
  TUR:[34.4,39,9,'Turkey Türkiye Turquia'],
  DEN:[9.2,56.3,10,'Denmark Danmark']
 };
 // Each flag follows the map coordinates, so its stripes turn with the land.
 // Frame the mainland rather than the full extent of overseas islands.
 // West, south, east, north and the camera distance for a focused country.
 const frames={
  ENG:[-5.5,51.0,2.5,54.2,1.025], ESP:[-9.3,36.65,3.3,43.12,1.051],
  ITA:[6.65,36.5,18.55,47.1,1.055], GER:[5.8,47.2,15.1,55.1,1.036],
  FRA:[-4.9,42.3,8.3,51.1,1.054], NED:[3.36,50.7,7.2,53.6,1.006],
  POR:[-9.64,38.7,-6.28,40.44,1.016], BEL:[2.55,49.5,6.4,51.5,1.005],
  TUR:[27.75,35.9,39.55,42.1,1.08], DEN:[7.92,55.15,12.22,57.05,1.008]
 };
 const minDistance=1.003;
 async function loadFlags(){
  const {default:images,countryNames:names=[]}=await import('/modelo/flags.js');
  const textures={};
  await Promise.all(Object.entries(images).map(async ([key,src])=>{
   const flag=new Image();
   flag.src=src;
   try{await flag.decode()}catch{return}
   const buf=document.createElement('canvas');
   const w=buf.width=flag.naturalWidth,h=buf.height=flag.naturalHeight;
   const c=buf.getContext('2d');c.drawImage(flag,0,0);
   const [west,south,east,north]=frames[key];
   textures[key]={pixels:c.getImageData(0,0,w,h).data,w,h,west,north,
    dx:w/(east-west),dy:h/(north-south)};
  }));
  return {textures,names};
 }
 const home=[10.5,47.8,1.16];
 const fold=s=>s.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase().replace(/[^a-z0-9 ]/g,'').trim();
 const byId=id=>document.getElementById(id);

 // The red and green channels encode a single 16-bit territory ID.
 async function loadAtlas(){
  const img=new Image();
  img.src='/modelo/atlas.png?v=2';
  await img.decode();
  const temp=document.createElement('canvas');
  temp.width=img.width;temp.height=img.height;
  const g=temp.getContext('2d',{willReadFrequently:true});
  g.drawImage(img,0,0);
  const rgba=g.getImageData(0,0,temp.width,temp.height).data;
  const lookup=new Uint16Array(rgba.length/4);
  for(let i=0;i<lookup.length;i++)lookup[i]=rgba[i*4]|(rgba[i*4+1]<<8);
  temp.width=temp.height=0;
  return lookup;
 }
 function cell(lon,lat){
  if(lon>=-22 && lon<50 && lat<=74 && lat>24)
   return (1080+Math.floor((74-lat)*30))*2160+Math.floor((lon+22)*30);
  return Math.min(1079,Math.floor((90-lat)*6))*2160+Math.floor(((lon+540)%360)*6);
 }

 // Los países con partidos usan su grupo deportivo. Las tierras sin partidos
 // se tiñen en un tono más tenue y nunca añaden resultados al calendario.
 const continents={
  'Europa':{anchor:[16,51],color:[22,185,157],rest:[17,32,60,70,76,77,81,89,101,104,131,151,178,179,180,183,234,235,236,237]},
  'África':{anchor:[16,5],color:[237,160,68],rest:[25,26,31,38,41,96,97,98,125,163,185,228]},
  'Asia':{anchor:[86,33],color:[155,128,243],rest:[36,78,129,130,153,155,181,182,240,268]},
  'América del Norte':{anchor:[-101,42],color:[63,159,240],rest:[144,188,198,201,216,217,220,263,266,267]},
  'América del Sur':{anchor:[-57,-14],color:[233,104,132],rest:[150,184,252,253]},
  'Oceanía':{anchor:[136,-24],color:[41,193,219],rest:[203,207,208,215,227,239,242,244,245,246,248,250,251,255,257,258,259,261,262,265]}
 };
 function create(onChoose,onRegion){
  const stage=byId('mapStage'), canvas=byId('worldMap'), ctx=canvas.getContext('2d');
  const surface=document.createElement('canvas'), paint=surface.getContext('2d');
  const available=new Map();
  let atlas,textures={},names=[],hovered=0,focus='',wheelTimer=0;
  let frame=0,drag,view=home,motion,ready,pixelFrame;
  let centre=home,spotlight,international=false,baseAtlas,worldAtlas;
  function setMap(){
   if(!baseAtlas)return;
   if(international&&!worldAtlas){
    // La capa de ligas separa Inglaterra. Distinguimos las otras tres federaciones
    // dentro del contorno británico, en las dos resoluciones del atlas.
    worldAtlas=baseAtlas.slice();
    // Martinica y Bonaire comparten código con Francia y Países Bajos en la capa base.
    for(const [x,y,id,target] of [[713,452,32,272],[670,467,104,273]]){
     for(let j=y-3;j<=y+3;j++)for(let i=x-3;i<=x+3;i++){
      const pos=j*2160+i;
      if(worldAtlas[pos]===id)worldAtlas[pos]=target;
     }
    }
    for(let i=0;i<worldAtlas.length;i++){
     if(worldAtlas[i]!==89)continue;
     const europe=i>=2160*1080,step=europe?30:6;
     const lon=(i%2160+.5)/step-(europe?22:180);
     const lat=(europe?74:90)-(Math.floor(i/2160)-(europe?1080:0)+.5)/step;
     worldAtlas[i]=lat<53.6?270:lat<55.35&&lon< -5.4?271:269;
    }
   }
   atlas=international?worldAtlas:baseAtlas;
  }
  const reduce=window.matchMedia('(prefers-reduced-motion: reduce)');
  const zoomIn=byId('zoomIn'), zoomOut=byId('zoomOut');
  const label=byId('placeLabel');
  let cx,cy,radius,lng,sinLat,cosLat,d,scale;
  let region='Mundo',regions=[],overGroup='';
  const root=byId('continentLabels');
  const buttons=Object.keys(continents).map(name=>{
   const b=document.createElement('button');
   b.type='button';b.className='continentName';b.dataset.continent=name;
   b.textContent=name.replace(' del ','\n'+'del ');b.setAttribute('aria-label',name);
   b.onclick=()=>onRegion(region===name?'Mundo':name);
   b.onpointerenter=()=>{overGroup=name;schedule()};
   b.onpointerleave=()=>{overGroup='';schedule()};
   root.append(b);
   return b;
  });
  // Inversa de geographic(): cada nombre se mueve con su territorio.
  // Solo se proyecta la cara visible de la esfera.
  function drawNames(){
   if(!international||root.hidden)return;
   const placed=[];
   for(const b of buttons){
    const name=b.dataset.continent;
    const [lon,lat]=continents[name].anchor;
    const dx=(lon-lng)*rad,phi=lat*rad;
    const z=sinLat*Math.sin(phi)+cosLat*Math.cos(phi)*Math.cos(dx);
    const chosen=region===name;
    b.hidden=z<=1/d+.015||!!focus;
    if(b.hidden)continue;
    const factor=radius*scale/(d-z);
    const x=cx+factor*Math.cos(phi)*Math.sin(dx);
    const y=cy-factor*(cosLat*Math.sin(phi)-sinLat*Math.cos(phi)*Math.cos(dx));
    const w=b.offsetWidth/2,h=b.offsetHeight/2;
    let left=clamp(x,cx-radius+w,cx+radius-w);
    const top=clamp(chosen&&d<3?cy-radius+19:y,cy-radius+h,cy+radius-h);
    // Dejar espacio para la botonera, incluso al girar o ampliar el mapa.
    const tools=stage.querySelector('.mapTools');
    if(top-h<tools.offsetTop+tools.offsetHeight+5&&top+h>tools.offsetTop-5){
     left=Math.min(left,tools.offsetLeft-w-7);
    }
    const touch=placed.some(p=>Math.abs(left-p.x)<w+p.w+3&&Math.abs(top-p.y)<h+p.h+3);
    if(touch){b.hidden=true;continue}
    placed.push({x:left,y:top,w,h});
    b.style.left=left+'px';b.style.top=top+'px';
    b.setAttribute('aria-pressed',String(chosen));
   }
  }
  function setup(){
   const w=canvas.clientWidth,h=canvas.clientHeight;
   cx=w/2;cy=h/2;
   const r=Math.min(w*.45,h*.466);
   if(radius!==r){radius=r;canvas.style.clipPath='circle('+r+'px at 50% 50%)'}
   lng=view[0];sinLat=Math.sin(view[1]*rad);cosLat=Math.cos(view[1]*rad);
   d=view[2];scale=Math.sqrt(d*d-1);
  }
  // Hit testing and drawing share the same inverse perspective projection.
  function point(event){
   const rect=canvas.getBoundingClientRect();
   const x=(event.clientX-rect.left-cx)/radius,y=(event.clientY-rect.top-cy)/radius;
   return x*x+y*y<=1?{x,y}:null;
  }
  function geographic({x,y},[lon0,lat0,dist]=view){
   const s=Math.sqrt(Math.max(0,1-x*x-y*y)),factor=Math.sqrt(dist*dist-1);
   const north=-y*factor,forward=1+dist*s,a=lat0*rad;
   const lat=Math.asin(clamp((forward*Math.sin(a)+north*Math.cos(a))/(dist+s),-1,1));
   const lon=lon0*rad+Math.atan2(x*factor,forward*Math.cos(a)-north*Math.sin(a));
   return {lat,lon};
  }
  function territory(i,lon,lat){
   const id=atlas[i];
   if(!international)return id;
   // Ambos lados de San Martín comparten una celda. Macao ocupa solo una fracción.
   if(id===49)return lat<18.05?48:49;
   if(id===20&&lon>113.52&&lon<113.59&&lat>22.1&&lat<22.22)return 264;
   return id;
  }
  function locate(pt){
   if(!pt||!atlas)return 0;
   const {lat,lon}=geographic(pt);
   return territory(cell(lon/rad,lat/rad),lon/rad,lat/rad);
  }
  function pointAt(pt){
   const id=locate(pt),country=available.get(id);
   const group=international&&regions[id];
   canvas.style.cursor=country||group?'pointer':'grab';
   if(hovered!==id){hovered=id;schedule()}
   // El nombre del continente ya está en el globo. Tras acercarse
   // mostramos la etiqueta de país sin tapar el botón del continente.
   const name=group&&region!==group&&!focus?'':country?.name||names[id];
   label.hidden=!name;
   if(!name)return;
   if(label.textContent!==name)label.textContent=name;
   const x=cx+radius*pt.x,y=cy+radius*pt.y;
   const half=label.offsetWidth/2;
   const left=clamp(x,half+4,2*cx-half-4);
   // Leave room for the zoom buttons in the upper right.
   const top=y<50 || (left+half>2*cx-50&&y<170) ? y+36 : y-36;
   label.style.left=left+'px';
   label.style.top=clamp(top,16,2*cy-16)+'px';
  }
  function sphere(moving){
   const size=moving?216:Math.round(radius*2*Math.min(2.5,Math.max(2,window.devicePixelRatio)));
   if(surface.width!==size){
    surface.width=surface.height=size;
    pixelFrame=paint.createImageData(size,size);
   }
   const rgb=pixelFrame.data;
   const colors=Array(Math.max(274,names.length)).fill([50,93,136]);
   colors[0]=[12,39,78];
   const flags=[],selected=hovered||places[focus]?.[2];
   const lit=international&&(overGroup||(!focus&&region!==regions[hovered]&&regions[hovered]));
   if(international)regions.forEach((name,id)=>{
    const color=continents[name].color, participant=available.get(id);
    const dim=region!=='Mundo'&&region!==name;
    const strength=lit===name?1.19:dim ? .48:participant?1:.72;
    colors[id]=color.map(v=>v*strength);
   });
   for(const [id,p] of available){
    flags[id]=international?null:textures[p.key];
    const muted=spotlight&&!p.leagues.includes(spotlight);
    if(muted)colors[id]=[50,93,136];
    else if(focus===p.key)colors[id]=[241,180,65];
    else if(!international||!regions[id])colors[id]=p.color||[28,183,167];
   }
   // Invert the projection for each visible pixel. Dragging uses a smaller
   // buffer; a full-resolution frame is drawn only when the camera settles.
   for(let j=0,k=0;j<size;j++){
    const y=(2*j+1)/size-1;
    for(let i=0;i<size;i++,k+=4){
     const x=(2*i+1)/size-1,s2=1-x*x-y*y;
     if(s2<=0)continue;
     const s=Math.sqrt(s2),north=-y*scale,forward=1+d*s;
     const lat=Math.asin(clamp((forward*sinLat+north*cosLat)/(d+s),-1,1))/rad;
     const lon=lng+Math.atan2(x*scale,forward*cosLat-north*sinLat)/rad;
     const index=cell(lon,lat),id=territory(index,lon,lat),c=colors[id];
     const detail=lat>24&&lat<=74&&lon>=-22&&lon<50?30:6;
     // One screen pixel in atlas cells. Shrink the sampling distance at high zoom.
     const step=Math.max(1,Math.round(2*detail*scale/(rad*size*(d+1))));
     const edge=id&&(id!==atlas[index+step]||id!==atlas[index+2160*step]);
     const flag=flags[id];
     const highlight=!lit&&hovered!==0&&id===hovered;
     if(highlight){
      // A bright rim inside the true outline, including islands and coastlines.
      const inset=Math.max(step,Math.round(detail*2.8*scale/(rad*radius*(d+1))));
      if(id!==atlas[index+inset]||id!==atlas[index-inset]||
         id!==atlas[index+2160*inset]||id!==atlas[index-2160*inset]){
       rgb[k]=255;rgb[k+1]=210;rgb[k+2]=83;rgb[k+3]=255;
       continue;
      }
      if(!flag){rgb[k]=255;rgb[k+1]=184;rgb[k+2]=65;rgb[k+3]=255;continue}
     }
     if(flag){
      // Clamp offshore pixels to the nearest band. Reframe the Canaries.
      const canaries=id===places.ESP[2]&&lat<31;
      const u=clamp(Math.floor(canaries?(lon+18.2)*flag.w/4.9:(lon-flag.west)*flag.dx),0,flag.w-1);
      const v=clamp(Math.floor(canaries?(29.45-lat)*flag.h/1.9:(flag.north-lat)*flag.dy),0,flag.h-1);
      const at=(v*flag.w+u)*4;
      const border=edge||id!==atlas[index-step]||id!==atlas[index-2160*step];
      const bright=.88+.12*s-.04*y, outline=border?(id===selected ? .82 : .22):0;
      const shade=highlight ? .79 : bright*(1-outline);
      rgb[k]=flag.pixels[at]*shade+255*outline;
      rgb[k+1]=flag.pixels[at+1]*shade+(id===selected?197:245)*outline;
      rgb[k+2]=flag.pixels[at+2]*shade+(id===selected?73:255)*outline;
      if(highlight){rgb[k]+=64;rgb[k+1]+=57;rgb[k+2]+=41}
      rgb[k+3]=Math.min(255,s2*size*66);
      continue;
     }
     const grid=Math.min(Math.abs(lon-10*Math.round(lon/10))*cosLat,Math.abs(lat-10*Math.round(lat/10)));
     const line=edge?(id<=10&&!international?70:22):Math.max(0,1-grid*scale*1.25)*(id?7:21);
     const light=.68+.38*s-.14*x-.17*y, rim=(1-s)**3;
     rgb[k]=c[0]*light+line+58*rim;
     rgb[k+1]=c[1]*light+line+140*rim;
     rgb[k+2]=c[2]*light+line+185*rim;
     rgb[k+3]=Math.min(255,s2*size*66);
    }
   }
   paint.putImageData(pixelFrame,0,0);
   ctx.drawImage(surface,cx-radius,cy-radius,radius*2,radius*2);

  }
  function draw(){
   setup();
   if(!atlas||!radius)return;
   const ratio=Math.min(2,devicePixelRatio||1), w=Math.round(cx*2*ratio),h=Math.round(cy*2*ratio);
   if(canvas.width!==w||canvas.height!==h){canvas.width=w;canvas.height=h}
   ctx.setTransform(ratio,0,0,ratio,0,0);
   ctx.clearRect(0,0,cx*2,cy*2);
   sphere(motion||drag?.moved||wheelTimer);
   drawNames();
   zoomIn.disabled=d<=minDistance+.0001;zoomOut.disabled=d>=6;
  }
  function schedule(){
   if(!frame&&stage.isConnected&&!stage.hidden)frame=requestAnimationFrame(t=>{
    frame=0;
    if(motion){
     const u=clamp((t-motion.t)/380,0,1),k=1-(1-u)**3;
     view=motion.a.map((a,i)=>a+(motion.b[i]-a)*k);
     if(u===1)motion=null;else schedule();
    }
    draw();
   });
  }
  function go(target,animate=true){
   pointAt(null);
   const start=view.slice();
   start[0]=target[0]+((start[0]-target[0]+540)%360-180);
   motion=null;
   if(animate&&!reduce.matches)motion={a:start,b:target,t:performance.now()};
   else view=target;
   schedule();
  }
  function zoom(factor){
   const [lon,lat,dist]=motion?.b||view;
   go([lon,lat,clamp(1+(dist-1)*factor,minDistance,6)]);
  }
  zoomIn.onclick=()=>zoom(.43);zoomOut.onclick=()=>zoom(2.3);
  byId('mapHome').onclick=()=>international?onRegion('Mundo'):go(centre);
  // Solve for the new camera centre while keeping the geographic point
  // under the wheel fixed, including across the antimeridian.
  function zoomAt(pt,next){
   const {lat,lon}=geographic(pt);
   const s=Math.sqrt(Math.max(0,1-pt.x*pt.x-pt.y*pt.y)),factor=Math.sqrt(next*next-1);
   const north=-pt.y*factor,forward=1+next*s;
   const a=Math.asin(clamp(Math.sin(lat)*(next+s)/Math.hypot(north,forward),-1,1));
   const offset=Math.atan2(north,forward);
   const candidates=[a-offset,Math.PI-a-offset,-Math.PI-a-offset];
   const centre=candidates.reduce((best,v)=>Math.abs(v-view[1]*rad)<Math.abs(best-view[1]*rad)?v:best);
   const phi=clamp(centre,-Math.PI/2,Math.PI/2);
   const lng0=lon-Math.atan2(pt.x*factor,forward*Math.cos(phi)-north*Math.sin(phi));
   view=[((lng0/rad)%360+540)%360-180,phi/rad,next];
  }
  canvas.addEventListener('wheel',e=>{
   const pt=point(e);
   if(!atlas||drag||!pt||!e.deltaY)return;
   e.preventDefault();
   const pixels=e.deltaY*(e.deltaMode===1?16:e.deltaMode===2?2*cy:1);
   const factor=Math.exp(clamp(pixels*.0045,-.7,.7));
   const next=clamp(1+(view[2]-1)*factor,minDistance,6);
   if(next===view[2])return;
   motion=null;
   zoomAt(pt,next);
   pointAt(pt);
   clearTimeout(wheelTimer);
   wheelTimer=setTimeout(()=>{wheelTimer=0;schedule()},105);
   schedule();
  },{passive:false});
  canvas.onpointerdown=e=>{
   if(!atlas||!e.isPrimary||e.button!==0||!point(e))return;
   motion=null;
   drag={x:e.clientX,y:e.clientY,id:e.pointerId,origin:view};
   canvas.setPointerCapture(e.pointerId);
  };
  canvas.onpointermove=e=>{
   if(!drag){
    if(e.pointerType!=='touch'&&!motion)pointAt(point(e));
    return;
   }
   if(e.pointerId!==drag.id)return;
   const dx=e.clientX-drag.x,dy=e.clientY-drag.y;
   if(!drag.moved&&Math.hypot(dx,dy)<5)return;
   if(!drag.moved){pointAt(null);canvas.style.cursor='grabbing'}
   drag.moved=true;
   const [lon,lat,dist]=drag.origin, units=Math.sqrt((dist-1)/(dist+1))/(radius*rad);
   view=[((lon-dx*units/Math.max(.28,Math.cos(lat*rad)))%360+540)%360-180,clamp(lat+dy*units,-90,90),dist];
   schedule();
  };
  canvas.onpointerleave=()=>{if(!drag)pointAt(null)};
  canvas.onpointerup=e=>{
   if(!drag||e.pointerId!==drag.id)return;
   const moved=drag.moved;
   drag=null;schedule();
   const pt=point(e);
   if(moved){pointAt(e.pointerType==='touch'?null:pt);return}
   const id=locate(pt);
   if(international&&regions[id]&&region!==regions[id]&&!focus){onRegion(regions[id]);return}
   const selected=available.get(id);
   if(selected)onChoose(selected.key);
   else pointAt(pt);
  };
  canvas.onlostpointercapture=canvas.onpointercancel=e=>{
   if(drag?.id===e.pointerId){drag=null;pointAt(null);schedule()}
  };
  const resize=new ResizeObserver(schedule);
  return {
   highlight(league){spotlight=league;schedule()},
   open(countries,camera,group='Mundo',world){
    international=!!camera;centre=camera||home;spotlight=null;overGroup='';
    region=group;root.hidden=!international||!world;
    regions=[];
    if(international&&world){
     for(const [name,c] of Object.entries(continents))for(const id of c.rest)regions[id]=name;
     for(const p of world.values())regions[p.id]=p.group;
    }
    setMap();
    byId('mapHome').title=international?'Ver el mundo':'Centrar en Europa';
    byId('mapHome').setAttribute('aria-label',byId('mapHome').title);
    motion=drag=null;view=centre;hovered=0;focus='';label.hidden=true;
    available.clear();
    for(const [key,item] of countries){
     const id=item.id||places[key]?.[2];
     if(id)available.set(id,{key,...item});
    }
    stage.hidden=!ctx;
    if(!ctx)return;
    resize.observe(stage);
    if(!ready)ready=Promise.all([loadAtlas(),loadFlags().catch(()=>({textures:{},names:[]}))])
     .then(([data,images])=>{baseAtlas=data;setMap();textures=images.textures;names=images.names;
     names[272]='Martinica';names[273]='Bonaire';
     names[269]='Escocia';names[270]='Gales';names[271]='Irlanda del Norte';stage.classList.add('ready');schedule()})
     .catch(()=>{stage.hidden=true;ready=null});
    schedule();
   },
   select(key){
    focus=key;
    const geo=places[key];
    if(international&&key&&!geo){schedule();return}
    go(geo?[geo[0],geo[1],frames[key][4]]:centre);
   },
   close(){
    clearTimeout(wheelTimer);wheelTimer=0;
    resize.disconnect();cancelAnimationFrame(frame);frame=0;motion=drag=null;
   }
  };
 }

 // The native select remains the source of truth for the current fixture filter.
 function attach({select,brand,catalog,change,count}){
  const dialog=byId('leagueDialog'), list=byId('leagueList'), search=byId('countrySearch');
  const clear=byId('countryClear'), heading=byId('countrySummary'), sub=byId('countryCount');
  let countries,globe,domestic,world=false,ticket=0;
  const groups=window.Torneos;
  let region='Mundo',atlasCountries;
  function updateWorld(next){
   if(!world||!atlasCountries)return;
   region=next;
   countries=region==='Mundo'?atlasCountries:groups.countries(region,fold);
   search.value='';
   const picking=region==='Mundo';
   byId('mapStage').querySelector('.touchHint').textContent=picking?'Gira el globo y toca un continente':'Toca un país para ver sus torneos';
   byId('mapStage').querySelector('.mouseHint').textContent=picking?'Gira el globo y elige un continente':'Elige un país para ver sus torneos';
   globe.open(countries,groups.cameras[region],region,atlasCountries);
   render();
  }
  async function mode(next){
   const current=++ticket;
   world=next;
   dialog.classList.toggle('showWorld',world);
   byId('worldMode').setAttribute('aria-pressed',String(world));
   byId('domesticMode').setAttribute('aria-pressed',String(!world));
   byId('leagueTitle').textContent=world?'Internacionales':'Explorar ligas';
   list.setAttribute('aria-label',world?'Competiciones internacionales':'Ligas disponibles');
   atlasCountries=null;
   search.placeholder=world?'Buscar continente, país o torneo':'Buscar país o liga';
   search.setAttribute('aria-label',search.placeholder);
   search.value='';clear.hidden=true;
   byId('mapStage').querySelector('.touchHint').textContent=world?'Gira el globo y toca un continente':'Gira el globo o toca una bandera';
   byId('mapStage').querySelector('.mouseHint').textContent=world?'Gira el globo y elige un continente':'Arrastra para girar y usa la rueda para ampliar';
   search.disabled=false;
   if(!world){
    countries=domestic;render();globe.open(countries);return;
   }
   search.disabled=true;
   countries=new Map();globe.open(countries,groups.cameras[region]);
   heading.textContent='Cargando…';sub.textContent='';list.replaceChildren();
   try{
    await groups.load();
    if(current!==ticket||!dialog.open)return;
    search.disabled=false;atlasCountries=groups.countries('Mundo',fold);updateWorld(region);
   }catch{
    if(current!==ticket)return;
    heading.textContent='No se pudo cargar el calendario';
    const retry=document.createElement('button');
    retry.type='button';retry.textContent='Reintentar';retry.onclick=()=>mode(true);
    list.replaceChildren(retry);
   }
  }
  byId('worldMode').onclick=()=>{region='Mundo';mode(true)};
  byId('domesticMode').onclick=()=>mode(false);
  const reset=()=>{
   if(world&&(!search.value||fold(search.value)===fold(region))&&region!=='Mundo'){updateWorld('Mundo');return}
   search.value='';render();globe?.select(null);
  };
  function render(key){
   const q=fold(search.value), matches=[...countries].filter(([code,item])=>
    key?code===key:!search.value.trim()||!!q&&item.terms.some(t=>t.includes(q)));
   const sole=matches.length===1?matches[0]:null;
   const total=matches.reduce((prev,[,item])=>prev+item.leagues.length,0);
   clear.hidden=!search.value&&(!world||region==='Mundo');
   clear.setAttribute('aria-label',search.value?'Borrar búsqueda':'Ver el mundo');
   heading.textContent=sole?sole[1].name:matches.length?matches.length+' países':'Sin resultados';
   sub.textContent=total?(total===1?'1 liga':total+' ligas'):'';
   const rows=world?groups.internationalRows(matches,sole?.[0],globe,dialog,q,fold,brand,region):[];
   if(world){
    sub.textContent=rows.length===1?'1 competición':rows.length+' competiciones';
    globe.highlight(rows.length===1?rows[0].dataset.tournament:null);
    if(!search.value&&region!=='Mundo')heading.textContent=region;
   }
   if(!world)for(const [code,item] of matches){
    for(const name of item.leagues){
     const btn=document.createElement('button');
     btn.type='button';btn.className='leagueRow';
     brand(btn,name,false,count(name));btn.dataset.country=code;
     if(name===select.value)btn.setAttribute('aria-current','true');
     btn.onclick=()=>{
      dialog.close();
      if(select.value!==name){select.value=name;change()}
     };
     rows.push(btn);
    }
   }
   if(!rows.length){
    const empty=document.createElement('div');
    empty.className='emptyCountry';
    empty.textContent='No hay competiciones para esta búsqueda.';
    rows.push(empty);
   }
   if(search.value||world&&region!=='Mundo'){
    const back=document.createElement('button');
    back.type='button';back.className='allCountries';back.textContent=search.value?'Ver todos los países':'Ver el mundo';
    back.onclick=reset;rows.push(back);
   }
   list.replaceChildren(...rows);list.scrollTop=0;
   return sole?.[0];
  }
  function choose(key){
   search.value=countries.get(key).name;search.blur();render(key);globe.select(key);
  }
  search.oninput=()=>{
   if(!search.value.trim()){reset();return}
   if(world&&atlasCountries){
    const name=Object.keys(groups.cameras).find(c=>fold(c)===fold(search.value));
    if(name){
     const input=search.value;
     updateWorld(name);
     // Permitir seguir escribiendo «Europa League» sin borrar la primera palabra.
     search.value=input;clear.hidden=false;
     return;
    }
   }
   globe.select(render());
  };
  search.onkeydown=e=>{
   if(e.isComposing)return;
   if(e.key==='Enter' || e.key==='ArrowDown'){
    e.preventDefault();
    const results=list.querySelectorAll('.leagueRow');
    if(e.key==='Enter'&&results.length===1)results[0].click();
    else results[0]?.focus();
   }
  };
  clear.onclick=reset;
  byId('leagueDismiss').onclick=()=>dialog.close();
  dialog.onclick=e=>{if(e.target===dialog)dialog.close()};
  dialog.onclose=()=>globe?.close();
  function open(){
   if(dialog.open)return;
   const entries=new Map();
   for(const {value:name} of select.options){
    const {code:key,country,title}=catalog[name];
    if(!entries.has(key))entries.set(key,{name:country,leagues:[],terms:[country,key,places[key]?.[3]||''].map(fold)});
    entries.get(key).leagues.push(name);
    entries.get(key).terms.push(fold(name),fold(title));
   }
   domestic=new Map([...entries].sort((a,b)=>a[1].name.localeCompare(b[1].name,'es')));
   dialog.showModal();
   if(!globe)globe=create(choose,updateWorld);
   mode(world);
  }
  byId('leagueButton').onclick=open;
  return open;
 }
 return {attach};
})();
