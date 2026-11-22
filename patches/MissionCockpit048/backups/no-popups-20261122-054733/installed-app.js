'use strict';
const $ = id => document.getElementById(id);
const escapeHtml = s => String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
let state=null, view='command', mapStyle='iso', selectedTrace=null, observationNotes=[], approvals=[], lastQwen=null;
let busy=false, uploadedPreviewURL=null, photoWorld=null, worldMode='sim', photoLayout='iso';
let orbitCamera={yaw:45,pitch:40,zoom:1},orbitPointer=null,showPhotoPoints=false;
let photoWalk={sceneToken:null,start:null,startOrigin:null,targetPoint:null,waypoints:[],capture:null,route:null,progress:null};
const ACTIONS=['Turn left','Turn right','Move forward','Pick up','Drop','Toggle gate','Done','Wait one step'];
const roleIcons=['◎','⌖','◇','⬡','▣','▤'];
function toast(message,error=false){const t=$('toast');t.textContent=message;t.className='visible'+(error?' error':'');clearTimeout(toast.timer);toast.timer=setTimeout(()=>t.className='',4600)}
async function api(path,payload){
 const options=payload===undefined?{}:{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)};
 const res=await fetch(path,options);let data={};try{data=await res.json()}catch(e){throw Error('Server did not return valid JSON')}
 if(!res.ok)throw Error(data.error||'HTTP '+res.status);return data;
}
async function operation(fn){if(busy)return;busy=true;try{await fn()}catch(e){toast(e.message||String(e),true)}finally{busy=false}}
function download(name,content,mime='text/plain'){const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([content],{type:mime}));a.download=name;document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(a.href),1000)}
function selectPage(page){
 view=page;
 document.querySelectorAll('[data-page]').forEach(n=>n.classList.toggle('active',n.dataset.page===page));
 document.querySelectorAll('.view').forEach(n=>n.classList.toggle('active',n.id==='page-'+page));
 const titles={command:'Command Center',mesh:'Six-Agent Mesh',detective:'Mechanism Detective',visual:'Visual Copilot',steward:'Evidence Steward'};
 $('crumb-title').textContent=titles[page]||page;
 if(page==='command'||page==='visual'){requestAnimationFrame(drawAll)}
 if(page==='mesh')renderMesh();
 if(page==='detective')refreshDiagnosis();
 if(page==='steward'&&!$('evidence-results').children.length)queryEvidence();
}
async function fetchState(){
 state=await api('/api/state');renderState(state);
}
function updateStatus(s){
 const q=s.integration?.qwen||{};
 const connected=!!q.connected;
 const current=q.state||'starting';
 const gettingReady=['starting','warming','retrying'].includes(current);
 const label=connected?'ONLINE':gettingReady?'AUTO STARTING':current==='needs_setup'?'SETUP NEEDED':current==='port_conflict'?'PORT CONFLICT':'UNAVAILABLE';
 $('side-qwen').textContent=label;
 $('side-qwen-dot').className='dot '+(connected?'green':'amber');
 $('visual-qwen').textContent=connected?'● QWEN CONNECTED':gettingReady?'◌ QWEN AUTO STARTING':'○ QWEN '+label;
 const box=$('qwen-supervisor');
 if(box){box.textContent=connected?('✓ Automatic Qwen3-VL service ready. '+(q.model||'')):(qwenStatusText(q));}
 $('ask-qwen').disabled=!connected;
 $('header-hashes').textContent=s.evidence.verified_files+'/39';
}
function qwenStatusText(q){return 'Automatic model service ['+(q.state||'starting')+']: '+(q.detail||'Preparing local Qwen3-VL…')+ ' · Status refreshes automatically.';}
function renderState(s){
 const a=s.arena,m=s.metrics,p=s.pending;
 updateStatus(s);
 $('metric-status').textContent=a.success?'COMPLETE':s.stopped?'STOPPED':p?'AWAITING':'ACTIVE';
 $('metric-status').style.color=a.success?'#59e6bb':s.stopped?'#fc8a8a':'#e9f1f9';
 $('metric-sub').textContent=a.success?'Goal reached':p?'Operator approval required':'Local demo arena';
 $('metric-yaw').textContent=a.telemetry.heading_degrees+'°';
 $('metric-battery').textContent=a.telemetry.battery_percent.toFixed(1)+'%';
 $('metric-steps').textContent=String(m.executed_actions);
 $('metric-decisions').textContent=m.agent_decisions+' agent proposals';
 $('metric-gate').textContent=a.gate_open?'OPEN':a.gate_armed?'ARMED':'LOCKED';
 $('metric-gate').style.color=a.gate_open?'#65dfbd':'#f1c078';
 $('metric-gate-sub').textContent=a.gate_armed&&!a.gate_open?'Waits '+a.wait_count+'/4':'Controlled demo physics';
 $('camera-coord').textContent=`POS ${String(a.position[0]).padStart(2,'0')},${String(a.position[1]).padStart(2,'0')} · HDG ${String(a.telemetry.heading_degrees).padStart(3,'0')}°`;
 $('map-route').textContent=`Remaining route: ${Math.max(0,a.route.length-1)} cells`;
 $('scene-caption').textContent=a.telemetry.last_action;
 if(worldMode==='sim')$('visual-map-status').textContent='Position '+a.position.join(',')+' · heading '+a.telemetry.heading_degrees+'°';
 $('approve').disabled=!(p&&p.safe);
 $('batch').disabled=!(p&&p.safe&&p.source==='planner');
 if(p){
  $('proposal-pill').textContent=p.safe?'SAFETY VERIFIED':'SAFETY VETO';
  $('proposal-pill').style.color=p.safe?'#71dfbb':'#ffadb4';
  $('proposal-body').innerHTML=`<div class="proposal-major ${p.safe?'':'warning'}">${escapeHtml(p.name)}</div><div class="proposal-reason">${escapeHtml(p.reason)}</div><div class="proposal-meta">PROPOSAL BY ${escapeHtml(p.source)} · ${escapeHtml(p.safety_reason)} · ACTION ${p.action}</div>`;
 }else{
  $('proposal-pill').textContent='NO PENDING ACTION';
  $('proposal-body').innerHTML='<div class="empty-callout">Select <b>Plan next step</b> to generate a safety-checked action.</div>';
 }
 renderEvents(s.events);if(view==='mesh')renderMesh();if(view==='command'||view==='visual')drawAll();
}
function renderEvents(events){
 const target=$('event-log');if(!events.length){target.innerHTML='<div class="empty-callout">No actions recorded yet.</div>';return}
 target.innerHTML=events.slice().reverse().slice(0,16).map(e=>`<div class="event"><time>${escapeHtml(e.at)}</time><span class="etype ${escapeHtml(e.type)}">${escapeHtml(e.type)}</span><span class="desc">${escapeHtml(e.message)} <span style="color:#7395ab">${escapeHtml(e.source||'')}</span></span></div>`).join('');
}
function renderMesh(){
 const names=['Vision','Planner','Mechanism','Safety','Executor','Auditor'];
 const defaults=['Reads simulator-generated forward field, never a physical camera.','Computes waypoint routes over known simulator occupancy.','Ranks four hypotheses against frozen Research 038 fingerprints.','Vetoes blocked moves and invalid gate interactions.','Executes a command only with a one-time human approval token.','Attributes every approved simulator action; frozen evidence stays read-only.'];
 const active=state?.pending?.agents||[];
 $('mesh-grid').innerHTML=names.map((name,i)=>{
  const ag=active.find(a=>a.name===name);
  return `<div class="mesh-card"><span class="mesh-number">0${i+1} / 06</span><span class="mesh-icon">${roleIcons[i]}</span><h3>${name} Agent</h3><p>${escapeHtml(ag?.reason||defaults[i])}</p><span class="mesh-status">${escapeHtml(ag?.state||'READY / DEMO')}</span></div>`;
 }).join('');
}
// Simulator-only perspective renderer. RGB pixels are generated client-side from exact simulator geometry.
function drawCamera(a,canvasId='camera'){
 const canvas=$(canvasId),ctx=canvas.getContext('2d');if(!ctx)return;
 const w=canvas.width,h=canvas.height;
 const sky=ctx.createLinearGradient(0,0,0,h*.52);sky.addColorStop(0,'#183448');sky.addColorStop(1,'#456578');ctx.fillStyle=sky;ctx.fillRect(0,0,w,h*.52);
 const floor=ctx.createLinearGradient(0,h*.48,0,h);floor.addColorStop(0,'#263c43');floor.addColorStop(1,'#0f2432');ctx.fillStyle=floor;ctx.fillRect(0,h*.5,w,h*.5);
 ctx.fillStyle='#b4e5dd18';ctx.fillRect(0,h*.5-2,w,4);
 for(let i=1;i<=18;i++){const f=i/18, y=h*.5+f*f*h*.5;ctx.strokeStyle=`rgba(96,162,172,${.07+.06*f})`;ctx.beginPath();ctx.moveTo(0,y);ctx.lineTo(w,y);ctx.stroke()}
 const walls=new Set(a.walls.map(x=>x.join(','))),obstacles=new Set(a.obstacles.map(x=>x.join(',')));
 const [px,py]=a.position;const origin=[px+.5,py+.5],face=[-Math.PI/2,0,Math.PI/2,Math.PI][a.heading];
 const FOV=1.15;
 for(let x=0;x<w;x+=3){
  const theta=face+(x/w-.5)*FOV,dx=Math.cos(theta),dy=Math.sin(theta);let kind='wall',dist=16;
  for(let d=.04;d<17;d+=.035){const tx=Math.floor(origin[0]+dx*d),ty=Math.floor(origin[1]+dy*d),key=tx+','+ty;
   if(walls.has(key)){kind='wall';dist=d;break}
   if(obstacles.has(key)){kind='obstacle';dist=d;break}
   if(!a.gate_open&&tx===a.gate[0]&&ty===a.gate[1]){kind='gate';dist=d;break}
   if(tx===a.goal[0]&&ty===a.goal[1]){kind='goal';dist=d;break}
  }
  const effective=Math.max(.2,dist*Math.cos(theta-face)),height=Math.min(h*.94,h/(effective*.67));
  let tint=Math.max(.3,1-dist/18),r=50,g=94,b=113;
  if(kind==='obstacle'){r=91;g=139;b=156}
  if(kind==='gate'){r=222;g=165;b=69}
  if(kind==='goal'){r=239;g=74;b=87}
  const shade=(.40+.6*tint);
  ctx.fillStyle=`rgb(${Math.round(r*shade)},${Math.round(g*shade)},${Math.round(b*shade)})`;
  ctx.fillRect(x,h/2-height/2,4,height);
  if(kind==='gate'){
   ctx.fillStyle=`rgba(255,225,155,${Math.max(.15,.72-dist*.02)})`;
   if(Math.floor(x/3)%7===0)ctx.fillRect(x,h/2-height/2,1,height);
  }
  if(kind==='goal'){
   ctx.fillStyle='#ffb5a9';ctx.fillRect(x,h/2-height*.35,4,height*.7);
  }
 }
 // Lens vignetting is a canvas effect; no source camera feed exists.
 const vignette=ctx.createRadialGradient(w/2,h/2,h*.1,w/2,h/2,w*.7);
 vignette.addColorStop(0,'#0000');vignette.addColorStop(1,'#030b16af');ctx.fillStyle=vignette;ctx.fillRect(0,0,w,h);
 ctx.strokeStyle='#e3f7ee11';for(let y=0;y<h;y+=5){ctx.beginPath();ctx.moveTo(0,y+.5);ctx.lineTo(w,y+.5);ctx.stroke()}
}
function iso(x,y,sc,ox,oy){return [ox+(x-y)*sc,oy+(x+y)*sc*.46]}
function polygon(ctx,pts,fill,stroke){ctx.beginPath();pts.forEach(([x,y],i)=>i?ctx.lineTo(x,y):ctx.moveTo(x,y));ctx.closePath();ctx.fillStyle=fill;ctx.fill();if(stroke){ctx.strokeStyle=stroke;ctx.lineWidth=1;ctx.stroke()}}
function drawMap(a,canvasId='map'){
 const c=$(canvasId),ctx=c.getContext('2d');if(!ctx)return;
 const w=c.width,h=c.height;ctx.clearRect(0,0,w,h);
 ctx.fillStyle='#091c2b';ctx.fillRect(0,0,w,h);
 ctx.strokeStyle='#204456';ctx.lineWidth=.7;
 for(let i=-h;i<w+h;i+=41){ctx.beginPath();ctx.moveTo(i,0);ctx.lineTo(i+h,h);ctx.stroke();ctx.beginPath();ctx.moveTo(i+h,0);ctx.lineTo(i,h);ctx.stroke()}
 const walls=new Set(a.walls.map(v=>v.join(','))),obs=new Set(a.obstacles.map(v=>v.join(',')));
 if(mapStyle==='top'){
  const unit=Math.min((w-120)/a.width,(h-110)/a.height),left=(w-a.width*unit)/2,top=(h-a.height*unit)/2;
  for(let y=0;y<a.height;y++)for(let x=0;x<a.width;x++){
   const key=x+','+y;let fill='#1d3444';if(walls.has(key))fill='#425e70';
   if(obs.has(key))fill='#4a7783';if(x===a.gate[0]&&y===a.gate[1])fill=a.gate_open?'#376e5a':'#b17c40';
   ctx.fillStyle=fill;ctx.fillRect(left+x*unit+.6,top+y*unit+.6,unit-1.2,unit-1.2);
  }
  if(a.route.length>1){ctx.strokeStyle='#68e3db';ctx.lineWidth=2.8;ctx.beginPath();a.route.forEach(([x,y],i)=>{const xx=left+(x+.5)*unit,yy=top+(y+.5)*unit;i?ctx.lineTo(xx,yy):ctx.moveTo(xx,yy)});ctx.stroke()}
  let px=left+(a.position[0]+.5)*unit,py=top+(a.position[1]+.5)*unit;
  ctx.fillStyle='#5afbd6';ctx.beginPath();ctx.arc(px,py,unit*.38,0,2*Math.PI);ctx.fill();ctx.fillStyle='#f76d7b';ctx.beginPath();ctx.arc(left+(a.goal[0]+.5)*unit,top+(a.goal[1]+.5)*unit,unit*.4,0,2*Math.PI);ctx.fill();
  return;
 }
 const s=Math.min(28,w/39),ox=w*.50,oy=h*.12;
 // Ground and occupancy prisms sorted in painter's order.
 for(let depth=0;depth<a.width+a.height-1;depth++)for(let y=0;y<a.height;y++){
  const x=depth-y;if(x<0||x>=a.width)continue;
  const p0=iso(x,y,s,ox,oy),p1=iso(x+1,y,s,ox,oy),p2=iso(x+1,y+1,s,ox,oy),p3=iso(x,y+1,s,ox,oy);
  const key=x+','+y;let fill=(x+y)%2?'#1b3645':'#1c3948';
  if(walls.has(key))fill='#2c475a';
  if(obs.has(key))fill='#224b5e';
  if(x===a.gate[0]&&y===a.gate[1])fill=a.gate_open?'#2a705c':'#a17b41';
  polygon(ctx,[p0,p1,p2,p3],fill,'#396075');
  if(walls.has(key)||obs.has(key)||(!a.gate_open&&x===a.gate[0]&&y===a.gate[1])){
   const tall=walls.has(key)?16:obs.has(key)?12:20;
   polygon(ctx,[p3,p2,[p2[0],p2[1]-tall],[p3[0],p3[1]-tall]],'#172d40','#3b6579');
   polygon(ctx,[p1,p2,[p2[0],p2[1]-tall],[p1[0],p1[1]-tall]],x===a.gate[0]&&y===a.gate[1]?'#d8ab62':'#35546b','#567182');
   polygon(ctx,[[p0[0],p0[1]-tall],[p1[0],p1[1]-tall],[p2[0],p2[1]-tall],[p3[0],p3[1]-tall]],
     x===a.gate[0]&&y===a.gate[1]?'#e8b96f':'#4e6e81','#6c8998');
  }
 }
 if(a.route.length>1){ctx.strokeStyle='#64eee1';ctx.lineWidth=3;ctx.shadowColor='#58e5d4';ctx.shadowBlur=12;ctx.beginPath();a.route.forEach(([x,y],i)=>{const [cx,cy]=iso(x+.5,y+.5,s,ox,oy);i?ctx.lineTo(cx,cy-3):ctx.moveTo(cx,cy-3)});ctx.stroke();ctx.shadowBlur=0}
 const [gx,gy]=iso(a.goal[0]+.5,a.goal[1]+.5,s,ox,oy);
 ctx.fillStyle='#ff677c';ctx.shadowColor='#ff566c';ctx.shadowBlur=18;ctx.beginPath();ctx.arc(gx,gy-6,9,0,Math.PI*2);ctx.fill();ctx.shadowBlur=0;
 const [ax,ay]=iso(a.position[0]+.5,a.position[1]+.5,s,ox,oy);
 ctx.strokeStyle='#b8fff4';ctx.lineWidth=2;ctx.beginPath();ctx.moveTo(ax,ay-43);ctx.lineTo(ax,ay);ctx.stroke();
 ctx.shadowColor='#6dffe3';ctx.shadowBlur=22;ctx.fillStyle='#65ffe1';ctx.beginPath();ctx.arc(ax,ay-7,11,0,Math.PI*2);ctx.fill();ctx.shadowBlur=0;
 ctx.strokeStyle='#e7fffa';ctx.lineWidth=2;ctx.beginPath();ctx.arc(ax,ay-7,15,0,Math.PI*2);ctx.stroke();
 ctx.fillStyle='#b5d0db';ctx.font='bold 15px Segoe UI';ctx.fillText('CV-01',ax+18,ay-15);
 ctx.fillStyle='#ff8d92';ctx.fillText('TARGET',gx+15,gy-13);
}
function drawAll(){if(!state)return;drawCamera(state.arena);drawMap(state.arena);drawCamera(state.arena,'visual-camera');if(worldMode==='sim')drawMap(state.arena,'visual-map');else drawPhotoWorld()}
async function refreshDiagnosis(){
 try{
  const o=await api('/api/diagnose',{observations:observationNotes});
  $('posterior-bars').innerHTML=o.ranked.map(r=>`<div><div class="bar-label"><b>${escapeHtml(r.mechanism.replaceAll('_',' '))}</b><span>${(r.probability*100).toFixed(1)}%</span></div><div class="bar-bg"><div class="bar-fill" style="width:${r.probability*100}%"></div></div></div>`).join('');
  $('probe-recommend').innerHTML=`<b>Suggested information-only probe:</b> ${o.next_probe.wait} wait steps · Expected gain ${o.next_probe.expected_information_gain_bits.toFixed(3)} bits.<br><small>${escapeHtml(o.warning)}</small>`;
  $('observations').innerHTML=observationNotes.map((x,i)=>`<div>Observation ${i+1}: waited ${x.wait} steps · gate ${x.opened?'opened':'stayed closed'}</div>`).join('');
 }catch(e){toast(e.message,true)}
}
async function queryEvidence(){
 const q=$('evidence-question').value;
 try{const out=await api('/api/evidence/ask',{question:q});$('evidence-results').innerHTML=out.matches.map(r=>`<div class="claim"><b>${escapeHtml(r.claim)}</b><span>STATUS: ${escapeHtml(r.state)} · ${escapeHtml(r.limitations)}</span><small>FROZEN SOURCE: ${escapeHtml(r.source)}</small></div>`).join('')}
 catch(e){toast(e.message,true)}
}
async function loadTraces(){
 try{const r=await api('/api/visual/rows');const options=r.rows.filter(x=>['qwen_rgb_only','qwen_rgb_with_guard'].includes(x.controller));
  $('trace-select').innerHTML=options.map((x,i)=>`<option value="${i}">${escapeHtml(x.env)} · ${escapeHtml(x.controller)} · ${escapeHtml(x.seed)}</option>`).join('');selectedTrace=options;
 }catch(e){toast(e.message,true)}
}

