const {chromium,webkit}=require('playwright');
const fs=require('fs');
const paths=JSON.parse(fs.readFileSync('profile-manifest.json','utf8'));
const base=process.env.QA_BASE || 'http://127.0.0.1:8000/';
(async()=>{
 if(paths.length<308 || new Set(paths).size!==paths.length) throw Error('Expected 308 unique profiles');
 for(const [engine,width,height] of [[chromium,1440,900],[process.env.LOCAL_CHROMIUM?chromium:webkit,390,844]]){
   const b=await engine.launch(process.env.LOCAL_CHROMIUM?{executablePath:process.env.LOCAL_CHROMIUM,args:['--no-sandbox']}:{});
   try{
   const ctx=await b.newContext({viewport:{width,height}});
   const pages=await Promise.all(Array.from({length:6},()=>ctx.newPage()));
   const failures=[];
   await Promise.all(pages.map(async(p,i)=>{
    for(let j=i;j<paths.length;j+=pages.length){
     const f=paths[j];let errs=[];
     const fn=e=>errs.push(e.message);p.on('pageerror',fn);
     try{
       const resp=await p.goto(base+f,{waitUntil:'domcontentloaded'});
       if(!resp?.ok()) throw Error('HTTP '+resp?.status());
       await p.evaluate(()=>document.fonts.ready);
       const result=await p.evaluate(()=>({overflow:document.documentElement.scrollWidth>innerWidth+1,clipped:[...document.querySelectorAll('h1,h2,h3,.fact,.tag,.cta,.price strong,.detail-fact')].filter(e=>e.scrollWidth>e.clientWidth+2&&e.clientWidth>0).map(e=>e.textContent.slice(0,100)),robots:document.querySelector('meta[name=robots]')?.content,h1:document.querySelectorAll('h1').length,cta:!!document.querySelector('#kapcsolat a[href^="https://"]'),desc:!!document.querySelector('meta[name=description]')?.content,broken:[...document.querySelectorAll('a[href^="helyszin-"]')].map(e=>e.getAttribute('href'))}));
       if(await p.locator('[data-bms-inquiry]').count()!==3)throw Error('Missing inquiry entry points');
       if(j<24){
         await p.locator(width<600?'.mobile-cta [data-bms-inquiry]':'.price [data-bms-inquiry]').click();
         if(!await p.locator('.bms-inquiry-dialog').isVisible())throw Error('Inquiry did not open');
         await p.locator('#bms-activity').fill('Jóga');await p.locator('#bms-people').fill('12');await p.locator('#bms-time').fill('Minden kedden 18:00');await p.locator('#bms-needs').fill('matrac, csend');
         let body=await p.locator('#bms-message').inputValue();
         if(!['BeMySpace','Jóga','12 fő','Minden kedden 18:00','matrac, csend','Utóirat','info@napalatti.hu'].every(x=>body.includes(x)))throw Error('Missing inquiry variables');
         let links=await p.locator('#bms-send a').evaluateAll(a=>a.map(x=>x.href));
         if(!links.some(x=>x.startsWith('mailto:')||x.startsWith('tel:')))throw Error('No venue channel');
         for(const u of links.filter(x=>x.startsWith('mailto:')||x.startsWith('https://wa.me/'))){if(!decodeURIComponent(u).includes('Minden kedden 18:00')||!decodeURIComponent(u).includes('Utóirat'))throw Error('Broken draft link')}
         if(await p.evaluate(()=>document.documentElement.scrollWidth>innerWidth+1))throw Error('Inquiry overflows viewport');
         await p.locator('.bms-close button').click();
       }
       if(result.overflow||result.clipped.length||result.robots!=='noindex,nofollow,noarchive'||result.h1!==1||!result.cta||!result.desc||result.broken.some(x=>!paths.includes(x))||errs.length) throw Error(JSON.stringify({result,errs}));
     }catch(e){failures.push(f+' '+width+' '+e.message)}finally{p.off('pageerror',fn)}
    }
   }));
   if(failures.length)throw Error(failures.join('\n'));
   console.log('PASS '+paths.length+' pages at '+width+' px, links, metadata and overflow');
   }finally{await b.close()}
 }
})().catch(e=>{console.error(e);process.exit(1)});
