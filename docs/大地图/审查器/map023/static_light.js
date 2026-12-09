/* MAP-017 static directional visibility; no simulation or geography changes. */
(function(root,factory){const api=factory();if(typeof module==='object'&&module.exports)module.exports=api;else root.StaticMapLight=api;})(globalThis,function(){
'use strict';
const Art=typeof module==='object'&&module.exports?require('./art_profile.js'):globalThis.MapArt;const SUN=Art.profile.lighting.direction;
function plan(span,aspect,maxSize=2048){const size=Math.min(2048,maxSize),width=span*2*Math.max(1,aspect),distance=span*2+100,far=distance*2,texel=width/size;return {size,width,distance,far,bias:(texel*.85+.008)/(far-.1),strength:Art.profile.lighting.shadowStrength*(1-Math.max(0,Math.min(1,(span-Art.profile.lighting.shadowFade[0])/(Art.profile.lighting.shadowFade[1]-Art.profile.lighting.shadowFade[0]))))};}
const header=`uniform sampler2D dcShadowDepth; uniform mat4 dcShadowMatrix; uniform vec3 dcShadowParams; varying vec3 dcShadowWorld;
float dcSunVisibility(){
 if(dcShadowParams.z<=0.0)return 1.0;
 vec4 q=dcShadowMatrix*vec4(dcShadowWorld,1.0);vec3 p=q.xyz/q.w*.5+.5;
 if(p.x<=0.0||p.x>=1.0||p.y<=0.0||p.y>=1.0||p.z<=0.0||p.z>=1.0)return 1.0;
 float lit=0.0;
 for(int i=-1;i<=1;i++)for(int j=-1;j<=1;j++){
 vec2 uv=p.xy+vec2(float(i),float(j))*dcShadowParams.x;
 float d=texture2D(dcShadowDepth,clamp(uv,vec2(0.0),vec2(1.0))).r;
 lit+=step(p.z-dcShadowParams.y,d);}
 return 1.0-dcShadowParams.z*(1.0-lit/9.0);
}`;
function create(T,renderer,scene){
 if(!renderer.capabilities.isWebGL2||renderer.capabilities.maxTextures<16||renderer.capabilities.maxTextureSize<1024)return {supported:false,update(){},dispose(){}};
 const size=Math.min(2048,renderer.capabilities.maxTextureSize),target=new T.WebGLRenderTarget(size,size,{minFilter:T.NearestFilter,magFilter:T.NearestFilter,depthBuffer:true,stencilBuffer:false});
 target.depthTexture=new T.DepthTexture(size,size,T.UnsignedIntType);target.depthTexture.minFilter=target.depthTexture.magFilter=T.NearestFilter;
 const cam=new T.OrthographicCamera(),sun=new T.Vector3(...SUN).normalize(),depthMat=new T.MeshDepthMaterial({side:T.DoubleSide});cam.layers.set(1);
 const u={dcShadowDepth:{value:target.depthTexture},dcShadowMatrix:{value:new T.Matrix4()},dcShadowParams:{value:new T.Vector3(1/size,0,0)}};const patched=new Set();let last='';
 function patch(mat){if(!mat||patched.has(mat)||!(mat.isMeshBasicMaterial||mat.isMeshStandardMaterial)||mat.wireframe)return;patched.add(mat);const prev=mat.onBeforeCompile,key=mat.customProgramCacheKey();mat.onBeforeCompile=s=>{prev.call(mat,s);Object.assign(s.uniforms,u);if(!s.vertexShader.includes('#include <project_vertex>')||!s.fragmentShader.includes('#include <output_fragment>'))throw Error('Static light shader interface');s.vertexShader='varying vec3 dcShadowWorld;\n'+s.vertexShader.replace('#include <project_vertex>','dcShadowWorld=(modelMatrix*vec4(transformed,1.0)).xyz;\n#include <project_vertex>');s.fragmentShader=header+'\n'+s.fragmentShader.replace('#include <output_fragment>','outgoingLight *= dcSunVisibility();\n#include <output_fragment>');};mat.customProgramCacheKey=()=>key+'-static-light017';mat.needsUpdate=true;}
 function update(cx,cy,cz,span,aspect,on){const p=plan(span,aspect,size);if(!on||p.strength<=0){u.dcShadowParams.value.z=0;last='';return;}
  const ids=[];scene.traverseVisible(o=>{if(!o.isMesh)return;for(const mat of Array.isArray(o.material)?o.material:[o.material])patch(mat);if(o.userData.dcNoCast){o.layers.disable(1);return;}o.layers.enable(1);ids.push(o.id,o.geometry.id);});scene.updateMatrixWorld(true);
  const transforms=[];scene.traverseVisible(o=>{if(o.isMesh&&!o.userData.dcNoCast)transforms.push(...o.matrixWorld.elements);});
  const sig=[cx,cy,cz,p.width,p.far,...ids,...transforms].join('/');u.dcShadowParams.value.set(1/size,p.bias,p.strength);if(sig===last)return;
  cam.left=cam.bottom=-p.width/2;cam.right=cam.top=p.width/2;cam.near=.1;cam.far=p.far;cam.position.set(cx,cy,cz).addScaledVector(sun,p.distance);cam.lookAt(cx,cy,cz);cam.updateProjectionMatrix();cam.updateMatrixWorld(true);u.dcShadowMatrix.value.multiplyMatrices(cam.projectionMatrix,cam.matrixWorldInverse);
  const previous=renderer.getRenderTarget(),override=scene.overrideMaterial;
  try{scene.overrideMaterial=depthMat;renderer.setRenderTarget(target);renderer.clear(true,true,true);renderer.render(scene,cam);last=sig;}
  catch(e){u.dcShadowParams.value.z=0;last='';console.warn('Static shadow pass unavailable',e);}
  finally{scene.overrideMaterial=override;renderer.setRenderTarget(previous);}
 }
 return {supported:true,update,dispose(){target.dispose();depthMat.dispose();patched.clear();}};
}
return {plan,create,SUN,header};});
