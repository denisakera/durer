'use strict';
// Orthographic bench view. Units are millimetres; z=0 is the visible face.
// Project the same coordinates for artwork, component meshes and callouts.
function bench(ctx, cx, cy, width, height, scale, yaw, pitch) {
  const a=Math.cos(yaw), b=Math.sin(yaw), c=Math.cos(pitch), d=Math.sin(pitch);
  function project(x,y,z=0) {
    x-=cx; y-=cy;
    return [width/2+scale*(a*x+b*z),height/2+scale*(c*y+d*(b*x-a*z))];
  }
  function plane(z=0) {
    ctx.transform(a*scale,b*d*scale,0,c*scale,...project(0,0,z));
  }
  function delta(u,v) {
    const x=u/(a*scale);
    return [x,(v/scale-b*d*x)/c];
  }
  function polygon(points,color) {
    ctx.fillStyle=color;
    ctx.beginPath();
    for (const point of points) ctx.lineTo(...point);
    ctx.closePath();
    ctx.fill();
  }
  function gradient(x,y,z,w,h,colors) {
    const g=ctx.createLinearGradient(...project(x-w/2,y-h/2,z),...project(x+w/2,y+h/2,z));
    colors.forEach((color,i)=>g.addColorStop(i/(colors.length-1),color));
    return g;
  }
  // Extrude a chamfered outline and draw only faces towards the viewer.
  function block(x,y,z,w,h,t,material,chamfer=.045) {
    const r=Math.min(w/3,h/3,chamfer);
    const l=x-w/2, u=y-h/2, m=x+w/2, v=y+h/2;
    const outline=[[l+r,u],[m-r,u],[m,u+r],[m,v-r],[m-r,v],[l+r,v],[l,v-r],[l,u+r]];
    const bottom=outline.map(([i,j])=>project(i,j,z));
    const top=outline.map(([i,j])=>project(i,j,z+t));
    top.forEach(([i,j],k)=>{
      const n=(k+1)%8;
      if ((top[n][0]-i)*(bottom[k][1]-j)-(top[n][1]-j)*(bottom[k][0]-i)<0)
        polygon([top[k],top[n],bottom[n],bottom[k]],material[k%2?2:k%4?1:0]);
    });
    polygon(top,gradient(x,y,z+t,w,h,material.slice(3)));
  }
  const alloy=['#787d7c','#4a5359','#b9c0c3','#8999a2','#fafcfd','#9ba7ad','#dae0e2','#838d98'];
  const epoxy=['#23252a','#101317','#424750','#575b61','#303339','#15191b'];
  const ceramic=['#9e917b','#726c62','#e2dfd2','#ebe5d9','#ada895'];
  function shadow(x,y,w,h) {
    ctx.save();
    plane();
    const g=ctx.createRadialGradient(0,0,0,0,0,1);
    g.addColorStop(0,'#000e');g.addColorStop(.53,'#000a');g.addColorStop(1,'#0000');
    ctx.translate(x+.08,y+.12);
    ctx.scale(w*.91,h*.91);
    ctx.fillStyle=g;
    ctx.fillRect(-1,-1,2,2);
    ctx.restore();
  }
  function mark(x,y,z,txt,size,vertical) {
    if (scale*size<6) return;
    ctx.save();
    plane(z);
    ctx.translate(x,y);
    if (vertical) ctx.rotate(-Math.PI/2);
    ctx.scale(size/100,size/100);
    ctx.font='bold 100px monospace';
    ctx.textAlign='center';
    ctx.textBaseline='middle';
    ctx.fillStyle='#dfdfd6';
    ctx.fillText(txt,0,0);
    ctx.restore();
  }
  function resistor(x,y,vertical,code) {
    function part(s,z,length,w,t,mat) {
      if (vertical) block(x,y+s,z,w,length,t,mat);
      else block(x+s,y,z,length,w,t,mat);
    }
    shadow(x,y,vertical?1:2.2,vertical?2.2:1);
    for (const s of [-1,1]) part(.78*s,0,.5,.78,.14,alloy);
    part(0,.08,1.56,.78,.36,ceramic);
    part(0,.44,1.1,.76,.07,epoxy);
    for (const s of [-1,1]) part(.66*s,.07,.29,.81,.45,alloy);
    mark(x,y,.52,code,.30,vertical);
  }
  function transistor() {
    const [x,y]=steps.Q1.box;
    shadow(x,y,3,3.4);
    for (const [,u,v] of steps.Q1.pins) {
      const sign=Math.sign(u-x);
      block(u,v,0,.82,.49,.12,alloy);
      block(u,v,.11,.52,.38,.13,alloy);
      block(x+sign*.84,v,.21,.16,.38,.35,alloy);
      block(x+sign*.72,v,.45,.38,.38,.13,alloy);
    }
    block(x,y,.12,1.34,2.92,.94,epoxy,.13);
    mark(x,y,1.06,'138',.44,true);
    ctx.save();
    plane(1.06);
    ctx.beginPath();
    ctx.arc(x-.38,y-1.12,.11,0,Math.PI*2);
    ctx.fillStyle='#e5e0d5';
    ctx.fill();
    ctx.restore();
  }
  function wire(path,diameter,color) {
    ctx.save();
    ctx.lineCap='round';
    ctx.beginPath();
    ctx.moveTo(...project(...path[0]));
    ctx.bezierCurveTo(...path.slice(1).flatMap(p=>project(...p)));
    for (const [size,tint] of [[1.08,'#171919'],[1,color],[.32,'#ffffff44']]) {
      ctx.strokeStyle=tint;ctx.lineWidth=diameter*scale*size;ctx.stroke();
    }
    ctx.restore();
  }
  function leads(jack) {
    const insulation={AIN:'#4697c1',GND:'#272931',VCC:'#be4939'};
    for (const [name,x,y] of views[jack].pins) {
      const s=(x-160)*.28;
      shadow(x,y,1.6,2);
      block(x,y,0,1.04,1.42,.31,alloy,.39);
      wire([[x,y,.24],[x,y+.4,.37],[x+s*.3,y+.75,.45],[x+s*.4,y+1,.65]],.33,'#c19059');
      wire([[x+s*.4,y+1,.65],[x+s,y+2,.91],[x+s*2,y+3,1.5],[x+s*2,y+5,2]],.68,insulation[name]);
    }
  }
  function emitter(x,y,lit) {
    resistor(x+3.4,y-3.5,true,'471');
    shadow(x,y,2.5,1.6);
    for (const s of [-1,1]) {
      block(x+s*3.4,y,0,.92,1.1,.25,alloy,.3);
      wire([[x+s*3.4,y,.22],[x+s*2.6,y+.15,.62],[x+s*1.45,y-.16,.68],[x+s*.86,y,.65]],.19,s<0?'#353d4b':'#b95131');
    }
    // The lens is against the laminate. Only the carrier and terminations face out.
    block(x,y,0,1.82,1.18,.46,lit?
      ['#ffa021','#e07113','#ffcc61','#ffedac','#ffab31']:ceramic);
    block(x,y,.46,2,1.25,.26,ceramic);
    for (const s of [-1,1]) block(x+s*.82,y,.48,.36,1.25,.27,alloy);
    block(x-.4,y,.72,.13,1.2,.02,epoxy);
  }
  function components(rear,lit) {
    if (rear) {
      sites.forEach(([x,y])=>emitter(320-x,y,lit));
      leads('J2');
    } else {
      for (const [key,code] of [['R1','106'],['R2','103'],['R3','105']]) {
        const [x,y]=steps[key].box;
        resistor(x,y,key==='R1',code);
      }
      transistor();
      if (current==='J1') leads('J1');
    }
  }
  function board() {
    block(160,108.5,-1,320,217,1,['#9c8452','#6b583c','#c7ae79','#141819','#141819'],3);
    plane();
    ctx.beginPath();
    ctx.roundRect(0,0,320,217,3);
    ctx.clip();
  }
  return {project,delta,board,components};
}
