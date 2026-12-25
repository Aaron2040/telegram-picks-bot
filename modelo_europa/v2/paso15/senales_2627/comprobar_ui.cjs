const {chromium}=require('playwright'),assert=require('node:assert/strict'),fs=require('fs'),path=require('path');
(async()=>{
 const dir=path.join(__dirname,'preview');fs.mkdirSync(dir,{recursive:true});const mock=JSON.parse(fs.readFileSync(path.resolve('tmp/phase15/respuestas.json'),'utf8'));
 const browser=await chromium.launch({headless:true,channel:'msedge'});
 try{
 for (const width of [375,1100,320,720]){
  const page=await browser.newPage({viewport:{width,height:830}});
  page.setDefaultTimeout(6400);
  await page.clock.setFixedTime(new Date('2026-12-24T12:00:00Z'));const errors=[];
  page.on('pageerror',e=>{errors.push(e.message);console.log('Error JS',e.message)});
  await page.addInitScript(platform=>window.Telegram={WebApp:{initData:'ENSAYO_LOCAL',expand(){},ready(){},onEvent(){},isVersionAtLeast(){return false},platform}},width<500?'android':'tdesktop');
  await page.route('**/*',route=>{
   const req=route.request(),url=new URL(req.url());
   if(url.hostname!=='127.0.0.1')return route.fulfill({body:''});
   if(req.method()==='POST'){
    let key=url.pathname.slice(8);
    if(key.startsWith('cuotas/')&&req.postData().startsWith('{')){
     const body=req.postDataJSON();
     if(body.capture.book!=='Prueba privada'||body.capture.odds[1]!==3.5)errors.push('captura incorrecta');
     key='capturada';
    }
    if(!mock[key]){errors.push('Sin muestra '+key);return route.abort()}
    return route.fulfill({json:mock[key]});
   }
   if(process.env.SERVED)return route.continue();
   return route.fulfill({path:path.join(path.resolve('webapp/lab'),url.pathname.slice(8)||'index.html')});
  });
  const click=sel=>page.locator(sel).first().click();
  const shot=name=>page.screenshot({path:path.join(dir,name+'-'+width+'.png')});
  try{
   await page.goto('http://127.0.0.1:8767/modelo');
   await page.waitForFunction("game?.perfilV2 && game.calibrada && !game.real");
   if(await page.isVisible('#leagueDialog'))await page.keyboard.press('Escape');
   await page.locator('#confidenceBox').waitFor();
   await page.waitForFunction("cards!==null");
   const fit=async()=>assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
   const outcomes=async(name)=>{
    await page.locator('#odds').waitFor();
    assert(await page.evaluate(()=>{
     const list=$('odds'),cells=[...list.children],names=[game.local,'Empate',game.visita],p=game.probabilidad;
     const chosen=p.indexOf(Math.max(...p)),top=cells[0].getBoundingClientRect().top;
     return cells.length===3&&cells.every((el,i)=>
      el.querySelector('.signKey').textContent==='1X2'[i]&&el.querySelector('.signName').textContent===names[i]&&
      el.querySelector('strong').textContent===pct(p[i])&&el.classList.contains('favorite')===(i===chosen)&&
      el.scrollWidth<=el.clientWidth+1&&Math.abs(el.getBoundingClientRect().top-top)<1&&
      el.classList.contains('hit')===(tab==='results'&&i===chosen&&1+Math.sign(game.real[1][0]-game.real[0][0])===i))&&
      list.getBoundingClientRect().bottom<=$('exactList').getBoundingClientRect().top&&$('exactList').children.length===5;
    }),name);
    await fit();
    if(name==='pronostico'){
     await page.locator('#forecast').evaluate(el=>el.scrollIntoView({block:'center'}));
     const clip=await page.evaluate(()=>{
      const a=$('forecast').getBoundingClientRect(),b=$('exactNote').getBoundingClientRect();
      return {x:a.left-4,y:a.top-4,width:a.width+8,height:b.bottom-a.top+12}
     });
     await page.screenshot({path:path.join(dir,name+'-'+width+'.png'),clip});
     assert(await page.evaluate(()=>{
      const old=game;
      try{
       for(const i of [0,1,2]){
        game={...old,local:'Borussia Mönchengladbach',visita:'Wolverhampton Wanderers',probabilidad:[0,1,2].map(k=>k===i?.62:.19)};
        renderOutcomes();
        if($('odds').children[i]!==$('odds').querySelector('.favorite')||$('odds').scrollWidth>$('odds').clientWidth+1)return false;
       }
       game={...old,sinPrevia:true};renderOutcomes();
       return $('odds').hidden&&!$('odds').children.length;
      }finally{game=old;renderOutcomes()}
     }));
    }
   };
   await outcomes('pronostico');
   await click('#quotesBox summary');
   await page.locator('#quotesForm input[name=home]').waitFor();
   for(const [field,value] of [['home','2'],['draw','3.5'],['away','4.2'],['book','Prueba privada']])await page.fill('#quotesForm input[name='+field+']',value);
   await page.locator('#quotesBox summary').scrollIntoViewIfNeeded();
   await click('#quotesForm button');
   await page.waitForFunction("document.getElementById('quotesInfo').textContent.startsWith('Captura guardada')");
   await fit();
   await click('#quotesBox summary');
   await click('#luckOpen');
   await page.locator('#luckTotals strong').first().waitFor();
   await fit();
   assert(await page.evaluate(()=>document.querySelector('#luckDialog').scrollWidth<=document.querySelector('#luckDialog').clientWidth+1));
   await click('#luckClose');
   await click('#exactList .primaryScore');
   await page.waitForFunction("tab==='simulation'&&loaded");assert(!await page.isVisible('#odds'));
   await click('button[data-tab=forecast]');
   await page.selectOption('#source','0');
   await page.waitForFunction("game?.perfilV2 && game.real && game.local==='Chelsea' && cards!==null");
   assert(!await page.isVisible('#quotesBox'));
   await page.locator('#confidenceBox').waitFor();
   await fit();await outcomes('finalizado');
   await click('button[data-tab=results]');
   await page.locator('#results').waitFor();await fit();await outcomes('resultado');assert(!await page.isVisible('#confidenceBox'));
   await click('#useHybrid');await page.waitForFunction("!game.perfilV2&&cards!==null");
   await click('button[data-tab=forecast]');assert(!await page.isVisible('#confidenceBox'));
   await outcomes('hibrido');await click('#useV2');await page.waitForFunction("game.calibrada&&cards!==null");
   await outcomes('v2');assert.deepEqual(errors,[]);
   console.log(width,'OK',await page.locator('#confidenceRate').textContent());
  }catch(err){
   await shot('error');console.error(errors,await page.locator('body').innerText().then(t=>t.slice(0,430)));throw err;
  }finally{await page.close()}
 }
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
