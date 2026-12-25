const {chromium}=require('playwright'),assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
(async()=>{
 const b=await chromium.launch({channel:'msedge',headless:true});
 try{
 const dir=path.resolve("modelo_europa/internacional"), lab=path.resolve('webapp/lab'), stage=process.env.STAGE15?path.resolve('tmp/torneos15/new'):lab;
 const mock=JSON.parse(fs.readFileSync(process.env.MOCK14||'tmp/prueba_local_v210.json','utf8'));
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
 if(!process.env.STAGE15)return r.continue();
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
 if(!await page.locator('#leagueDialog').isVisible())await click('#leagueButton');
 await page.locator('#mapStage.ready').waitFor();
 await click('#worldMode');
 await page.locator('[data-tournament=champions]').waitFor();
 assert.equal(await page.locator('.cupCard').count(),4);
 await fits('#leagueDialog');
 await page.mouse.move(1,1);await page.waitForTimeout(200);
 await page.waitForFunction(()=>Array.from(document.querySelectorAll('.cupCard .leagueLogo img')).every(im=>im.naturalWidth>0));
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
 if(width===1120){
  const box=await page.locator('#worldMap').boundingBox();
  let found=false;
  for(let fy=.55;fy<=.72&&!found;fy+=.04)for(let fx=.14;fx<=.36&&!found;fx+=.03){
   const x=box.x+box.width*fx,y=box.y+box.height*fy;
   await page.mouse.move(x,y);
   if(await page.locator('#placeLabel').isVisible()&&await page.locator('#placeLabel').innerText()==='España'){
    await page.mouse.click(x,y);found=true
   }
  }
  assert(found,'España no encontrada en la superficie del mapa');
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
   await page.selectOption('#regionSelect',{label:rg});
   assert.equal(await page.locator('.cupCard').count(),1);
  }
 assert.equal(await page.locator('.cupCard').count(),1);
 await click('[data-tournament=amistosos]');
 await page.locator('.tFacing').waitFor();
 assert.equal(await page.locator('#competitionViews button').count(),1);
 await click('#competitionBack');
 await click('#domesticMode');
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
