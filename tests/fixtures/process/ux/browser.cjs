const { createRequire } = require('node:module');
const { createServer } = require('node:http');
const { readFile } = require('node:fs/promises');
const path = require('node:path');
const assert = require('node:assert/strict');
const playwright = createRequire(process.env.XT_PLAYWRIGHT_MODULE)('playwright');
const root = __dirname;
const server = createServer(async (req, res) => {
  const name = req.url === '/' ? 'index.html' : req.url === '/state.js' ? 'state.js' : '';
  if (!name) { res.writeHead(404).end(); return; }
  res.setHeader('Content-Type', name.endsWith('.js') ? 'text/javascript' : 'text/html');
  res.end(await readFile(path.join(root, name)));
});
(async () => {
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  const browser = await playwright.chromium.launch({headless: true});
  try {
    const results = [];
    for (const viewport of [{width: 375, height: 812}, {width: 1440, height: 900}]) {
      const context = await browser.newContext({viewport});
      const page = await context.newPage();
      await page.goto(`http://127.0.0.1:${server.address().port}/`);
      await page.keyboard.press('Tab');
      assert.equal(await page.evaluate(() => document.activeElement.id), 'message');
      await page.keyboard.press('Tab');
      assert.equal(await page.evaluate(() => document.activeElement.tagName), 'BUTTON');
      await page.keyboard.press('Enter');
      assert.equal(await page.locator('#message').getAttribute('aria-invalid'), 'true');
      assert.equal(await page.evaluate(() => document.activeElement.id), 'message');
      assert.match(await page.getByRole('alert').innerText(), /Nhập nội dung/);
      assert.equal(await page.getByRole('textbox', {name:'Nội dung'}).count(), 1);
      await page.locator('#message').fill('Xin hỗ trợ');
      await context.setOffline(true);
      await page.getByRole('button', {name:'Gửi yêu cầu'}).click();
      assert.match(await page.getByRole('alert').innerText(), /Mất mạng/);
      assert.equal(await page.locator('#message').inputValue(), 'Xin hỗ trợ');
      await context.setOffline(false);
      const times=[];
      for (let i=0; i<30; i++) {
        const elapsed=await page.evaluate(() => {
          const start=performance.now();
          document.querySelector('form').requestSubmit();
          return performance.now()-start;
        });
        times.push(elapsed);
      }
      assert.equal(await page.getByRole('status').innerText(), 'Đã gửi yêu cầu');
      const stale=await page.evaluate(async () => {
        const x=await import('/state.js');
        return x.submit(x.input(x.initial(),'a'),{online:true,version:1,currentVersion:2});
      });
      assert.equal(stale.status,'stale');
      times.sort((a,b)=>a-b);
      results.push({viewport, samples:times.length, p95_ms:times[Math.ceil(times.length*0.95)-1]});
      await context.close();
    }
    console.log(JSON.stringify({browser:browser.version(), results, screen_reader:'chưa chạy', real_users:'chưa chạy'}));
  } finally { await browser.close(); server.close(); }
})().catch(err => { console.error(err); server.close(); process.exitCode=1; });
