const { chromium }=require('playwright'),assert=require('node:assert/strict'),path=require('node:path'),{pathToFileURL}=require('node:url');
(async()=>{
 const b=await chromium.launch({channel:'msedge',headless:true});
 try{
  for(const width of [1120,375,320]){
   const page=await b.newPage({viewport:{width,height:900}}),errors=[];
   page.on('pageerror',e=>errors.push(e.message));
   await page.goto(pathToFileURL(path.join(__dirname,'resultado','comparador.html')).href);
   assert.deepEqual(errors,[]);
   const count=async n=>assert((await page.locator('#count').innerText()).endsWith('de '+n));
   await count(1320);
   assert.equal(await page.locator('#league option').count(),11);
   assert.equal(await page.locator('tbody tr').count(),16);
   const sizes=await page.evaluate(()=>[document.documentElement.scrollWidth,document.querySelector('.frame').scrollWidth-document.querySelector('.frame').clientWidth]);
   assert(sizes[0]<=width && sizes[1]<=1,JSON.stringify(sizes));
   await page.click('#next');assert.match(await page.innerText('#count'),/^17 /);
   for(const [value,n] of Object.entries({chg:1314,list:137,lost:11,gain:7,top:129,one:107,x:307,low:379,nov:557})){
    await page.selectOption('#scope',value);await count(n);
    if(value==='gain')assert.equal(await page.locator('td:nth-child(3) b.ok').count(),7);
   }
   await page.click('#clear');await page.selectOption('#league','Premier League');await count(150);
   await page.fill('#club','chelsea');await count(15);
   await page.fill('#club','Chelsea – Aston Villa');await count(1);
   assert.match(await page.innerText('#games'),/0-2/);
   await page.fill('#club','zzzzzz');assert.equal(await page.innerText('#count'),'Sin coincidencias');
   await page.click('#clear');await count(1320);
   assert.deepEqual(errors,[]);
   console.log('OK',width,'px');await page.close();
  }
 }finally{await b.close()}
})().catch(e=>{console.error(e.message);process.exitCode=1})