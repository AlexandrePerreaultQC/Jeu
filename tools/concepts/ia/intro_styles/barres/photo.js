const {chromium}=require('playwright'),fs=require('fs');(async()=>{const [,,mode]=process.argv;const b=await chromium.launch();const p=await b.newPage({viewport:{width:1920,height:1080},deviceScaleFactor:mode=='film'?2/3:mode=='essai'?1:4/3});
await p.goto('file:///root/w/barre/barres.html');await p.evaluate(async()=>{await Promise.all([document.fonts.load('600 20px B'),document.fonts.load('800 20px B')]);await document.getElementById('i').decode()});
if(mode=='film'){fs.mkdirSync('/root/w/barre/f',{recursive:true});for(let n=0;n<4;n++)for(let i=0;i<72;i++){await p.evaluate(([n,i])=>page(n,ease(4,62,i),i/18),[n,i]);await p.screenshot({path:`/root/w/barre/f/${String(n*72+i).padStart(4,'0')}.jpg`,type:'jpeg',quality:95})}}
else for(let n=0;n<4;n++){await p.evaluate(n=>page(n,.64,1.3),n);await p.screenshot({path:`/root/w/barre/${n+1}.png`})}
await b.close()})()
