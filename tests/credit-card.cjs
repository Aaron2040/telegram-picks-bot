const {chromium}=require("playwright");
const assert=require("node:assert/strict");

(async()=>{
  const browser=await chromium.launch({channel:"chrome"});
  try{
    const page=await browser.newPage({viewport:{width:390,height:800},deviceScaleFactor:1.5,reducedMotion:"no-preference"});
    await page.route("http://preview.test/**",route=>{
      const name=new URL(route.request().url()).pathname;
      return route.fulfill({path:"webapp/wallet"+(name==="/"?"/index.html":name)});
    });
    await page.goto("http://preview.test/?pick=live1");
    await page.waitForSelector(".creditClover");
    const frame=ms=>page.evaluate(ms=>{
      const card=document.querySelector(".wallet");
      const animations=card.getAnimations({subtree:true});
      animations.forEach(a=>{a.pause();a.currentTime=ms});
      const bounds=selector=>card.querySelector(selector).getBoundingClientRect().toJSON();
      return {animations:animations.map(a=>a.animationName).sort(),amount:bounds("#balance"),
        clover:bounds(".creditClover"),shine:getComputedStyle(card,"::before").transform};
    },ms);
    const first=await frame(0);
    assert.deepEqual(first.animations,["cloverSway","creditGlints","goldReflection"]);
    for(const width of [320,390,480]){
      await page.setViewportSize({width,height:800});
      for(const lang of ["es","en","ar"]){
        await page.evaluate(lang=>{setLanguage(lang);render()},lang);
        const start=await frame(0),end=await frame(2500);
        assert.deepEqual(start.amount,end.amount);
        assert(end.clover.x>start.clover.x+5);
        assert.notEqual(start.shine,end.shine);
        assert(start.clover.right<start.amount.left||end.clover.left>start.amount.right);
      }
    }
    await page.setViewportSize({width:390,height:800});
    await page.evaluate(()=>{setLanguage("es");render()});
    if(process.argv.includes("--preview")){
      const sharp=require("sharp");
      const frames=[];
      const box=await page.locator(".wallet").boundingBox();
      const clip={x:0,y:Math.floor(box.y)-12,width:390,height:Math.ceil(box.height)+25};
      let info;
      for(let ms=0;ms<5000;ms+=50){
        await frame(ms);
        const snap=await page.screenshot({clip});
        const raw=await sharp(snap).removeAlpha().raw().toBuffer({resolveWithObject:true});
        info=raw.info;
        frames.push(raw.data);
      }
      const {width,height,channels}=info;
      const output="tmp/credit-card.gif";
      await sharp(Buffer.concat(frames),{raw:{width,height:height*frames.length,channels,pageHeight:height}})
        .gif({loop:0,delay:frames.map(()=>50),dither:0.4,effort:4}).toFile(output);
      const meta=await sharp(output,{animated:true}).metadata();
      assert.equal(meta.delay.reduce((a,b)=>a+b,0),5000);
      for(const index of [0,32,50]){
        await sharp(output,{page:index}).png().toFile("tmp/credit-frame-"+index+".png");
      }
    }
    await page.emulateMedia({reducedMotion:"reduce"});
    assert.deepEqual((await frame(0)).animations,[]);
    console.log("OK: steady balance, clover motion, reflection, RTL and reduced motion");
  }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
