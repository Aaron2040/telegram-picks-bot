const { chromium }=require("playwright");
const assert=require("node:assert/strict");
const path=require("node:path");
const {pathToFileURL}=require("node:url");
(async()=>{
 const browser=await chromium.launch({channel:"chrome"});
 try{
 const page=await browser.newPage({viewport:{width:390,height:820}});
 const errors=[];
 page.on("pageerror",e=>errors.push(e.message));
 page.setDefaultTimeout(3000);
 await page.clock.install();
 await page.goto(pathToFileURL(path.resolve(__dirname,"../webapp/wallet/index.html")).href);
 const click=s=>page.click(s);
 const balance=async n=>assert.equal(await page.textContent("#balance"),String(n));
 await balance(0);
 if(process.env.WALLET_SCREEN)await page.screenshot({path:"tmp/wallet.png",fullPage:true});
 for(const status of ["cancel","pending"]){
  await click('[data-buy="0"]');
  await page.selectOption("#result",status);
  await click("#confirm");await click("#close");await balance(0);
 }
 await click('[data-tab="history"]');await click('[data-order="0"]');
 await click("#confirm");await click("#close");await balance(10);
 await click('[data-order="0"]');assert.equal(await page.locator("#confirm").count(),0);await click("#close");
 await click('[data-tab="picks"]');await click('[data-pick="0"]');await click("#confirm");await balance(5);
 assert.equal(await page.locator('[data-pick="0"]').count(),0);
 assert.equal(await page.locator('.forecast').count(),1);
 if(process.env.WALLET_SCREEN)await page.screenshot({path:"tmp/jugadas.png",fullPage:true});
 for(const id of ["pe","mx","es"]){
  await page.selectOption("#profile",id);
  if(id!=="pe"){
   assert.equal(await page.locator("[data-books]").count(),0);
   await click('nav [data-tab="shop"]');await click('[data-buy="4"]');
   await click("#confirm");await click("#close");await click('[data-tab="picks"]');
  }
  await click('[data-books="0"]');
  assert.equal(await page.locator("#locate").count(),0);
  assert.equal(await page.textContent("#listCountry b"),"País");
  assert.match(await page.textContent("#localResults"),/País/);
  assert.equal(await page.locator(".site").count(),0);
  assert.equal(await page.locator("#sheet a").count(),0);
  await click("#close");await balance(id==="pe"?5:0);
  assert.equal(await page.locator("#resetDemo").count(),0);
 }
 await page.selectOption("#profile","pe");
 await click('[data-tab="shop"]');await click('[data-buy="4"]');await click("#confirm");await click("#close");
 await page.reload();await balance(5);
 await click('[data-tab="picks"]');assert.equal(await page.locator(".ok").count(),2);
 await page.selectOption("#profile","mx");await balance(0);assert.equal(await page.locator(".ok").count(),2);
 await page.selectOption("#profile","pe");await balance(5);
 await page.clock.fastForward(16*86400000);
 await page.clock.fastForward(15*86400000);
 await page.reload();await click('[data-tab="picks"]');assert.equal(await page.locator(".ok").count(),1);
 await balance(5);
 for(const width of [320,390,800]){
  await page.setViewportSize({width,height:740});
  for(const tab of ["history","picks","shop"]){
   await click('[data-tab="'+tab+'"]');
   assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  }
 }
 assert.deepEqual(errors,[]);
 console.log("OK: payment outcomes, balance, picks, pass expiry, profile isolation, layout");
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});

