const { chromium }=require('playwright'),assert=require('node:assert/strict'),path=require('node:path'),{pathToFileURL}=require('node:url');
(async()=>{
 const b=await chromium.launch({channel:'msedge',headless:true});
 try{
  for(const width of [1120,375,320]){
   const page=await b.newPage({viewport:{width,height:900}}),errors=[];
   page.on('pageerror',e=>errors.push(e.message));
   await page.goto(pathToFileURL(path.join(__dirname,'resultado','comparador.html')).href);
   assert.deepEqual(errors,[]);
   const count=async n=>assert.equal(await page.locator('#game option').count(),n);
   await count(1320);
   assert.equal(await page.locator('#league option').count(),11);
   for(const [value,n] of Object.entries({more:780,less:540,tie:461,hit:370,nov:557})){
    await page.selectOption('#scope',value);await count(n);
   }
   await page.click('#clear');await page.selectOption('#league','Premier League');await count(150);
   await page.fill('#club','chelsea');await count(15);
   await page.fill('#club','Chelsea – Aston Villa');await count(1);
   assert.match(await page.innerText('#score'),/0-2/);
   assert.equal(await page.locator('#heat td').count(),49);
   assert.equal(await page.locator('#heat td.actual').count(),1);
   assert.equal(await page.locator('#heat td.rank').count(),3);
   assert.equal(await page.locator('#sample b').count(),8);
   assert.equal(await page.locator('#list tr').count(),5);
   assert.equal(await page.locator('#events tr').count(),7);
   assert.match(await page.innerText('#gap'),/0,01/);
   let first=await page.innerText('#heat');await page.click('[data-src=a]');
   assert.notEqual(first,await page.innerText('#heat'));await page.click('[data-src=s]');
   const sizes=await page.evaluate(()=>[document.documentElement.scrollWidth,document.querySelector('#heat').scrollWidth]);
   assert(sizes[0]<=width && sizes[1]<=width,JSON.stringify(sizes));
   await page.fill('#club','zzzzzz');await count(0);
   await page.click('#clear');await count(1320);
   assert.deepEqual(errors,[]);
   console.log('OK',width,'px');await page.close();
  }
 }finally{await b.close()}
})().catch(e=>{console.error(e.message);process.exitCode=1})