function setMapStyle(next){
 mapStyle=next;
 for(const prefix of ['map','visual-map']){
  $(prefix+'-iso').classList.toggle('selected',next==='iso');
  $(prefix+'-top').classList.toggle('selected',next==='top');
 }
 drawAll();
}
// A qualitative image-coordinate scene diagram, NOT a top-down/metric floor plan.
function drawPhotoSemantic(){
 const canvas=$('photo-world-canvas'),ctx=canvas.getContext('2d');if(!ctx)return;
 const w=canvas.width,h=canvas.height;ctx.clearRect(0,0,w,h);
 ctx.fillStyle='#081b28';ctx.fillRect(0,0,w,h);
 // Horizontal left/center/right and estimated distance lanes; no metric axes.
 const bands=[['FAR',h*.19],['MIDDLE',h*.46],['NEAR',h*.75]];
 ctx.lineWidth=1;
 for(let i=0;i<3;i++){
   const y=h*(.10+i*.28);ctx.fillStyle=i%2?'#122d3b':'#102736';ctx.fillRect(20,y,w-40,h*.25);
   ctx.strokeStyle='#376176';ctx.strokeRect(20,y,w-40,h*.25);
   ctx.fillStyle='#75a5b5';ctx.font='bold 20px Segoe UI';ctx.fillText(['FAR / visually estimated','MIDDLE','NEAR'][i],35,y+28);
 }
 for(let i=1;i<4;i++){ctx.strokeStyle='#245163';ctx.beginPath();ctx.moveTo(i*w/4,h*.10);ctx.lineTo(i*w/4,h*.91);ctx.stroke()}
 if(!photoWorld)return;
 const nodes={};const objects=photoWorld.objects||[];
 objects.forEach((o,i)=>{
   if(!Number.isFinite(o.x)||!Number.isFinite(o.y))return; // no fabricated positions
   const depth={'far':.22,'middle':.50,'near':.78,'unknown':.50}[o.depth]||.5;
   const xx=Math.min(w-110,Math.max(110,o.x*w));const yy=h*depth+(i%3-1)*17;
   nodes[o.id]=[xx,yy];
 });
 (photoWorld.relationships||[]).forEach(r=>{
   if(!nodes[r.subject]||!nodes[r.object])return;
   const [a,b]=[nodes[r.subject],nodes[r.object]];ctx.strokeStyle='#76cdd079';ctx.lineWidth=2;
   ctx.beginPath();ctx.moveTo(a[0],a[1]);ctx.lineTo(b[0],b[1]);ctx.stroke();
 });
 objects.forEach((o,i)=>{
   if(!nodes[o.id])return;
   const [x,y]=nodes[o.id],label=o.name.slice(0,26);
   const boxW=Math.min(226,Math.max(115,label.length*11+28)),bh=51;
   ctx.fillStyle=o.confidence==='low'?'#654b2a':'#1e5860';ctx.strokeStyle=o.confidence==='low'?'#e5b868':'#78e6d6';ctx.lineWidth=2;
   ctx.beginPath();ctx.roundRect(x-boxW/2,y-bh/2,boxW,bh,10);ctx.fill();ctx.stroke();
   ctx.fillStyle='#f0ffff';ctx.font='bold 17px Segoe UI';ctx.textAlign='center';ctx.fillText(label,x,y-1);
   ctx.font='12px Segoe UI';ctx.fillStyle='#b5d4df';ctx.fillText(o.confidence.toUpperCase()+' · '+o.depth.toUpperCase(),x,y+17);ctx.textAlign='start';
 });
 const unlocated=objects.filter(o=>!Number.isFinite(o.x)||!Number.isFinite(o.y));
 if(unlocated.length||objects.length===0){
  if(Object.keys(nodes).length===0){
   // These are LABELS ONLY in a clearly separated tray; no invented x/y map positions.
   ctx.fillStyle='#102333ea';ctx.fillRect(100,h*.30,w-200,h*.44);
   ctx.strokeStyle='#66889d';ctx.lineWidth=2;ctx.strokeRect(100,h*.30,w-200,h*.44);
   ctx.font='bold 24px Segoe UI';ctx.fillStyle='#ffe4a1';ctx.textAlign='center';
   ctx.fillText(objects.length?'UNLOCATED OBJECTS · NO SPATIAL PLACEMENT':'NO USABLE OBJECTS EXTRACTED',w/2,h*.37);
   ctx.font='18px Segoe UI';ctx.fillStyle='#d7edf1';
   objects.slice(0,8).forEach((o,i)=>{const col=i%2,row=Math.floor(i/2),cx=w*(col?.68:.32),cy=h*(.445+row*.068);ctx.fillText(o.name.slice(0,34)+' · location unknown',cx,cy)});
   if(!objects.length)ctx.fillText('A scene description is available below; no map was fabricated.',w/2,h*.52);
   ctx.textAlign='start';
  }
  ctx.fillStyle='#d0eaf0';ctx.font='18px Segoe UI';ctx.textAlign='center';
  ctx.fillText('No reliable image-relative positions' + (objects.length?' for '+unlocated.length+' object(s)':''),w/2,h*.065);
  if(unlocated.length){
   ctx.fillStyle='#a2cedb';ctx.font='15px Segoe UI';
   ctx.fillText('Unlocated: '+unlocated.slice(0,5).map(o=>o.name).join(' · ').slice(0,100),w/2,h*.96);
  }
  ctx.textAlign='start';
 }
 ctx.fillStyle='#93c4ce';ctx.font='15px Segoe UI';
 ctx.fillText('LEFT OF IMAGE',27,h-19);ctx.textAlign='right';ctx.fillText('RIGHT OF IMAGE',w-27,h-19);ctx.textAlign='start';
}
// Photo spatial interpretation is illustrative ONLY. It never queries simulator occupancy.
function orbitPhoto(yawDelta,pitchDelta=0,zoomFactor=1){
 orbitCamera.yaw=(orbitCamera.yaw+yawDelta+3600)%360;
 orbitCamera.pitch=Math.min(75,Math.max(15,orbitCamera.pitch+pitchDelta));
 orbitCamera.zoom=Math.min(1.8,Math.max(.65,orbitCamera.zoom*zoomFactor));
 const status=$('photo-orbit-status');
 if(status)status.textContent=`Yaw ${Math.round(orbitCamera.yaw)}° · Tilt ${Math.round(orbitCamera.pitch)}° · Zoom ${Math.round(orbitCamera.zoom*100)}%`;
 if(worldMode==='photo'&&photoLayout==='iso')drawPhotoWorld();
}
function resetPhotoOrbit(){orbitCamera={yaw:45,pitch:40,zoom:1};orbitPhoto(0)}
function drawPhotoIsometric(){
 const canvas=$('photo-world-canvas'),ctx=canvas.getContext('2d');if(!ctx)return;
 const w=canvas.width,h=canvas.height;ctx.clearRect(0,0,w,h);
 const bg=ctx.createLinearGradient(0,0,w,h);bg.addColorStop(0,'#092c3b');bg.addColorStop(1,'#081929');ctx.fillStyle=bg;ctx.fillRect(0,0,w,h);
 const rad=Math.PI/180,az=orbitCamera.yaw*rad,el=orbitCamera.pitch*rad;
 const ca=Math.cos(az),sa=Math.sin(az),ce=Math.cos(el),se=Math.sin(el);
 const scale=276*orbitCamera.zoom;
 // This is a virtual 3D camera orbiting a conceptual board of IMAGE COORDINATES.
 // The board is not a measured floor plane: X/Z are pixel-relative annotation locations.
 const project3=(u,v,height=0)=>{
  const x=(u-.5)*2,z=(v-.5)*2;
  const horizontal=ca*x-sa*z,vertical=sa*x+ca*z;
  return [w*.5+horizontal*scale,h*.57+vertical*se*scale-height*ce*scale];
 };
 // Unbounded dashed reference plane (NOT estimated walls, dimensions or route).
 const corners=[project3(0,0),project3(1,0),project3(1,1),project3(0,1)];
 polygon(ctx,corners,'#102b3b','#599bab');
 ctx.strokeStyle='#2f5d6a';ctx.lineWidth=1;
 for(let i=1;i<8;i++){
  let a=project3(i/8,0),b=project3(i/8,1);ctx.beginPath();ctx.moveTo(...a);ctx.lineTo(...b);ctx.stroke();
  a=project3(0,i/8);b=project3(1,i/8);ctx.beginPath();ctx.moveTo(...a);ctx.lineTo(...b);ctx.stroke();
 }
 ctx.save();ctx.strokeStyle='#91d7d6';ctx.setLineDash([9,9]);ctx.lineWidth=2;
 ctx.beginPath();corners.forEach((p,i)=>i?ctx.lineTo(...p):ctx.moveTo(...p));ctx.closePath();ctx.stroke();ctx.restore();
 // Operator-annotated image-space walkthrough: no floor/obstacle geometry or pathfinding.
 if(photoWalk.route){
  const waypoints=photoWalk.route.points||[];
  if(waypoints.length>1){
   ctx.save();ctx.strokeStyle='#f0c272';ctx.lineWidth=4;ctx.setLineDash([12,9]);ctx.beginPath();
   waypoints.forEach((p,i)=>{const q=project3(p.x,p.y,.015);if(i)ctx.lineTo(...q);else ctx.moveTo(...q)});
   ctx.stroke();ctx.setLineDash([]);
   const first=project3(waypoints[0].x,waypoints[0].y,.03),last=project3(waypoints[waypoints.length-1].x,waypoints[waypoints.length-1].y,.03);
   for(const [loc,color,text] of [[first,'#6ef9de','S'],[last,'#ff8b9a','T']]){
    ctx.beginPath();ctx.arc(loc[0],loc[1],13,0,Math.PI*2);ctx.fillStyle=color;ctx.fill();ctx.fillStyle='#091d2b';ctx.font='bold 15px Segoe UI';ctx.textAlign='center';ctx.fillText(text,loc[0],loc[1]+5);
   }
   if(photoWalk.progress){const position=photoWalk.progress.position,here=project3(position.x,position.y,.07);
    ctx.beginPath();ctx.arc(here[0],here[1],15,0,Math.PI*2);ctx.fillStyle='#f7e29d';ctx.fill();
    ctx.strokeStyle='#041722';ctx.lineWidth=3;ctx.stroke();ctx.fillStyle='#041722';ctx.font='bold 17px Segoe UI';ctx.fillText('V',here[0],here[1]+5);}
   ctx.restore();ctx.textAlign='start';
  }
 }
 ctx.fillStyle='#b3e8ea';ctx.font='bold 17px Segoe UI';ctx.fillText('PHOTO · ROTATABLE SYMBOLIC 3D VIEW',24,35);
 ctx.fillStyle='#f3d19a';ctx.font='14px Segoe UI';
 ctx.fillText('No measured walls, routes or object dimensions',24,58);
 ctx.fillText('Horizontal and depth positions come from Qwen image x/y guesses',24,78);
 if(!photoWorld)return;
 const objects=photoWorld.objects||[],located=objects.filter(o=>Number.isFinite(o.x)&&Number.isFinite(o.y));
 if(!located.length){
  ctx.fillStyle='#f2d2a5';ctx.font='bold 24px Segoe UI';ctx.textAlign='center';ctx.fillText('NO POSITIONED OBJECTS',w*.5,h*.52);
  ctx.font='17px Segoe UI';ctx.fillText('See the unlocated object list below; no coordinates were invented.',w*.5,h*.58);ctx.textAlign='start';return;
 }
 const palette={furniture:'#51c8bd',structure:'#f2b36b',surface:'#9cb5db',object:'#64b9d5'};
 const data=located.map(o=>{
  const label=String(o.name||'object').toLowerCase();
  const kind=/sofa|couch|chair|table|ottoman|cabinet|bench|stool|bed/.test(label)?'furniture':
    /door|entrance|opening/.test(label)?'structure':
    /wall|ceiling|floor|curtain|painting|art|light|window|pillow/.test(label)?'surface':'object';
  const [px,py]=project3(o.x,o.y);
  const depth=(o.x-.5)*sa+(o.y-.5)*ca;
  return {o,px,py,kind,depth};
 }).sort((a,b)=>a.depth-b.depth);
 const tags=[];
 for(const item of data){
  const {o,px,py,kind}=item;
  const color=palette[kind];
  // Only furniture gets small symbolic raised prisms. Doors, walls, floor and
  // ceiling lights are annotation PINS: their 3D footprints are unknown.
  const isBlock=kind==='furniture';
  const high=isBlock?.11:.06,side=isBlock?.055:.025;
  const top=project3(o.x,o.y,high),base=project3(o.x,o.y,0);
  ctx.save();ctx.strokeStyle=o.confidence==='low'||o.confidence==='unverified'?'#f4b968':'#7bbac4';ctx.lineWidth=1.8;
  ctx.beginPath();ctx.ellipse(base[0],base[1]+7,isBlock?25:15,isBlock?11:7,0,0,Math.PI*2);ctx.stroke();ctx.restore();
  if(isBlock){
   const left=project3(Math.max(0,o.x-side),o.y,high*.52),right=project3(Math.min(1,o.x+side),o.y,high*.52);
   polygon(ctx,[base,left,top,right],color,'#b3fff1');
  }else{
   ctx.strokeStyle='#c5e3ed';ctx.lineWidth=2;ctx.beginPath();ctx.moveTo(...base);ctx.lineTo(...top);ctx.stroke();
   ctx.fillStyle=color;ctx.beginPath();ctx.arc(top[0],top[1],8,0,Math.PI*2);ctx.fill();
  }
  const name=String(o.name||'object').slice(0,25),bw=Math.min(206,Math.max(96,name.length*9+20));
  let lx=top[0],ly=top[1]-34;
  for(let n=0;n<9;n++){
   const box=[lx-bw/2,ly-15,lx+bw/2,ly+15];
   if(!tags.some(t=>!(box[2]+5<t[0]||box[0]-5>t[2]||box[3]+5<t[1]||box[1]-5>t[3])))break;
   ly-=27;lx+=(n%2?30:-30);
  }
  lx=Math.max(bw/2+9,Math.min(w-bw/2-9,lx));ly=Math.max(111,Math.min(h-49,ly));
  tags.push([lx-bw/2,ly-15,lx+bw/2,ly+15]);
  ctx.strokeStyle='#6ea6b0';ctx.lineWidth=1;ctx.beginPath();ctx.moveTo(top[0],top[1]);ctx.lineTo(lx,ly+14);ctx.stroke();
  ctx.fillStyle='#183d49';ctx.strokeStyle='#5bcfc2';ctx.beginPath();ctx.roundRect(lx-bw/2,ly-15,bw,30,6);ctx.fill();ctx.stroke();
  ctx.font='bold 14px Segoe UI';ctx.fillStyle='#f1ffff';ctx.textAlign='center';ctx.fillText(name,lx,ly+5);ctx.textAlign='start';
 }
 const missing=objects.length-located.length;
 ctx.fillStyle='#cce9f0';ctx.font='14px Segoe UI';ctx.fillText(`${located.length} positions shown · ${missing} unknown`,24,h-39);
 ctx.fillStyle='#efd196';ctx.fillText('VIRTUAL CAMERA ORBIT · IMAGE-RELATIVE POINTS · NOT MEASURED 3D',24,h-19);
}
function drawPhotoOverlay(){
 const img=$('visual-preview'),layer=$('photo-point-layer'),toggle=$('photo-overlay-toggle');
 const ready=!!(photoWorld&&img&&!img.hidden&&img.naturalWidth&&img.naturalHeight);
 if(!ready){layer.replaceChildren();layer.hidden=true;toggle.disabled=true;return;}
 toggle.disabled=false;toggle.textContent=showPhotoPoints?'HIDE IMAGE POINTS':'SHOW IMAGE POINTS';toggle.setAttribute('aria-pressed',String(showPhotoPoints));
 layer.replaceChildren();layer.hidden=!(showPhotoPoints||photoWalk.route||photoWalk.start||photoWalk.targetPoint||photoWalk.waypoints.length);
 if(layer.hidden)return;
 const frame=img.getBoundingClientRect();
 const scale=Math.min(frame.width/img.naturalWidth,frame.height/img.naturalHeight);
 const drawnW=img.naturalWidth*scale,drawnH=img.naturalHeight*scale;
 const left=(frame.width-drawnW)/2,top=(frame.height-drawnH)/2;
 layer.style.top=img.offsetTop+'px';layer.style.height=frame.height+'px';
 for(const o of (showPhotoPoints?photoWorld.objects||[]:[])){
  if(!Number.isFinite(o.x)||!Number.isFinite(o.y))continue;
  const marker=document.createElement('span');marker.className='photo-image-point';
  marker.style.left=(left+o.x*drawnW)+'px';marker.style.top=(top+o.y*drawnH)+'px';
  marker.title=`${o.name}: model-estimated x ${Math.round(o.x*100)}%, y ${Math.round(o.y*100)}%, ${o.confidence} confidence`;
  const dot=document.createElement('b');dot.textContent='+';marker.appendChild(dot);
  const tag=document.createElement('small');tag.textContent=o.name;marker.appendChild(tag);
  layer.appendChild(marker);
 }
 // Route overlay uses the SAME annotated image-relative coordinates as Qwen.
 const route=photoWalk.route;
 const routeNodes=route?.points||[];
 if(routeNodes.length>1){
  const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');
  svg.setAttribute('width',String(frame.width));svg.setAttribute('height',String(frame.height));
  svg.style.position='absolute';svg.style.inset='0';svg.style.pointerEvents='none';svg.style.zIndex='3';
  const line=document.createElementNS('http://www.w3.org/2000/svg','polyline');
  line.setAttribute('points',routeNodes.map(v=>`${left+v.x*drawnW},${top+v.y*drawnH}`).join(' '));
  line.setAttribute('fill','none');line.setAttribute('stroke','#ffca73');line.setAttribute('stroke-width','3');
  line.setAttribute('stroke-dasharray','8 6');svg.appendChild(line);layer.appendChild(svg);
 }
 const marks=[];
 if(photoWalk.start)marks.push([photoWalk.start,'S','photo-nav-start','Operator-selected start']);
 if(route?.points?.length)marks.push([route.points.at(-1),'T','photo-nav-goal','Image-relative target']);
 else if(photoWalk.targetPoint)marks.push([photoWalk.targetPoint,'T','photo-nav-goal','Operator-selected target']);
 if(photoWalk.progress)marks.push([photoWalk.progress.position,'V','photo-nav-cursor','Virtual cursor (not a physical robot)']);
 for(const [pos,symbol,cls,title] of marks){
  const n=document.createElement('span');n.className='photo-image-point '+cls;
  n.style.left=(left+pos.x*drawnW)+'px';n.style.top=(top+pos.y*drawnH)+'px';n.title=title;
  const text=document.createElement('b');text.textContent=symbol;n.appendChild(text);layer.appendChild(n);
 }
}
function resetPhotoWalk(keepScene=false){
 const sceneToken=keepScene?photoWalk.sceneToken:null;
 photoWalk={sceneToken,start:null,startOrigin:null,targetPoint:null,waypoints:[],capture:null,route:null,progress:null};
 const pick=$('photo-nav-target');if(pick&&!keepScene)pick.innerHTML='<option value="">Analyze a photo first</option>';
 renderPhotoWalkUI();drawPhotoOverlay();
 if(worldMode==='photo')drawPhotoWorld();
}
function renderPhotoWalkUI(){
 const ready=!!(photoWorld&&photoWalk.sceneToken);
 const choice=$('photo-nav-target')?.value||'';
 $('photo-nav-start').classList.toggle('armed',photoWalk.capture==='start');
 $('photo-nav-target-point').classList.toggle('armed',photoWalk.capture==='target');
 $('photo-nav-waypoint').classList.toggle('armed',photoWalk.capture==='waypoint');
 $('visual-preview').classList.toggle('photo-click-armed',!!photoWalk.capture);
 // A target is enough: the server supplies a disclosed bottom-centre *virtual* start.
 const validTarget=!!(choice&& (choice!=='__point__'||photoWalk.targetPoint));
 $('photo-nav-plan').disabled=!(ready&&validTarget);
 $('photo-nav-quick').disabled=!(ready&&Array.from($('photo-nav-target').options).some(o=>o.value&&o.value!=='__point__'));
 $('photo-nav-advance').disabled=!(photoWalk.progress?.token);
 $('photo-nav-batch').disabled=!(photoWalk.progress?.token);
 let text='';
 if(!ready)text='Analyze an uploaded photo to enable the symbolic walkthrough.';
 else if(photoWalk.capture)text='Click the uploaded PHOTO or ISOMETRIC BOARD to choose a '+({start:'virtual start',target:'virtual target',waypoint:'manual waypoint'}[photoWalk.capture])+'.';
 else if(photoWalk.progress)text=`Route visible · virtual start: ${photoWalk.startOrigin==='DEFAULT_IMAGE_BOTTOM_CENTER_VIRTUAL_ONLY'?'automatic lower-centre anchor (NOT robot pose)':'operator-picked image point'} · virtual cursor: ${photoWalk.progress.completed_steps}/${photoWalk.progress.total_steps} steps · ${photoWalk.progress.complete?'IMAGE POINT REACHED':'approve a step to move marker'}. No safe/physical route is certified.`;
 else if(!validTarget)text='STEP 1: Choose any target in the list, click Pick target then click the photo, or try One-click example. STEP 2: The virtual line appears automatically. Changing the start is optional.';
 else text='Target selected. Preview a virtual line from the default lower-centre image anchor (NOT a robot pose). You may override it using Change start.';
 $('photo-nav-status').textContent=text;
 $('photo-nav-step-start').textContent=photoWalk.start?('START '+Math.round(photoWalk.start.x*100)+'%, '+Math.round(photoWalk.start.y*100)+'%'+(photoWalk.startOrigin==='DEFAULT_IMAGE_BOTTOM_CENTER_VIRTUAL_ONLY'?' · DEFAULT':'')):'START · AUTO IF NEEDED';
 $('photo-nav-step-target').textContent=validTarget?'TARGET · SELECTED':'TARGET · CHOOSE BELOW';
 $('photo-nav-step-route').textContent=photoWalk.route?('ROUTE · '+photoWalk.progress.completed_steps+'/'+photoWalk.progress.total_steps):'ROUTE · NOT YET DRAWN';
}
async function previewPhotoRoute(automatic=false){
 if(!photoWalk.sceneToken)throw Error('Analyze an uploaded photo before building a virtual route.');
 const target=$('photo-nav-target').value;
 if(!target)throw Error('Choose a landmark or click Pick target, then click inside the photograph.');
 const body={scene_token:photoWalk.sceneToken,start:photoWalk.start,waypoints:photoWalk.waypoints};
 if(target==='__point__'){
  if(!photoWalk.targetPoint)throw Error('Click Pick target, then choose a point inside the uploaded photograph.');
  body.target_point=photoWalk.targetPoint;
 } else body.target_id=target;
 const originalScene=photoWalk.sceneToken;
 const route=await api('/api/photo/navigation/plan',body);
 if(originalScene!==photoWalk.sceneToken)return;
 photoWalk.route=route;photoWalk.progress=route.progress;
 photoWalk.start=route.points[0];photoWalk.startOrigin=route.start_origin;
 renderPhotoWalkUI();drawPhotoOverlay();setPhotoLayout('iso');
 if(!automatic)toast('Virtual line drawn. Approve 1 step or run 12. Not a safe physical path.');
}
function commitPhotoPick(pos){
 if(!photoWalk.capture)return;
 if(photoWalk.capture==='start'){photoWalk.start=pos;photoWalk.startOrigin='OPERATOR_SELECTED_IMAGE_POINT';}
 else if(photoWalk.capture==='waypoint'){
  if(photoWalk.waypoints.length>=6)return toast('Limit: 6 manual image waypoints.',true);
  photoWalk.waypoints.push(pos);
 } else {photoWalk.targetPoint=pos;$('photo-nav-target').value='__point__';}
 photoWalk.capture=null;photoWalk.route=null;photoWalk.progress=null;
 renderPhotoWalkUI();drawPhotoOverlay();if(worldMode==='photo')drawPhotoWorld();
 // Rebuild right after a target is clicked. Selecting START is optional.
 if(photoWalk.sceneToken&&$('photo-nav-target').value)operation(()=>previewPhotoRoute(true));
}
function selectPhotoPoint(e){
 if(!photoWalk.capture||!photoWorld)return;
 const img=$('visual-preview');if(img.hidden||!img.naturalWidth)return;
 const rect=img.getBoundingClientRect();const scale=Math.min(rect.width/img.naturalWidth,rect.height/img.naturalHeight);
 const drawnW=img.naturalWidth*scale,drawnH=img.naturalHeight*scale;
 const left=rect.left+(rect.width-drawnW)/2,top=rect.top+(rect.height-drawnH)/2;
 const x=(e.clientX-left)/drawnW,y=(e.clientY-top)/drawnH;
 if(x<0||x>1||y<0||y>1)return toast('Click inside the actual image, not the black margins.',true);
 commitPhotoPick({x:Math.round(x*10000)/10000,y:Math.round(y*10000)/10000});
}
function photoBoardClickToImage(e){
 // Inverse of the DISPLAY-ONLY project3 image annotation transform.
 // This is not perspective reconstruction or camera calibration.
 const canvas=$('photo-world-canvas'),rect=canvas.getBoundingClientRect();
 const cx=(e.clientX-rect.left)*canvas.width/rect.width;
 const cy=(e.clientY-rect.top)*canvas.height/rect.height;
 const a=orbitCamera.yaw*Math.PI/180,p=orbitCamera.pitch*Math.PI/180;
 const scale=276*orbitCamera.zoom;
 const horiz=(cx-canvas.width*.5)/scale,vert=(cy-canvas.height*.57)/(Math.sin(p)*scale);
 const x=.5+(Math.cos(a)*horiz+Math.sin(a)*vert)/2;
 const y=.5+(-Math.sin(a)*horiz+Math.cos(a)*vert)/2;
 if(x<0||x>1||y<0||y>1)return null;
 return {x:Math.round(x*10000)/10000,y:Math.round(y*10000)/10000};
}
function activatePhotoClick(mode){
 if(!photoWorld||!photoWalk.sceneToken)return toast('Analyze your image first.',true);
 photoWalk.capture=photoWalk.capture===mode?null:mode;renderPhotoWalkUI();
}
function drawPhotoWorld(){if(photoLayout==='iso')drawPhotoIsometric();else drawPhotoSemantic()}
function setPhotoLayout(mode){
 photoLayout=mode==='lanes'?'lanes':'iso';
 $('photo-layout-iso').classList.toggle('selected',photoLayout==='iso');
 $('photo-layout-lanes').classList.toggle('selected',photoLayout==='lanes');
 $('photo-layout-note').textContent=photoLayout==='iso'?
  'Rotatable symbolic 3D camera · IMAGE coordinates, NOT measured geometry or SLAM.':
  'Original near / middle / far semantic diagram; positions are approximate.';
 if(worldMode==='photo')drawPhotoWorld();
}
function setWorldMode(mode){
 worldMode=mode==='photo'?'photo':'sim';
 const isPhoto=worldMode==='photo';
 $('world-mode-photo').classList.toggle('selected',isPhoto);
 $('world-mode-sim').classList.toggle('selected',!isPhoto);
 $('photo-world').hidden=!isPhoto;$('sim-world').hidden=isPhoto;
 $('photo-world-details').hidden=!isPhoto;
 $('world-mode-badge').textContent=isPhoto?'MODEL-ESTIMATED':'LIVE SIMULATOR';
 $('world-subtitle').textContent=isPhoto?'Approximate image-relative scene, displayed as an isometric illustration; NOT a measured 3D map.':'Exact simulator occupancy, independent of uploaded photograph.';
 $('world-source-caption').textContent=isPhoto?'Model-estimated appearance · no measured geometry or SLAM':'Exact local simulator occupancy';
 $('visual-map-status').textContent=isPhoto?(photoWorld?(photoWorld.positioned_objects??photoWorld.objects.filter(o=>Number.isFinite(o.x)&&Number.isFinite(o.y)).length)+' placed · '+photoWorld.objects.length+' reported':'Awaiting photo analysis'):(state?'Position '+state.arena.position.join(','):'Live state');
 $('photo-world-empty').hidden=!!photoWorld;
 requestAnimationFrame(()=>{if(isPhoto)drawPhotoWorld();else if(state)drawMap(state.arena,'visual-map')});
}
function showPhotoWorld(scene,sceneToken){
 photoWorld=scene;photoWalk.sceneToken=sceneToken;photoWalk.start=null;photoWalk.startOrigin=null;photoWalk.targetPoint=null;photoWalk.waypoints=[];photoWalk.capture=null;photoWalk.route=null;photoWalk.progress=null;
 const picker=$('photo-nav-target');picker.innerHTML='<option value="">Select a detected object…</option><option value="__point__">Use point clicked on photograph</option>';
 for(const o of scene.objects||[]){if(!Number.isFinite(o.x)||!Number.isFinite(o.y))continue;const opt=document.createElement('option');opt.value=o.id;opt.textContent=o.name+' · estimated ('+Math.round(o.x*100)+'%, '+Math.round(o.y*100)+'%)';picker.appendChild(opt);}picker.value='';renderPhotoWalkUI();
 showPhotoPoints=true;drawPhotoOverlay();$('photo-world-empty').hidden=true;
 $('photo-world-summary').textContent=scene.scene_summary||'Scene observations extracted from the uploaded image.';
 $('photo-world-items').innerHTML=(scene.objects||[]).map(o=>`<div class="photo-object"><b>${escapeHtml(o.name)}</b> <span>${escapeHtml(o.category)} · ${escapeHtml(o.depth)} · ${escapeHtml(o.confidence)} confidence · image x=${(Number.isFinite(o.x)?Math.round(o.x*100)+'%':'unlocated')}</span></div>`).join('');
 const rel=(scene.relationships||[]).map(r=>`${r.subject} ${r.relation.replaceAll('_',' ')} ${r.object}`);
 const floor=(scene.walkable_areas||[]).map(x=>escapeHtml(x));
 $('photo-world-caveats').innerHTML='<b>Extraction status:</b> '+escapeHtml(scene.extraction_status||'unknown')+'<br><b>Visible floor (unverified):</b> '+(floor.join('; ')||'Unknown')+'<br><b>Relative relations:</b> '+escapeHtml(rel.join('; ')||'Not established')+'<br><b>Limitations:</b> '+(scene.uncertainties||[]).map(escapeHtml).join('; ');
 $('download-photo-world').disabled=false;setWorldMode('photo');
}
function syncVisualSource(){
 const upload=$('visual-source').value==='upload';
 const hasFile=!!$('visual-file').files[0];
 $('visual-camera').hidden=upload;
 $('visual-preview').hidden=!upload||!hasFile;
 $('visual-empty').hidden=!upload||hasFile;
 $('visual-source-label').textContent=upload?'UPLOADED PHOTO · SEMANTIC SCENE':'SIMULATOR CAMERA · LIVE';
 $('visual-file-name').textContent=hasFile?$('visual-file').files[0].name:'No uploaded image selected';
 $('ask-qwen').textContent=upload?'◎ Analyze image and build semantic scene map':'◎ Ask Qwen for a simulator action';
 $('approve-qwen').hidden=upload;
 $('approve-qwen').disabled=true;lastQwen=null;
 drawPhotoOverlay();
 if(upload){setWorldMode('photo');}else{setWorldMode('sim');if(state)drawCamera(state.arena,'visual-camera');}
}

