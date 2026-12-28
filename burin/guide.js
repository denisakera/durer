'use strict';
const $ = s => document.querySelector(s);
const canvas = $('canvas'), ctx = canvas.getContext('2d');
const colors = {SENSE:'#67eadb', DRIVE:'#ff7751', GND:'#d2bcff', AIN:'#89beff', VCC:'#fcda7f'};
// All geometry is in millimetres from the top left of the front copper.
const steps = {
  R1: {value:'10 MΩ', type:'0603', box:[154.6,154.6,5,5],
    note:'Fit vertically, just left of Q1. This resistor pulls the gate to ground. Either end can go on top.',
    pins:[['SENSE',154.6,153.85],['GND',154.6,155.35,1]]},
  R2: {value:'10 kΩ', type:'0603', box:[161.45,157.8,5,4],
    note:'Fit horizontally above the wire lands. This is the output pull-up. Either orientation works.',
    pins:[['AIN',160.7,157.8],['VCC',162.2,157.8,1,'+3 V']]},
  R3: {value:'1 MΩ', type:'0603', box:[170,154.65,5,4],
    note:'Fit horizontally on the isolated pair to the right. This resistor limits current to DRIVE. Either orientation works.',
    pins:[['VCC',169.25,154.65,0,'+3 V'],['DRIVE',170.75,154.65,1]]},
  Q1: {value:'BSS138', type:'SOT-23', box:[158.05,154.6,6,5.5],
    note:'Face the single lead to the right. Gate is upper left, source lower left, drain right. Tack one lead and check alignment before soldering the others.',
    pins:[['SENSE',157,153.65,0,'1 · Gate'],['GND',157,155.55,1,'2 · Source'],['AIN',159.1,154.6,0,'3 · Drain']]},
  J2: {value:'Battery & output', type:'Rear', rear:true, box:[160,183,36,23],
    note:'Rear, top edge up. Disconnect power. Tin and solder red to +3 V, black to GND, blue to AIN (optional output). Secure the insulated leads. Use one isolated 3 V battery here or on J1, never both.',
    pins:[['VCC',151,184,1,'+3 V'],['GND',160,184,1],['AIN',169,184,1]]},
  LEDs: {value:'Rear windows', type:'9 pairs', box:[204,95,76,57],rear:true,
    note:'Rear view, top edge up. Fit one vertical 470 Ω resistor and one prewired amber 0805 LED at each site. Centre the lens against the bare laminate, facing into the board. Select a pair to zoom.'},
  test: {value:'Bridge test', type:'100 kΩ', box:[152.5,147,81,29],
    note:'Clean off flux and check for shorts. On an isolated 3 V battery, expect AIN near 3 V and all windows dark. Bridge SENSE and DRIVE with 100 kΩ: AIN should fall low and all nine windows glow. Remove the bridge to check recovery. Use a resistor or fingers only.'}
};
const overview = {
  J1: {title:'J1 · Alternate front feed',box:[159.75,160,12,7.5],
    note:'Instead of J2, use these three strokes on the front: black GND, optional blue AIN output, red +3 V. Disconnect power while soldering and secure the wires. Do not feed both sides.',
    pins:[['GND',156.5,158.9],['AIN',159.7,160.4,1],['VCC',163,161.2,0,'+3 V']],next:'J2',action:'Show rear pads'},
  back:{box:[160,108.5,320,217],rear:true,title:'Rear of the plate',
    note:'Top edge up. Use the three J2 lands below the printed instructions. Hide hot zones to read the entire legend.',next:'J2',action:'Locate rear power'},
  plate: {box:[160,108.5,320,217], title:'Start with the artwork',
    note:'Keep the monogram at the upper left. Solder the sensor on this face, then flip the board over for the nine window lights. Select a part for its pads and orientation.', next:'pads', action:'Locate solder lands'},
  windows: {box:[115,96,77,60],title:'Window glow · simulation',
    note:'The nine windows light together when touch pulls AIN low. The amber glow is illustrative. Select a window to see its wiring from the back.',next:'LEDs',action:'Flip to rear'},
  pads: {box:[162.5,157.6,23,13], title:'Twelve hand-solder lands',
    note:'The nine smaller strokes take the four components. The three larger strokes along the wheel take wire leads. Select a label for a closer look.', next:'R1', action:'Start with R1'},
  contacts: {box:steps.test.box,title:'Two touch electrodes',
    note:'SENSE is the broad turquoise hatching (225 mm²). DRIVE is the smaller coral area farther right (45 mm²). Leave both exposed and free of solder.',next:'test',action:'See bridge test'},
  SENSE:{box:[145.5,145,65,22],title:'SENSE · 225 mm²',
    note:'Small bridges join the highlighted strokes to the gate of Q1. Keep this area and the gap to DRIVE clean.',next:'DRIVE',action:'Find DRIVE'},
  DRIVE:{box:[182.8,149,16,15],title:'DRIVE · 45 mm²',
    note:'This group of strokes connects to the 3 V supply through R3. Use it together with SENSE for the bridge test.',next:'contacts',action:'Show both electrodes'}
};
const views = {...overview,...steps};
const sites = [[89.15,78.1],[108.75,77.6],[130.5,77.45],[90.85,93.55],[112.1,93.55],
               [134.35,94.25],[92.1,114.3],[116.85,115.3],[141.3,116.1]];
