import { useEffect, useRef } from "react";

export default function KineticBackground() {
  const canvasRef = useRef(null);
  useEffect(() => {
    const canvas = canvasRef.current;
    const ctx = canvas?.getContext("2d");
    if (!ctx) return;
    let width = 0, height = 0, raf = 0, particles = [], dpr = 1;
    const mouse = { x: -9999, y: -9999, active: false };
    const palette = ["99, 102, 241", "56, 189, 248", "167, 139, 250", "45, 212, 191"];
    const resize = () => {
      dpr = Math.min(window.devicePixelRatio || 1, 2);
      width = window.innerWidth; height = window.innerHeight;
      canvas.width = width * dpr; canvas.height = height * dpr;
      canvas.style.width = `${width}px`; canvas.style.height = `${height}px`;
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      const count = Math.min(210, Math.max(95, Math.floor(width * height / 7200)));
      particles = Array.from({ length: count }, (_, i) => {
        const angle = Math.random() * Math.PI * 2;
        const speed = .15 + Math.random() * .42;
        return { x: Math.random() * width, y: Math.random() * height,
          vx: Math.cos(angle) * speed, vy: Math.sin(angle) * speed,
          r: .8 + Math.random() * 2.2, color: palette[i % palette.length], phase: Math.random() * 6.28 };
      });
    };
    const move = e => { mouse.x = e.clientX; mouse.y = e.clientY; mouse.active = true; };
    const leave = () => { mouse.active = false; mouse.x = -9999; mouse.y = -9999; };
    const draw = () => {
      ctx.clearRect(0, 0, width, height);
      // Soft, multi-colour halo follows the cursor
      if (mouse.active) {
        const halo = ctx.createRadialGradient(mouse.x, mouse.y, 0, mouse.x, mouse.y, 340);
        halo.addColorStop(0, "rgba(99,102,241,.12)");
        halo.addColorStop(.42, "rgba(56,189,248,.055)");
        halo.addColorStop(1, "rgba(99,102,241,0)");
        ctx.fillStyle = halo; ctx.fillRect(0, 0, width, height);
      }
      // Gentle ambient glows
      const glow1 = ctx.createRadialGradient(width*.18, height*.22, 0, width*.18, height*.22, Math.max(width,height)*.48);
      glow1.addColorStop(0, "rgba(129,140,248,.07)"); glow1.addColorStop(1, "rgba(129,140,248,0)");
      ctx.fillStyle = glow1; ctx.fillRect(0,0,width,height);
      const glow2 = ctx.createRadialGradient(width*.84, height*.78, 0, width*.84, height*.78, Math.max(width,height)*.4);
      glow2.addColorStop(0, "rgba(34,211,238,.055)"); glow2.addColorStop(1, "rgba(34,211,238,0)");
      ctx.fillStyle = glow2; ctx.fillRect(0,0,width,height);

      for (let i = 0; i < particles.length; i++) {
        const p = particles[i];
        if (mouse.active) {
          const dx = p.x - mouse.x, dy = p.y - mouse.y, dist = Math.hypot(dx,dy);
          if (dist < 190 && dist > 0) {
            const force = (190-dist)/190 * .9;
            p.vx += dx/dist * force * .045; p.vy += dy/dist * force * .045;
          }
        }
        p.vx += Math.sin(p.phase + Date.now()*.00025)*.003;
        p.vy += Math.cos(p.phase + Date.now()*.00022)*.003;
        p.vx *= .992; p.vy *= .992;
        const max = .9; const speed = Math.hypot(p.vx,p.vy);
        if (speed > max) { p.vx *= max/speed; p.vy *= max/speed; }
        p.x += p.vx; p.y += p.vy;
        if (p.x < -8) p.x = width+8; if (p.x > width+8) p.x = -8;
        if (p.y < -8) p.y = height+8; if (p.y > height+8) p.y = -8;

        // Network links, softly tinted and brighter near the cursor
        for (let j = i+1; j < particles.length; j++) {
          const q = particles[j], dx = q.x-p.x, dy = q.y-p.y, dist = Math.hypot(dx,dy);
          if (dist < 145) {
            const nearMouse = mouse.active && Math.hypot((p.x+q.x)/2-mouse.x,(p.y+q.y)/2-mouse.y) < 230;
            ctx.beginPath(); ctx.moveTo(p.x,p.y); ctx.lineTo(q.x,q.y);
            ctx.strokeStyle = `rgba(${nearMouse ? "125,160,255" : p.color},${(1-dist/145)*(nearMouse?.28:.13)})`;
            ctx.lineWidth = nearMouse ? 1.15 : .75; ctx.stroke();
          }
        }
        // Glow around nodes + crisp center
        ctx.beginPath(); ctx.arc(p.x,p.y,p.r*3.5,0,Math.PI*2);
        ctx.fillStyle = `rgba(${p.color},.09)`; ctx.fill();
        ctx.beginPath(); ctx.arc(p.x,p.y,p.r,0,Math.PI*2);
        ctx.fillStyle = `rgba(${p.color},${.5+Math.sin(p.phase+Date.now()*.001)*.2})`; ctx.fill();
      }
      // Cursor ripple rings
      if (mouse.active) {
        ctx.beginPath(); ctx.arc(mouse.x,mouse.y,24+Math.sin(Date.now()*.003)*3,0,Math.PI*2);
        ctx.strokeStyle = "rgba(129,140,248,.22)"; ctx.lineWidth = 1; ctx.stroke();
        ctx.beginPath(); ctx.arc(mouse.x,mouse.y,6,0,Math.PI*2);
        ctx.fillStyle = "rgba(165,180,252,.35)"; ctx.fill();
      }
      raf = requestAnimationFrame(draw);
    };
    resize(); draw();
    window.addEventListener("resize", resize); window.addEventListener("mousemove", move); window.addEventListener("mouseleave", leave);
    return () => { cancelAnimationFrame(raf); window.removeEventListener("resize", resize); window.removeEventListener("mousemove", move); window.removeEventListener("mouseleave", leave); };
  }, []);
  return <canvas ref={canvasRef} className="kinetic-canvas" aria-hidden="true" />;
}
