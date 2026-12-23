const $ = id=>document.getElementById(id);
const DATA=JSON.parse($("payload").textContent), MARK=Object.fromEntries(DATA.markers.map((m,i)=>[m,i]));
const LAST=DATA.before+DATA.after, N=DATA.markers.length, hands=['FIRST','SECOND','THIRD','FOURTH','FIFTH'];
let points, bounds, indexFrame, playing=false, ticket, tick, newClip=true;
function decode(clip) {
  let bytes = Uint8Array.from(atob(clip.payload),c=>c.charCodeAt(0)), v=new DataView(bytes.buffer);
  if(bytes.length!==(LAST+1)*N*6) throw Error("样本不完整");
  points = Array.from({length:LAST+1},(_,i)=>Array.from({length:N},(_,m)=>
    Array.from({length:3},(_,k)=>v.getInt16((i*N+m)*6+k*2,true))));
  const flat=points.flatMap((frame,i)=>frame.slice(i>DATA.before?1:0));
  const edge=(k,fn)=>fn(...flat.map(a=>a[k]));
  bounds={top:edge(2,Math.max)+166,bottom:Math.min(...points.flatMap(t=>
    ["LEFT_BIG_TOE","RIGHT_BIG_TOE","LEFT_HEEL","RIGHT_HEEL"].map(key=>t[MARK[key]][2])))-46,
    width:[0,1].map(k=>edge(k,Math.max)-edge(k,Math.min)+350),
    mid:[0,1].map(k=>(edge(k,Math.max)+edge(k,Math.min))/2)};
}
function draw(canvas,axis) {
  const ctx=canvas.getContext("2d"), W=canvas.clientWidth,H=canvas.clientHeight;
  if (!points || W<1 || H<1) return;
  const d=Math.min(devicePixelRatio||1,3);
  if(canvas.width!==Math.round(W*d)||canvas.height!==Math.round(H*d)){
    canvas.width=Math.round(W*d);canvas.height=Math.round(H*d);
  }
  ctx.setTransform(d,0,0,d,0,0); ctx.clearRect(0,0,W,H);
  const s=Math.min((H-41)/(bounds.top-bounds.bottom),(W-14)/Math.max(...bounds.width));
  const floor=(H+s*(bounds.top-bounds.bottom))/2+6, x0=W/2-s*bounds.mid[axis];
  const raw=points[indexFrame];
  const proj = ([x,y,z])=>[x0+s*(axis?y:x),floor-s*(z-bounds.bottom)];
  const K=key=>proj(raw[MARK[key]]);
  function line(pts,color,w,fill=null) {
    ctx.beginPath();pts.forEach(([x,y],i)=>i?ctx.lineTo(x,y):ctx.moveTo(x,y));ctx.strokeStyle=color;
    ctx.lineWidth=w;ctx.lineJoin='round';ctx.lineCap='round';if(fill){ctx.fillStyle=fill;ctx.fill()}ctx.stroke();
  }
  function dot([x,y],r,fill,stroke=null,lw=1){
    ctx.beginPath();ctx.arc(x,y,r,0,Math.PI*2);ctx.fillStyle=fill;ctx.fill();
    if(stroke){ctx.strokeStyle=stroke;ctx.lineWidth=lw;ctx.stroke()}
  }
  const gridColor="rgba(149,193,214,.084)",spacing=Math.max(24,s*250);
  for(let y=floor;y>8;y-=spacing)line([[0,y],[W,y]],gridColor,.75);
  for(let x=x0%spacing;x<W;x+=spacing)line([[x,0],[x,H]],gridColor,.75);
  line([[12,floor],[W-12,floor]],"#406078",1);
  const L="#a9c3e5",R="#56e5c8",trunk="#d2e2f1",width=Math.max(2.1,s*26),joint=Math.max(3,s*32);
  const neck=K("NECK"),leftEar=K("LEFT_EAR"),rightEar=K("RIGHT_EAR");
  const head=leftEar.map((a,i)=>(a+rightEar[i])/2);
  line([neck,head],trunk,width);
  dot(head,s*102,"#234359",trunk,1.6);
  line([K("LEFT_SHOULDER"),K("RIGHT_SHOULDER"),K("RIGHT_HIP"),K("LEFT_HIP"),K("LEFT_SHOULDER")],"#9cb9cb",width*.78,"#496d8a30");
  line([neck,K("MID_HIP")],"#89a6b896",width*.53);
  dot(K("NOSE"),1.95,trunk);dot(neck,2.5,trunk);
  if(axis)for(const k of ["LEFT_EYE","RIGHT_EYE"])dot(K(k),1.7,trunk);
  for(const [prefix,color] of [["LEFT_",L],["RIGHT_",R]]){
    const P=key=>K(prefix+key);
    const leg=["HIP","KNEE","ANKLE"],arm=["SHOULDER","ELBOW","WRIST"];
    line(leg.map(P),color,width);line(arm.map(P),color,width);
    line(["ANKLE","HEEL","BIG_TOE","SMALL_TOE","ANKLE"].map(P),color,width*.57);
    for (const finger of hands){
      const js=(finger==="FIRST"?["CMC","MCP","IP","DISTAL"]:["MCP","PIP","DIP","DISTAL"]);
      line([P("WRIST"),...js.map(j=>P(finger+"_FINGER_"+j))],color,Math.max(1,s*9));
    }
    for(const k of [...leg,...arm])dot(P(k),joint,color,"#102538",1);
  }
  if(indexFrame<=DATA.before) {
    const [x,y]=K("BALL"), r=s*119;
    dot([x,y],r,"#ffa450ec","#ffc183",1);
    ctx.save();ctx.translate(x,y);ctx.rotate(-0.55);
    ctx.strokeStyle="#66391b";ctx.lineWidth=Math.max(.9,r*.075);
    ctx.beginPath();ctx.moveTo(0,-r);ctx.lineTo(0,r);ctx.moveTo(-r,0);ctx.lineTo(r,0);
    for(let a of [-1,1]){ctx.moveTo(a*r*.72,-r*.69);ctx.quadraticCurveTo(a*r*.02,0,a*r*.72,r*.69)}
    ctx.stroke();ctx.restore();
  }
}
function paint(){
  draw($("front"),1);draw($("side"),0);
  $("seek").value=indexFrame;
  const p=100*indexFrame/LAST;
  $("seek").style.background="linear-gradient(90deg,#62e5cc "+p+"%,#3c566c "+p+"%)";
  $("frame").textContent=(indexFrame+1)+" / "+(LAST+1)+" 帧";
}
function playback(on) {
  playing=on;cancelAnimationFrame(ticket);
  $("play").setAttribute("aria-label",on?"暂停":"播放");
  $("play").innerHTML='<svg width="20" height="20" viewBox="0 0 24 24" fill="currentColor"><path d="'+
    (on?'M5 4h5v16H5zM14 4h5v16h-5z':'M7 3 21 12 7 21z')+'"/></svg>';
  if(on){
    if(newClip||indexFrame>=LAST) indexFrame=0;
    newClip=false;
    tick=performance.now()-indexFrame*1000/(DATA.hz*Number($("speed").value));
    ticket=requestAnimationFrame(update);
  }
}
function update(now){
  if(!playing)return;
  const current=Math.floor(Math.max(0,now-tick)*DATA.hz*Number($("speed").value)/1000);
  if(current!==indexFrame){indexFrame=Math.min(current,LAST);paint()}
  if(current>=LAST)playback(false);else ticket=requestAnimationFrame(update);
}
function toFrame(n){playback(false);newClip=false;indexFrame=Math.max(0,Math.min(LAST,n));paint()}
$("seek").max=LAST;
$("seek").oninput=()=>toFrame(Number($("seek").value));
$("prevFrame").onclick=()=>toFrame(indexFrame-1);
$("nextFrame").onclick=()=>toFrame(indexFrame+1);
$("anchor").onclick=()=>toFrame(DATA.before);
$("play").onclick=()=>playback(!playing);
$("speed").onchange=()=>{if(playing)playback(true)};
new ResizeObserver(paint).observe($("views"));
document.addEventListener("keydown",e=>{
  if($("details").open||e.target.closest("textarea,input,button,select")||e.ctrlKey||e.altKey||e.metaKey)return;
  if(e.key===" "){e.preventDefault();playback(!playing)}
  else if(["ArrowRight","ArrowLeft"].includes(e.key)){e.preventDefault();toFrame(indexFrame+(e.key==="ArrowRight"?1:-1))}
});