sites.forEach(([x,y],i)=>{
  views[`D${i+1}`]={rear:true,box:[320-x,y-1.6,15,12],title:`D${i+1} · R${i+4} / rear`,
    note:`Fit R${i+4} (470 Ω, 0603) vertically above the right lead. With the top edge up, solder the cathode on the left and anode on the right. Fix the LED lens-down over the amber opening with clear, nonconductive adhesive.`,
    next:i<8?`D${i+2}`:'LEDs',action:i<8?'Next pair':'All rear pairs'};
});
const keys = Object.keys(steps);
let current = 'plate', visible = true, ready = false, lit = true;
let model=false, populated=false, yaw=0, pitch=0, scene, rotating=false;
const whole=()=>current==='plate'||current==='back';
const elevation=()=>model?Math.abs(Math.sin(yaw)*Math.sin(pitch)):0;
let width, height, fit, scale, cx, cy, frame;
const images = ['front','detail','zones','rear','windows','rear-detail'].map(name => {
  const img = new Image();
  img.src = name+'.png';
  return img;
});
const [plate,detail,zones,rear,glow,rearDetail] = images;

// A selected checklist entry is independent of its completion state.
const storageKey = 'burin.hand-solder.v1';
let done = new Set();
try { done = new Set(JSON.parse(localStorage.getItem(storageKey)).filter(k=>keys.includes(k))); } catch {}
function progress() {
  $('#count').textContent = `${done.size} / ${keys.length}`;
  $('progress').value = done.size;
}
for (const [key,step] of Object.entries(steps)) {
  const row = document.createElement('div');
  row.className = 'row';
  row.innerHTML = `<input type="checkbox" aria-label="Complete ${key} ${step.value}">
    <button class="part" data-view="${key}"><strong>${key==='test'?'Ω':key}</strong>${step.value}<small>${step.type}</small></button>`;
  const check = row.querySelector('input');
  check.checked = done.has(key);
  check.onchange = () => {
    if (check.checked) done.add(key); else done.delete(key);
    try {localStorage.setItem(storageKey,JSON.stringify([...done]));} catch {}
    progress();
  };
  $('#steps').append(row);
}
progress();

