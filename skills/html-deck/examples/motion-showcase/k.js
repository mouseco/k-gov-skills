(()=>{
'use strict';
/* =========================================================
   기본 엔진: 1600×900 스테이지, 장 전환 와이프, 순차 등장, 타이핑, 내비게이션, 편집 모드
   ========================================================= */
const W=1600,H=900;
const stage=document.getElementById('stage');
const slides=[...document.querySelectorAll('.slide')];
const N=slides.length;
const HAS3=typeof THREE!=='undefined';
let scale=1,cur=-1,timers=[],editing=false;

function fit(){scale=Math.min(innerWidth/W,innerHeight/H);stage.style.transform='scale('+scale+')';}
addEventListener('resize',fit);fit();

/* 스테이지 좌표계 마우스 (-1..1 정규화 포함) */
const M={x:W/2,y:H/2,nx:0,ny:0,t:0,down:false};
function toStage(cx,cy){const r=stage.getBoundingClientRect();return{x:(cx-r.left)/scale,y:(cy-r.top)/scale};}
addEventListener('pointermove',e=>{const p=toStage(e.clientX,e.clientY);M.vx=p.x-M.x;M.vy=p.y-M.y;M.x=p.x;M.y=p.y;M.nx=p.x/W*2-1;M.ny=p.y/H*2-1;M.t=performance.now();
  const g=document.getElementById('glow');g.style.left=p.x+'px';g.style.top=p.y+'px';});
const live=()=>performance.now()-M.t<3000;

/* 제목 단어 단위 분해 (.split) */
function splitWords(el){let k=0;
  (function walk(node){[...node.childNodes].forEach(c=>{
    if(c.nodeType===3){const parts=c.textContent.split(/(\s+)/);const frag=document.createDocumentFragment();
      parts.forEach(p=>{if(!p)return;if(/^\s+$/.test(p)){frag.appendChild(document.createTextNode(p));return;}
        const w=document.createElement('span');w.className='w';const s=document.createElement('span');s.textContent=p;s.style.setProperty('--i',k++);w.appendChild(s);frag.appendChild(w);});
      c.replaceWith(frag);}
    else if(c.nodeType===1&&!c.classList.contains('w'))walk(c);});})(el);}
document.querySelectorAll('.split').forEach(splitWords);

/* 타이핑: data-swap이 있으면 마지막 단어를 강조 칩으로 지웠다 쓰기 */
function typeText(e){
  const full=e.dataset.type||'',sw=(e.dataset.swap||'').split('|').filter(Boolean),d=+(e.dataset.delay||0);
  e.innerHTML='';const tt=document.createElement('span'),tw=document.createElement('span'),caret=document.createElement('i');
  caret.className='caret';e.append(tt,tw,caret);
  if(editing){tt.textContent=full;return;}
  let prefix=full,words=[];
  if(sw.length){const last=sw[sw.length-1];if(full.endsWith(last)){prefix=full.slice(0,full.length-last.length);words=sw;}}
  let i=0;
  const T=(f,ms)=>timers.push(setTimeout(f,ms));
  function typeWord(w,done){tw.className='sw';let j=0;(function ty(){if(j<=w.length){tw.textContent=w.slice(0,j);j++;T(ty,95);}else{tw.classList.remove('pop');void tw.offsetWidth;tw.classList.add('pop');done();}})();}
  let wi=words.length-1;
  function loop(){T(function del(){const s=tw.textContent;if(s.length){tw.textContent=s.slice(0,-1);T(del,45);}else{wi=(wi+1)%words.length;typeWord(words[wi],loop);}},2200);}
  T(function tick(){if(i<=prefix.length){tt.textContent=prefix.slice(0,i);i++;T(tick,prefix[i-1]===' '?40:66);}
    else if(words.length){typeWord(words[wi],loop);}},d);
}

/* 슬라이드별 효과 등록소 */
const FX={};
function loop(fn){let run=false,id=0,last=0,t=0;return{start(){if(run)return;run=true;last=performance.now();
  const f=now=>{if(!run)return;const dt=Math.min(.05,(now-last)/1000);last=now;t+=dt;try{fn(dt,t);}catch(err){console.error(err);run=false;return;}id=requestAnimationFrame(f);};id=requestAnimationFrame(f);},
  stop(){run=false;cancelAnimationFrame(id);}};}

/* =========================================================
   장 수명주기 · 전환
   ========================================================= */
const wipe=document.getElementById('wipe'),src=document.getElementById('src');
function enter(n){const s=slides[n];
  s.querySelectorAll('.typer').forEach(typeText);
  const f=FX[s.dataset.fx];if(f)f.start();
  document.body.classList.toggle('on-dark',s.classList.contains('dark'));
  src.textContent=s.dataset.src||'';}
function leave(n){if(n<0)return;timers.forEach(clearTimeout);timers=[];const f=FX[slides[n].dataset.fx];if(f)f.stop();}
function activate(n){n=Math.max(0,Math.min(N-1,n));leave(cur);if(cur>=0)slides[cur].classList.remove('active');cur=n;slides[n].classList.add('active');enter(n);updateNav();
  try{history.replaceState(null,'','#'+(n+1));}catch(e){}}
let busy=false;
function go(n){n=Math.max(0,Math.min(N-1,n));if(n===cur||busy)return;busy=true;
  wipe.classList.remove('run');void wipe.offsetWidth;wipe.classList.add('run');
  setTimeout(()=>activate(n),430);setTimeout(()=>{busy=false;},700);}

/* 하단 진행 트랙 */
const track=document.getElementById('track'),fill=track.querySelector('.fill'),knob=track.querySelector('.knob'),tip=track.querySelector('.tip');
slides.forEach((s,i)=>{const t=document.createElement('i');t.className='tick';t.style.left=(i/(N-1)*100)+'%';t.dataset.i=i;track.appendChild(t);
  t.addEventListener('mouseenter',()=>{tip.textContent=(i+1)+'. '+(s.dataset.title||'');tip.style.left=t.style.left;tip.classList.add('on');});
  t.addEventListener('mouseleave',()=>tip.classList.remove('on'));});
track.addEventListener('click',e=>{const r=track.getBoundingClientRect();go(Math.round((e.clientX-r.left)/r.width*(N-1)));});
function updateNav(){const p=cur/(N-1)*100;fill.style.width=p+'%';knob.style.left=p+'%';
  track.querySelectorAll('.tick').forEach((t,i)=>t.classList.toggle('done',i<=cur));
  document.getElementById('pgn').textContent=String(cur+1).padStart(2,'0');document.getElementById('pgt').textContent='/ '+N;}
document.getElementById('prev').onclick=()=>go(cur-1);
document.getElementById('next').onclick=()=>go(cur+1);
function toggleFs(){try{if(document.fullscreenElement)document.exitFullscreen();else{const p=document.documentElement.requestFullscreen&&document.documentElement.requestFullscreen();if(p&&p.catch)p.catch(()=>{});}}catch(e){}}
document.getElementById('fs').onclick=toggleFs;
addEventListener('keydown',e=>{
  if(editing&&e.target.isContentEditable)return;
  if(['ArrowRight','PageDown',' '].includes(e.key)){e.preventDefault();go(cur+1);}
  else if(['ArrowLeft','PageUp'].includes(e.key)){e.preventDefault();go(cur-1);}
  else if(e.key==='Home')go(0);else if(e.key==='End')go(N-1);
  else if(e.key==='e'||e.key==='E')setEdit(!editing);
  else if(e.key==='f'||e.key==='F')toggleFs();});
let wl=0;addEventListener('wheel',e=>{if(editing||Date.now()-wl<900||Math.abs(e.deltaY)<20)return;wl=Date.now();go(cur+(e.deltaY>0?1:-1));},{passive:true});
let tx0=null,ty0=null;
addEventListener('touchstart',e=>{tx0=e.touches[0].clientX;ty0=e.touches[0].clientY;},{passive:true});
addEventListener('touchend',e=>{if(tx0==null)return;const dx=e.changedTouches[0].clientX-tx0,dy=e.changedTouches[0].clientY-ty0;
  if(Math.abs(dx)>60&&Math.abs(dx)>Math.abs(dy)*1.3&&!slides[cur].dataset.fx?.match(/globe/))go(cur+(dx<0?1:-1));tx0=null;},{passive:true});

/* 목차 */
(()=>{const toc=document.getElementById('toc');slides.forEach((s,i)=>{if(i<2)return;
  const b=document.createElement('button');b.type='button';b.className='it rv';b.style.setProperty('--d',(300+i*70)+'ms');
  b.innerHTML=`<span class="no">${String(i+1).padStart(2,'0')}</span><span><b>${s.dataset.title}</b><span>${(s.dataset.src||'').replace(/^기법:\s*/,'')}</span></span>`;
  b.onclick=()=>go(i);toc.appendChild(b);});})();

/* =========================================================
   편집 모드 (E): 글자 바로 수정, 수정본 HTML 저장
   ========================================================= */
const EDITABLE='h1,h2,.title p,.sub,.gl-card p,.notes h4,.notes p,.road h4,.road p,.takes div,.chips .chip,.s-toc .side p';
function setEdit(on){editing=on;document.body.classList.toggle('editing',on);
  document.querySelectorAll(EDITABLE).forEach(x=>{if(on)x.setAttribute('contenteditable','true');else x.removeAttribute('contenteditable');});
  if(on){timers.forEach(clearTimeout);timers=[];slides[cur].querySelectorAll('.typer').forEach(e=>{const t=e.querySelector('span');if(t)t.textContent=e.dataset.type;const w=t&&t.nextSibling;if(w)w.textContent='';});}}
document.getElementById('edit').onclick=()=>setEdit(!editing);
document.getElementById('exitEdit').onclick=()=>setEdit(false);
function saveHTML(){
  const c=document.documentElement.cloneNode(true);
  c.querySelectorAll('[contenteditable]').forEach(x=>x.removeAttribute('contenteditable'));
  c.querySelectorAll('.split .w').forEach(w=>w.replaceWith(w.textContent));
  c.querySelectorAll('.typer,#toc,#lifeDots').forEach(x=>x.innerHTML='');
  c.querySelectorAll('#track .tick').forEach(x=>x.remove());
  c.querySelectorAll('.fx').forEach(x=>{x.querySelectorAll('canvas').forEach(cv=>{if(cv.dataset.three)cv.remove();});x.querySelectorAll('.nogl').forEach(n=>n.remove());});
  c.querySelectorAll('.slide').forEach(s=>s.classList.remove('active'));
  const b=c.querySelector('body');b.className='';
  const html='<!DOCTYPE html>\n'+c.outerHTML;
  const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([html],{type:'text/html'}));a.download=(document.title||'slides')+'.html';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),4000);}
