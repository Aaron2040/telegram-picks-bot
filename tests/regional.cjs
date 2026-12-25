const {chromium}=require("playwright");
const assert=require("node:assert/strict");
const fs=require("node:fs");
(async()=>{
 const browser=await chromium.launch({channel:"chrome"});
 try{
  const page=await browser.newPage({viewport:{width:370,height:800}});
  page.setDefaultTimeout(4500);
  let errors=[],requests=[];
  page.on("pageerror",e=>{errors.push(e.message);console.log("Page error",e.message)});
  page.on("request",r=>{if(r.url().includes("/national/"))requests.push(new URL(r.url()).pathname)});
  await page.addInitScript(()=>{Object.defineProperty(navigator,"geolocation",{get(){throw Error("Unexpected location access")}})});
  const click=s=>page.click(s);
  const unlock=async()=>{await click("[data-pick]");await click("#confirm")};
  const wait=()=>page.waitForFunction(()=>document.querySelectorAll(".site").length&&document.querySelector("#findSite"));
  const choose=async code=>{
    await click("#listCountry button");await click('#picker .place:has([data-code="'+code+'"])');await wait();
  };
  await page.goto("http://127.0.0.1:8768/?pick=live1");
  await unlock();await click("[data-books]");
  assert.equal(requests.length,0);
  await click("#listCountry button");
  assert.equal(await page.locator(".place").count(),72);
  assert(await page.locator(".place span").evaluateAll(nodes=>nodes.every(n=>getComputedStyle(n).backgroundImage!=="none")));
  await page.screenshot({path:"tmp/national-picker.png"});
  await click("#picker .row button");
  const codes=await page.evaluate(()=>directory.countries);
  const areaCounts={AR:24,US:51,CA:13,GB:4,CH:2};
  let total=0;
  for(const code of codes){
    const regional=areaCounts[code]&&page.waitForResponse(res=>res.url().endsWith("/national/"+code));
    await choose(code);
    assert.equal(requests.at(-1),"/national/"+code);
    const names=await page.locator(".brandName").allTextContents();
    assert.equal(names.length,new Set(names).size);
    total+=names.length;
    assert.equal(await page.locator("#listArea").count(),regional?1:0);
    if(regional){
      const catalog=await (await regional).json();
      assert.equal(await page.inputValue("#listArea"),"");
      const zones=await page.locator("#listArea option").allTextContents();
      assert.equal(zones.length,areaCounts[code]+1);
      assert.equal(zones[0],"Todas las regiones");
      assert(await page.evaluate(()=>document.querySelector("#sheet").scrollWidth<=document.querySelector("#sheet").clientWidth+1));
      const actual=await page.evaluate(()=>{
        const select=document.querySelector("#listArea");
        return [...select.options].slice(1).map(option=>{
          select.value=option.value;
          select.dispatchEvent(new Event("change"));
          return [...document.querySelectorAll(".brandName")].map(el=>el.textContent).sort();
        });
      });
      const expected=zones.slice(1).map(zone=>catalog.filter(brand=>brand.sites.some(site=>
        code==="CH"?site.label===zone:site.zones.includes(zone))).map(brand=>brand.name).sort());
      assert.deepEqual(actual,expected);
      await page.selectOption("#listArea","");
      assert.equal(await page.locator(".site").count(),names.length);
    }
    assert.equal(await page.textContent("#balance"),"5");
    assert(await page.locator(".site").evaluateAll(nodes=>nodes.every(n=>n.offsetWidth>n.offsetHeight)));
    if(code==="AR"){
      await page.screenshot({path:"tmp/country-all.png"});
      await page.fill("#findSite","Stake");
      assert.equal(await page.locator(".site").count(),1);
      await click(".site");
      assert.equal(await page.locator(".exitSite").count(),2);
      assert.match(await page.textContent(".departure"),/La Rioja/);
      await page.screenshot({path:"tmp/national-argentina.png"});
      await click(".departure button:last-child");
      await page.selectOption("#listArea","La Rioja");
      assert.equal(await page.locator(".site").count(),1);
      await click(".site");
      assert.equal(await page.locator(".exitSite").count(),1);
      assert.match(await page.textContent(".departure"),/La Rioja/);
      await click(".departure button:last-child");
      await page.fill("#findSite","");
      await page.screenshot({path:"tmp/country-region.png"});
    }
    if(code==="US")await page.screenshot({path:"tmp/national-usa.png"});
    if(code==="SE")assert(names.length>=4);
  }
  assert.equal(total,413);
  let country="PE",test=true,member=false,lang="es",seen=false,launch=true,claimed=0,trialEnd=0,membership;
  await page.route("https://telegram.org/**",r=>r.fulfill({contentType:"text/javascript",body:'window.Telegram={WebApp:{initData:"signed",ready(){},expand(){},close(){window.closedMini=true},openTelegramLink(url){window.openedInvite=url},onEvent(name,cb){if(name==="activated")window.wake=cb},get LocationManager(){throw Error("Unexpected Telegram location")}}}'}));
  const locales=await page.evaluate(()=>directory.locales);
  await page.route("https://demo.test/**",async r=>{
    const route=new URL(r.request().url()).pathname;
    if(route==="/panel/status")return r.fulfill({json:{membership:membership||"member",now:Date.now()/1000}});
    if(route==="/session")return r.fulfill({json:{tester:test,scope:"demo",region:"es",language:lang,membership:membership||"member",ipCountry:test?country:undefined,welcome:test||member?{language:lang,launch:launch&&!trialEnd,end:trialEnd,repeat:false,now:Date.now()/1000,membership}:null}});
    if(route.startsWith("/national/")){
      if(route.endsWith("/PL"))await new Promise(done=>setTimeout(done,550));
      return r.fulfill({response:await r.fetch({url:"http://127.0.0.1:8768"+route})});
    }
    if(route.startsWith("/welcome/")){
      if(route==="/welcome/membership")return r.fulfill({json:{membership:membership||"outside"}});
      if(route==="/welcome/offer")return r.fulfill({json:{ticket:"sample"}});
      if(route.includes("/claim/")){claimed++;trialEnd||=Date.now()/1000+604800;return r.fulfill({json:{end:trialEnd,link:"https://t.me/test"}})}
      if(route==="/welcome/seen"){seen=true;return r.fulfill({json:{ok:true}})}
      if(route.startsWith("/welcome/language/"))return r.fulfill({json:{ok:true}});
      assert.equal(route,"/welcome/video");
      return r.fulfill({json:{sources:Object.fromEntries(Object.keys(locales).map(key=>[key,key==="es"?"/test.mp4":"/short.mp4"]))}});
    }
    if(route==="/test.mp4"||route==="/short.mp4"){
      const path=route==="/test.mp4"?"assets/lucky/Español.mp4":"assets/lucky/intro/English.mp4";
      const range=/^bytes=(\d+)-(\d*)$/.exec(r.request().headers().range||"");
      if(!range)return r.fulfill({path,contentType:"video/mp4"});
      const bytes=fs.readFileSync(path),start=Number(range[1]),end=range[2]?Number(range[2]):bytes.length-1;
      return r.fulfill({status:206,body:bytes.subarray(start,end+1),contentType:"video/mp4",
        headers:{"Accept-Ranges":"bytes","Content-Range":"bytes "+start+"-"+end+"/"+bytes.length}});
    }
    return r.fulfill({path:"webapp/wallet"+(route==="/"?"/index.html":route)});
  });
  await page.goto("https://demo.test/");
  await page.waitForFunction(()=>document.querySelector("video")?.readyState>=1);
  assert.equal(await page.locator("#close,#welcomeButton,#residence,video[controls]").count(),0);
  assert.equal(await page.locator("#welcomeLanguage option").count(),23);
  await page.waitForSelector("#tryCommunity.trialOffer");
  await page.screenshot({path:"tmp/video-welcome-gold.png"});
  await page.keyboard.press("Escape");
  assert.equal(await page.locator("#sheet[open],main:visible,.wallet:visible,.game").count(),0);
  assert(await page.locator("#welcomeScreen").isVisible());
  await page.reload();
  await page.waitForSelector("#welcomeVideo");
  await click("#continueFree");await page.waitForFunction(()=>window.closedMini);
  assert.equal(claimed,0);
  await page.reload();await page.waitForSelector("#welcomeVideo");
  const fill=selector=>page.locator(selector).evaluate(el=>getComputedStyle(el).backgroundImage);
  const checkHover=async selector=>{
    await page.mouse.move(1,1);
    const initial=await fill(selector);
    await page.hover(selector);
    assert.notEqual(await fill(selector),initial,selector);
    await page.mouse.move(1,1);
    assert.equal(await fill(selector),initial);
  };
  await checkHover("#tryCommunity");
  await checkHover("#continueFree");
  const gold=await fill("#tryCommunity");
  await click("#tryCommunity");await page.waitForSelector("#trialDialog[open]");
  assert.equal(await page.locator("#sheet[open],main:visible,#confirmTrial,#trialNotice").count(),0);
  assert(await page.isVisible("#welcomeVideo"));
  assert(await page.isVisible("#welcomeLanguage"));
  assert.equal(await page.textContent("#trialDialogText"),"Al confirmar empiezan tus 7 días gratis para toda la comunidad.");
  await checkHover("#acceptTrial");
  assert.equal(await fill("#acceptTrial"),gold);
  assert.equal(claimed,0);
  await click("#cancelTrial");
  await page.waitForSelector("#trialDialog",{state:"detached"});
  assert(await page.isVisible("#welcomeVideo"));
  assert.equal(claimed,0);
  await page.selectOption("#welcomeLanguage","en");
  await page.waitForFunction(()=>document.documentElement.lang==="en");
  assert.equal(await page.textContent("#tryCommunity"),locales.en.start);
  await click("#tryCommunity");
  await page.waitForSelector("#trialDialog[open]");
  assert.match(await page.textContent("#trialDialogText"),/^7 free days/);
  assert.equal(await page.textContent("#acceptTrial"),locales.en.terms[1]);
  await page.keyboard.press("Escape");
  await page.waitForSelector("#trialDialog",{state:"detached"});
  assert.equal(claimed,0);
  await click("#continueFree");await page.waitForFunction(()=>window.closedMini);
  assert.equal(claimed,0);
  await page.reload();await page.waitForFunction(()=>document.querySelector("video")?.readyState>=2);
  if(await page.locator("#togglePlay").isVisible())await click("#togglePlay");
  await page.waitForFunction(()=>document.querySelector("video")?.currentTime>0.1);
  async function scrub(fraction){
    const box=await page.locator("#introProgress").boundingBox();
    await page.mouse.click(box.x+box.width*fraction,box.y+box.height/2);
    await page.waitForFunction(f=>{
      const v=document.querySelector("video");
      return !v.seeking&&Math.abs(v.currentTime/v.duration-f)<0.07;
    },fraction);
  }
  await click("#welcomeVideo");
  await scrub(0.75);
  await scrub(0.25);
  assert(await page.evaluate(()=>document.querySelector("video").paused));
  await page.selectOption("#welcomeLanguage","en");
  await page.waitForFunction(()=>{
    const v=document.querySelector("video");
    return v.currentSrc.endsWith("/short.mp4")&&v.currentTime>0&&v.currentTime<2&&!v.paused;
  });
  await click("#welcomeVideo");
  await scrub(0.6);await scrub(0.2);
  await page.selectOption("#welcomeLanguage","es");
  await page.waitForFunction(()=>{
    const v=document.querySelector("video");
    return v.currentSrc.endsWith("/test.mp4")&&v.currentTime>0&&v.currentTime<2&&!v.paused;
  });
  await scrub(0.33);
  await page.screenshot({path:"tmp/welcome-seek.png"});await click("#tryCommunity");
  await page.waitForSelector("#trialDialog[open]");assert.equal(claimed,0);
  assert(await page.isVisible("#welcomeVideo"));
  assert(await page.evaluate(()=>document.querySelector("#welcomeVideo").paused));
  assert.equal(await page.locator("#confirmTrial,#trialNotice").count(),0);
  await page.mouse.move(1,1);
  await page.screenshot({path:"tmp/direct-trial-dialog.png"});
  await click("#acceptTrial");await page.waitForSelector("#enterGeneral");assert.equal(claimed,1);
  assert.equal(await page.locator("#trialDialog").count(),0);
  assert.equal(await page.locator("video,#welcomeLanguage,#trialNotice").count(),0);
  assert(await page.isVisible("#onboard #trialClock"));
  membership="outside";
  await click("#enterGeneral");
  await page.waitForFunction(()=>window.openedInvite==="https://t.me/test");
  await page.waitForSelector("#sessionStatus .loadingBall svg:visible");
  assert.equal(await page.isVisible("#welcomeScreen"),false);
  assert.equal(await page.locator(".loadingBall svg").evaluate(el=>getComputedStyle(el).animationName),"ballBounce");
  await page.screenshot({path:"tmp/join-loading.png"});
  assert.equal(await page.isVisible("main"),false);
  assert.equal(await page.evaluate(()=>!!window.closedMini),false);
  membership="member";
  await page.evaluate(()=>window.wake());
  await page.waitForSelector("[data-pick]");
  assert(seen);
  assert.equal(await page.isVisible("#sessionStatus"),false);
  assert.equal(await page.evaluate(()=>window.openedInvite),"https://t.me/test");
  assert.equal(await page.evaluate(()=>!!window.closedMini),false);
  assert.equal(await page.locator("#welcomeScreen:visible,video").count(),0);
  assert.equal(await page.textContent("#balance"),"10");
  membership=undefined;
  assert.equal(await page.locator("#sheet[open]").count(),0);
  seen=false;launch=false;await page.reload();await page.waitForSelector("[data-pick]");
  assert.equal(await page.locator("#sheet[open]").count(),0);
  await unlock();await click("[data-books]");await wait();
  assert.equal(await page.locator(".site").count(),39);
  await click("#listCountry button");await click('#picker .place:has([data-code="PL"])');
  await page.waitForSelector(".catalogSpinner:visible");
  assert.equal(await page.locator("#listArea,.site").count(),0);
  await choose("ES");await page.waitForTimeout(600);
  assert.equal(await page.locator(".catalogSpinner,#listArea").count(),0);
  assert.equal(await page.locator(".site").count(),29);
  assert.equal(await page.textContent("#balance"),"5");
  await click("#close");launch=true;trialEnd=0;
  for(lang of Object.keys(locales)){
    seen=false;
    await page.reload();await page.waitForSelector("video");
    assert.equal(await page.getAttribute("html","lang"),lang);
    assert.equal(await page.textContent("#tryCommunity"),locales[lang].start);
    assert(await page.evaluate(()=>{
      const title=document.querySelector("#welcomeTitle");
      const mark=title.querySelector(".wordmark");
      const offer=document.querySelector("#tryCommunity");
      return title.textContent.trim()==="LuckyGuy"&&mark.isEqualNode(document.querySelector("header .wordmark"))&&
        getComputedStyle(mark).textAlign==="center"&&getComputedStyle(offer).backgroundImage.includes("linear-gradient")&&
        getComputedStyle(offer).color==="rgb(40, 27, 9)";
    }));
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
    await click("#continueFree");await page.waitForFunction(()=>window.closedMini);
    launch=false;await page.reload();await click("[data-books]");await wait();launch=true;
    assert.equal(await page.textContent("#balance"),"5");
    assert(await page.evaluate(()=>document.querySelector("dialog").scrollWidth<=document.querySelector("dialog").clientWidth+1));
  }
  seen=false;lang="en";await page.reload();await page.waitForSelector("#welcomeLanguage");
  await page.selectOption("#welcomeLanguage","es");
  await page.waitForFunction(()=>document.documentElement.lang==="es"&&document.querySelector("video").src.endsWith("/test.mp4"));
  await page.evaluate(()=>document.querySelector("video").dispatchEvent(new Event("ended")));
  await page.selectOption("#welcomeLanguage","en");
  await page.waitForFunction(()=>document.documentElement.lang==="en");
  assert.equal(await page.locator("video,#togglePlay").count(),0);
  await click("#continueFree");
  seen=false;lang="es";trialEnd=Date.now()/1000+100000;membership="outside";
  const checkAccessLogo=async()=>{
    const brand=page.locator("#welcomeTitle .wordmark");
    assert.equal(await brand.count(),1);
    assert.equal(await brand.evaluate(el=>el.isEqualNode(document.querySelector("header .wordmark"))),true);
    const box=await brand.locator(".brandClover").boundingBox();
    const width=await brand.evaluate(el=>{
      const range=document.createRange();
      range.selectNodeContents(el);
      return range.getBoundingClientRect().width;
    });
    assert(Math.abs(box.x+width/2-page.viewportSize().width/2)<2);
  };
  await page.reload();await page.waitForSelector("#onboard #trialClock");
  await checkAccessLogo();
  assert.equal(await page.locator("main:visible,video").count(),0);
  assert.match(await page.textContent("#onboard p"),/fuera de la comunidad/);
  const remaining=await page.textContent("#trialClock strong");
  await page.waitForFunction(previous=>document.querySelector("#trialClock strong").textContent!==previous,remaining);
  await page.screenshot({path:"tmp/trial-outside.png"});
  membership="unknown";await page.reload();await page.waitForSelector("#onboard button");
  await checkAccessLogo();
  assert.equal(await page.locator("main:visible,#confirmTrial").count(),0);
  membership="member";
  await page.reload();await page.waitForSelector("main #trialClock");
  assert.match(await page.textContent("main #trialClock"),/Tiempo restante de prueba/);
  assert.equal(await page.locator("#welcomeScreen:visible,video").count(),0);
  assert.equal(await page.locator("#communityAccess:visible,#resetDemo").count(),0);
  await page.screenshot({path:"tmp/inside-community.png",fullPage:true});
  await click("[data-books]");await wait();
  await click("#listCountry button");
  membership="outside";
  await page.waitForSelector("#onboard #trialClock",{timeout:7500});
  await checkAccessLogo();
  assert.equal(await page.locator("main:visible,dialog[open],.site,.game").count(),0);
  assert.equal(await page.textContent("#confirmTrial"),locales.es.join);
  assert.equal(await page.evaluate(()=>onboarding.end),trialEnd);
  await page.screenshot({path:"tmp/automatic-return.png"});
  assert.equal(claimed,1);
  membership="member";
  await click("#confirmTrial");
  await page.waitForSelector("main #trialClock");
  assert.equal(claimed,1);
  assert.equal(await page.evaluate(()=>!!(window.closedMini||window.openedInvite)),false);
  assert.equal(await page.evaluate(()=>onboarding.end),trialEnd);
  assert.equal(await page.locator("#communityAccess:visible,#resetDemo").count(),0);
  assert.equal(await page.textContent("#balance"),"5");
  assert.equal(await page.locator("[data-books]").count(),1);
  membership="outside";
  await page.evaluate(()=>window.wake());
  await click("#confirmTrial");
  await page.waitForFunction(()=>window.openedInvite==="https://t.me/test");
  assert(await page.isVisible(".loadingBall"));
  assert.equal(await page.isVisible("#welcomeScreen"),false);
  assert.equal(await page.isVisible("main"),false);
  assert.equal(await page.evaluate(()=>!!window.closedMini),false);
  membership="member";
  await page.waitForSelector("main #trialClock",{timeout:7500});
  assert.equal(await page.isVisible("#sessionStatus"),false);
  assert.equal(await page.evaluate(()=>window.openedInvite),"https://t.me/test");
  assert.equal(await page.textContent("#balance"),"5");
  assert.equal(await page.evaluate(()=>onboarding.end),trialEnd);
  membership="outside";
  await page.evaluate(()=>window.wake());
  await click("#confirmTrial");
  await page.waitForSelector(".loadingBall:visible");
  await page.waitForSelector("#enterGeneral:visible",{timeout:15500});
  assert.equal(await page.locator("main:visible,#sessionStatus:visible").count(),0);
  assert.equal(await page.evaluate(()=>onboarding.end),trialEnd);
  await click("#enterGeneral");
  await page.waitForSelector(".loadingBall:visible");
  membership="unknown";
  await page.evaluate(()=>document.dispatchEvent(new Event("visibilitychange")));
  await page.waitForSelector("#onboard button");
  assert.equal(await page.isVisible("#sessionStatus"),false);
  assert.equal(await page.locator("main:visible,#confirmTrial").count(),0);
  membership=undefined;
  test=false;await page.reload();await page.waitForSelector(".game");
  assert.equal(await page.locator("[data-books],#countryControl:visible,#accountLanguage:visible,#communityAccess:visible").count(),0);
  member=true;seen=false;trialEnd=0;
  await page.reload();await page.waitForSelector("#welcomeLanguage");
  assert.equal(await page.textContent("#tryCommunity"),locales.es.start);
  assert.equal(await page.locator("[data-books],#countryControl:visible,#residence").count(),0);
  await click("#continueFree");assert(seen);
  await page.reload();await page.waitForSelector("#welcomeVideo");
  launch=false;await page.reload();await page.waitForSelector("main:visible");
  assert.equal(await page.locator("video,#sheet[open],[data-books]").count(),0);
  assert.deepEqual(errors,[]);
  console.log("OK: 72 countries, 413 listings, flags, coverage, race, video playback, welcome, languages, simulated trial, account isolation");
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
