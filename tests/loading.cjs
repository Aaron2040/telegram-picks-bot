const { chromium } = require("playwright");
const assert = require("node:assert/strict");

(async () => {
  const browser = await chromium.launch({channel: "chrome"});
  try {
    const page = await browser.newPage({viewport: {width: 375, height: 740}});
    page.setDefaultTimeout(6000);
    const errors = [];
    page.on("pageerror", error => errors.push(error.message));
    let release;
    const waiting = new Promise(resolve => { release = resolve });
    await page.route("https://telegram.org/**", r => r.fulfill({
      contentType: "text/javascript",
      body: 'window.Telegram={WebApp:{initData:"test",ready(){},expand(){}}}'
    }));
    await page.route("https://demo.test/**", async r => {
      const path = new URL(r.request().url()).pathname;
      if (path === "/session") {
        await waiting;
        return r.fulfill({json: {membership: "member", tester: true, scope: "demo", region: "es", language: "es"}});
      }
      if (path === "/panel/status") return r.fulfill({json: {membership: "member"}});
      return r.fulfill({path: "webapp/wallet" + (path === "/" ? "/index.html" : path)});
    });
    await page.goto("https://demo.test/?pick=live1");
    assert.equal(await page.isVisible("main"), false);
    const ball = page.locator(".loadingBall svg");
    await ball.waitFor({state: "visible"});
    assert.equal(await ball.evaluate(el => getComputedStyle(el).animationName), "ballBounce");
    const frame = async (ms, name) => {
      await page.evaluate(time => {
        for (const animation of document.getAnimations()) {
          animation.pause();
          animation.currentTime = time;
        }
      }, ms);
      await page.screenshot({path: "tmp/loading-" + name + ".png"});
      const box = await ball.boundingBox();
      assert(Math.abs(box.x + box.width / 2 - 187.5) < 2);
      assert(Math.abs(box.y + box.height / 2 - 370) < 25);
      return box;
    };
    const peak = await frame(623.5, "peak");
    const rest = await frame(1131, "rest");
    assert(peak.y < rest.y && peak.width > rest.width * 1.15);
    await page.emulateMedia({reducedMotion: "reduce"});
    assert.equal(await ball.evaluate(el => getComputedStyle(el).animationName), "none");
    release();
    await page.waitForSelector("main:visible");
    assert.equal(await page.isVisible("#sessionStatus"), false);
    assert.deepEqual(errors, []);
    console.log("OK: loading, bounce, reduced motion, panel");
  } finally {
    await browser.close();
  }
})().catch(error => {console.error(error); process.exitCode = 1});
