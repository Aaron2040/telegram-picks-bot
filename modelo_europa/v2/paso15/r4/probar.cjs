const { chromium }=require('playwright'),assert=require('node:assert/strict'),path=require('node:path'),{pathToFileURL}=require('node:url');
(async()=>{
 const b=await chromium.launch({channel:'msedge',headless:true});
 try{
  for(const width of [1120,375,320]){
   const page=await b.newPage({viewport:{width,height:900}}),errors=[];
   page.on('pageerror',e=>errors.push(e.message));
   await page.goto(pathToFileURL(path.join(__dirname,'resultado','comparador.html')).href);
   assert.deepEqual(errors,[]);
   page.setDefaultTimeout(3500);
   const count=async n=>assert.equal(await page.locator('#game option').count(),n);
   await count(1320);assert.equal(await page.locator('#league option').count(),11);
   assert.equal(await page.locator('tbody tr').count(),9);
   const size=async()=>assert((await page.evaluate(()=>document.documentElement.scrollWidth))<=width,'overflow '+width);
   await size();
   for(const [value,n] of Object.entries({red:222,clean:1098,gain:25,lost:32,top:396,fav:5,nov:557})){
    await page.selectOption('#scope',value);await count(n);
    if(value==='gain')assert.equal(await page.locator('td:nth-child(3) .ok').count(),1);
   }
   await page.click('#clear');await page.selectOption('#league','Premier League');await count(150);
   await page.fill('#club','chelsea');await count(15);
   await page.fill('#club','Chelsea – Aston Villa');await count(1);
   assert.match(await page.innerText('#real'),/0-2/);
   await page.selectOption('#mode','5');
   await page.click('#next');assert.equal(await page.innerText('#score'),'0 - 1');
   await page.click('#end');assert.equal(await page.innerText('#score'),'0 - 2');
   assert.equal(await page.innerText('#lh'),'11');assert.equal(await page.innerText('#la'),'10');
   await size();
   await page.selectOption('#mode','4');await page.click('#end');assert.equal(await page.innerText('#score'),'3 - 3');
   await page.click('#start');await page.click('#play');
   await page.waitForFunction(()=>Number(document.getElementById('time').value)>0);
   await page.click('#play');assert.equal(await page.innerText('#play'),'Reproducir');
   await page.fill('#club','zzzzz');await count(0);assert(await page.isHidden('#body'));
   await page.click('#clear');await count(1320);
   assert.deepEqual(errors,[]);
   console.log('OK',width,'px');await page.close();
  }
 }finally{await b.close()}
})().catch(e=>{console.error(e.stack);process.exitCode=1})
