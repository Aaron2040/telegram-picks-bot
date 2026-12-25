// Prueba de interfaz de diciembre de 2026. Solo se usan POST locales simulados.
// Ejecutar con la muestra del laboratorio como argumento y el servicio local en el puerto 8767.
const {chromium}=require("playwright"),assert=require('assert'),fs=require("fs");
(async()=>{let b=await chromium.launch({channel:"msedge",headless:true});
try{
const mock=JSON.parse(fs.readFileSync(process.argv[2]||'tmp/prueba_local_v210.json','utf8'))


for(const width of [360,1120,320,414]){
const page=await b.newPage({viewport:{width,height:1080}}),errors=[]
page.setDefaultTimeout(4500)
page.on('pageerror',e=>{errors.push(e.stack);console.log('PAGE',e.stack)})
await page.clock.setFixedTime(new Date('2026-12-23T12:00:00Z'))
await page.addInitScript(platform=>window.Telegram={WebApp:{initData:'LOCAL_TEST',ready(){},expand(){},onEvent(){},isVersionAtLeast(){return false},platform}},width<500?'android':'tdesktop')
await page.route('**/*',r=>{
 const req=r.request(),url=new URL(req.url())
 if(url.hostname!=='127.0.0.1')return r.fulfill({body:''})
 if(req.method()==='POST'){
  const data=mock[url.pathname.slice(8)]
  if(!data){errors.push('missing mock '+url.pathname);return r.abort()}
  return r.fulfill({json:data})
 }
 return r.continue()
})
await page.goto('http://127.0.0.1:8767/modelo')
const w=cond=>page.waitForFunction(cond,null,{timeout:9000})
try{
await w("!$('content').hidden && game && cards")
await page.keyboard.press('Escape')
const click=id=>page.locator(id).first().click()
const errs=[]
const validate=async(cond,msg)=>{if(!await cond)errs.push(msg)}
await validate(page.locator('#modelPair').isVisible(),'falta selector con dos botones')
await validate(page.locator('#variantBox').isHidden(),'desplegable en programados')
await validate(page.locator('#useV2').isEnabled(),'El programado no ofrece V2')
await page.locator('#modelPair').screenshot({path:'tmp/modelos10-'+width+'.png'})
await click('#useV2')
await w("game.perfilV2 && cards")
assert.equal(await page.locator('#variantBox').isVisible(),false)
await click('#useHybrid')
await w("game.key[0]==='h' && cards")
await page.selectOption('#source','0',{force:true})
await w("game.real && cards")
await click('[data-tab=results]')
await w("tab==='results' && cards")
await page.selectOption('#side','3')
assert.equal(await page.locator('#variantBox').isVisible(),false)
assert(await page.locator('#useV2').isEnabled())
const test=await page.evaluate(()=>{
 const old={real:game.real,acta:game.acta,posesion:game.posesion,bandas:game.bandas}
 game.real=(game.medias||game.estimacion).map(row=>row.map(Math.round))
 game.real[0][1]+=1;game.real[1][1]-=1
 game.acta={differences:[[0,1]]}
 game.posesion={previsto:[49.9,50.1],real:[50.1,49.9]}
 game.bandas={previsto:[17,19],real:[20,18],muestra:35}
 numbers()
 const snapshot=()=>Array.from($('numbers').rows,r=>Array.from(r.cells,c=>[c.querySelector('.delta')?.dataset.direction||'-',c.classList.contains('hit'),c.querySelector('.delta')?getComputedStyle(c.querySelector('.delta')).color:null]))
 const disputed=snapshot()
 game.acta=null;numbers()
 const paired=snapshot()
 game.bandas.real=null;numbers()
 const missing=snapshot()
 $('side').value='0';numbers()
 const home=snapshot()
 $('side').value='2';numbers()
 const total=snapshot()
 Object.assign(game,old);$('side').value='3';numbers()
 return {paired,disputed,missing,home,total}
})
for(const j of [1,10,11]){
 await validate(test.paired[j][1][0]==='up'&&test.paired[j][4][0]==='down','flechas en fila '+j)
 await validate(test.paired[j][0][0]==='-'&&test.paired[j][3][0]==='-','flecha en previsto')
}
await validate(test.paired[0].filter(c=>c[1]).length===4&&test.paired[0].every(c=>c[0]==='-'),'aciertos')
await validate(test.disputed[1][1][0]==='-'&&test.missing[11].every(c=>c[0]==='-'),'faltantes')
await validate(test.home[1][2][0]==='up'&&test.total[1][2][1],'individual total')
console.log(width,errs)
assert.deepEqual(errs,[])
assert.equal(test.paired[1][1][2],'rgb(0, 133, 78)')
assert.equal(test.paired[1][4][2],'rgb(207, 35, 55)')
await click('#useV2')
await w("game.perfilV2 && cards")
await click('#accuracy summary')
await page.selectOption('#v2Scope',{index:2})
assert((await page.locator('#v2Rows').innerText()).includes('370 de 1320'))
await click('#accuracy summary')
const gameID=mock.datos.calendario[1].key
const selectGame=key=>page.evaluate(key=>{$('match').value=key;return changeGame()},key)
await selectGame(gameID)
await w("game.historico && game.perfilV2 && cards")
for(const m of ['V2','Hybrid']){
 if(m==='Hybrid'){
 await click('#useHybrid')
 await w("game.key[0]==='j' && cards")
 }
 await page.selectOption('#side','3')
 await click('[data-tab=forecast]')
 await w("tab==='forecast' && cards")
 assert.equal(await page.locator('#numbers .hit').count(),0)
 assert.equal(await page.locator('#numbers tr:first-child > *').count(),3)
 await click('[data-tab=results]')
 await w("tab==='results'&&cards&&document.querySelector('.teamComparison')")
 const info=await page.evaluate(()=>{
  const t=$('numbers'),row=[...t.rows],err=[]
  const values=game.medias||game.estimacion
  for(const [k,r] of row.entries()){
   if(r.cells.length!==5||r.innerText.includes('Prev.'))err.push(['cols',k])
   for(const i of [0,1]){
    let p=k===10?game.posesion.previsto[i]:k===11?game.bandas.previsto[i]:values[i][k]
    let a=k===10?game.posesion.real[i]:k===11?game.bandas.real[i]:game.real[i][k]
    let correct=(k===10?p===a:hitCount(p,a))&&!disputed(i,k)
    for(const j of [0,1]){
     let c=r.cells[i*3+j], n=j===0?p:a
     if(c.classList.contains('hit')!==correct)err.push(['hit',i,j,k])
     if(correct&&getComputedStyle(c).backgroundColor!=='rgb(222, 248, 233)')err.push(['color',i,j,k,getComputedStyle(c).backgroundColor])
     if(parseFloat(c.textContent.replace(',','.'))!==(k===10?n:Math.round(n)))err.push(['val',i,j,k,c.innerText,n])
     if(c.scrollWidth>c.clientWidth+1)err.push(['clip',k,j])
    }
   }
  }
  return {rows:t.rows.length,hits:t.querySelectorAll('.hit').length,err,cols:$('cols').rows[1].innerText,wide:document.documentElement.scrollWidth>innerWidth+1}
 })
 console.log(width,m,info)
 await page.locator('#stats').evaluate(el=>el.scrollIntoView({block:'center',behavior:'instant'}))
 if(m==='V2')await page.locator('#stats').screenshot({path:'tmp/tabla10-'+width+'.png'})
 assert.equal(info.rows,12)
 assert.equal(info.err.length,0)
 assert(!info.wide)
 if(m==='V2'){
 const test=await page.evaluate(()=>{
   const prev=game.real,acta=game.acta,saques=game.bandas
   const backup=[game.local,game.visita]
   game.local="Borussia Mönchengladbach";game.visita="Wolverhampton Wanderers"
   game.real=(game.medias||game.estimacion).map(row=>row.map(Math.round))
   game.acta={differences:[[0,4]]}
   game.bandas={...game.bandas,real:null}
   numbers()
   const r=$('numbers').rows
   const ok=!r[4].cells[0].classList.contains('hit')&&r[4].cells[3].classList.contains('hit')&&
    !r[11].querySelector('.hit')&&r[11].cells[1].textContent==='—'&&
    document.documentElement.scrollWidth<=innerWidth+1
   game.real=prev;game.acta=acta;game.bandas=saques;[game.local,game.visita]=backup;numbers()
   return ok
 })
 assert(test)
 }
 for(const sid of ['2','1','0','3']){
  await page.selectOption('#side',sid)
  assert.equal(await page.locator('#numbers tr:first-child > *').count(),sid==='3'?5:3)
  assert.equal(await page.locator('#numbers .throwIns').count(),1)
 }
 await click('[data-tab=forecast]')
 await w("tab==='forecast' && cards")
 assert.equal(await page.locator('#stats .hit,.delta').count(),0)
}
await click('[data-tab=results]')
await selectGame(mock.datos.calendario[0].key)
await w("game.sinPrevia && $('modelPair').hidden")
assert.equal(await page.locator('#numbers tr').count(),12)
assert.equal(await page.locator('#numbers tr:first-child > *').count(),3)
assert.equal(await page.locator('#stats .hit').count(),0)
const issues=await page.evaluate(()=>({wide:document.documentElement.scrollWidth>innerWidth+1,bad:/NaN|undefined/.test(document.body.innerText)}))
console.log({width,errors,issues})
assert(!issues.wide && !issues.bad && !errors.length)
}catch(e){console.log(await page.evaluate(()=>[document.body.innerText.slice(0,870),document.querySelector('#message').innerText,document.querySelector('#exactList')?.innerHTML.slice(0,200)]));throw e}
await page.close()
}
}finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1})