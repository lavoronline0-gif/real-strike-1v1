// Shader unico (uber-shader) con varianti a define: PBR compatto pensato per GPU mobili.
// Due texture per materiale: C = albedo, N = (nx, ny, ruvidità+metallo impacchettati).
export const VERT = /* glsl */`
uniform mat4 uVMProj; uniform float uTime; uniform vec4 uWind;
varying vec3 vWP; varying vec3 vN; varying vec2 vUv;
#ifdef LIGHTMAP
attribute vec2 uv1; varying vec2 vUv1;
#endif
#ifdef VLIGHT
attribute vec4 color; varying vec4 vCol;
#endif
#ifdef GROUND
varying vec2 vSplat; uniform vec4 uSplatR;
#endif
#ifdef VTINT
attribute vec4 tint; varying vec4 vTint;
#endif
#include <skinning_pars_vertex>
void main(){
  vUv = uv;
  #ifdef VTINT
    vTint = tint;
  #endif
  vec3 objectNormal = normal; vec3 transformed = position; vec3 vNormalDummy;
  #ifdef USE_SKINNING
    mat4 boneMatX = getBoneMatrix(skinIndex.x), boneMatY = getBoneMatrix(skinIndex.y), boneMatZ = getBoneMatrix(skinIndex.z), boneMatW = getBoneMatrix(skinIndex.w);
    mat4 sk = skinWeight.x*boneMatX + skinWeight.y*boneMatY + skinWeight.z*boneMatZ + skinWeight.w*boneMatW; sk = bindMatrixInverse*sk*bindMatrix;
    objectNormal = (sk*vec4(objectNormal,0.)).xyz; transformed = (sk*vec4(transformed,1.)).xyz;
  #endif
  mat4 mw = modelMatrix;
  #ifdef USE_INSTANCING
    mw = modelMatrix*instanceMatrix;
  #endif
  vec4 wp = mw*vec4(transformed,1.);
  #ifdef WIND
    float wh = clamp(transformed.y*uWind.w, 0., 1.); wp.xyz += (sin(uTime*1.7+wp.x*.7+wp.z*.5)*.6+sin(uTime*3.1+wp.x*1.9)*.25+sin(uTime*7.+wp.z*4.+wp.y*3.)*.15)*uWind.xyz*wh;
  #endif
  vWP = wp.xyz; vN = normalize(mat3(mw)*objectNormal);
  #ifdef LIGHTMAP
    vUv1 = uv1;
  #endif
  #ifdef VLIGHT
    vCol = color;
  #endif
  #ifdef GROUND
    vSplat = (wp.xz-uSplatR.xy)*uSplatR.zw;
  #endif
  vec4 mv = viewMatrix*wp;
  #ifdef VIEWMODEL
    gl_Position = uVMProj*mv; gl_Position.z = gl_Position.z*.04-gl_Position.w*.96;
  #else
    gl_Position = projectionMatrix*mv;
  #endif
}`;

// funzioni condivise da tutti i materiali illuminati
export const LIGHT_FN = /* glsl */`
uniform vec3 uSunDir, uSunCol; uniform samplerCube uEnv; uniform vec3 uAmb; uniform vec4 uEnvP; // x intensità, y lod max, z luminanza media, w scala lightmap
uniform vec3 uFogC, uFogS; uniform vec4 uFogP; // densità, quota base, decadimento, massimo
uniform vec4 uPLp[2]; uniform vec3 uPLc[2]; uniform float uExp;
float sq(float x){return x*x;}
float lum(vec3 c){return dot(c,vec3(.2126,.7152,.0722));}
vec3 envBRDF(vec3 f0,float r,float nv){vec4 q=r*vec4(-1.,-.0275,-.572,.022)+vec4(1.,.0425,1.04,-.04);float a=min(q.x*q.x,exp2(-9.28*nv))*q.x+q.y;vec2 ab=vec2(-1.04,1.04)*a+q.zw;return f0*ab.x+ab.y*clamp(f0.g*50.,0.,1.);}
float specT(float nh,float lh,float r){float a=max(r*r,.0025),a2=a*a,d=nh*nh*(a2-1.)+1.00001;return min(a2/(d*d*max(.1,lh*lh)*(a*4.+2.)),40.);}
vec3 applyFog(vec3 c,vec3 wp){vec3 v=wp-cameraPosition;float d=length(v);v/=max(d,1e-3);float h=exp(-max(0.,(wp.y+cameraPosition.y)*.5-uFogP.y)*uFogP.z);float f=min(uFogP.w,1.-exp(-d*uFogP.x*h));float s=pow(max(0.,dot(v,uSunDir)),6.);return mix(c,mix(uFogC,uFogS,s),f);}
vec3 tone(vec3 c){c*=.72;return clamp((c*(2.51*c+.03))/(c*(2.43*c+.59)+.14),0.,1.);}
vec4 outc(vec3 c,float a){
#ifdef LDR_OUT
  return vec4(pow(tone(c*uExp),vec3(1./2.2)),a);
#else
  return vec4(min(c*uExp,vec3(60.)),a);
#endif
}`;