const saveBtn=document.getElementById('saveEdit');
if(window.__NO_SAVE)saveBtn.remove();else saveBtn.onclick=saveHTML;

/* =========================================================
   three.js 공통 도우미
   ========================================================= */
function three3d(hostId,setup){let st=null,lp=null;const host=document.getElementById(hostId);
  return{start(){
    if(!HAS3){if(!host.querySelector('.nogl'))host.insertAdjacentHTML('beforeend','<div class="nogl">3D 장면은 인터넷 연결(three.js)이 필요합니다</div>');return;}
    if(!st){const w=host.offsetWidth,h=host.offsetHeight;
      const r=new THREE.WebGLRenderer({antialias:true,alpha:true,powerPreference:'high-performance'});
      r.setPixelRatio(Math.min(2,Math.max(.6,(devicePixelRatio||1)*scale)));r.setSize(w,h,false);
      r.domElement.dataset.three='1';host.appendChild(r.domElement);
      st=setup(r,w,h,host);st.r=r;lp=loop((dt,t)=>{st.update(dt,t);r.render(st.scene,st.camera);});}
    if(st.onStart)st.onStart();lp.start();},
  stop(){if(lp)lp.stop();}};}
const C=hex=>new THREE.Color(hex);

/* ---------- 01 표지: 셰이더 포인트 물결 ---------- */
FX.cover=three3d('fx-cover',(r,w,h)=>{
  const scene=new THREE.Scene(),camera=new THREE.PerspectiveCamera(55,w/h,.1,300);camera.position.set(0,9,32);
  const cols=180,rows=90,pos=new Float32Array(cols*rows*3),rnd=new Float32Array(cols*rows);
  for(let j=0;j<rows;j++)for(let i=0;i<cols;i++){const k=j*cols+i;pos[k*3]=(i/(cols-1)-.5)*130;pos[k*3+1]=0;pos[k*3+2]=-(j/(rows-1))*90+28;rnd[k]=Math.random();}
  const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.BufferAttribute(pos,3));g.setAttribute('aR',new THREE.BufferAttribute(rnd,1));
  const u={uT:{value:0},uM:{value:new THREE.Vector2()},c1:{value:C('#1677C5')},c2:{value:C('#9FD0F3')},c3:{value:C('#ffffff')}};
  const m=new THREE.ShaderMaterial({uniforms:u,transparent:true,depthWrite:false,blending:THREE.AdditiveBlending,
    vertexShader:`uniform float uT;uniform vec2 uM;attribute float aR;varying float vH;varying float vD;varying float vR;
      void main(){vec3 p=position;
        float h=sin(p.x*.12+uT*.9)*1.6+cos(p.z*.16+uT*.7)*1.3+sin((p.x+p.z)*.07+uT*.5)*2.0;
        float dm=length(p.xz-vec2(uM.x*55.,-uM.y*30.+5.));h+=3.5*exp(-dm*dm*.004)*sin(dm*.35-uT*4.);
        p.y+=h;vH=h;vR=aR;vec4 mv=modelViewMatrix*vec4(p,1.);gl_PointSize=(1.6+aR*2.2)*(70./-mv.z);vD=-mv.z;gl_Position=projectionMatrix*mv;}`,
    fragmentShader:`uniform vec3 c1;uniform vec3 c2;uniform vec3 c3;varying float vH;varying float vD;varying float vR;
      void main(){vec2 c=gl_PointCoord-.5;float d=length(c);if(d>.5)discard;float a=smoothstep(.5,.0,d);
        float k=clamp(vH*.18+.5,0.,1.);vec3 col=mix(c1,c2,k);col=mix(col,c3,smoothstep(.85,1.,k)*.7);
        gl_FragColor=vec4(col,a*clamp(1.5-vD/95.,0.,1.)*(.55+.45*vR));}`});
  scene.add(new THREE.Points(g,m));
  const mm=new THREE.Vector2();
  return{scene,camera,update(dt,t){u.uT.value=t;mm.x+=((live()?M.nx:Math.sin(t*.3)*.5)-mm.x)*.04;mm.y+=((live()?M.ny:.1)-mm.y)*.04;u.uM.value.copy(mm);
    camera.position.x+=(mm.x*6-camera.position.x)*.03;camera.position.y+=(9-mm.y*3-camera.position.y)*.03;camera.lookAt(0,0,-14);}};
});

