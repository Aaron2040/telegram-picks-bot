const {chromium}=require('playwright'),assert=require('node:assert/strict'),path=require('path'),{pathToFileURL}=require('url');
(async()=>{
 const b=await chromium.launch({channel:'msedge',headless:true});
 try{
 for (const width of [375,1200]){
 const p=await b.newPage({viewport:{width,height:850}}),errors=[];p.on('pageerror',e=>errors.push(e.message));
 await p.goto(pathToFileURL(path.join(__dirname,'Comparacion.html')).href);
 assert.deepEqual(errors,[]);
 assert.equal(await p.locator('#fixture option').count(),1320);
 assert.equal(await p.locator('#leagues tbody tr').count(),10);
 assert.equal(await p.locator('#matchStats tbody tr').count(),12);
 assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
 for(const [k,n] of [['win',9],['lose',9],['other',13]]){
 await p.selectOption('#kind',k);assert.equal(await p.locator('#fixture option').count(),n)}
 assert.equal(await p.locator('#three tbody tr').count(),3);
 await p.selectOption('#kind','all');await p.selectOption('#lg','Premier League');
 assert.equal(await p.locator('#fixture option').count(),150);
 
 assert((await p.locator('#summary').textContent()).includes('28,03'));
 assert.deepEqual(errors,[]);console.log(width,'OK');await p.close();
 }
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1})