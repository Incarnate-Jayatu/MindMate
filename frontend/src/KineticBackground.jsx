import { useEffect, useRef } from "react";

// A lightweight, dependency-free pseudo-3D neural field. Nodes live in 3D space,
// rotate gently and respond to pointer position through parallax + repulsion.
export default function KineticBackground() {
  const canvasRef = useRef(null);
  useEffect(() => {
    const canvas = canvasRef.current;
    const ctx = canvas?.getContext("2d");
    if (!ctx) return;
    let w = 0, h = 0, dpr = 1, raf = 0, nodes = [], tick = 0;
    const pointer = { x: 0, y: 0, nx: 0, ny: 0, active: false };
    const colors = ["99,102,241", "56,189,248", "167,139,250", "45,212,191", "129,140,248"];
    const reduced = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
    const resize = () => {
      dpr = Math.min(devicePixelRatio || 1, 2); w = innerWidth; h = innerHeight;
      canvas.width = w*dpr; canvas.height = h*dpr; canvas.style.width = `${w}px`; canvas.style.height = `${h}px`;
      ctx.setTransform(dpr,0,0,dpr,0,0);
      const count = Math.min(260, Math.max(150, Math.floor(w*h/4800)));
      nodes = Array.from({length:count},(_,i)=>{
        // Distribute through a broad, softly spherical volume.
        const theta = Math.random()*Math.PI*2, z = Math.random()*2-1, rr = Math.sqrt(1-z*z);
        const radius = .25+Math.random()*.78;
        return { x:Math.cos(theta)*rr*radius, y:z*radius, z:Math.sin(theta)*rr*radius,
          phase:Math.random()*Math.PI*2, size:.7+Math.random()*2.1, color:colors[i%colors.length], drift:Math.random()*.35 };
      });
    };
    const onMove=e=>{pointer.nx=(e.clientX/w-.5)*2;pointer.ny=(e.clientY/h-.5)*2;pointer.active=true;};
    const onLeave=()=>{pointer.active=false;pointer.nx=pointer.ny=0;};
    const project=(n,rot)=>{
      const a=rot+pointer.x*.22, b=pointer.y*.16;
      let x=n.x*Math.cos(a)-n.z*Math.sin(a), z=n.x*Math.sin(a)+n.z*Math.cos(a);
      let y=n.y*Math.cos(b)-z*Math.sin(b); z=n.y*Math.sin(b)+z*Math.cos(b);
      const perspective=480/(480+z*260);
      return {x:w*.5+x*Math.min(w,h)*.62*perspective, y:h*.5+y*Math.min(w,h)*.62*perspective,
        depth:z, scale:perspective};
    };
    const draw=()=>{
      tick+=.008; pointer.x+=(pointer.nx-pointer.x)*.035;pointer.y+=(pointer.ny-pointer.y)*.035;
      ctx.clearRect(0,0,w,h);
      // Ambient aurora-like wash
      const wash=ctx.createRadialGradient(w*.5,h*.48,0,w*.5,h*.48,Math.max(w,h)*.7);
      wash.addColorStop(0,"rgba(73,86,180,.075)");wash.addColorStop(.45,"rgba(24,161,210,.035)");wash.addColorStop(1,"rgba(0,0,0,0)");
      ctx.fillStyle=wash;ctx.fillRect(0,0,w,h);
      if(pointer.active){const g=ctx.createRadialGradient(pointer.nx*w/2+w/2,pointer.ny*h/2+h/2,0,pointer.nx*w/2+w/2,pointer.ny*h/2+h/2,300);g.addColorStop(0,"rgba(90,110,255,.14)");g.addColorStop(1,"rgba(90,110,255,0)");ctx.fillStyle=g;ctx.fillRect(0,0,w,h);}
      const rot=tick+(pointer.x*.18); const pts=nodes.map(n=>project(n,rot));
      // Connections, weighted by depth and pointer proximity.
      for(let i=0;i<pts.length;i++)for(let j=i+1;j<pts.length;j++){
        const p=pts[i],q=pts[j],dx=q.x-p.x,dy=q.y-p.y,dist=Math.hypot(dx,dy);
        if(dist<Math.min(150,Math.max(100,w*.115))){
          const midx=(p.x+q.x)/2,midy=(p.y+q.y)/2,near=pointer.active&&Math.hypot(midx-(pointer.nx*w/2+w/2),midy-(pointer.ny*h/2+h/2))<250;
          const alpha=(1-dist/150)*(.11+Math.max(0,(p.depth+q.depth+2)/4)*.08)+(near?.24:0);
          ctx.beginPath();ctx.moveTo(p.x,p.y);ctx.lineTo(q.x,q.y);ctx.strokeStyle=`rgba(${near?"130,170,255":nodes[i].color},${Math.min(.5,alpha)})`;ctx.lineWidth=near?1.25:.65;ctx.stroke();
        }
      }
      // Depth-sorted luminous nodes
      pts.map((p,i)=>({p,n:nodes[i]})).sort((a,b)=>a.p.depth-b.p.depth).forEach(({p,n})=>{
        const pulse=.72+.28*Math.sin(tick*2.4+n.phase),r=n.size*p.scale*pulse;
        ctx.beginPath();ctx.arc(p.x,p.y,r*5.5,0,Math.PI*2);ctx.fillStyle=`rgba(${n.color},${.035+.035*pulse})`;ctx.fill();
        ctx.beginPath();ctx.arc(p.x,p.y,r*2.1,0,Math.PI*2);ctx.fillStyle=`rgba(${n.color},.16)`;ctx.fill();
        ctx.beginPath();ctx.arc(p.x,p.y,r,0,Math.PI*2);ctx.fillStyle=`rgba(${n.color},${.55+.3*pulse})`;ctx.fill();
      });
      // Pointer focal rings
      if(pointer.active){const x=pointer.nx*w/2+w/2,y=pointer.ny*h/2+h/2;ctx.beginPath();ctx.arc(x,y,35+Math.sin(tick*3)*3,0,Math.PI*2);ctx.strokeStyle="rgba(125,160,255,.25)";ctx.lineWidth=1;ctx.stroke();}
      if(!reduced)raf=requestAnimationFrame(draw);
    };
    resize();draw();window.addEventListener("resize",resize);window.addEventListener("mousemove",onMove);window.addEventListener("mouseleave",onLeave);
    return()=>{cancelAnimationFrame(raf);window.removeEventListener("resize",resize);window.removeEventListener("mousemove",onMove);window.removeEventListener("mouseleave",onLeave);};
  },[]);
  return <canvas ref={canvasRef} className="kinetic-canvas" aria-hidden="true"/>;
}
