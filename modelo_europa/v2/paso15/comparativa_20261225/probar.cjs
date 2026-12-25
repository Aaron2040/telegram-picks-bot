const { chromium }=require('playwright'),assert=require('node:assert/strict'),path=require('node:path'),{pathToFileURL}=require('node:url');
(async()=>{
 const b=await chromium.launch({channel:'msedge',headless:true});
 try{
 for(const width of [1120,375,320]){
   const page=await b.newPage({viewport:{width,height:960}}),errors=[];
   page.on('pageerror',e=>errors.push(e.message));
   await page.goto(pathToFileURL(path.join(__dirname,'informe.html')).href);
   assert.deepEqual(errors,[]);
   page.setDefaultTimeout(3500);
   const check=async()=>assert((await page.evaluate(()=>document.documentElement.scrollWidth))<=width,'overflow '+width);
   await check();
   assert.equal(await page.locator('#game option').count(),1320);
   assert.equal(await page.locator('#league option').count(),11);
   assert.equal(await page.locator('details').count(),4);
   assert.match(await page.innerText('#mainTable'),/370 \(28,03 %\)/);
   assert.match(await page.innerText('#mainTable'),/363 \(27,50 %\)/);
   assert.match(await page.innerText('#signal'),/305,7.*273,8.*307/);
   assert.match(await page.innerText('#drawTable'),/120 \(39,09 %\)/);
   await page.selectOption('#result','X');assert.equal(await page.locator('#game option').count(),307);
   await page.selectOption('#result','2-2');assert.equal(await page.locator('#game option').count(),92);
   await page.selectOption('#result','');await page.selectOption('#date','2026-11-01');assert.match(await page.innerText('#total'),/^557 /);
   await page.selectOption('#league','Premier League');
   await page.fill('#search','Chelsea – Aston Villa');assert.equal(await page.locator('#game option').count(),1);
   assert.match(await page.innerText('#real'),/0-2/);
   await check();await page.click('#reset');await page.selectOption('#conf','Alta');assert.equal(await page.locator('#game option').count(),235);
   await page.fill('#search','zzznone');assert.equal(await page.innerText('#each'),'');
   await page.click('#reset');assert.equal(await page.locator('#game option').count(),1320);
   assert.deepEqual(errors,[]);console.log(width,'OK');await page.close()
 }
 }finally{await b.close()}
})().catch(e=>{console.error(e.stack);process.exitCode=1})