async function handleQwen(){
 const source=$('visual-source').value;
 const imageAtStart=source==='upload'?$('visual-file').files[0]:null;
 let b64;
 if(source==='arena'){
  if(!state)throw Error('Simulator not yet available');
  b64=$('camera').toDataURL('image/png').split(',')[1];
 }else{
  const file=$('visual-file').files[0];if(!file)throw Error('Choose an RGB image first');if(file.size>5*1024*1024)throw Error('Image must be <= 5MB');
  const url=await new Promise((resolve,reject)=>{const r=new FileReader();r.onload=()=>resolve(r.result);r.onerror=()=>reject(Error('Cannot read image'));r.readAsDataURL(file)});
  b64=String(url).split(',')[1];
 }
 $('qwen-result').textContent=source==='upload'?'Analyzing visible objects and constructing a qualitative scene model…':'Contacting local Qwen3-VL…';
 if(source==='upload'){
  // A photo map NEVER enters the simulator proposal/approval endpoint.
  const result=await api('/api/photo/world-model',{mission:$('visual-mission').value,image_base64:b64});
  if($('visual-source').value!=='upload'||$('visual-file').files[0]!==imageAtStart)return;
  showPhotoWorld(result.scene,result.scene_token);
  const nPlaced=result.scene.positioned_objects??result.scene.objects.filter(o=>Number.isFinite(o.x)&&Number.isFinite(o.y)).length;
  const hasMap=nPlaced>0;
  $('qwen-result').innerHTML='<b>'+(hasMap?'Approximate photo scene sketch ready':'Partial scene report · positions unavailable')+'</b><p>'+escapeHtml(result.scene.scene_summary)+'</p><small>'+nPlaced+' placed of '+result.scene.objects.length+' reported objects. '+(hasMap?'Positions are estimated, not measured.':'No objects were positioned artificially; the report and unlocated labels remain available.')+'</small>';
  toast(hasMap?'Photo-derived diagram ready · review-only':'Qwen returned a partial scene report · no coordinates invented');
  return;
 }
 const history=(state?.events||[]).filter(e=>e.type==='executed'&&Number.isInteger(e.action)&&e.action>=0&&e.action<=6).slice(-12).map(e=>({action:e.action}));
 const response=await api('/api/qwen/propose',{mission:$('visual-mission').value,image_base64:b64,history,review_only:false});
 lastQwen=response;
 const suggestion=response.qwen.suggestion;
 $('qwen-result').innerHTML=`<b>Proposed: ${escapeHtml(response.qwen.action_name)}</b><p>${escapeHtml(suggestion.reason)}</p><small>Source: ${escapeHtml(response.qwen.model)} · ${escapeHtml(response.notice)}</small>`;
 $('approve-qwen').disabled=!(response.proposal?.safe);
 await fetchState();
 if(response.proposal&&!response.proposal.safe)toast('Qwen proposal vetoed by safety agent',true);
 else toast('Qwen suggestion received. Explicit approval required.');
}

