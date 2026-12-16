const http=require('http'),fs=require('fs'),path=require('path');
const {chromium}=require('playwright');
const root=process.argv[2], mode=process.argv[3], out=process.argv[4];
const types={'.html':'text/html','.js':'text/javascript','.json':'application/json'};
const srv=http.createServer((q,r)=>{const f=path.join(root,decodeURIComponent(q.url.split('?')[0]));fs.readFile(f,(e,d)=>{if(e){r.writeHead(404);return r.end();}r.writeHead(200,{'Content-Type':types[path.extname(f)]||'application/octet-stream'});r.end(d);});}).listen(0, async()=>{
  const port=srv.address().port;
  const b=await chromium.launch({args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist']});
  const p=await b.newPage({viewport:{width:720,height:1280},deviceScaleFactor:1});
  p.on('console',m=>console.log('PAGE',m.text())); p.on('pageerror',e=>console.log('ERR',e.message));
  await p.goto(`http://localhost:${port}/scene.html`); await p.waitForFunction('window.ready===true',null,{timeout:60000});
  const total=await p.evaluate('window.TOTAL'); fs.mkdirSync(out,{recursive:true});
  const fps=30;
  if(mode==='stills'){ const times=process.argv[5].split(',').map(Number); let t=0;
    for(const T of times){ while(t<T){ t=Math.min(T,t+(process.env.STEP?+process.env.STEP:1/fps)); await p.evaluate(x=>window.renderAt(x),t);} await p.screenshot({path:`${out}/s_${T.toFixed(1)}.jpg`,quality:80}); }
  } else { const n=Math.ceil(total*fps); const t0=Date.now();
    for(let i=0;i<n;i++){ await p.evaluate(x=>window.renderAt(x),i/fps); await p.screenshot({path:`${out}/f_${String(i).padStart(5,'0')}.jpg`,quality:92}); if(i%150==0) console.log(i,'/',n,((Date.now()-t0)/1000).toFixed(0)+'s'); }
  }
  await b.close(); srv.close();
});