/* ---------- 03 지구본: 점 구체 + 곡선 위를 달리는 빛 ---------- */
FX.globe=three3d('fx-globe',(r,w,h,host)=>{
  const scene=new THREE.Scene(),camera=new THREE.PerspectiveCamera(38,w/h,.1,200);camera.position.set(0,2,47);camera.lookAt(0,0,0);
  const R=10,grp=new THREE.Group();scene.add(grp);
  const n=6000,pp=new Float32Array(n*3);for(let i=0;i<n;i++){const k=i+.5,phi=Math.acos(1-2*k/n),th=Math.PI*(1+Math.sqrt(5))*k;
    pp[i*3]=R*Math.sin(phi)*Math.cos(th);pp[i*3+1]=R*Math.cos(phi);pp[i*3+2]=R*Math.sin(phi)*Math.sin(th);}
  const pg=new THREE.BufferGeometry();pg.setAttribute('position',new THREE.BufferAttribute(pp,3));
  grp.add(new THREE.Points(pg,new THREE.PointsMaterial({color:C('#9FD0F3'),size:.12,transparent:true,opacity:.9})));
  grp.add(new THREE.Mesh(new THREE.SphereGeometry(R*.985,48,48),new THREE.MeshBasicMaterial({color:C('#071f3a')})));
  // 대기 빛
  const cv=document.createElement('canvas');cv.width=cv.height=256;const x=cv.getContext('2d');const rg=x.createRadialGradient(128,128,70,128,128,128);
  rg.addColorStop(0,'rgba(75,163,227,0)');rg.addColorStop(.62,'rgba(75,163,227,.55)');rg.addColorStop(1,'rgba(75,163,227,0)');x.fillStyle=rg;x.fillRect(0,0,256,256);
  const halo=new THREE.Sprite(new THREE.SpriteMaterial({map:new THREE.CanvasTexture(cv),blending:THREE.AdditiveBlending,depthWrite:false,transparent:true}));halo.scale.set(R*3.05,R*3.05,1);scene.add(halo);
  const ll=(lat,lon,rr=R)=>{const phi=(90-lat)*Math.PI/180,th=(lon+180)*Math.PI/180;return new THREE.Vector3(-rr*Math.sin(phi)*Math.cos(th),rr*Math.cos(phi),rr*Math.sin(phi)*Math.sin(th));};
  const hub=[37.57,126.98];
  const cities=[[35.18,129.08],[35.68,139.69],[1.35,103.82],[51.51,-.13],[40.71,-74.0],[-33.87,151.21],[37.77,-122.42],[48.86,2.35],[25.2,55.27],[-6.2,106.85],[21.03,105.85],[22.32,114.17],[55.75,37.62],[-23.55,-46.63],[43.65,-79.38]];
  const lineVS=`attribute float aT;varying float vT;void main(){vT=aT;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`;
  const lineFS=`uniform float uH;uniform vec3 uC;varying float vT;void main(){float d=uH-vT;float a=(d>0.&&d<.4)?pow(1.-d/.4,2.):0.;gl_FragColor=vec4(uC,a*1.2+.22);}`;
  const arcs=[];const headGeo=new THREE.BufferGeometry();const heads=new Float32Array(cities.length*3);headGeo.setAttribute('position',new THREE.BufferAttribute(heads,3));
  cities.forEach((c,i)=>{const a=ll(hub[0],hub[1]),b=ll(c[0],c[1]);const mid=a.clone().add(b).multiplyScalar(.5);const dist=a.distanceTo(b);mid.normalize().multiplyScalar(R+dist*.42);
    const curve=new THREE.QuadraticBezierCurve3(a,mid,b);const pts=curve.getPoints(80);const g=new THREE.BufferGeometry().setFromPoints(pts);
    const at=new Float32Array(pts.length);for(let k=0;k<pts.length;k++)at[k]=k/(pts.length-1);g.setAttribute('aT',new THREE.BufferAttribute(at,1));
    const mat=new THREE.ShaderMaterial({uniforms:{uH:{value:-Math.random()},uC:{value:C(i%3?'#4BA3E3':'#2DC0E8')}},vertexShader:lineVS,fragmentShader:lineFS,transparent:true,depthWrite:false,blending:THREE.AdditiveBlending});
    grp.add(new THREE.Line(g,mat));arcs.push({curve,mat,sp:.25+Math.random()*.25});
    const ring=new THREE.Mesh(new THREE.RingGeometry(.18,.28,24),new THREE.MeshBasicMaterial({color:C('#9FD0F3'),side:THREE.DoubleSide,transparent:true}));ring.position.copy(b.clone().multiplyScalar(1.002));ring.lookAt(b.clone().multiplyScalar(2));grp.add(ring);arcs[i].ring=ring;});
  const hubDot=new THREE.Mesh(new THREE.SphereGeometry(.28,16,16),new THREE.MeshBasicMaterial({color:C('#ffffff')}));hubDot.position.copy(ll(hub[0],hub[1],R*1.01));grp.add(hubDot);
  grp.add(new THREE.Points(headGeo,new THREE.PointsMaterial({color:C('#ffffff'),size:.42,transparent:true,blending:THREE.AdditiveBlending,depthWrite:false})));
  const s0=ll(hub[0],hub[1]);const base=-Math.atan2(s0.x,s0.z);grp.rotation.x=.35;
  let drag=0,vel=0,dragging=false,px=0;
  host.addEventListener('pointerdown',e=>{dragging=true;px=e.clientX;host.setPointerCapture(e.pointerId);});
  host.addEventListener('pointermove',e=>{if(!dragging)return;const d=(e.clientX-px)/scale;px=e.clientX;vel=d*.006;drag+=vel;});
  host.addEventListener('pointerup',()=>{dragging=false;});host.style.touchAction='none';
  return{scene,camera,update(dt,t){if(!dragging){drag+=vel;vel*=.94;}grp.rotation.y=base+Math.sin(t*.12)*.9+drag;
    arcs.forEach((a,i)=>{let hh=a.mat.uniforms.uH.value+dt*a.sp;if(hh>1.6)hh=-Math.random()*.6;a.mat.uniforms.uH.value=hh;
      const p=a.curve.getPoint(Math.min(1,Math.max(0,hh)));heads[i*3]=p.x;heads[i*3+1]=p.y;heads[i*3+2]=p.z;
      const s=1+((t*1.3+i*.37)%1)*1.6;a.ring.scale.set(s,s,s);a.ring.material.opacity=1-((t*1.3+i*.37)%1);});
    headGeo.attributes.position.needsUpdate=true;}};
});