function choose(key,animate=true) {
  const flip = !!views[current].rear!==!!views[key].rear;
  current = key;
  const view = views[key], step = steps[key];
  const [x,y,w,h] = view.box;
  const title = view.title || (key==='test'?'Bridge test':`${key} · ${step.value}`);
  const next = view.next || keys[keys.indexOf(key)+1] || 'plate';
  const action = view.action || (key==='test'?'Return to full plate':`Next: ${next==='test'?'bridge test':next}`);
  $('#info').innerHTML = `<h3>${title}</h3><p>${view.note}</p>
    ${key==='J2'?'<button data-view="J1">Alternate J1</button>':step?.pins?`<p>${step.type} · ${x.toFixed(2)}, ${y.toFixed(2)} mm from top left</p>`:''}
    ${key==='LEDs'?`<div class="sites">${[3,2,1,6,5,4,9,8,7].map(n=>`<button data-view="D${n}">D${n} / R${n+3}</button>`).join('')}</div>`:''}
    ${key==='windows'?`<button id="light">${lit?'Lights off':'Lights on'}</button>`:''}
    ${key==='back'?'<button data-view="LEDs">LED array</button>':view.rear?'<button data-view="back">Rear legend</button>':''}
    <button data-view="${next}">${action} →</button>`;
  if (key==='windows') $('#light').onclick=()=>$('#lights').click();
  const active=key==='J1'?'J2':/^D\d+$/.test(key)?'LEDs':key;
  document.querySelectorAll('.part').forEach(b=>b.setAttribute('aria-current',b.dataset.view===active));
  const tab = active==='J2'?'pads':view.rear?'windows':['SENSE','DRIVE','test'].includes(key)?'contacts':step?'pads':key;
  document.querySelectorAll('nav [data-view]').forEach(b=>b.setAttribute('aria-pressed',b.dataset.view===tab));
  if (!width) return;
  const target = whole()?fit:Math.min((width-40)/w,(height-40)/(h+w*elevation()));
  $('#flip').textContent=view.rear?'Flip to front':'Flip to rear';
  canvas.setAttribute('aria-label',`${view.rear?'Rear':'Front'} view. Arrows pan, plus and minus zoom, Home fits the plate. In 3D drag to rotate or Shift-drag to pan.`);
  cancelAnimationFrame(frame);
  if (flip || !animate || !scale || matchMedia('(prefers-reduced-motion: reduce)').matches) {
    cx=x; cy=y; scale=target; draw(); return;
  }
  const sx=cx, sy=cy, start=scale, time=performance.now();
  function move(now) {
    const t = Math.min(1,Math.max(0,(now-time)/380));
    const ease = t*t*(3-2*t);
    scale = start*(target/start)**ease;
    // Interpolate screen offsets so a large zoom never races across the plate.
    const mix = ease*target/((1-ease)*start+ease*target);
    cx = sx+(x-sx)*mix;
    cy = sy+(y-sy)*mix;
    draw(t===1);
    if (t<1) frame=requestAnimationFrame(move);
  }
  frame=requestAnimationFrame(move);
}
document.addEventListener('click',e=>{
  const b=e.target.closest('[data-view]');
  if (!b) return;
  choose(b.dataset.view);
  if (matchMedia('(max-width:880px)').matches) {
    if (scrollY>54) window.scrollTo(0,54);
  } else $('aside').scrollTop=0;
});
function tags() {
  const tray = $('#labels');
  tray.replaceChildren();
  if (!visible) return;
  function tag(label,x,y,dy,view,color='#f5d290') {
    const [px,py] = scene.project(x,y);
    if (px<0||px>width||py<0||py>height) return;
    if (py+dy<16 || py+dy>height-16) dy=-dy;
    const b=document.createElement(view?'button':'span');
    if (view) b.dataset.view=view;
    b.className='tag'+(dy>0?' below':'')+(view?'':' pin');
    if (current==='windows'||current==='LEDs') b.classList.add('window');
    b.textContent=label;
    b.style.cssText=`left:${px}px;top:${py+dy}px;--accent:${color};--length:${Math.abs(dy)-15}px`;
    tray.append(b);
  }
  const pins=views[current].pins;
  if (views[current].rear || current==='windows') {
    if (current==='back') {
      tag('Rear LEDs',208,93.55,-46,'LEDs');
      tag('J2 · Power',160,184,45,'J2');
    } else if (current==='J2') {
      for (const [net,x,y,,label] of pins) tag(label||net,x,y,Math.min(92,scale*4.7),null,colors[net]);
    } else if (current==='windows' || current==='LEDs') {
      sites.forEach(([x,y],i)=>tag(`D${i+1}`,current==='LEDs'?320-x:x,y,scale<6?31:42,`D${i+1}`));
    } else {
      const [x,y]=sites[Number(current.slice(1))-1];
      tag('− K',320-x-3.4,y,47,null,colors.AIN);
      tag('+ A',320-x+3.4,y,47,null,colors.VCC);
      tag('470 Ω',320-x+3.4,y-4.25,-41,null);
    }
    return;
  }
  if (current==='plate' && scale<6) tag('Windows',112,93.55,scale<1.45?-79:-47,'windows');
  const electrodeView = ['contacts','SENSE','DRIVE','test'].includes(current);
  if (pins && scale>=Math.min(26,(width-40)/views[current].box[2])) {
    for (const [net,x,y,below,label] of pins)
      tag(label||net,x,y,(below?1:-1)*Math.min(Math.max(64,scale*.95),height*.24),null,colors[net]);
  } else if (!electrodeView && (scale>=12 || (current==='pads' && scale>=9))) {
    tag('R1',154.6,153.85,-44,'R1');
    tag('Q1',157,153.65,scale<18?-82:-54,'Q1');
    tag('R2',161.45,157.8,-43,'R2');
    tag('R3',170,154.65,-48,'R3');
    tag('J1 · Leads',159.7,160.4,50,'J1');
    if (current!=='pads' && scene.project(149,148)[1]>24) {
      tag('SENSE',149,148.5,-43,'SENSE',colors.SENSE);
      tag('DRIVE',183,149.5,-43,'DRIVE',colors.DRIVE);
    }
  } else {
    tag('SENSE',130,148.5,scale<1.45?-88:-52,'SENSE',colors.SENSE);
    tag('DRIVE',183,149.5,-52,'DRIVE',colors.DRIVE);
    tag('Solder lands',160,158,49,'pads');
  }
}
function draw(showTags=true) {
  if (!ready || !scale) return;
  scene=bench(ctx,cx,cy,width,height,scale,yaw,pitch);
  ctx.clearRect(0,0,width,height);
  ctx.imageSmoothingQuality='high';
  ctx.save();
  scene.board();
  if (views[current].rear) {
    ctx.drawImage(rear,0,0,320,217);
    if (scale>8) ctx.drawImage(rearDetail,148,66,100,130);
  } else drawFront();
  ctx.restore();
  if (populated) scene.components(views[current].rear,lit);
  $('#level').textContent=(scale/fit).toFixed(1)+'×';
  if (showTags) tags(); else $('#labels').replaceChildren();
}
function drawFront() {
  ctx.drawImage(plate,0,0,320,217);
  if (lit) ctx.drawImage(glow,72,66,80,63);
  const crop=[110,134,85,34];
  if (scale>6) ctx.drawImage(detail,...crop);
  if (visible && current!=='windows') {
    ctx.fillStyle=`rgba(8,10,11,${scale>10?.56:scale>fit*1.4?.35:.06})`;
    ctx.fillRect(0,0,320,217);
    const pins = views[current].pins;
    ctx.save();
    if (pins && scale>20) {
      ctx.beginPath();
      for (const [,x,y] of pins) {
        const r=current==='J1'?1.44:.73;
        ctx.rect(x-r,y-r,2*r,2*r);
      }
      ctx.clip();
    }
    ctx.drawImage(zones,...crop);
    ctx.restore();
  }
}
function resize() {
  width=canvas.clientWidth; height=canvas.clientHeight;
  const ratio = Math.min(devicePixelRatio,2);
  canvas.width=Math.round(width*ratio); canvas.height=Math.round(height*ratio);
  ctx.setTransform(ratio,0,0,ratio,0,0);
  fit=Math.min((width-22)/320,(height-22)/(model?275:217));
  choose(current,false);
}
new ResizeObserver(resize).observe(canvas);
$('#toggle').onclick=()=>{
  visible=!visible;
  $('#toggle').setAttribute('aria-pressed',visible);
  draw();
};
const touch=matchMedia('(pointer:coarse)').matches;
const flatHint=touch?'Pinch to zoom · Drag to pan':'Select a label · Drag to pan · Scroll to zoom';
function setParts(value) {
  populated=value;
  $('#parts').setAttribute('aria-pressed',value);
  draw();
}
$('#parts').onclick=()=>setParts(!populated);
$('#model').onclick=()=>{
  model=!model;
  $('#model').setAttribute('aria-pressed',model);
  $('#hint').textContent=model?(touch?'Drag to tilt · Two fingers to pan':'Drag to rotate · Shift-drag to pan'):flatHint;
  yaw=model?-.38:0;
  pitch=model ? .57 : 0;
  if (model) setParts(true);
  resize();
};
$('#flip').onclick=()=>choose(current==='J2'?'J1':current==='J1'?'J2':
  views[current].rear?(whole()?'plate':'windows'):(whole()?'back':'LEDs'));
