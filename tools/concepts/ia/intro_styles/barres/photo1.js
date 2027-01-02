const {chromium}=require('playwright'),fs=require('fs');(async()=>{const [,,mode]=process.argv;const b=await chromium.launch();const p=await b.newPage({viewport:{width:1920,height:1080},deviceScaleFactor:mode=='film'?1:mode=='essai'?1:4/3});
await p.goto('file:///root/w/barre/barre.html');await p.evaluate(async()=>{await Promise.all([document.fonts.load('600 20px B'),document.fonts.load('800 20px B')]);await document.getElementById('i').decode()});
if(mode=='film'){fs.mkdirSync('/root/w/barre/g',{recursive:true});for(let n=2;n<3;n++)for(let i=0;i<144;i++){await p.evaluate(([n,i])=>page(n,ease(6,126,i),i/24),[n,i]);await p.screenshot({path:`/root/w/barre/g/${String(i).padStart(4,'0')}.jpg`,type:'jpeg',quality:95})}}
else for(const q of [0,.62,1]){await p.evaluate(q=>page(2,q,1.3),q);await p.screenshot({path:`/root/w/barre/t${Math.round(q*100)}.png`})}
await b.close()})()