/* ---------- 04 셰이더: 도메인 워핑 유체 ---------- */
FX.shader=three3d('fx-shader',(r,w,h)=>{
  r.setPixelRatio(Math.min(1.25,Math.max(.5,(devicePixelRatio||1)*scale)));r.setSize(w,h,false);
  const scene=new THREE.Scene(),camera=new THREE.OrthographicCamera(-1,1,1,-1,0,1);
  const u={uT:{value:0},uM:{value:new THREE.Vector2(.5,.5)},uRes:{value:new THREE.Vector2(w,h)}};
  scene.add(new THREE.Mesh(new THREE.PlaneGeometry(2,2),new THREE.ShaderMaterial({uniforms:u,
    vertexShader:`varying vec2 vUv;void main(){vUv=uv;gl_Position=vec4(position.xy,0.,1.);}`,
    fragmentShader:`precision highp float;uniform float uT;uniform vec2 uM;uniform vec2 uRes;varying vec2 vUv;
      float hash(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
      float noise(vec2 p){vec2 i=floor(p),f=fract(p);vec2 u=f*f*(3.-2.*f);return mix(mix(hash(i),hash(i+vec2(1,0)),u.x),mix(hash(i+vec2(0,1)),hash(i+vec2(1,1)),u.x),u.y);}
      float fbm(vec2 p){float v=0.,a=.5;mat2 m=mat2(1.6,1.2,-1.2,1.6);for(int i=0;i<5;i++){v+=a*noise(p);p=m*p;a*=.5;}return v;}
      void main(){float asp=uRes.x/uRes.y;vec2 p=vUv*vec2(asp,1.)*2.4;vec2 m=uM*vec2(asp,1.)*2.4;float t=uT*.13;
        vec2 q=vec2(fbm(p+t),fbm(p+vec2(5.2,1.3)-t));
        float dm=length(p-m);vec2 pull=(m-p)*.9*exp(-dm*1.4);
        vec2 r=vec2(fbm(p+3.*q+vec2(1.7,9.2)+t*1.3+pull),fbm(p+3.*q+vec2(8.3,2.8)-t+pull));
        float f=fbm(p+3.*r);
        vec3 navy=vec3(.025,.10,.20),blue=vec3(.086,.467,.773),sky=vec3(.29,.64,.89),ice=vec3(.88,.95,1.);
        vec3 col=mix(navy,blue,clamp(f*f*2.4,0.,1.));col=mix(col,sky,clamp(length(q)*.95-.25,0.,1.));
        col=mix(col,ice,clamp(pow(r.x,3.)*1.8,0.,1.)*.75);col*=.7+.55*f;col+=vec3(.1,.25,.4)*exp(-dm*2.5)*.6;
        col*=1.-.45*length(vUv-.5);gl_FragColor=vec4(col,1.);}`})));
  const mm=new THREE.Vector2(.5,.5);
  return{scene,camera,update(dt,t){u.uT.value=t;const tx=live()?M.x/W:.5+Math.sin(t*.4)*.25,ty=live()?1-M.y/H:.5+Math.cos(t*.3)*.2;mm.x+=(tx-mm.x)*.05;mm.y+=(ty-mm.y)*.05;u.uM.value.copy(mm);}};
});

