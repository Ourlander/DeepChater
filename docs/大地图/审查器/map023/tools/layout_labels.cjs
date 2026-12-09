const fs=require('fs'),S=require('../strategic.js'),q=JSON.parse(fs.readFileSync(0,'utf8'));
if(q.action==='styles')console.log(JSON.stringify({styles:q.items.map(a=>S.style(a.kind,a.area,q.span,q.w,q.mode)),geo:S.geography,scale:S.scale(q.span,q.w)}));else console.log(JSON.stringify(S.layout(q.items,q.w,q.h)));
