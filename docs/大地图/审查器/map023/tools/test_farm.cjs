const assert=require('node:assert/strict'),N=require('../landscape.js'),meta=require('../landscape/farm_art.json'),fs=require('fs'),crypto=require('crypto');
assert.equal(meta.parcelsPerRepeat,Object.values(meta.classes).reduce((a,b)=>a+b,0));assert.equal(meta.historicalLandUse,false);assert.equal(meta.repeatMapKm,14);
let cases=0;for(let i=0;i<=100;i++){let prev=0;for(let j=0;j<=100;j++){const p=N.farmPriority(i/100,j/100);assert(p>=0&&p<=1);assert(p>=prev-1e-12);prev=p;assert.equal(p,N.farmPriority(i/100,j/100));cases++;}}
assert.equal(N.farmPriority(1,0),0);assert.equal(N.farmPriority(0,1),1);assert.equal(N.farmPriority(0,0),0);
const result={priorityGrid:cases,parcelTypes:meta.classes};console.log(result);fs.writeFileSync('farm_test_results.json',JSON.stringify(result,null,2));
