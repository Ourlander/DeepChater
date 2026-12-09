/* MAP-005: global UV, independent coastline, filtered periodic artistic detail. */
(function(root,factory){const api=factory();if(typeof module==='object'&&module.exports)module.exports=api;else root.MapDetail=api})(globalThis,function(){
'use strict';const Art=typeof module==='object'&&module.exports?require('./art_profile.js'):globalThis.MapArt;
function smooth(a,b,x){const t=Math.max(0,Math.min(1,(x-a)/(b-a)));return t*t*(3-2*t);}
function weights(span){return Art.profile.detailFades.map(([a,b])=>1-smooth(a,b,span));}
function pixelRatio(w,h,dpr,quality,maxPixels=5000000){if(!(w>0&&h>0&&dpr>0))return 1;return Math.min(quality?Math.min(dpr,2.5):Math.min(dpr,1.5),Math.sqrt(maxPixels/(w*h)));}
function sourceAt(m,u,v){const hits=m.sources.filter(s=>u>=s.rect[0]&&v>=s.rect[1]&&u<=s.rect[2]&&v<=s.rect[3]);return hits[hits.length-1]||m.sources[0];}
const shaderHeader=`
uniform sampler2D dcLand; uniform sampler2D dcMask; uniform sampler2D dcDetail;
uniform vec2 dcSize; uniform vec4 dcWeight; uniform float dcEnabled;
uniform vec3 dcSea; varying vec3 dcGeo;
uniform sampler2D dcSlopeGlobal; uniform sampler2D dcSlopeLocal;
uniform float dcSlopeReady; uniform float dcLocalReady; uniform vec4 dcLocalBounds;
uniform vec3 dcTemperateColor; uniform vec3 dcMediterraneanColor; uniform vec3 dcStoneColor; uniform vec3 dcSunDir; uniform vec3 dcSnowColor; uniform vec4 dcMacroProfile; uniform float dcVerticalScale; uniform float dcArtReady; uniform float dcStrategicFar;
`;
const shaderBody=`
#ifdef USE_MAP
 vec2 worldKm=vec2(vUv.x,1.0-vUv.y)*dcSize;
 float land=texture2D(dcMask,vUv).r;
 vec3 groundColor=texture2D(dcLand,vUv).rgb;
 // Global projected UV: no reset at tile edges. Mipmaps filter subpixel frequencies.
 vec2 coarse=texture2D(dcDetail,worldKm/32.0).rg-vec2(0.5);
 vec2 medium=texture2D(dcDetail,mat2(0.8,-0.6,0.6,0.8)*worldKm/6.0).rg-vec2(0.5);
 vec2 fine=texture2D(dcDetail,mat2(0.6,0.8,-0.8,0.6)*worldKm/1.2).rg-vec2(0.5);
 float variation=0.70*coarse.x*dcWeight.y+0.52*medium.x*dcWeight.z+0.36*fine.x*dcWeight.w;
 float tint=0.20*coarse.y*dcWeight.y+0.15*medium.y*dcWeight.z;
 groundColor*=clamp(vec3(1.0+variation+tint,1.0+variation,1.0+variation-tint),0.64,1.38);
 // Actual triangle slope shading, not an invented elevation texture.
 vec3 nrm=normalize(cross(dFdx(dcGeo),dFdy(dcGeo)));
 nrm*=nrm.y<0.0?-1.0:1.0;
 // Smooth shared DEM normal; local higher-resolution source fades into continental field.
 vec3 demN=normalize(texture2D(dcSlopeGlobal,vUv).rgb*2.0-1.0);
 vec2 luv=(worldKm-dcLocalBounds.xy)/dcLocalBounds.zw;
 float border=min(min(luv.x,luv.y),min(1.0-luv.x,1.0-luv.y));
 float localMix=dcLocalReady*smoothstep(0.0,0.025,border);
 vec3 localN=normalize(texture2D(dcSlopeLocal,vec2(clamp(luv.x,0.0,1.0),1.0-clamp(luv.y,0.0,1.0))).rgb*2.0-1.0);
 demN=normalize(mix(demN,localN,localMix));
 float reliefMix=dcSlopeReady*dcEnabled*max(dcWeight.z,dcArtReady*.85);
 vec3 dcNormal=normalize(mix(nrm,demN,.93*reliefMix));
 float oldHill=clamp(0.66+0.43*dot(nrm,normalize(dcSunDir)),0.57,1.10);
 float hill=clamp(.68+.49*dot(dcNormal,normalize(dcSunDir)),.39,1.16);
 float elev=max(0.0,dcGeo.y*1000.0/dcVerticalScale);
 float slope=length(dcNormal.xz)/(max(.03,dcNormal.y)*dcVerticalScale);
 float rock=smoothstep(.13,.48,slope)*smoothstep(250.0,900.0,elev);
 rock=max(rock,.68*smoothstep(1700.0,2800.0,elev));
 vec3 stone=mix(vec3(.31,.29,.25),mix(vec3(.37,.35,.31),dcStoneColor,.30),dcArtReady)*clamp(1.0+.85*medium.x+.58*fine.y,.60,1.40);
 groundColor=mix(groundColor,stone,rock*.84*reliefMix);
 groundColor*=mix(1.0,mix(oldHill,hill,reliefMix),max(dcWeight.z,dcArtReady*.85));
 // Static high-altitude tint; artistic, not observed snow cover.
 float alpine=smoothstep(1900.0,3500.0,elev)*(1.0-.55*smoothstep(.18,.55,slope));
 groundColor=mix(groundColor,dcSnowColor*clamp(hill,.55,1.0),alpine*.78*dcStrategicFar*dcArtReady);
 // MAP-023: blend legacy relief art only at continental scale; then recover directional contrast.
 float dcAtlasFar=dcStrategicFar*dcEnabled*dcArtReady;
 float dcAtlasRelief=mix(1.0,clamp(1.0+dcMacroProfile.x*(dot(dcNormal,normalize(dcSunDir))-.77),dcMacroProfile.y,dcMacroProfile.z),dcAtlasFar*dcSlopeReady);
 groundColor=mix(groundColor,diffuseColor.rgb,dcMacroProfile.w*dcAtlasFar*land);
 groundColor=mix(groundColor,mix(dcTemperateColor,dcMediterraneanColor,smoothstep(.38,.77,worldKm.y/dcSize.y))*clamp(hill,.55,1.15),.14*dcAtlasFar*(1.0-rock)*land);
 groundColor*=dcAtlasRelief;
 vec3 nearColor=mix(dcSea,groundColor,smoothstep(0.18,0.82,land));
 diffuseColor.rgb=mix(diffuseColor.rgb,nearColor,max(dcWeight.x,dcArtReady)*dcEnabled);
#endif
`;
async function create(T,renderer,m,base){
 const load=new T.TextureLoader(), cap=renderer.capabilities, aniso=Math.min(16,cap.getMaxAnisotropy());
 const [legacyLand,detail,maskImage]=await Promise.all([load.loadAsync('data/land_color.png'),load.loadAsync('data/detail.png'),load.loadAsync('data/land_mask.png')]);
 function filter(t){t.anisotropy=aniso;t.minFilter=T.LinearMipmapLinearFilter;t.magFilter=T.LinearFilter;t.generateMipmaps=true;}
 if(!cap.isWebGL2)throw Error('清晰度升级需要 WebGL2');
 // A one-channel mask (not RGBA); downsample only when GPU max texture dimension requires it.
 const src=maskImage.image, scale=Math.min(1,cap.maxTextureSize/src.width,cap.maxTextureSize/src.height),w=Math.floor(src.width*scale),h=Math.floor(src.height*scale);
 const canvas=document.createElement('canvas');canvas.width=w;canvas.height=h;const ctx=canvas.getContext('2d',{willReadFrequently:true});ctx.drawImage(src,0,0,w,h);const rgb=ctx.getImageData(0,0,w,h).data,red=new Uint8Array(w*h);
 for(let z=0;z<h;z++)for(let x=0;x<w;x++)red[(h-1-z)*w+x]=rgb[(z*w+x)*4];
 maskImage.dispose();canvas.width=canvas.height=1;
 const mask=new T.DataTexture(red,w,h,T.RedFormat,T.UnsignedByteType);mask.unpackAlignment=1;mask.needsUpdate=true;
 let land=legacyLand,artReady=0;
 try{if(cap.maxTextureSize>=4096){land=await load.loadAsync('surface/albedo.jpg');artReady=1;legacyLand.dispose();}}catch(e){console.warn('Surface art unavailable; legacy ground retained',e);}
 land.encoding=T.sRGBEncoding;detail.encoding=T.LinearEncoding;detail.wrapS=detail.wrapT=T.RepeatWrapping;
 [base,land,detail,mask].forEach(filter);
 const neutral=new T.DataTexture(new Uint8Array([128,255,128,255]),1,1,T.RGBAFormat);neutral.needsUpdate=true;
 const light=Art.profile.lighting;const uniforms={dcTemperateColor:{value:new T.Vector3(...Art.linear(Art.profile.palette.temperate))},dcMediterraneanColor:{value:new T.Vector3(...Art.linear(Art.profile.palette.mediterranean))},dcStoneColor:{value:new T.Vector3(...Art.linear(Art.profile.palette.rock))},dcSunDir:{value:new T.Vector3(...light.direction)},dcSnowColor:{value:new T.Vector3(...Art.linear(Art.profile.palette.snow))},dcMacroProfile:{value:new T.Vector4(light.macroGain,light.macroMin,light.macroMax,light.legacyMix)},dcStrategicFar:{value:0},dcArtReady:{value:artReady},dcSlopeGlobal:{value:neutral},dcSlopeLocal:{value:neutral},dcSlopeReady:{value:0},dcLocalReady:{value:0},dcLocalBounds:{value:new T.Vector4(0,0,1,1)},dcVerticalScale:{value:m.verticalScale},dcLand:{value:land},dcMask:{value:mask},dcDetail:{value:detail},dcSize:{value:new T.Vector2(m.widthKm,m.depthKm)},dcWeight:{value:new T.Vector4()},dcEnabled:{value:1},dcSea:{value:new T.Color(artReady?0x426f82:0x355968)}};
 const mat=new T.MeshBasicMaterial({map:base,side:T.DoubleSide});
 mat.onBeforeCompile=s=>{Object.assign(s.uniforms,uniforms);if(!s.fragmentShader.includes('#include <map_fragment>'))throw Error('Three.js shader API mismatch');s.vertexShader='varying vec3 dcGeo;\n'+s.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\n dcGeo=position;');s.fragmentShader=shaderHeader+s.fragmentShader.replace('#include <map_fragment>','#include <map_fragment>\n'+shaderBody);};mat.customProgramCacheKey=()=> 'dc-map023-atlas-v1';
 let localId=null,token=0,globalSlope=null,localSlope=null;
 function slopeFilter(t){t.encoding=T.LinearEncoding;filter(t);return t;}
 try{if(cap.maxTextureSize>=4096&&cap.maxTextures>=15){globalSlope=slopeFilter(await load.loadAsync('relief/europe.png'));uniforms.dcSlopeGlobal.value=globalSlope;uniforms.dcSlopeReady.value=1;}}catch(e){console.warn('Slope data unavailable, old material retained',e);}
 async function setNear(p,redraw){const id=globalSlope&&p?p.id:null;if(id===localId)return;localId=id;const ticket=++token;uniforms.dcLocalReady.value=0;uniforms.dcSlopeLocal.value=neutral;if(localSlope){localSlope.dispose();localSlope=null;}if(!id)return;let tex;try{tex=slopeFilter(await load.loadAsync('relief/'+id+'.png'));if(ticket!==token){tex.dispose();return;}localSlope=tex;uniforms.dcSlopeLocal.value=tex;uniforms.dcLocalBounds.value.set(p.x*m.widthKm/m.tilesX,p.z*m.depthKm/m.tilesZ,m.widthKm/m.tilesX,m.depthKm/m.tilesZ);uniforms.dcLocalReady.value=1;redraw?.();}catch(e){if(ticket===token)console.warn('Local slope unavailable; using global',e);}}
 return {mat,maskSize:[w,h],setNear,reliefStatus:()=>globalSlope?(localSlope?'local':'global'):'legacy',set(span,on){const a=Art.weights(span);uniforms.dcWeight.value.set(...weights(span).map(v=>v*a.detail));uniforms.dcStrategicFar.value=a.macro;uniforms.dcEnabled.value=on?1:0;}};
}
return {weights,pixelRatio,sourceAt,create,shaderHeader,shaderBody};});
