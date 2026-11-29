import { useEffect, useRef } from "react";

// Light-mode futuristic holographic field with perspective grid, orbit rings and cursor-reactive constellations.
export default function KineticBackground() {
 const canvasRef=useRef(null);
 useEffect(()=>{
  const canvas=canvasRef.current,ctx=canvas?.getContext("2d");if(!ctx)return;
  let w=0,h=0,dpr=1,frame=0,t=0,running=true,points=[];
  const reduced=window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
  const pointer={x:-999,y:-999,tx:-999,ty:-999,active:false};
  const resize=()=>{w=innerWidth;h=innerHeight;dpr=Math.min(devicePixelRatio||1,2);canvas.width=w*dpr;canvas.height=h*dpr;canvas.style.width=w+"px";canvas.style.height=h+"px";ctx.setTransform(dpr,0,0,dpr,0,0);points=Array.from({length:Math.min(115,Math.max(55,Math.floor(w*h/15000)))},()=>({x:Math.random()*w,y:Math.random()*h,z:.25+Math.random()*.75,phase:Math.random()*6.28,r:1+Math.random()*1.8}));};
  const move=e=>{pointer.tx=e.clientX;pointer.ty=e.clientY;pointer.active=true;},leave=()=>pointer.active=false;
  function draw(){
   t+=reduced?0:.006;pointer.x+=(pointer.tx-pointer.x)*.06;pointer.y+=(pointer.ty-pointer.y)*.06;ctx.clearRect(0,0,w,h);
   const bg=ctx.createLinearGradient(0,0,w,h);bg.addColorStop(0,"rgba(222,242,255,.22)");bg.addColorStop(.5,"rgba(248,250,255,.08)");bg.addColorStop(1,"rgba(218,250,246,.20)");ctx.fillStyle=bg;ctx.fillRect(0,0,w,h);
   // Perspective holographic grid
   ctx.strokeStyle="rgba(75,145,194,.075)";ctx.lineWidth=1;const horizon=h*.43;
   for(let i=-16;i<=16;i++){ctx.beginPath();ctx.moveTo(w/2+i*22,horizon);ctx.lineTo(w/2+i*w*.075,h);ctx.stroke();}
   for(let j=0;j<18;j++){let p=j/18,y=horizon+(h-horizon)*p*p;ctx.beginPath();ctx.moveTo(0,y);ctx.lineTo(w,y);ctx.stroke();}
   // HUD orbit rings in asymmetric positions
   [[w*.16,h*.22,Math.min(w,h)*.14],[w*.84,h*.78,Math.min(w,h)*.19],[w*.77,h*.18,Math.min(w,h)*.09]].forEach(([cx,cy,r],i)=>{
    ctx.save();ctx.translate(cx,cy);ctx.rotate(t*(i%2?-.15:.12));ctx.strokeStyle="rgba(62,150,207,.12)";
    [1,.78,.55].forEach(s=>{ctx.beginPath();ctx.arc(0,0,r*s,0,Math.PI*2);ctx.stroke();});
    ctx.setLineDash([3,9]);ctx.beginPath();ctx.arc(0,0,r*1.12,t*2+i,t*2+i+2.3);ctx.stroke();ctx.setLineDash([]);
    for(let a=0;a<12;a++){let ang=a*Math.PI/6;ctx.beginPath();ctx.moveTo(Math.cos(ang)*r*.88,Math.sin(ang)*r*.88);ctx.lineTo(Math.cos(ang)*r,Math.sin(ang)*r);ctx.stroke();}ctx.restore();
   });
   const mapped=points.map(p=>{let x=p.x+Math.sin(t+p.phase)*18*p.z,y=p.y+Math.cos(t*1.2+p.phase)*14*p.z;if(pointer.active){let dx=x-pointer.x,dy=y-pointer.y,d=Math.hypot(dx,dy)||1,f=Math.max(0,1-d/230)*18*p.z;x+=dx/d*f;y+=dy/d*f;}return{x,y,p};});
   mapped.forEach((a,i)=>mapped.slice(i+1).forEach(b=>{let d=Math.hypot(a.x-b.x,a.y-b.y);if(d<135){ctx.strokeStyle=`rgba(58,139,190,${(1-d/135)*.13*Math.min(a.p.z,b.p.z)})`;ctx.lineWidth=.8;ctx.beginPath();ctx.moveTo(a.x,a.y);ctx.lineTo(b.x,b.y);ctx.stroke();}}));
   mapped.forEach(({x,y,p})=>{ctx.beginPath();ctx.arc(x,y,p.r*p.z,0,Math.PI*2);ctx.fillStyle=`rgba(55,145,200,${.22+.28*p.z})`;ctx.fill();ctx.beginPath();ctx.arc(x,y,p.r*p.z+2.5,0,Math.PI*2);ctx.strokeStyle="rgba(100,190,220,.12)";ctx.stroke();});
   ctx.strokeStyle="rgba(61,160,206,.10)";ctx.lineWidth=1.2;ctx.beginPath();ctx.arc(w*.5,h*.5,Math.min(w,h)*.35,t*.25,t*.25+1.1);ctx.stroke();
   if(pointer.active){const g=ctx.createRadialGradient(pointer.x,pointer.y,0,pointer.x,pointer.y,190);g.addColorStop(0,"rgba(93,190,224,.13)");g.addColorStop(1,"rgba(93,190,224,0)");ctx.fillStyle=g;ctx.fillRect(pointer.x-190,pointer.y-190,380,380);}
   if(!reduced&&running)frame=requestAnimationFrame(draw);
  }
  resize();draw();window.addEventListener("resize",resize);window.addEventListener("pointermove",move,{passive:true});window.addEventListener("pointerleave",leave);
  return()=>{running=false;cancelAnimationFrame(frame);window.removeEventListener("resize",resize);window.removeEventListener("pointermove",move);window.removeEventListener("pointerleave",leave);};
 },[]);
 return <canvas ref={canvasRef} className="kinetic-canvas" aria-hidden="true"/>;
}
