// Les dessins de la barre pour le jeu (assets/loading/) : node barre/sprites.js <dossier>. bateau.png : 7 images de voile, de gonflée à relâchée ; ile.png : éteinte, puis château allumé.
const {chromium}=require('playwright');(async()=>{const D=process.argv[2],b=await chromium.launch(),p=await b.newPage({viewport:{width:1400,height:500},deviceScaleFactor:2});
await p.goto('file:///root/w/barre/barre.html');await p.evaluate(()=>{document.body.style.background='none';document.getElementById('i').remove()});
const shot=async(f,w,h,draw)=>{await p.evaluate(draw);await p.screenshot({path:`${D}/${f}`,omitBackground:true,clip:{x:0,y:0,width:w,height:h}})};
await shot('bateau.png',7*170,120,()=>{g.setTransform(DPR,0,0,DPR,0,0);g.clearRect(0,0,1920,1080);for(let k=0;k<7;k++)bateau(170*k+80,95,0,Math.asin(Math.max(-1,Math.min(1,(k-3)/3)))/2.2)});
await shot('ile.png',2*290,180,()=>{g.clearRect(0,0,1920,1080);ile(145,155,false);ile(290+145,155,true)});await b.close()})()