export const FRAG = /* glsl */`
precision highp float; precision highp sampler2DShadow;
uniform sampler2D uC; uniform sampler2D uN; uniform vec3 uTint; uniform float uSoft; uniform vec4 uMat; // x normale, y ruvidità*, z metallo+, w emissione
varying vec3 vWP; varying vec3 vN; varying vec2 vUv;
${LIGHT_FN}
#ifdef LIGHTMAP
varying vec2 vUv1; uniform sampler2D uLM;
#endif
#ifdef VLIGHT
varying vec4 vCol;
#endif
#ifdef PROBE
uniform vec3 uAC[6]; uniform float uSunVis;
#endif
#ifdef VTINT
varying vec4 vTint;
#endif
#ifdef RIMU
uniform vec3 uRim;
#endif
#ifdef CAMO
uniform vec3 uCamo[3]; uniform sampler2D uCamoT; uniform float uCamoK;
#endif
#ifdef GROUND
varying vec2 vSplat; uniform sampler2D uSplat; uniform sampler2D uC2; uniform sampler2D uN2; uniform vec4 uGr; // scala2, bagnato, contrasto, parallasse
#endif
#ifdef NEONS
uniform vec4 uNLp[6]; uniform vec4 uNLe[6]; uniform vec3 uNLc[6]; // insegne: centro+nx, semiasse+nz, colore
#endif
#ifdef ROOMS
uniform sampler2D uRooms; uniform vec4 uRoom; // quota accese, intensità, seme, profondità
float h21(vec2 p){p=fract(p*vec2(.1031,.1137)+.07);p+=dot(p,p.yx+33.33);return fract((p.x+p.y)*p.x);}
#endif
#ifdef MACRO
uniform sampler2D uMacro; uniform vec4 uMac; // scala, intensità, sporco
#endif
#ifdef SHADOWS
uniform sampler2DShadow uDyn; uniform mat4 uDynM[2]; uniform vec2 uDynOn; uniform vec2 uDynPx;
float dynTap(vec3 p){
  #ifdef SOFT4
    float s=texture(uDyn,vec3(p.xy+uDynPx*vec2(-.6,-.35),p.z));s+=texture(uDyn,vec3(p.xy+uDynPx*vec2(.65,-.6),p.z));s+=texture(uDyn,vec3(p.xy+uDynPx*vec2(-.35,.7),p.z));s+=texture(uDyn,vec3(p.xy+uDynPx*vec2(.6,.45),p.z));return s*.25;
  #else
    return texture(uDyn,p);
  #endif
}
float dynShadow(vec3 wp){float s=1.;
  if(uDynOn.x>0.){vec3 p=(uDynM[0]*vec4(wp,1.)).xyz;if(p.x>.002&&p.x<.498&&p.y>.004&&p.y<.996&&p.z<1.)s=mix(1.,dynTap(p),uDynOn.x*smoothstep(1.,.75,p.z));}
  if(uDynOn.y>0.){vec3 p=(uDynM[1]*vec4(wp,1.)).xyz;if(p.x>.502&&p.x<.998&&p.y>.004&&p.y<.996&&p.z<1.)s=min(s,mix(1.,dynTap(p),uDynOn.y*smoothstep(1.,.75,p.z)));}
  return s;}
#endif
#ifdef STATSHADOW
uniform sampler2DShadow uStat; uniform mat4 uStatM; uniform float uStatPx;
float statShadow(vec3 wp){vec3 p=(uStatM*vec4(wp,1.)).xyz;if(p.x<0.||p.x>1.||p.y<0.||p.y>1.)return 1.;
  #ifdef SOFT4
    float s=texture(uStat,vec3(p.xy+uStatPx*vec2(-.7,-.4),p.z));s+=texture(uStat,vec3(p.xy+uStatPx*vec2(.75,-.65),p.z));s+=texture(uStat,vec3(p.xy+uStatPx*vec2(-.4,.8),p.z));s+=texture(uStat,vec3(p.xy+uStatPx*vec2(.65,.5),p.z));return s*.25;
  #else
    return texture(uStat,p);
  #endif
}
#endif
vec3 bumpN(vec3 N,vec2 uv,vec2 m){vec3 dp1=dFdx(vWP),dp2=dFdy(vWP);vec2 d1=dFdx(uv),d2=dFdy(uv);vec3 p2=cross(dp2,N),p1=cross(N,dp1);vec3 T=p2*d1.x+p1*d2.x,B=p2*d1.y+p1*d2.y;float k=inversesqrt(max(max(dot(T,T),dot(B,B)),1e-20));return normalize(T*k*m.x-B*k*m.y+N*sqrt(max(.05,1.-dot(m,m))));}
void main(){
  vec4 tc=texture2D(uC,vUv,uSoft);
  #ifdef ATEST
    if(tc.a<ATEST)discard;
  #endif
  vec3 tn=texture2D(uN,vUv,uSoft).xyz; vec3 alb=tc.rgb*uTint; float wet=0.;
  #ifdef GROUND
    vec4 sp=texture2D(uSplat,vSplat); vec3 c2=texture2D(uC2,vUv*uGr.x).rgb,n2=texture2D(uN2,vUv*uGr.x).xyz;
    float h1=lum(tc.rgb),k2=clamp((sp.r-.5)*uGr.z+.5+(lum(c2)-h1)*.9,0.,1.); alb=mix(alb,c2,k2); tn=mix(tn,n2,k2);
    wet=uGr.y*smoothstep(.42,.62,sp.g-(h1-.25)*.35); float damp=uGr.y*smoothstep(.1,.55,sp.g); alb*=mix(1.,.5,max(damp*.8,wet));
  #endif
  #ifdef MACRO
    vec3 mc=texture2D(uMacro,vWP.xz*uMac.x+vWP.yy*uMac.x*.73).rgb; alb*=1.+(mc.r-.5)*uMac.y;
  #endif
  #ifdef VTINT
    #if defined(ATEST)||defined(DECAL)
      alb*=vTint.rgb;
    #elif defined(TMASK)
      alb*=mix(vec3(1.),vTint.rgb,clamp((tc.a-.62)*2.8,0.,1.));
    #else
      float tm=clamp((tc.a-.3)*1.43,0.,1.); vec3 r0=min(vec3(.12,.052,.022)*(1.-tm),alb); alb=r0+(alb-r0)*vTint.rgb;
    #endif
    #ifndef DECAL
      alb*=mix(vec3(.34,.30,.26),vec3(1.),vTint.a);
    #endif
  #endif
  #ifdef CAMO
    float cl=texture2D(uCamoT,vUv).r; float g=lum(tc.rgb); vec3 cp=mix(uCamo[0],uCamo[1],smoothstep(.10,.24,g)); cp=mix(cp,uCamo[2],smoothstep(.22,.42,g)); alb=mix(alb,cp*(.35+g*2.2),cl*uCamoK);
  #endif
  float met=smoothstep(.47,.53,tn.z), rough=clamp((tn.z-mix(.04,.56,met))*2.5*uMat.y,.05,1.); met=clamp(met+uMat.z,0.,1.);
  vec3 N=normalize(vN);
  #ifdef DOUBLE
    if(!gl_FrontFacing)N=-N;
  #endif
  vec3 Ng=N; vec2 m=(tn.xy*2.-1.)*uMat.x;
  #ifdef GROUND
    rough=mix(rough,.35,damp*.6); rough=mix(rough,.04,wet); m*=1.-wet;
  #endif
  #ifndef NONORMAL
    N=bumpN(N,vUv,m);
  #endif
  vec3 V=cameraPosition-vWP; float dist=length(V); V/=dist; float nv=clamp(dot(N,V),.001,1.);
  vec3 amb; float sun;
  float nlg=dot(Ng,uSunDir),nl=max(0.,dot(N,uSunDir));
  #ifdef LIGHTMAP
    vec4 lm=texture2D(uLM,vUv1); amb=lm.rgb*lm.rgb*uEnvP.w; float up=dot(N,Ng); amb*=.35+.65*clamp(up,0.,1.)+max(0.,N.y-Ng.y)*.25; sun=lm.a*lm.a*nl;
  #else
    #ifdef VLIGHT
      amb=vCol.rgb*vCol.rgb*uEnvP.w; amb*=.55+.45*clamp(dot(N,Ng),0.,1.)+max(0.,N.y-Ng.y)*.2; sun=nl*smoothstep(-.02,.12,nlg);
    #else
      #ifdef PROBE
        vec3 q=N*N; amb=q.x*(N.x>0.?uAC[0]:uAC[1])+q.y*(N.y>0.?uAC[2]:uAC[3])+q.z*(N.z>0.?uAC[4]:uAC[5]); sun=nl*uSunVis;
      #else
        amb=vec3(.25); sun=nl;
      #endif
    #endif
    #ifdef STATSHADOW
      if(sun>.001)sun*=statShadow(vWP+Ng*.03);
    #endif
  #endif
  #ifndef VIEWMODEL
    amb=sqrt(amb*amb+uAmb*uAmb*(.78+.22*N.y)); // minimo di luce diffusa: gli angoli ciechi restano leggibili
  #endif
  #ifdef SHADOWS
    if(sun>.001)sun*=dynShadow(vWP+Ng*.012);
  #endif
  #ifdef AOTEX
    amb*=AOTEX;
  #endif
  #ifdef VIEWMODEL
    amb=mix(vec3(lum(amb)),amb,.58); // l'arma resta metallo brunito anche negli interni molto caldi
  #endif
  vec3 f0=mix(vec3(.04),alb,met), dif=alb*(1.-met*.96); vec3 L=uSunDir,H=normalize(L+V);
  vec3 sl=uSunCol*sun; vec3 col=dif*(amb+sl);
  #ifdef TRANSL
    col+=dif*uSunCol*TRANSL*max(0.,dot(-N,uSunDir))*(sun>.0?1.:.6);
  #endif
  col+=f0*specT(max(0.,dot(N,H)),max(0.,dot(L,H)),rough)*sl;
  vec3 R=reflect(-V,N); float occ=clamp(lum(amb)*uEnvP.z,0.03,1.);
  vec3 er=textureLod(uEnv,R,rough*uEnvP.y).rgb*uEnvP.x;
  #ifdef VIEWMODEL
    er=mix(vec3(lum(er)),er,.42);
  #endif
  col+=er*envBRDF(f0,rough,nv)*occ;
  for(int i=0;i<2;i++){ if(uPLc[i].x+uPLc[i].z>0.){vec3 pl=uPLp[i].xyz-vWP;float d2=dot(pl,pl);float at=sq(clamp(1.-d2*uPLp[i].w,0.,1.))/(1.+d2*1.4);if(at>.0005){pl*=inversesqrt(d2);float n=max(0.,dot(N,pl))*.85+.15;vec3 h2=normalize(pl+V);col+=uPLc[i]*at*n*(dif+f0*specT(max(0.,dot(N,h2)),max(0.,dot(pl,h2)),max(rough,.2)));}}}
  #ifdef NEONS
    for(int i=0;i<6;i++){vec3 c0=uNLp[i].xyz-vWP,e0=uNLe[i].xyz;float fc=dot(vec2(uNLp[i].w,uNLe[i].w),-c0.xz);if(fc>0.){float a0=dot(R,e0);vec3 lv=c0+e0*clamp((dot(R,c0)*a0-dot(c0,e0))/max(dot(e0,e0)-a0*a0,.02),-1.,1.);float d2=dot(lv,lv),d1=sqrt(d2);lv/=d1;vec3 h2=normalize(lv+V);float r3=clamp(rough+.22/d1,.13,1.);col+=uNLc[i]*(specT(max(0.,dot(N,h2)),max(0.,dot(lv,h2)),r3)*f0*(1.+2.*wet)*max(0.,dot(N,lv))*min(1.,fc)/(1.+d2));}}
  #endif
  #ifdef ROOMS
    vec2 rw=vUv*4.,r1=dFdx(rw),r2=dFdy(rw);
    if(tc.a<.5){vec2 id=floor(rw);float sd=floor(vTint.g*255.+.5)*1.7+floor(vTint.r*255.+.5)*.9+uRoom.z,h3=h21(id+sd),h4=h21(id*1.7+sd+9.3);
      if(h3<uRoom.x){vec3 tg=normalize(cross(vec3(0.,1.,0.),Ng));vec2 dr=-vec2(dot(V,tg),-V.y)/max(dot(V,Ng),.12)*uRoom.w,q0=(rw-id-vec2(.02,.20))/vec2(.96,.74),h5=fract(vec2(h3*41.7+h4,h4*57.3));
        dr=mix(sign(dr)*1e-3,dr,step(vec2(1e-3),abs(dr)));vec2 tt=(step(0.,dr)-q0)/dr;float th=min(1.,min(tt.x,tt.y));vec2 ph=clamp(q0+dr*th,.02,.98),ce=vec2(floor(h4*4.),floor(fract(h4*13.7)*4.));
        vec3 rc=th>=1.?textureGrad(uRooms,(ce+ph)*.25,r1*.26,r2*.33).rgb:textureLod(uRooms,(ce+vec2(.5,.45))*.25,5.).rgb*mix(1.25,.7,th)*(tt.y<tt.x&&dr.y>0.?.5:1.);
        float cw=h5.x<.72?.07+.20*h5.x:0.,cx=min(q0.x,1.-q0.x),cu=smoothstep(.012,-.012,cx-cw*(1.-.12*q0.y)),bl=h5.y<.24?smoothstep(.01,-.01,q0.y-.15-h5.y*2.2):0.;
        vec3 cc=mix(vec3(.62,.54,.42),mix(vec3(.42,.16,.10),vec3(.28,.36,.42),step(.5,h5.y)),step(.45,h5.x))*(.32+.16*sin(cx*120.+q0.y*2.));rc=mix(rc,cc*vec3(1.,.80,.56),cu);rc=mix(rc,vec3(.50,.42,.30)*(.42+.26*step(.45,fract(q0.y*34.))),bl);
        rc*=mix(vec3(1.12,.86,.60),vec3(.80,.92,1.),step(.90,h5.x));col+=rc*(uRoom.y*(.55+.8*h5.y))*(1.-.6*pow(1.-nv,4.));}}
  #endif
  #if defined(GLASS)
  #elif defined(VTINT)
    col+=alb*uMat.w;
  #else
    col+=tc.rgb*uMat.w;
  #endif
  #ifdef RIM
    col+=RIM*pow(1.-nv,3.)*uEnvP.x*.5;
  #endif
  #ifdef RIMU
    col+=uRim*pow(1.-nv,2.6)*(.55+.45*N.y);
  #endif
  #ifndef NOFOG
    col=applyFog(col,vWP);
  #endif
  #ifdef DECAL
    gl_FragColor=outc(col,tc.a*vTint.a);
  #elif defined(GLASS)
    float fr=.04+.96*pow(1.-nv,5.); gl_FragColor=outc(col*max(uMat.z,uMat.w)+er*max(fr,.08),clamp(max(fr*1.4,max(GLASS,uMat.w)),0.,1.)); // uMat.w: vetro in frantumi, piu' opaco
  #else
    gl_FragColor=outc(col,1.);
  #endif
}`;

