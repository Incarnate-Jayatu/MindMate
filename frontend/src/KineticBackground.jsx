import { useEffect, useRef } from "react";

// A light, full-screen flowing-field animation. Soft ribbons and floating
// particles bend gently toward the pointer without competing with the UI.
export default function KineticBackground() {
  const canvasRef = useRef(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    const ctx = canvas?.getContext("2d");
    if (!ctx) return;

    let width = 0;
    let height = 0;
    let dpr = 1;
    let frame = 0;
    let time = 0;
    let particles = [];
    let running = true;
    const reducedMotion = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
    const pointer = { x: 0, y: 0, tx: 0, ty: 0, active: false };
    const palette = ["66, 153, 225", "45, 190, 190", "139, 132, 232", "117, 185, 220"];

    const resize = () => {
      width = window.innerWidth;
      height = window.innerHeight;
      dpr = Math.min(window.devicePixelRatio || 1, 2);
      canvas.width = Math.round(width * dpr);
      canvas.height = Math.round(height * dpr);
      canvas.style.width = `${width}px`;
      canvas.style.height = `${height}px`;
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      const count = Math.min(150, Math.max(75, Math.floor((width * height) / 10500)));
      particles = Array.from({ length: count }, (_, i) => ({
        x: Math.random() * width,
        y: Math.random() * height,
        phase: Math.random() * Math.PI * 2,
        speed: 0.12 + Math.random() * 0.32,
        size: 1 + Math.random() * 2.2,
        color: palette[i % palette.length],
        drift: 12 + Math.random() * 34,
      }));
    };

    const onPointerMove = (event) => {
      pointer.tx = event.clientX;
      pointer.ty = event.clientY;
      pointer.active = true;
    };
    const onPointerLeave = () => { pointer.active = false; };

    const draw = () => {
      time += reducedMotion ? 0 : 0.006;
      pointer.x += (pointer.tx - pointer.x) * 0.035;
      pointer.y += (pointer.ty - pointer.y) * 0.035;
      ctx.clearRect(0, 0, width, height);

      // Soft colour atmosphere, deliberately pale so foreground text stays crisp.
      const atmosphere = ctx.createLinearGradient(0, 0, width, height);
      atmosphere.addColorStop(0, "rgba(190, 224, 255, 0.13)");
      atmosphere.addColorStop(0.52, "rgba(224, 231, 255, 0.08)");
      atmosphere.addColorStop(1, "rgba(190, 245, 239, 0.12)");
      ctx.fillStyle = atmosphere;
      ctx.fillRect(0, 0, width, height);

      // Flowing aurora ribbons span the viewport rather than clustering centrally.
      for (let band = 0; band < 5; band++) {
        const baseY = height * (0.12 + band * 0.19);
        const amplitude = 22 + band * 7;
        const phase = time * (0.7 + band * 0.08) + band * 1.25;
        ctx.beginPath();
        for (let x = -30; x <= width + 30; x += 18) {
          const wave = Math.sin(x * 0.0042 + phase) * amplitude
            + Math.sin(x * 0.009 + phase * 0.72) * 11;
          const influence = pointer.active
            ? Math.exp(-Math.pow((x - pointer.x) / Math.max(180, width * 0.2), 2)) * (pointer.y - baseY) * 0.055
            : 0;
          const y = baseY + wave + influence;
          if (x === -30) ctx.moveTo(x, y); else ctx.lineTo(x, y);
        }
        ctx.strokeStyle = [
          "rgba(92, 170, 232, 0.12)",
          "rgba(70, 190, 185, 0.10)",
          "rgba(151, 143, 231, 0.09)",
          "rgba(106, 177, 218, 0.10)",
          "rgba(119, 198, 190, 0.08)",
        ][band];
        ctx.lineWidth = 18 + band * 3;
        ctx.lineCap = "round";
        ctx.shadowBlur = 22;
        ctx.shadowColor = "rgba(122, 184, 224, 0.12)";
        ctx.stroke();
      }
      ctx.shadowBlur = 0;

      // Airy particles drift along the field and gently respond to the pointer.
      particles.forEach((particle) => {
        const flow = Math.sin(time * 1.4 + particle.phase) * particle.drift;
        let x = particle.x + flow + Math.sin(time + particle.phase) * 8;
        let y = particle.y + Math.cos(time * 1.1 + particle.phase) * particle.drift * 0.55;
        if (pointer.active) {
          const dx = x - pointer.x;
          const dy = y - pointer.y;
          const distance = Math.hypot(dx, dy) || 1;
          const force = Math.max(0, 1 - distance / 190) * 17;
          x += (dx / distance) * force;
          y += (dy / distance) * force;
        }
        const alpha = 0.22 + (Math.sin(time * 2 + particle.phase) + 1) * 0.12;
        ctx.beginPath();
        ctx.arc(x, y, particle.size, 0, Math.PI * 2);
        ctx.fillStyle = `rgba(${particle.color}, ${alpha})`;
        ctx.fill();
      });

      // A subtle cursor aura gives the background a tactile response.
      if (pointer.active) {
        const glow = ctx.createRadialGradient(pointer.x, pointer.y, 0, pointer.x, pointer.y, 210);
        glow.addColorStop(0, "rgba(112, 190, 235, 0.10)");
        glow.addColorStop(1, "rgba(112, 190, 235, 0)");
        ctx.fillStyle = glow;
        ctx.fillRect(pointer.x - 210, pointer.y - 210, 420, 420);
      }

      if (!reducedMotion && running) frame = requestAnimationFrame(draw);
    };

    resize();
    draw();
    window.addEventListener("resize", resize);
    window.addEventListener("pointermove", onPointerMove, { passive: true });
    window.addEventListener("pointerleave", onPointerLeave);
    return () => {
      running = false;
      cancelAnimationFrame(frame);
      window.removeEventListener("resize", resize);
      window.removeEventListener("pointermove", onPointerMove);
      window.removeEventListener("pointerleave", onPointerLeave);
    };
  }, []);

  return <canvas ref={canvasRef} className="kinetic-canvas" aria-hidden="true" />;
}
