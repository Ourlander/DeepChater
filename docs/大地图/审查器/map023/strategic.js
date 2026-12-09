/* MAP-022 screen-space cartography; no changes to geographic anchors. */
(function(root,factory){const api=factory();if(typeof module==='object'&&module.exports)module.exports=api;else root.StrategicMap=api})(globalThis,function(){
'use strict';const Art=typeof module==='object'&&module.exports?require('./art_profile.js'):globalThis.MapArt;const clamp=(x,a,b)=>Math.max(a,Math.min(b,x));
function style(kind,area,span,w,mode){const pixels=area*(w/span)**2;switch(kind){
 case 'nation':if(!['political','administration'].includes(mode)||pixels<1000)return null;return {size:Math.round(clamp(13+3.5*Math.log2(Math.max(1,pixels/1800)),13,30)),rank:span>900?900+Math.log2(pixels):500+Math.log2(pixels),weight:700,spacing:.8,serif:true};
 case 'district':if(mode!=='administration'||span>165||pixels<4000)return null;return {size:14,rank:550+Math.log2(pixels),weight:700,spacing:.6,serif:true};
 case 'review':return mode==='reviewed'?{size:13,rank:1000,weight:700,spacing:0}:null;
 case 'capital':case 'city':case 'port':case 'town':case 'castle':case 'village':{if(mode==='reviewed')return null;const limit=Art.profile.typography.limits[kind];if(span>limit)return null;const rank={capital:800,city:650,port:600,town:200,castle:180,village:100}[kind];return {size:kind==='capital'?13:kind==='city'||kind==='port'?12:11,rank,weight:kind==='capital'?700:500,spacing:0,marker:true};}
 case 'water':case 'range':if(span<650||mode==='reviewed'||(kind==='range'&&mode!=='terrain'))return null;return {size:span>3000?15:13,rank:kind==='water'?400:350,weight:500,spacing:1.6,serif:true};
 default:return null;
}}
function intersects(a,b,p=4){return a[0]<b[2]+p&&a[2]>b[0]-p&&a[1]<b[3]+p&&a[3]>b[1]-p;}
function layout(items,w,h){const used=[[Math.max(0,w-210),Math.max(0,h-78),w,h]],result=[];if(!(w>0&&h>0))return result;for(const a of items.slice().sort((a,b)=>b.rank-a.rank||String(a.id).localeCompare(String(b.id)))){if(![a.x,a.y,a.width,a.height,a.rank].every(Number.isFinite)||a.width<=0||a.height<=0||a.x<8||a.x>w-8||a.y<8||a.y>h-8)continue;const r=a.width/2,t=a.height/2;const shifts=a.marker?[[0,-t-10],[0,t+10],[r+11,0],[-r-11,0]]:[[0,0]];for(const [dx,dy] of shifts){const x=a.x+dx,y=a.y+dy,b=[x-r,y-t,x+r,y+t],dot=[a.x-5,a.y-5,a.x+5,a.y+5];if(b[0]<8||b[2]>w-8||b[1]<8||b[3]>h-8||used.some(q=>intersects(q,b)||a.marker&&intersects(q,dot,2)))continue;used.push(b);if(a.marker)used.push(dot);result.push({id:a.id,x,y,anchorX:a.x,anchorY:a.y,box:b,marker:!!a.marker});break;}}return result;}
function scale(span,w){if(!Number.isFinite(span)||!Number.isFinite(w)||span<=0||w<=0)return null;const target=span*130/w,base=10**Math.floor(Math.log10(target)),value=[1,2,5].map(v=>v*base).filter(v=>v<=target).pop()||base/2;return {value,pixels:value*w/span};}
function tint(mode,span){return Art.tint(mode,span);}
const geography=[['大西洋',-15,47,'water'],['地中海',17,35,'water'],['北海',4,56,'water'],['波罗的海',19,57,'water'],['黑海',34,43,'water'],['挪威海',1,66,'water'],['阿尔卑斯山',10,46.7,'range'],['喀尔巴阡山',24,48,'range'],['比利牛斯山',0.5,42.7,'range'],['亚平宁山脉',13,42,'range']];
return {style,layout,scale,tint,geography,intersects};});
