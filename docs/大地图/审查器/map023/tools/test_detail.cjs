const assert=require('node:assert/strict'),D=require('../detail.js'),T=require('../three.min.js'),m=require('../data/manifest.json');let samples=0;
for(let span=1;span<=8000;span++){const w=D.weights(span);assert(w.every(x=>Number.isFinite(x)&&x>=0&&x<=1));const next=D.weights(span+1);assert(w.every((x,i)=>x>=next[i]-1e-12));samples++;}
for(const w of [320,1280,1920,2560,3840,7680])for(const h of [360,1080,1440,2160])for(const dpr of [1,1.5,2,3,4])for(const q of [true,false]){const r=D.pixelRatio(w,h,dpr,q);assert(r>0&&r<=dpr&&w*h*r*r<=5000000.001);samples++;}
assert.deepEqual(D.weights(7600),[0,0,0,0]);assert.equal(T.REVISION,'149');assert(T.ShaderChunk.map_fragment.includes('vUv'));for(const s of m.sources){const r=s.rect;assert(D.sourceAt(m,(r[0]+r[2])/2,(r[1]+r[3])/2));}
console.log(JSON.stringify({numericChecks:samples,threeRevision:T.REVISION,shaderChunkContract:true}));
