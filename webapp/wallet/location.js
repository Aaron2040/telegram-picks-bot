"use strict";
// Approximate regional selection only. Never use as proof of legal eligibility.
const regionalLocation=(()=>{
  const names={PE:"Perú",ES:"España",CO:"Colombia",FR:"Francia",PL:"Polonia","CA-ON":"Ontario, Canadá",MX:"México"};
  function resolve({latitude:y,longitude:x,accuracy}){
    if(![x,y,accuracy].every(Number.isFinite)||Math.abs(x)>180||Math.abs(y)>90||
       accuracy<=0||accuracy>3000)return "uncertain";
    const sx=111000*Math.cos(y*Math.PI/180),sy=110500;
    // Leave room for the resolution of Natural Earth's generalized boundaries.
    const margin=(accuracy+1000)**2;
    let found=null;
    for(const [code,polygons] of Object.entries(geoBorders)){
      for(const rings of polygons){
        let inside=false;
        for(const ring of rings){
          for(let j=0,k=ring.length-1;j<ring.length;k=j++){
            const [ax,ay]=ring[k],[bx,by]=ring[j];
            if((ay>y)!==(by>y)&&x<(bx-ax)*(y-ay)/(by-ay)+ax)inside=!inside;
            const dx=(bx-ax)*sx,dy=(by-ay)*sy,u=(x-ax)*sx,v=(y-ay)*sy;
            const t=Math.min(1,Math.max(0,(u*dx+v*dy)/(dx*dx+dy*dy||1)));
            if((u-t*dx)**2+(v-t*dy)**2<=margin)return "uncertain";
          }
        }
        if(inside){
          if(found&&found!==code)return "uncertain";
          found=code;
        }
      }
    }
    return found||"outside";
  }
  // Ask the host about support without obtaining coordinates or prompting.
  function capability(app){
    if(!app?.initData)return Promise.resolve(navigator.geolocation?"browser":"unsupported");
    return new Promise(done=>{
      let settled=false;
      const finish=value=>{if(!settled){settled=true;clearTimeout(timer);done(value)}};
      const timer=setTimeout(()=>finish("hostTimeout"),4500);
      try{
        const manager=app.LocationManager;
        if(!manager||!app.isVersionAtLeast("8.0"))return finish("unsupported");
        const ready=()=>{
          try{
            if(manager.isAccessRequested&&!manager.isAccessGranted)return finish("telegramDenied");
            finish(manager.isLocationAvailable?"telegram":"hostUnavailable");
          }catch{finish("hostError")}
        };
        if(manager.isInited)ready();else manager.init(ready);
      }catch{finish("hostError")}
    });
  }
  function canUseWeb(result){
    return ["unsupported","hostUnavailable","hostTimeout","hostError"].includes(result)
      &&window.isSecureContext&&!!navigator.geolocation
      &&(document.permissionsPolicy||document.featurePolicy)?.allowsFeature?.("geolocation")!==false;
  }
  async function current(app,source){
    const mode=source||await capability(app);
    if(!["telegram","browser"].includes(mode))return mode;
    return new Promise(done=>{
      let settled=false;
      const timer=setTimeout(()=>finish("timeout"),16000);
      function finish(value){
        if(settled)return;
        settled=true;
        clearTimeout(timer);
        done(value);
      }
      function check(point){
        try{finish(resolve(point))}catch{finish("mapError")}
      }
      try{
        if(mode==="telegram"){
          const manager=app.LocationManager;
          if(manager.isAccessRequested&&!manager.isAccessGranted)return finish("telegramDenied");
          if(!manager.isLocationAvailable)return finish("hostUnavailable");
          manager.getLocation(pos=>pos?check({latitude:pos.latitude,longitude:pos.longitude,
            accuracy:pos.horizontal_accuracy}):finish("telegramDenied"));
        }else if(navigator.geolocation){
          if(app?.LocationManager?.isAccessRequested&&!app.LocationManager.isAccessGranted)
            return finish("telegramDenied");
          navigator.geolocation.getCurrentPosition(pos=>check(pos.coords),
            e=>finish(e.code===1?"denied":e.code===3?"timeout":"unavailable"),
            {enableHighAccuracy:true,maximumAge:0,timeout:14000});
        }else finish("unavailable");
      }catch{finish(mode==="telegram"?"hostError":"unavailable")}
    });
  }
  return {current,names,resolve,capability,canUseWeb};
})();