/* ---------- 05 잉크 유체: 컬 노이즈 입자 ---------- */
(()=>{const cv=document.querySelector('#fx-ink canvas'),g=cv.getContext('2d');const P=[];const n=4000;
  const sp=()=>({x:Math.random()*W,y:Math.random()*H,vx:0,vy:0,life:Math.random()*400,h:190+Math.random()*30,l:55+Math.random()*30});
  for(let i=0;i<n;i++)P.push(sp());
  const psi=(x,y,t)=>Math.sin(x*.004+t*.3)*Math.cos(y*.005-t*.2)+.8*Math.sin((x+y)*.003+t*.15)+.35*Math.cos(x*.009-y*.007+t*.4);
  let mvx=0,mvy=0,first=true;
  FX.ink=loop((dt,t)=>{if(first){g.fillStyle='#061A31';g.fillRect(0,0,W,H);first=false;}
    g.globalCompositeOperation='source-over';g.fillStyle='rgba(6,26,49,.05)';g.fillRect(0,0,W,H);g.globalCompositeOperation='lighter';
    mvx=mvx*.85+(M.vx||0)*.15;mvy=mvy*.85+(M.vy||0)*.15;M.vx=0;M.vy=0;const ml=live();
    for(const p of P){const e=1;const cx=(psi(p.x,p.y+e,t)-psi(p.x,p.y-e,t))/(2*e),cy=-(psi(p.x+e,p.y,t)-psi(p.x-e,p.y,t))/(2*e);
      p.vx=p.vx*.9+cx*90;p.vy=p.vy*.9+cy*90;
      if(ml){const dx=p.x-M.x,dy=p.y-M.y,d2=dx*dx+dy*dy;if(d2<22000){const f=1-d2/22000;p.vx+=mvx*f*.9+dx*.02*f;p.vy+=mvy*f*.9+dy*.02*f;}}
      const ox=p.x,oy=p.y;p.x+=p.vx*dt*3;p.y+=p.vy*dt*3;p.life--;
      if(p.x<0||p.x>W||p.y<0||p.y>H||p.life<0){Object.assign(p,sp(),{life:200+Math.random()*300});continue;}
      g.strokeStyle=`hsla(${p.h},95%,${p.l}%,.75)`;g.lineWidth=1.7;g.beginPath();g.moveTo(ox,oy);g.lineTo(p.x,p.y);g.stroke();}});
  const st=FX.ink.start;FX.ink.start=()=>{first=true;st();};})();

/* ---------- 06 물방울: 굴절 렌더링 ---------- */
(()=>{const cv=document.querySelector('#fx-drops canvas'),g=cv.getContext('2d');
  const mk=()=>{const c=document.createElement('canvas');c.width=W;c.height=H;return c;};
  const base=mk(),blur=mk(),sharp=mk(),flip=mk(),mask=mk(),tmp=mk(),micro=mk();let ready=false,microReady=false;
  function procedural(c){const x=c.getContext('2d');const gr=x.createLinearGradient(0,0,0,H);gr.addColorStop(0,'#071225');gr.addColorStop(1,'#0b2a4d');x.fillStyle=gr;x.fillRect(0,0,W,H);
    const cols=['#2DC0E8','#4BA3E3','#9FD0F3','#1677C5','#ffd28a'];for(let i=0;i<80;i++){const r=20+Math.random()*80,px=Math.random()*W,py=250+Math.random()*650;const rg=x.createRadialGradient(px,py,0,px,py,r);rg.addColorStop(0,cols[i%5]);rg.addColorStop(1,'transparent');x.globalAlpha=.6;x.fillStyle=rg;x.beginPath();x.arc(px,py,r,0,7);x.fill();}x.globalAlpha=1;}
  function build(img){const b=base.getContext('2d');
    if(img){const s=Math.max(W/img.width,H/img.height),w=img.width*s,h=img.height*s;b.drawImage(img,(W-w)/2,(H-h)/2,w,h);}else procedural(base);
    const bl=blur.getContext('2d');bl.filter='blur(20px) brightness(.72)';bl.drawImage(base,-40,-40,W+80,H+80);bl.filter='none';bl.fillStyle='rgba(6,26,49,.25)';bl.fillRect(0,0,W,H);
    const sh=sharp.getContext('2d');sh.filter='blur(3px)';sh.drawImage(base,0,0);
    const f=flip.getContext('2d');f.translate(W,H);f.scale(-1,-1);f.filter='blur(2px) brightness(1.25) saturate(1.3)';f.drawImage(base,0,0);ready=true;}
  // 배경 사진은 --asset __RAIN=사진경로 로 넣는다. 없으면 사진 없이 그린다
  if(!window.__RAIN){build(null);}else{const img=new Image();img.onload=()=>build(img);img.onerror=()=>build(null);img.src=window.__RAIN;}
  const D=[];const add=(x,y,r)=>D.push({x,y,r,vy:0,slide:false,seed:Math.random()*10});
  for(let i=0;i<100;i++)add(Math.random()*W,Math.random()*H,Math.pow(Math.random(),2.2)*24+3);
  for(let i=0;i<5;i++)add(250+Math.random()*1100,180+Math.random()*560,60+Math.random()*55);
  function drop(c,x,y,r){c.save();c.beginPath();c.ellipse(x,y,r,r*1.06,0,0,7);c.clip();const s=r*5.5;c.drawImage(flip,W-x-s/2,H-y-s/2,s,s,x-r,y-r*1.06,r*2,r*2.12);
    const gr=c.createRadialGradient(x-r*.15,y-r*.25,r*.2,x,y,r*1.08);gr.addColorStop(0,'rgba(255,255,255,0)');gr.addColorStop(.7,'rgba(0,0,0,0)');gr.addColorStop(1,'rgba(0,0,0,.55)');c.fillStyle=gr;c.fillRect(x-r,y-r*1.1,r*2,r*2.2);c.restore();
    c.fillStyle='rgba(255,255,255,.9)';c.beginPath();c.ellipse(x-r*.35,y-r*.42,Math.max(.6,r*.16),Math.max(.4,r*.09),-.6,0,7);c.fill();
    if(r>8){const cg=c.createRadialGradient(x+r*.1,y+r*.62,0,x+r*.1,y+r*.62,r*.55);cg.addColorStop(0,'rgba(255,255,255,.32)');cg.addColorStop(1,'rgba(255,255,255,0)');c.fillStyle=cg;c.beginPath();c.ellipse(x+r*.1,y+r*.62,r*.55,r*.3,0,0,7);c.fill();}}
  const mc=mask.getContext('2d'),tc=tmp.getContext('2d');
  FX.drops=loop(()=>{if(!ready)return;
    if(!microReady){const m=micro.getContext('2d');for(let i=0;i<1200;i++)drop(m,Math.random()*W,Math.random()*H,Math.random()*2.6+.6);microReady=true;}
    mc.globalCompositeOperation='destination-out';mc.fillStyle='rgba(0,0,0,.006)';mc.fillRect(0,0,W,H);mc.globalCompositeOperation='source-over';
    if(D.filter(d=>d.r>50).length<4&&Math.random()<.01)add(250+Math.random()*1100,150+Math.random()*560,55+Math.random()*60);
    if(D.length<150&&Math.random()<.12)add(Math.random()*W,Math.random()*H,Math.pow(Math.random(),2)*15+3);
    if(live()&&Math.random()<.35)add(M.x+(Math.random()-.5)*60,M.y+(Math.random()-.5)*60,Math.random()*10+5);
    for(const d of D){if(!d.slide&&d.r>12&&Math.random()<.0015*(Math.min(d.r,30)/12)*(d.r>50?.12:1))d.slide=true;
      if(d.slide){d.vy=Math.min(d.vy+.12,1.5+d.r*.05);d.y+=d.vy;d.x+=Math.sin(d.y*.04+d.seed)*.35;d.r*=.9993;
        mc.strokeStyle='#fff';mc.lineCap='round';mc.lineWidth=d.r*1.3;mc.beginPath();mc.moveTo(d.x,d.y-d.vy*2-d.r*.3);mc.lineTo(d.x,d.y);mc.stroke();
        if(Math.random()<.06)D.push({x:d.x+(Math.random()-.5)*d.r*.4,y:d.y-d.r*1.2,r:d.r*(.12+Math.random()*.15),vy:0,slide:false,seed:0});
        for(const o of D){if(o===d||o.dead)continue;const dx=o.x-d.x,dy=o.y-d.y;if(dx*dx+dy*dy<(d.r+o.r*.7)**2){const nr=Math.min(140,Math.sqrt(d.r*d.r+o.r*o.r));if(o.r>d.r){o.r=nr;d.dead=true;break;}d.r=nr;o.dead=true;}}
        if(d.y-d.r>H)d.dead=true;}}
    for(let i=D.length-1;i>=0;i--)if(D[i].dead||D[i].r<1.2)D.splice(i,1);
    g.drawImage(blur,0,0);tc.globalCompositeOperation='source-over';tc.clearRect(0,0,W,H);tc.drawImage(sharp,0,0);tc.globalCompositeOperation='destination-in';tc.drawImage(mask,0,0);
    g.drawImage(tmp,0,0);g.drawImage(micro,0,0);for(const d of D)drop(g,d.x,d.y,d.r);});})();