export const DEPTH_VERT = /* glsl */`
varying vec2 vUv;
#include <skinning_pars_vertex>
void main(){ vUv=uv; vec3 transformed=position;
#ifdef USE_SKINNING
 mat4 boneMatX=getBoneMatrix(skinIndex.x),boneMatY=getBoneMatrix(skinIndex.y),boneMatZ=getBoneMatrix(skinIndex.z),boneMatW=getBoneMatrix(skinIndex.w);
 mat4 sk=skinWeight.x*boneMatX+skinWeight.y*boneMatY+skinWeight.z*boneMatZ+skinWeight.w*boneMatW; transformed=(bindMatrixInverse*sk*bindMatrix*vec4(transformed,1.)).xyz;
#endif
#ifdef USE_INSTANCING
 gl_Position=projectionMatrix*modelViewMatrix*instanceMatrix*vec4(transformed,1.);
#else
 gl_Position=projectionMatrix*modelViewMatrix*vec4(transformed,1.);
#endif
}`;
export const DEPTH_FRAG = /* glsl */`
precision mediump float; varying vec2 vUv;
#ifdef ATEST
uniform sampler2D uC;
#endif
void main(){
#ifdef ATEST
 if(texture2D(uC,vUv).a<ATEST)discard;
#endif
 gl_FragColor=vec4(1.); }`;