$('#lights').onclick=()=>{
  lit=!lit;
  $('#lights').setAttribute('aria-pressed',lit);
  if ($('#light')) $('#light').textContent=lit?'Lights off':'Lights on';
  draw();
};
$('#fit').onclick=()=>{
  yaw=model?-.38:0;
  pitch=model ? .57 : 0;
  choose(views[current].rear?'back':'plate');
};
function adjust(factor,x=width/2,y=height/2,dx=0,dy=0) {
  cancelAnimationFrame(frame);
  const prior=scale;
  scale=Math.max(fit,Math.min(300,scale*factor));
  const clamp=(v,size)=>Math.min(size,Math.max(0,v));
  const [du,dv]=scene.delta((x-width/2)*(1-prior/scale)-dx*prior/scale,
                            (y-height/2)*(1-prior/scale)-dy*prior/scale);
  cx=clamp(cx+du,320);
  cy=clamp(cy+dv,217);
  if (scale===fit) {cx=160;cy=108.5;}
  draw();
}
$('#in').onclick=()=>adjust(1.5);
$('#out').onclick=()=>adjust(1/1.5);
canvas.onwheel=e=>{
  e.preventDefault();
  adjust(Math.exp(-Math.sign(e.deltaY)*.17),e.offsetX,e.offsetY);
};
canvas.onkeydown=e=>{
  const delta={ArrowUp:[0,60],ArrowDown:[0,-60],ArrowLeft:[60,0],ArrowRight:[-60]}[e.key];
  if (delta) adjust(1,undefined,undefined,...delta);
  else if (['+','='].includes(e.key)) adjust(1.5);
  else if (e.key==='-') adjust(1/1.5);
  else if (e.key==='Home') $('#fit').click();
  else return;
  e.preventDefault();
};
const pointers=new Map();
let tap;
function gesture() {
  const [a,b=a]=[...pointers.values()];
  return [(a.x+b.x)/2,(a.y+b.y)/2,Math.hypot(a.x-b.x,a.y-b.y)||1];
}
canvas.onpointerdown=e=>{
  canvas.setPointerCapture(e.pointerId);
  pointers.set(e.pointerId,{x:e.offsetX,y:e.offsetY});
  tap=pointers.size===1?[e.offsetX,e.offsetY]:null;
  rotating=model && pointers.size===1 && !e.shiftKey && e.button===0;
};
canvas.oncontextmenu=e=>e.preventDefault();
canvas.onpointermove=e=>{
  if (!pointers.has(e.pointerId)) return;
  const [x,y,d]=gesture();
  pointers.set(e.pointerId,{x:e.offsetX,y:e.offsetY});
  const [u,v,len]=gesture();
  if (tap && Math.hypot(u-tap[0],v-tap[1])<4) return;
  tap=null;
  if (rotating) {
    cancelAnimationFrame(frame);
    const limit=t=>Math.max(-1.32,Math.min(1.32,t));
    yaw=limit(yaw+(u-x)*.009);
    pitch=limit(pitch-(v-y)*.009);
    draw(false);
    return;
  }
  adjust(len/d,x,y,u-x,v-y);
};
canvas.onpointerup=e=>{
  pointers.delete(e.pointerId);
  if (rotating) tags();
  rotating=false;
  if (!tap || !visible) return;
  const [du,dv]=scene.delta(tap[0]-width/2,tap[1]-height/2);
  const x=cx+du, y=cy+dv;
  tap=null;
  if (views[current].rear || current==='windows' || (current==='plate' && y<125)) {
    if (views[current].rear && Math.abs(y-184)<10 && Math.abs(x-160)<16) {
      choose('J2');
      return;
    }
    const index=sites.findIndex(([u,v])=>Math.hypot(x-(views[current].rear?320-u:u),y-v)<5);
    if (index>=0) choose(current==='plate'?'windows':`D${index+1}`);
    return;
  }
  if (y>=137 && y<153 && x>=117 && x<174) choose('SENSE');
  else if (y>=144 && y<154 && x>177 && x<188) choose('DRIVE');
  else if (y>=152 && y<164 && x>152 && x<173) {
    const nearest=Object.keys(views).flatMap(k=>(views[k].pins||[]).map(([,u,v])=>[Math.hypot(x-u,y-v),k]))
      .sort((a,b)=>a[0]-b[0])[0];
    choose(scale>10 && nearest[0]<1.6?nearest[1]:'pads');
  }
};
canvas.onlostpointercapture=e=>{pointers.delete(e.pointerId);};
$('#hint').textContent=flatHint;
Promise.all(images.map(img=>img.decode())).then(()=>{
  ready=true;
  $('#status').hidden=true;
  resize();
  if (location.hash==='#3d') {
    $('#model').click();
    choose('pads',false);
  }
}).catch(()=>{$('#status').textContent='Keep the guide and its neighbouring PNGs in the same folder.';});