/* ---------- 07 3D 막대 도시 (예시 데이터) ---------- */
(()=>{const cats=['사업 A','사업 B','사업 C','사업 D','사업 E'],years=['2022','2023','2024','2025','2026'];
  const colors=['#0B2A4D','#123F6E','#1677C5','#4BA3E3','#9FD0F3'];
  const vals=[[42,48,55,61,70],[30,36,33,41,47],[55,58,66,72,81],[18,24,31,39,52],[25,27,29,34,38]];
  document.getElementById('barsLegend').innerHTML=cats.map((c,i)=>`<div><i style="background:${colors[i]}"></i>${c}</div>`).join('');
  let mode=0;document.querySelectorAll('#barsView button').forEach(b=>b.onclick=()=>{mode=+b.dataset.v;document.querySelectorAll('#barsView button').forEach(x=>x.classList.toggle('on',x===b));});
  const tipEl=document.getElementById('tip3d');
  FX.bars=three3d('fx-bars',(r,w,h,host)=>{
    const scene=new THREE.Scene(),camera=new THREE.PerspectiveCamera(40,w/h,.1,200);camera.position.set(14,10,14);
    scene.add(new THREE.HemisphereLight(0xffffff,0xc9d8ea,.75));const dl=new THREE.DirectionalLight(0xffffff,.85);dl.position.set(6,14,9);scene.add(dl);
    const grid=new THREE.GridHelper(14,14,0xb8c6da,0xdfe6f0);scene.add(grid);
    const geo=new THREE.BoxGeometry(.9,1,.9);geo.translate(0,.5,0);const bars=[];
    cats.forEach((c,i)=>years.forEach((y,j)=>{const mat=new THREE.MeshStandardMaterial({color:C(colors[i]),roughness:.35,metalness:.1,emissive:C('#000000')});
      const m=new THREE.Mesh(geo,mat);m.position.set((i-2)*1.7,0,(j-2)*1.7);m.scale.y=.001;m.userData={i,j,h:vals[i][j]/12,v:vals[i][j],delay:(i+j)*.09};scene.add(m);bars.push(m);}));
    const ray=new THREE.Raycaster(),nd=new THREE.Vector2();let hover=null,hp=null;
    host.addEventListener('pointermove',e=>{const rc=host.getBoundingClientRect();nd.x=(e.clientX-rc.left)/rc.width*2-1;nd.y=-((e.clientY-rc.top)/rc.height*2-1);hp=toStage(e.clientX,e.clientY);});
    host.addEventListener('pointerleave',()=>{hp=null;});
    const ease=x=>{const c1=1.70158,c3=c1+1;return 1+c3*Math.pow(x-1,3)+c1*Math.pow(x-1,2);};
    const camT=new THREE.Vector3();let t0=0;
    return{scene,camera,onStart(){t0=-1;},update(dt,t){if(t0<0)t0=t;const k=t-t0;
      bars.forEach(b=>{const p=Math.min(1,Math.max(0,(k-.3-b.userData.delay)/1.1));b.scale.y=Math.max(.001,b.userData.h*ease(p));});
      if(mode===0)camT.set(Math.cos(t*.25)*17,9,Math.sin(t*.25)*17);else if(mode===1)camT.set(0,5,19);else camT.set(.01,24,.6);
      camera.position.lerp(camT,.05);camera.lookAt(0,2.2,0);
      if(hp){ray.setFromCamera(nd,camera);const hit=ray.intersectObjects(bars)[0];const o=hit&&hit.object;
        if(o!==hover){if(hover)hover.material.emissive.set(0x000000);hover=o;if(o)o.material.emissive.set(0x1d4f88);}
        if(o){tipEl.innerHTML=`${cats[o.userData.i]} · ${years[o.userData.j]}<br><b>${o.userData.v}</b> (예시 값)`;tipEl.style.left=hp.x+'px';tipEl.style.top=hp.y+'px';tipEl.classList.add('on');}else tipEl.classList.remove('on');}
      else{if(hover){hover.material.emissive.set(0x000000);hover=null;}tipEl.classList.remove('on');}}};
  });})();

