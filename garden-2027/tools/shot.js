// node shot.js : renders ../plans/*.svg to PNG and one A3 PDF with headless Windows Edge, from WSL.
// Needs playwright-core; set PLAYWRIGHT_CORE to its folder if it is not in the default place below.
const {spawn}=require('child_process'),fs=require('fs'),path=require('path');
const {chromium}=require(process.env.PLAYWRIGHT_CORE||process.env.HOME+'/Repositories/daily-log/node_modules/playwright-core');
(async()=>{const P=path.join(__dirname,'../plans');
const e=spawn('/mnt/c/Program Files (x86)/Microsoft/Edge/Application/msedge.exe',['--headless=new','--remote-debugging-port=9341','--user-data-dir=C:\\Windows\\Temp\\garden-edge','about:blank'],{stdio:'ignore'});
let b;for(let i=0;i<40&&!b;i++){await new Promise(r=>setTimeout(r,500));b=await chromium.connectOverCDP('http://127.0.0.1:9341').catch(()=>null)}
if(!b)throw 'no edge';
const pg=await b.contexts()[0].newPage();await pg.setViewportSize({width:1700,height:4600});
const ks=['today','a','b','c','c-pergola'],sv=ks.map(k=>fs.readFileSync(`${P}/plan-${k}.svg`,'utf8').replace(/id="(pv|dk|gv|sl|pl)"/g,`id="${k}$1"`).replace(/url\(#(pv|dk|gv|sl|pl)\)/g,`url(#${k}$1)`));
await pg.setContent('<title>Garden plans 2027</title><style>@page{size:420mm 297mm;margin:0}body{margin:0}svg{display:block;break-after:page}svg:last-child{break-after:auto}</style>'+sv.join(''));
const cdp=await pg.context().newCDPSession(pg);
const r=await cdp.send('Page.printToPDF',{preferCSSPageSize:true,printBackground:true});fs.writeFileSync(P+'/garden-plans-A3.pdf',Buffer.from(r.data,'base64'));
const s=await pg.$$('svg');for(let i=0;i<ks.length;i++)await s[i].screenshot({path:`${P}/plan-${ks[i]}.png`});
const v=await b.newBrowserCDPSession();await v.send('Browser.close').catch(()=>{});process.exit(0)})().catch(e=>{console.error(e);process.exit(1)});
