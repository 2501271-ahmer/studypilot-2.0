"use client";

import { useEffect, useRef } from "react";

// Clean, subtle falling digital rain — ONLY rendered in Cyber Mode so text stays razor sharp.
export default function CyberRain({ color = "#00ff9d" }: { color?: string }) {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const chars = "01アイウエオカキクケコサシスセソタチツテト";
    const fontSize = 15;
    let width = (canvas.width = window.innerWidth);
    let height = (canvas.height = window.innerHeight);
    let cols = Math.floor(width / fontSize);
    let drops = Array.from({ length: cols }, () => Math.floor(Math.random() * -40));

    const onResize = () => {
      width = canvas.width = window.innerWidth;
      height = canvas.height = window.innerHeight;
      cols = Math.floor(width / fontSize);
      drops = Array.from({ length: cols }, () => Math.floor(Math.random() * -40));
    };
    window.addEventListener("resize", onResize);

    const draw = () => {
      ctx.fillStyle = "rgba(5, 10, 14, 0.1)";
      ctx.fillRect(0, 0, width, height);
      ctx.font = `${fontSize}px monospace`;

      for (let i = 0; i < drops.length; i++) {
        const ch = chars[Math.floor(Math.random() * chars.length)];
        const x = i * fontSize;
        const y = drops[i] * fontSize;

        ctx.fillStyle = Math.random() > 0.94 ? "#d9fff0" : color;
        ctx.fillText(ch, x, y);

        if (y > height && Math.random() > 0.975) {
          drops[i] = Math.floor(Math.random() * -12);
        } else {
          drops[i]++;
        }
      }
    };

    const timer = window.setInterval(draw, 48);
    return () => {
      window.clearInterval(timer);
      window.removeEventListener("resize", onResize);
    };
  }, [color]);

  return (
    <canvas
      ref={canvasRef}
      aria-hidden="true"
      className="pointer-events-none fixed inset-0 z-0 opacity-25"
    />
  );
}