/* ---------- 08 입자 메시지: 글자 샘플링 ---------- */
(()=>{const cv=document.querySelector('#fx-words canvas'),g=cv.getContext('2d');const n=2600,P=[];
  for(let i=0;i<n;i++)P.push({x:Math.random()*W,y:Math.random()*H,vx:0,vy:0,tx:W/2,ty:H/2,s:Math.random()});
  const words=['꿈','성장','미래','함께'];const cache={};let wi=0,lastSwitch=0,manual=0;
  function sample(word){if(cache[word])return cache[word];const c=document.createElement('canvas');c.width=W;c.height=H;const x=c.getContext('2d');
    let fs=word.length===1?440:340;x.font=`900 ${fs}px Pretendard, sans-serif`;const mw=x.measureText(word).width;fs=Math.min(fs,fs*1150/mw);
    x.font=`900 ${fs}px Pretendard, sans-serif`;x.textAlign='center';x.textBaseline='middle';x.fillStyle='#fff';x.fillText(word,W/2,H*.53);
    const d=x.getImageData(0,0,W,H).data;let filled=0;for(let i=3;i<d.length;i+=16)if(d[i]>128)filled++;filled*=4;
    const step=Math.max(2,Math.sqrt(filled/n)*.95),pts=[];for(let y=0;y<H;y+=step)for(let xx=0;xx<W;xx+=step){if(d[((y|0)*W+(xx|0))*4+3]>128)pts.push([xx+(Math.random()-.5)*step*.6,y+(Math.random()-.5)*step*.6]);}
    for(let i=pts.length-1;i>0;i--){const j=Math.random()*(i+1)|0;[pts[i],pts[j]]=[pts[j],pts[i]];}return cache[word]=pts;}
  function setWord(i){wi=i;const pts=sample(words[i]);P.forEach((p,k)=>{const q=pts[k%pts.length];p.tx=q[0];p.ty=q[1];p.vx+=(Math.random()-.5)*30;p.vy+=(Math.random()-.5)*30;});
    document.querySelectorAll('#wordSeg button').forEach((b,k)=>b.classList.toggle('on',k===i));}
  document.querySelectorAll('#wordSeg button').forEach(b=>b.onclick=()=>{manual=performance.now();setWord(+b.dataset.w);lastSwitch=performance.now()/1000;});
  const lp=loop((dt,t)=>{if(t-lastSwitch>4&&performance.now()-manual>8000){lastSwitch=t;setWord((wi+1)%words.length);}
    g.globalCompositeOperation='source-over';g.fillStyle='rgba(6,26,49,.3)';g.fillRect(0,0,W,H);g.globalCompositeOperation='lighter';
    const ml=live(),R2=150*150;
    for(const p of P){p.vx=p.vx*.84+(p.tx-p.x)*.06;p.vy=p.vy*.84+(p.ty+Math.sin(t*2+p.s*12)*1.5-p.y)*.06;
      if(ml){const dx=p.x-M.x,dy=p.y-M.y,d2=dx*dx+dy*dy;if(d2<R2&&d2>1){const d=Math.sqrt(d2),f=(1-d/150)*7;p.vx+=dx/d*f;p.vy+=dy/d*f;}}
      p.x+=p.vx;p.y+=p.vy;const hue=200+(p.x/W)*20,li=p.s>.93?92:58+p.s*20;g.fillStyle=`hsla(${hue|0},95%,${li|0}%,.9)`;const s=p.s>.93?3:2.2;g.fillRect(p.x-s/2,p.y-s/2,s,s);}});
  FX.words={start(){const go2=()=>{lastSwitch=0;setWord(wi);lp.start();};(document.fonts&&document.fonts.load?document.fonts.load('900 100px Pretendard').catch(()=>{}):Promise.resolve()).then(go2);},stop(){lp.stop();}};})();

/* ---------- 09 빛의 터널 ---------- */
FX.warp=three3d('fx-warp',(r,w,h)=>{
  const scene=new THREE.Scene(),camera=new THREE.PerspectiveCamera(70,w/h,.1,400);camera.position.set(0,0,5);
  const n=4500,pos=new Float32Array(n*6),col=new Float32Array(n*6),S=[];
  for(let i=0;i<n;i++){const a=Math.random()*Math.PI*2,rad=5+Math.random()*7;S.push({a,rad,z:-Math.random()*220,len:1+Math.random()*3,c:Math.random()<.18?C('#ffffff'):(Math.random()<.5?C('#4BA3E3'):C('#2DC0E8'))});}
  const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.BufferAttribute(pos,3));g.setAttribute('color',new THREE.BufferAttribute(col,3));
  scene.add(new THREE.LineSegments(g,new THREE.LineBasicMaterial({vertexColors:true,transparent:true,blending:THREE.AdditiveBlending,depthWrite:false})));
  const rings=[];for(let i=0;i<26;i++){const pts=new THREE.EllipseCurve(0,0,12.5,12.5,0,Math.PI*2).getPoints(90).map(p=>new THREE.Vector3(p.x,p.y,0));
    const m=new THREE.LineLoop(new THREE.BufferGeometry().setFromPoints(pts),new THREE.LineBasicMaterial({color:C('#1677C5'),transparent:true,opacity:.5,blending:THREE.AdditiveBlending,depthWrite:false}));m.position.z=-i*8.5;scene.add(m);rings.push(m);}
  let look=new THREE.Vector2();
  return{scene,camera,update(dt,t){const speed=38+Math.sin(t*.6)*16;
    for(let i=0;i<n;i++){const s=S[i];s.z+=speed*dt;if(s.z>6)s.z-=226;const tw=s.a+t*.08;const x=Math.cos(tw)*s.rad,y=Math.sin(tw)*s.rad,L=s.len*speed*.06;
      const k=i*6;pos[k]=x;pos[k+1]=y;pos[k+2]=s.z;pos[k+3]=x;pos[k+4]=y;pos[k+5]=s.z-L;
      const fade=Math.max(0,1-Math.abs(s.z)/220);col[k]=s.c.r*fade;col[k+1]=s.c.g*fade;col[k+2]=s.c.b*fade;col[k+3]=0;col[k+4]=0;col[k+5]=0;}
    g.attributes.position.needsUpdate=true;g.attributes.color.needsUpdate=true;
    rings.forEach(m=>{m.position.z+=speed*dt*.6;if(m.position.z>6)m.position.z-=221;m.material.opacity=Math.max(0,.55*(1-Math.abs(m.position.z)/220));m.rotation.z=t*.1;});
    look.x+=((live()?M.nx:Math.sin(t*.3)*.3)-look.x)*.04;look.y+=((live()?M.ny:0)-look.y)*.04;
    camera.lookAt(look.x*8,-look.y*5,-50);camera.rotation.z=Math.sin(t*.25)*.08;}};
});