function hook(){
 document.querySelectorAll('[data-page]').forEach(e=>e.addEventListener('click',event=>{event.preventDefault();selectPage(e.dataset.page)}));
 $('plan').addEventListener('click',()=>operation(async()=>{const p=await api('/api/mission/plan',{mission:$('mission').value});await fetchState();toast('Six-agent pipeline proposed: '+p.name)}));
 $('approve').addEventListener('click',()=>operation(async()=>{if(!state?.pending)return;await api('/api/mission/approve',{token:state.pending.token,confirmed:true});await fetchState();toast('Approved action executed in local simulator')}));
 $('batch').addEventListener('click',()=>operation(async()=>{if(!state?.pending)return;if(!confirm('Authorize up to 12 SIMULATOR actions? This never controls a physical robot.'))return;
  const out=await api('/api/mission/batch',{token:state.pending.token,max_steps:12,confirmed:true});await fetchState();toast('Executed '+out.steps_executed+' simulator steps.')}));
 $('stop').addEventListener('click',()=>operation(async()=>{await api('/api/mission/stop',{});await fetchState();toast('Pending actions canceled. Simulator execution stopped.')}));
 $('reset').addEventListener('click',()=>operation(async()=>{if(!confirm('Reset the local demo arena to its starting state? Research 038 remains unchanged.'))return;
  await api('/api/mission/reset',{confirmed:true});await fetchState();toast('Arena reset; frozen evidence untouched.')}));
 document.querySelectorAll('[data-manual]').forEach(el=>el.addEventListener('click',()=>operation(async()=>{
  const action=Number(el.dataset.manual);
  await api('/api/mission/manual',{action,confirmed:true});await fetchState();
 })));
 $('map-iso').addEventListener('click',()=>setMapStyle('iso'));
 $('map-top').addEventListener('click',()=>setMapStyle('top'));
 $('export-log').addEventListener('click',()=>{if(!state)return;download('CausaVeri048_Demo_Execution_Log.json',JSON.stringify({notice:'Product demonstration only; no new scientific trials',events:state.events,metrics:state.metrics},null,2),'application/json')});
 $('add-observation').addEventListener('click',()=>{if(observationNotes.length>=40)return toast('Maximum 40 demonstration observations',true);observationNotes.push({wait:Number($('wait-select').value),opened:$('opened-select').value==='true'});refreshDiagnosis();toast('Observation added as a demonstration note')});
 $('load-archive').addEventListener('click',()=>operation(async()=>{const o=await api('/api/replay',{family:$('archive-family').value,wait:Number($('archive-wait').value),index:0});
  $('archive-result').textContent=`Archived trial seed ${o.seed}: ${o.opened?'opened':'remained closed'}. Frozen source: ${o.source}.`;
  observationNotes.push({wait:o.wait,opened:o.opened});await refreshDiagnosis();}));
 $('visual-source').addEventListener('change',()=>syncVisualSource());
 $('visual-file').addEventListener('change',()=>{
  const f=$('visual-file').files[0];
  if(uploadedPreviewURL){URL.revokeObjectURL(uploadedPreviewURL);uploadedPreviewURL=null}
  if(f){
   if(!['image/png','image/jpeg','image/webp'].includes(f.type)||f.size>5*1024*1024){
    $('visual-file').value='';syncVisualSource();return toast('Please choose a PNG, JPEG or WebP image of 5 MB or less.',true);
   }
   $('visual-source').value='upload';photoWorld=null;resetPhotoWalk(false);showPhotoPoints=false;drawPhotoOverlay();$('photo-world-empty').hidden=false;$('photo-world-items').textContent='';$('photo-world-summary').textContent='No analysis yet';$('download-photo-world').disabled=true;uploadedPreviewURL=URL.createObjectURL(f);$('visual-preview').src=uploadedPreviewURL;
   if($('visual-mission').value==='Navigate to the red marker safely. Use one MiniGrid-style action at a time.')$('visual-mission').value='Describe the visible indoor objects, their approximate positions, possible clear floor, and uncertainty. Do not assume an exact map.';
  }
  syncVisualSource();
 });
 $('visual-map-iso').addEventListener('click',()=>setMapStyle('iso'));
 $('visual-map-top').addEventListener('click',()=>setMapStyle('top'));
 $('world-mode-photo').addEventListener('click',()=>setWorldMode('photo'));
 $('photo-layout-iso').addEventListener('click',()=>setPhotoLayout('iso'));
 $('photo-layout-lanes').addEventListener('click',()=>setPhotoLayout('lanes'));
 $('photo-orbit-left').addEventListener('click',()=>orbitPhoto(-22.5));
 $('photo-orbit-right').addEventListener('click',()=>orbitPhoto(22.5));
 $('photo-orbit-reset').addEventListener('click',resetPhotoOrbit);
 const photoCanvas=$('photo-world-canvas');
 photoCanvas.addEventListener('pointerdown',e=>{if(photoLayout!=='iso'||worldMode!=='photo')return;orbitPointer={id:e.pointerId,x:e.clientX,y:e.clientY,startX:e.clientX,startY:e.clientY};photoCanvas.setPointerCapture(e.pointerId)});
 photoCanvas.addEventListener('pointermove',e=>{if(!orbitPointer||orbitPointer.id!==e.pointerId)return;const dx=e.clientX-orbitPointer.x,dy=e.clientY-orbitPointer.y;orbitPointer.x=e.clientX;orbitPointer.y=e.clientY;orbitPhoto(dx*.55,dy*.36)});
 photoCanvas.addEventListener('pointerup',e=>{if(orbitPointer?.id!==e.pointerId)return;const delta=Math.hypot(e.clientX-orbitPointer.startX,e.clientY-orbitPointer.startY);orbitPointer=null;if(photoWalk.capture&&delta<5&&worldMode==='photo'&&photoLayout==='iso'){const point=photoBoardClickToImage(e);if(point)commitPhotoPick(point);else toast('Click within the tilted illustration board.',true);}});
 photoCanvas.addEventListener('pointercancel',e=>{if(orbitPointer?.id===e.pointerId)orbitPointer=null});
 photoCanvas.addEventListener('wheel',e=>{if(photoLayout!=='iso'||worldMode!=='photo')return;e.preventDefault();orbitPhoto(0,0,e.deltaY<0?1.075:1/1.075)},{passive:false});
 $('photo-nav-start').addEventListener('click',()=>activatePhotoClick('start'));
 $('photo-nav-target-point').addEventListener('click',()=>activatePhotoClick('target'));
 $('photo-nav-waypoint').addEventListener('click',()=>activatePhotoClick('waypoint'));
 $('visual-preview').addEventListener('click',selectPhotoPoint);
 $('photo-nav-target').addEventListener('change',()=>{
  photoWalk.route=null;photoWalk.progress=null;photoWalk.capture=null;
  if($('photo-nav-target').value!=='__point__')photoWalk.targetPoint=null;
  renderPhotoWalkUI();drawPhotoOverlay();drawPhotoWorld();
  const value=$('photo-nav-target').value;
  if(value&&value!=='__point__')operation(()=>previewPhotoRoute(true));
 });
 $('photo-nav-plan').addEventListener('click',()=>operation(()=>previewPhotoRoute(false)));
 $('photo-nav-quick').addEventListener('click',()=>operation(async()=>{
  const opts=Array.from($('photo-nav-target').options).filter(o=>o.value&&o.value!=='__point__');
  if(!opts.length)throw Error('No located objects. Use Pick target on photo / map to place your own virtual endpoint.');
  const preferred=opts.find(o=>/sofa|couch|door|table/i.test(o.textContent))||opts[0];
  $('photo-nav-target').value=preferred.value;
  photoWalk.targetPoint=null;photoWalk.route=null;photoWalk.progress=null;photoWalk.capture=null;
  await previewPhotoRoute(false);
 }));
 $('photo-nav-advance').addEventListener('click',()=>operation(async()=>{
  if(!photoWalk.progress?.token)return;
  if(!confirm('Approve ONE virtual image-marker step? No robot, camera, or simulator action will execute.'))return;
  photoWalk.progress=await api('/api/photo/navigation/step',{token:photoWalk.progress.token,confirmed:true});
  renderPhotoWalkUI();drawPhotoOverlay();drawPhotoWorld();
 }));
 $('photo-nav-batch').addEventListener('click',()=>operation(async()=>{
  if(!photoWalk.progress?.token)return;
  if(!confirm('Approve up to 12 IMAGE-SPACE CURSOR steps? NOT a collision-safe path; no simulator or robot commands.'))return;
  photoWalk.progress=await api('/api/photo/navigation/batch',{token:photoWalk.progress.token,confirmed:true,max_steps:12});
  renderPhotoWalkUI();drawPhotoOverlay();drawPhotoWorld();
 }));
 $('photo-nav-reset').addEventListener('click',()=>operation(async()=>{
  await api('/api/photo/navigation/reset',{});resetPhotoWalk(true);photoWalk.targetPoint=null;$('photo-nav-target').value='';renderPhotoWalkUI();toast('Virtual walkthrough cleared. Photo analysis preserved.');
 }));
 $('photo-overlay-toggle').addEventListener('click',()=>{showPhotoPoints=!showPhotoPoints;drawPhotoOverlay()});
 $('visual-preview').addEventListener('load',drawPhotoOverlay);
 $('world-mode-sim').addEventListener('click',()=>setWorldMode('sim'));
 $('download-photo-world').addEventListener('click',()=>{if(photoWorld)download('CausaVeri048_Photo_Semantic_Scene.json',JSON.stringify({notice:'Model-generated image-relative scene diagram; NOT metric SLAM or empirical navigation validation',scene:photoWorld},null,2),'application/json')});
 $('ask-qwen').addEventListener('click',()=>operation(handleQwen));
 $('approve-qwen').addEventListener('click',()=>operation(async()=>{if(!lastQwen?.proposal)return;await api('/api/mission/approve',{token:lastQwen.proposal.token,confirmed:true});
  approvals.push({action:lastQwen.proposal.action});lastQwen=null;$('approve-qwen').disabled=true;await fetchState();toast('Qwen action executed in local simulator with explicit approval')}));
 $('read-trace').addEventListener('click',()=>operation(async()=>{
  const row=selectedTrace?.[Number($('trace-select').value)];if(!row)throw Error('Choose a trajectory');
  const q=new URLSearchParams({controller:row.controller,env:row.env,seed:row.seed});const t=await api('/api/visual/trace?'+q);
  $('trace-summary').innerHTML=`<b>${escapeHtml(row.env)}</b> · Success: ${escapeHtml(row.success)} · Steps: ${escapeHtml(row.steps)}<br><small>Frozen archive: ${escapeHtml(t.source)}</small>`;
  $('trace-list').innerHTML=t.trajectory.slice(0,22).map((step,i)=>`<div class="trace-row">#${i+1} ${escapeHtml(JSON.stringify(step).slice(0,180))}</div>`).join('');
 }));
 $('trace-claim').addEventListener('click',queryEvidence);
 $('export-handoff').addEventListener('click',()=>operation(async()=>{const d=await api('/api/handoff',{observations:observationNotes,approved_actions:approvals,question:$('evidence-question').value});
  const appendix='\n\n## Cockpit 048 local demonstration\n\n- This dashboard is a deterministic simulator; robot hardware/ROS and SLAM are not connected.\n- Recorded simulator operations: '+String(state?.metrics.executed_actions||0)+'\n- Qwen actions executed in simulator after approval: '+String(state?.metrics.qwen_executed||0)+'\n- These are NOT scientific experiments.\n';
  download('CausaVeri_048_Application_Handoff.md',d.markdown+appendix,'text/markdown');toast('Traceable Markdown handoff exported.')}));
}
async function start(){
 hook();const clock=()=>{$('clock').textContent=new Date().toLocaleTimeString('en-GB',{hour12:false})};clock();setInterval(clock,1000);
 try{await fetchState();await Promise.all([loadTraces(),refreshDiagnosis()]);toast('Mission Cockpit ready · frozen Research 038 verified');}
 catch(e){toast('Startup error: '+e.message,true)}
 // Refresh connection state without replacing current browser interaction.
 setInterval(async()=>{if(busy)return;try{await fetchState()}catch(e){}},7000);
 window.addEventListener('resize',()=>{if(view==='command'||view==='visual')drawAll();drawPhotoOverlay()});
 syncVisualSource();
}
document.addEventListener('DOMContentLoaded',start);