export const SKY_VERT = /* glsl */`varying vec3 vD; void main(){ vD=position; vec4 p=projectionMatrix*mat4(mat3(viewMatrix))*vec4(position,1.); gl_Position=p.xyww; }`;
export const SKY_FRAG = /* glsl */`
precision highp float; varying vec3 vD; uniform sampler2D uSky; uniform vec4 uSkyP; // x: v dell'orizzonte, y: scala, z: rotazione, w: disco solare
${LIGHT_FN}
void main(){ vec3 d=normalize(vD); float u=.5-atan(-d.z,d.x)/6.2831853+uSkyP.z; float v=asin(clamp(d.y,-1.,1.))/3.14159265; vec2 uv=vec2(u,1.-(v-uSkyP.x)/(.5-uSkyP.x)); uv.y=clamp(uv.y,.001,.999);
 vec2 dx=dFdx(uv),dy=dFdy(uv); if(abs(dx.x)>.5)dx.x-=sign(dx.x); if(abs(dy.x)>.5)dy.x-=sign(dy.x); vec3 c=textureGrad(uSky,uv,dx,dy).rgb; c=c*c*uSkyP.y; float s=max(0.,dot(d,uSunDir)); c+=uSunCol*(uSkyP.w*(smoothstep(.99965,.99985,s)*14.+pow(s,900.)*1.2+pow(s,60.)*.10));
 float hz=exp(-max(0.,d.y)*9.); c=mix(c,mix(uFogC,uFogS,pow(s,6.)),hz*uFogP.w*.75); gl_FragColor=outc(c,1.); }`;