/* ---------- 10 형태 모핑 ---------- */
(()=>{let api=null;const shapesN=5;
  document.querySelectorAll('#morphSeg button').forEach(b=>b.onclick=()=>{if(api)api.to(+b.dataset.m,true);});
  FX.morph=three3d('fx-morph',(r,w,h)=>{
    const scene=new THREE.Scene(),camera=new THREE.PerspectiveCamera(45,w/h,.1,200);camera.position.set(0,0,19);
    const n=9000,cur=new Float32Array(n*3),from=new Float32Array(n*3),dl=new Float32Array(n);for(let i=0;i<n;i++)dl[i]=Math.random()*.45;
    const shapes=[];
    let a=new Float32Array(n*3);for(let i=0;i<n;i++){const k=i+.5,phi=Math.acos(1-2*k/n),th=Math.PI*(1+Math.sqrt(5))*k,R=5.2;a[i*3]=R*Math.sin(phi)*Math.cos(th);a[i*3+1]=R*Math.cos(phi);a[i*3+2]=R*Math.sin(phi)*Math.sin(th);}shapes.push(a);
    a=new Float32Array(n*3);for(let i=0;i<n;i++){const f=i%6,u=Math.random()*2-1,v=Math.random()*2-1,s=3.6;const p=[[1,u,v],[-1,u,v],[u,1,v],[u,-1,v],[u,v,1],[u,v,-1]][f];a[i*3]=p[0]*s;a[i*3+1]=p[1]*s;a[i*3+2]=p[2]*s;}shapes.push(a);
    a=new Float32Array(n*3);for(let i=0;i<n;i++){const t=i/n*Math.PI*2,rr=Math.cos(3*t)+2.2,j=()=>(Math.random()-.5)*.55;a[i*3]=(rr*Math.cos(2*t))*2+j();a[i*3+1]=(rr*Math.sin(2*t))*2+j();a[i*3+2]=-Math.sin(3*t)*2.2+j();}shapes.push(a);
    a=new Float32Array(n*3);for(let i=0;i<n;i++){const st=i%3,y=(i/n)*13-6.5,an=y*1.15+(st===1?Math.PI:0);let rad=2.6;if(st===2){rad*=Math.random()*2-1;}a[i*3]=Math.cos(an)*rad+(st<2?(Math.random()-.5)*.3:0);a[i*3+1]=y;a[i*3+2]=Math.sin(an)*rad;}shapes.push(a);
    a=new Float32Array(n*3);const gs=95;for(let i=0;i<n;i++){const gx=(i%gs)/(gs-1)*2-1,gz=Math.floor(i/gs)/(gs-1)*2-1;a[i*3]=gx*7.5;a[i*3+2]=gz*7.5;a[i*3+1]=0;}shapes.push(a);
    cur.set(shapes[0]);from.set(shapes[0]);
    const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.BufferAttribute(cur,3));
    const rr=new Float32Array(n);for(let i=0;i<n;i++)rr[i]=Math.random();g.setAttribute('aR',new THREE.BufferAttribute(rr,1));
    const mat=new THREE.ShaderMaterial({transparent:true,depthWrite:false,blending:THREE.AdditiveBlending,uniforms:{uT:{value:0}},
      vertexShader:`attribute float aR;varying float vY;varying float vR;uniform float uT;void main(){vY=position.y;vR=aR;vec4 mv=modelViewMatrix*vec4(position,1.);gl_PointSize=(1.4+aR*1.8)*(60./-mv.z)*(1.+.3*sin(uT*3.+aR*40.));gl_Position=projectionMatrix*mv;}`,
      fragmentShader:`varying float vY;varying float vR;void main(){float d=length(gl_PointCoord-.5);if(d>.5)discard;float a=smoothstep(.5,0.,d);vec3 c=mix(vec3(.086,.467,.773),vec3(.62,.82,.95),clamp(vY*.09+.5,0.,1.));c=mix(c,vec3(1.),step(.96,vR)*.8);gl_FragColor=vec4(c,a*.85);}`});
    const pts=new THREE.Points(g,mat);scene.add(pts);
    let target=0,prog=1,last=0,manual=-99,ct=0;
    api={to(i,man){if(man)manual=ct;from.set(cur);target=i;prog=0;document.querySelectorAll('#morphSeg button').forEach((b,k)=>b.classList.toggle('on',k===i));}};
    const ease=x=>x<.5?4*x*x*x:1-Math.pow(-2*x+2,3)/2;
    return{scene,camera,update(dt,t){ct=t;mat.uniforms.uT.value=t;
      if(prog>=1&&t-last>3.5&&t-manual>8){last=t;api.to((target+1)%shapesN);}
      if(prog<1){prog=Math.min(1,prog+dt/1.9);const T=shapes[target];for(let i=0;i<n;i++){const e=ease(Math.min(1,Math.max(0,(prog-dl[i])/(1-.45))));const k=i*3;
        cur[k]=from[k]+(T[k]-from[k])*e;cur[k+1]=from[k+1]+(T[k+1]-from[k+1])*e;cur[k+2]=from[k+2]+(T[k+2]-from[k+2])*e;}
        if(target===4){}g.attributes.position.needsUpdate=true;if(prog>=1)last=t;}
      if(target===4&&prog>=1){const T=shapes[4];for(let i=0;i<n;i++){const k=i*3;cur[k+1]=Math.sin(T[k]*.8+t*1.6)*Math.cos(T[k+2]*.8+t*1.2)*1.3;}g.attributes.position.needsUpdate=true;}
      pts.rotation.y+=dt*.25;pts.rotation.x+=((live()?M.ny*.6:.25)-pts.rotation.x)*.04;pts.rotation.z+=((live()?-M.nx*.3:0)-pts.rotation.z)*.04;}};
  });})();

/* ---------- 11 맺음말: 생애 경로 빛 + STEP 순차 등장 ---------- */
(()=>{const g=document.getElementById('lifeDots'),NS='http://www.w3.org/2000/svg';
  for(let i=0;i<6;i++){const c=document.createElementNS(NS,'circle');c.setAttribute('r',i%2?4:6);c.setAttribute('fill',i%2?'#9FD0F3':'#ffffff');
    const am=document.createElementNS(NS,'animateMotion');am.setAttribute('dur','6s');am.setAttribute('repeatCount','indefinite');am.setAttribute('begin',(-i)+'s');
    const mp=document.createElementNS(NS,'mpath');mp.setAttribute('href','#life');am.appendChild(mp);c.appendChild(am);g.appendChild(c);}
  const steps=['st1','st2','st3'].map(id=>document.getElementById(id));let tm=[];
  FX.end={start(){steps.forEach(s=>s.classList.remove('on'));tm=steps.map((s,i)=>setTimeout(()=>s.classList.add('on'),1200+i*900));},stop(){tm.forEach(clearTimeout);}};})();

/* 시작 */
window.__go=n=>activate(n);
const h0=parseInt((location.hash||'').slice(1),10);
activate(isNaN(h0)?0:h0-1);
})();
