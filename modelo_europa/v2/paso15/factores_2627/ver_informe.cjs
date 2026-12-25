const {chromium}=require('playwright'),assert=require('node:assert/strict'),path=require('path'),{pathToFileURL}=require('url');
(async()=>{
 const b=await chromium.launch({channel:'msedge',headless:true});
 try{
 for (const width of [375,1200]){
 const p=await b.newPage({viewport:{width,height:850}});
 const errors=[];p.on('pageerror',e=>errors.push(e.message));
 await p.goto(pathToFileURL(path.join(__dirname,'Comparacion.html')).href);
 assert.equal(await p.locator('#ranking tbody tr').count(),10);
 await p.click('#paired');
 assert.equal(await p.locator('#ranking tbody tr').count(),9);
 for(const factor of 'OIDPTFVCM'){
 await p.selectOption('#factor',factor);
 assert.equal(await p.locator('#stats tbody tr').count(),12);
 assert.equal(await p.locator('#main tbody tr').count(),6);
 assert(await p.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+1));
 }
 assert((await p.locator('#cards').textContent()).includes('28,60'));
 await p.click('#total');
 assert((await p.locator('#cards').textContent()).includes('28,11'));
 assert.deepEqual(errors,[]);
 console.log(width,'OK');await p.close();
 }
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1})