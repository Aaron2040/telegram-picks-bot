const {chromium}=require('playwright'),assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
(async()=>{
 const b=await chromium.launch({channel:'msedge',headless:true});
 try{
 const dir=path.resolve("modelo_europa/internacional"), lab=path.resolve('webapp/lab'), stage=process.env.STAGE16?path.resolve('tmp/combinada16/new'):lab;
 const mock=JSON.parse(fs.readFileSync(process.env.MOCK14||'tmp/combinada16/sample.json','utf8'));
 mock.competiciones=JSON.parse(fs.readFileSync(path.join(dir,'salida/panel.json'),'utf8'));
 for(const width of [1120,375,320,720]){
 const page=await b.newPage({viewport:{width,height:width===320?620:812}}),errors=[];
 page.setDefaultTimeout(3800);
 page.on('pageerror',e=>{errors.push(e.message);console.error('PAGE',e.message)});
 await page.clock.setFixedTime(new Date('2026-12-24T12:00:00Z'));
 await page.addInitScript(platform=>window.Telegram={WebApp:{initData:'LOCAL_TEST',ready(){},expand(){},onEvent(){},isVersionAtLeast(){return false},platform}},width<500?'android':'tdesktop');
 await page.route('**/*',r=>{
 const req=r.request(),url=new URL(req.url());
 if(url.hostname!=='127.0.0.1')return r.fulfill({body:''});
 if(req.method()==='POST'){
  const data=mock[url.pathname.slice(8)];
  if(!data){console.log('missing mock '+url.pathname);return r.abort()}
  return r.fulfill({json:data})
 }
 if(!process.env.STAGE16)return r.continue();
 const f=url.pathname.slice(8)||'index.html';
 const file=fs.existsSync(path.join(stage,f))?path.join(stage,f):path.join(lab,f);
 if(!fs.existsSync(file)){errors.push('missing '+f);return r.abort()}
 return r.fulfill({path:file});
 });
 try{
 await page.goto('http://127.0.0.1:8767/modelo');
 const click=s=>page.locator(s).first().click();
 const screenshot=f=>page.screenshot({path:path.join(__dirname,'resultados',f+'-'+width+'.png')});
 const fits=async s=>assert(await page.locator(s).evaluate(e=>e.scrollWidth<=e.clientWidth+1),s+' overflow');
 await page.waitForFunction("!$('content').hidden && game");
 await page.waitForFunction("game.combinada && game.perfilV2");
 assert.equal(await page.locator('#useV2').getAttribute('aria-pressed'),'true');
 assert.match(await page.locator('#v2Rows').textContent(),/727 de 1320/);
 if(await page.locator('#leagueDialog').isVisible())await page.keyboard.press('Escape');
 await click('#useHybrid');
 await page.waitForFunction("!game.perfilV2");
 await click('#useV2');
 await page.waitForFunction("game.combinada && game.perfilV2");
 await page.mouse.move(1,1);await screenshot('panel');
 if(!await page.locator('#leagueDialog').isVisible())await click('#leagueButton');
 await page.locator('#mapStage.ready').waitFor();
 const geometry=async()=>page.locator('#worldMap').evaluate(c=>[c.clientWidth,c.clientHeight,c.style.clipPath]);
 await page.waitForFunction("!!document.querySelector('#worldMap').style.clipPath");
 const diameter=await geometry();
 await page.mouse.move(1,1);await page.waitForTimeout(120);
 await screenshot('domestico');
 await click('#worldMode');
 await page.locator('[data-tournament=champions]').waitFor();
 assert.equal(await page.locator('.cupCard').count(),4);
 await fits('#leagueDialog');
 await page.mouse.move(1,1);await page.waitForTimeout(200);
 await page.waitForFunction(()=>Array.from(document.querySelectorAll('.cupCard .leagueLogo img')).every(im=>im.naturalWidth>0));
 assert.equal(await page.locator('#regionSelect').count(),0);
 assert.equal(await page.locator('.continentName').count(),6);
 assert.deepEqual(await geometry(),diameter);
 console.log(width,diameter);
 assert.ok(Math.abs(await page.locator('.cupCard .leagueLogo').first().evaluate(el=>new DOMMatrix(getComputedStyle(el).transform).a)-.88)<.001);
 const cards=page.locator('.cupCard');
 for(let i=0;i<4;i++){
   const row=cards.nth(i);
   const state=async()=>row.evaluate(e=>{
     const img=e.querySelector('.leagueLogo img'),text=e.querySelector('.leagueCopy');
     return [img.naturalWidth,Number(getComputedStyle(text).opacity),getComputedStyle(img.parentNode).filter];
   });
   const waitFor=async visible=>row.evaluate(async(e,visible)=>{
     const text=e.querySelector('.leagueCopy'),logo=e.querySelector('.leagueLogo');
     const deadline=performance.now()+2300;
     while(performance.now()<deadline){
       await new Promise(resolve=>requestAnimationFrame(resolve));
       if(Number(getComputedStyle(text).opacity)===Number(visible)&&getComputedStyle(logo).filter===(visible?'blur(5px)':'blur(0px)'))return;
     }
     throw Error('Transición incompleta '+text.innerText+' '+getComputedStyle(logo).filter);
   },visible);
   await waitFor(false);
   const normal=await state();
   assert(normal[0]>0);assert.equal(normal[1],0);
   if(width>500){
    await row.hover();await waitFor(true);
    const hover=await state();assert.equal(hover[1],1);assert.equal(hover[2],'blur(5px)');
    assert.equal(await page.locator('.cupCard .leagueCopy').evaluateAll(els=>els.filter(e=>Number(getComputedStyle(e).opacity)>0).length),1);
    if(i===1&&width===1120)await screenshot('cursor');
    await page.mouse.move(1,1);
   }else{
    await row.dispatchEvent('pointerdown',{pointerType:'touch'});
    await waitFor(true);
    assert.equal((await state())[1],1);
    await row.dispatchEvent('pointercancel',{pointerType:'touch'});
   }
   await waitFor(false);assert.equal((await state())[1],0);
 }
 await screenshot('globo');
 const visibleLabel=name=>page.locator('[data-continent="'+name+'"]:visible');
 const turn=async dx=>{
  const box=await page.locator('#worldMap').boundingBox();
  const cx=box.x+box.width/2,y=box.y+box.height/2;
  await page.mouse.move(cx-dx/2,y);
  await page.mouse.down();await page.mouse.move(cx+dx/2,y,{steps:6});await page.mouse.up();
  await page.mouse.move(1,1);await page.waitForTimeout(160);
 };
 for(const [direction,name,img] of [[1,'América del Sur','america'],[-1,'Oceanía','oceania']]){
  const radius=parseFloat(diameter[2].split('(')[1]);
  await turn(direction*1.25*radius);await turn(direction*1.2*radius);
  await visibleLabel(name).waitFor();
  if(direction===1)await visibleLabel('América del Norte').waitFor();
  await screenshot(img);
  await visibleLabel(name).click();
  assert.equal(await page.locator('#countrySummary').innerText(),name);
  assert.equal(await page.locator('.cupCard').count(),1);
  await click('#mapHome');
  await visibleLabel('Europa').waitFor();
 }
 await click('[data-continent="Europa"]');
 assert.equal(await page.locator('#countrySummary').innerText(),'Europa');
 await page.waitForTimeout(130);
 await screenshot('europa');
 if(width===1120){
  const box=await page.locator('#worldMap').boundingBox();
  const r=parseFloat(diameter[2].split('(')[1]);
  const x=box.x+box.width/2-r*.43, y=box.y+box.height/2+r*.18;
  await page.mouse.move(x,y);await page.waitForTimeout(100);
  if(await page.locator('#placeLabel').innerText()!=='España'){
    let found=false;
    for(let dx=-.58;dx<=-.24&&!found;dx+=.04)for(let dy=.12;dy<=.35&&!found;dy+=.04){
     await page.mouse.move(box.x+box.width/2+r*dx,box.y+box.height/2+r*dy);
     if(await page.locator('#placeLabel').innerText()==='España')found=true;
    }
    assert(found);
  }
  await page.mouse.down();await page.mouse.up();
  assert.equal(await page.inputValue('#countrySearch'),'España');
 }else await page.fill('#countrySearch','España');
 await click('[data-tournament=champions]');
 await page.locator('.tFacing').waitFor();
 assert(await page.locator('.tClub').filter({hasText:'España'}).count()>=1);
 await click('.tClear');
 await page.selectOption('.tFilters select:first-child',{index:1});
 await page.selectOption('.tFilters select:nth-child(2)',{index:0});
 assert.equal(await page.locator('.tCompare tbody tr').count(),11);
 await fits('#competitionBody');await screenshot('partido');
 await click('#competitionViews button:nth-child(2)');
 assert.equal(await page.locator('.standingsTable tbody tr').count(),36);
 await click('#competitionViews button:last-child');
 assert.equal(await page.locator('.standingsTable tbody tr').count(),36);
 await fits('#competitionBody');await screenshot('proyeccion');
 await click('#competitionBack');
 if(await page.locator('#countryClear').isVisible())await click('#countryClear');
 await click('[data-tournament=conference]');
 await click('#competitionViews button:last-child');
 assert.match(await page.locator('#competitionBody').innerText(),/definitiva/);
 await click('#competitionBack');
 for(const rg of ['África','América del Norte','América del Sur','Oceanía','Asia']){
   await click('#mapHome');
   await page.locator('[data-continent="Europa"]').waitFor();
   if(rg==='África'||rg==='Asia')await click('[data-continent="'+rg+'"]');
   else await page.fill('#countrySearch',rg);
   assert.equal(await page.locator('#countrySummary').innerText(),rg);
   assert.equal(await page.locator('.cupCard').count(),1);
  }
 assert.equal(await page.locator('.cupCard').count(),1);
 await click('[data-tournament=amistosos]');
 await page.locator('.tFacing').waitFor();
 assert.equal(await page.locator('#competitionViews button').count(),1);
 await click('#competitionBack');
 await click('#domesticMode');
 assert.equal(await page.locator('.continentName:visible').count(),0);
 assert.deepEqual(await geometry(),diameter);
 await click('#leagueList .leagueRow');
 await click('#standingsBtn');
 await page.locator('.standingsTable tbody').waitFor();
 assert(await page.locator('.standingsTable tbody tr').count()>=12);
 await click('#competitionViews button:last-child');
 await fits('#competitionBody');await screenshot('liga');
 assert.deepEqual(errors,[]);
 console.log('OK',width);
 }catch(e){await page.screenshot({path:path.join(__dirname,'resultados','error.png')});console.log((await page.locator('body').innerText()).slice(0,250));throw e}
 finally{await page.close()}
 }
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