export const FS_VERT = /* glsl */`varying vec2 vUv; void main(){ vUv=position.xy*.5+.5; gl_Position=vec4(position.xy,0.,1.); }`;
export const BLOOM_DOWN = /* glsl */`precision highp float; varying vec2 vUv; uniform sampler2D uT; uniform vec4 uP; uniform vec2 uUV; // xy texel, z soglia, w primo passaggio
void main(){ vec2 uv=vUv*uUV; vec2 h=uP.xy; vec2 mx=uUV-h; vec3 c=texture2D(uT,min(uv,mx)).rgb*4.; c+=texture2D(uT,min(uv-h,mx)).rgb; c+=texture2D(uT,min(uv+h,mx)).rgb; c+=texture2D(uT,min(uv+vec2(h.x,-h.y),mx)).rgb; c+=texture2D(uT,min(uv-vec2(h.x,-h.y),mx)).rgb; c*=.125;
 if(uP.w>0.){ float l=max(c.r,max(c.g,c.b)); c*=max(0.,l-uP.z)/max(l,1e-4); c=min(c,vec3(12.)); } gl_FragColor=vec4(c,1.); }`;
export const BLOOM_UP = /* glsl */`precision highp float; varying vec2 vUv; uniform sampler2D uT; uniform vec4 uP;
void main(){ vec2 h=uP.xy; vec3 c=texture2D(uT,vUv+vec2(-h.x*2.,0.)).rgb; c+=texture2D(uT,vUv+vec2(-h.x,h.y)).rgb*2.; c+=texture2D(uT,vUv+vec2(0.,h.y*2.)).rgb; c+=texture2D(uT,vUv+vec2(h.x,h.y)).rgb*2.; c+=texture2D(uT,vUv+vec2(h.x*2.,0.)).rgb; c+=texture2D(uT,vUv+vec2(h.x,-h.y)).rgb*2.; c+=texture2D(uT,vUv+vec2(0.,-h.y*2.)).rgb; c+=texture2D(uT,vUv+vec2(-h.x,-h.y)).rgb*2.; gl_FragColor=vec4(c/12.*uP.z,1.); }`;
// composizione finale: tone mapping, color grading, vignettatura, grana, nitidezza, ferite
export const FINAL = /* glsl */`precision highp float; varying vec2 vUv; uniform sampler2D uT; uniform sampler2D uB; uniform vec2 uUV; uniform vec4 uPx; // texel, nitidezza, bloom
uniform vec4 uGrade; uniform vec3 uLift, uGain; uniform vec4 uFx; // grade: contrasto, saturazione, vignetta, grana ; fx: danno, morte, tempo, aberrazione
vec3 tone(vec3 c){c*=.72;return clamp((c*(2.51*c+.03))/(c*(2.43*c+.59)+.14),0.,1.);}
vec3 rd(vec2 u){return texture2D(uT,min(u,uUV-uPx.xy*.5)).rgb;}
void main(){ vec2 uv=vUv*uUV; vec2 q=vUv-.5; float r2=dot(q,q); vec3 c;
 #ifdef LDR_IN
  c=rd(uv); c=pow(c,vec3(2.2));
 #else
  #ifdef ABERR
   vec2 o=q*r2*(uFx.w+uFx.x*.02)*uUV; c=vec3(rd(uv+o).r,rd(uv).g,rd(uv-o).b);
  #else
   c=rd(uv);
  #endif
  #ifdef SHARP
   vec3 a=rd(uv+vec2(uPx.x,0.)),b=rd(uv-vec2(uPx.x,0.)),d=rd(uv+vec2(0.,uPx.y)),e=rd(uv-vec2(0.,uPx.y)); vec3 mn=min(c,min(min(a,b),min(d,e))),mx=max(c,max(max(a,b),max(d,e))); vec3 w=sqrt(clamp(min(mn,8.-mx)/max(mx,1e-3),0.,1.))*-uPx.z; c=clamp((c+(a+b+d+e)*w)/(1.+4.*w),mn*.8,mx*1.2);
  #endif
  #ifdef BLOOM
   c+=texture2D(uB,vUv).rgb*uPx.w;
  #endif
  c=tone(c);
 #endif
 float l=dot(c,vec3(.2126,.7152,.0722)); c=mix(vec3(l),c,uGrade.y*(1.-uFx.y*.85)*(1.-uFx.x*.35)); c=pow(max(c,0.),vec3(1./2.2));
 c=mix(c,c*c*(3.-2.*c),uGrade.x); c=c*uGain+uLift*(1.-c); float v=smoothstep(.12,.62,r2); c*=1.-v*uGrade.z; c=mix(c,vec3(.42,.0,.0)*(.35+l),clamp(uFx.x*smoothstep(.06,.42,r2)*1.15,0.,.9));
 float n=fract(sin(dot(gl_FragCoord.xy+uFx.z*61.7,vec2(12.9898,78.233)))*43758.5453); c+=(n-.5)*uGrade.w*(1.-l*.6); gl_FragColor=vec4(c,1.); }`;
