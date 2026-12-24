// Open only the self-contained copy, with an isolated offline context.
const fs = require('node:fs');
const path = require('node:path');
const {pathToFileURL} = require('node:url');
const {chromium} = require(process.env.TRACE_PLAYWRIGHT || 'playwright');
(async()=>{
 const folder=path.resolve(process.argv[2]);
 const browser=await chromium.launchPersistentContext(path.join(folder,'isolated'),{
    executablePath:process.env.TRACE_EDGE,headless:true,offline:true,
    args:['--disable-background-networking','--disable-component-update','--no-first-run','--disable-sync','--host-resolver-rules=MAP * ~NOTFOUND'],
    viewport:{width:1360,height:940},serviceWorkers:'block'
 });
 try{
  const page=await browser.newPage(),errors=[];
  page.on('pageerror',e=>errors.push(e.message));
  page.setDefaultTimeout(8000);
  await page.goto(pathToFileURL(path.join(folder,'index.html')).href);
  await page.waitForSelector('#board .card');
  await page.screenshot({path:path.join(folder,'home.png')});
  await page.click('#tabs [data-key="BP"]');
  await page.click('#marks [data-go="139"]');
  await page.keyboard.press('ArrowLeft');
  if(await page.inputValue('#pos')!=='138')throw Error('key');
  await page.keyboard.press('ArrowRight');
  await page.screenshot({path:path.join(folder,'choice.png')});
  await page.click('#tabs [data-key="CP"]');
  await page.click('#marks [data-go="132"]');
  await page.click('#anc summary');
  if(!(await page.locator('#board').innerText()).includes('64'))throw Error('jump');
  await page.screenshot({path:path.join(folder,'win.png')});
  const results=[];
  for(const width of [1280,390]){
   await page.setViewportSize({width,height:920});
   await page.reload();
   if(width===390)await page.screenshot({path:path.join(folder,'small.png')});
   await page.evaluate(fs.readFileSync(path.join(__dirname,'check_ui.js'),'utf8'));
   const result=JSON.parse(await page.locator('#check').innerText());
   console.log(JSON.stringify(result));
   if(!result.ok||errors.length||result.width!==width)throw Error('page '+errors.join(' / '));
   results.push(result);
  }
  fs.writeFileSync(path.join(folder,'test.json'),JSON.stringify(results),{flag:'wx'});
 }finally{await browser.close()}
})().catch(e=>{console.error(e.message);process.exitCode=1});
