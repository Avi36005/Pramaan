import { useEffect, useRef } from "react";
import "./stack.css";

const FRONT = -32;           // angle where the labels read best
const TILT = 56;
const rad = Math.PI / 180;
const nearest = (from: number, to: number) => from + ((((to - from) % 360) + 540) % 360) - 180;

/** The 3D pipeline. It turns by itself, slower while the labels face the reader, and can be dragged. */
export function Stack({ image, active, hold }: { image: string; active: number; hold: boolean }) {
  const box = useRef<HTMLDivElement>(null);
  const layers = useRef<HTMLDivElement>(null);
  const holding = useRef(hold);
  const settleUntil = useRef(0);
  const first = useRef(true);
  useEffect(() => { holding.current = hold; }, [hold]);
  // A chosen stage turns to the front and stays there long enough to read.
  useEffect(() => {
    if (first.current) { first.current = false; return; }
    settleUntil.current = performance.now() + 6000;
  }, [active]);

  useEffect(() => {
    const host = box.current!, el = layers.current!;
    const still = matchMedia("(prefers-reduced-motion: reduce)");
    let angle = FRONT, tilt = TILT, wantTilt = TILT, last = 0, frame = 0, visible = true, dragX: number | null = null;
    const paint = () => {
      el.style.transform = `rotateX(${tilt.toFixed(2)}deg) rotateZ(${angle.toFixed(2)}deg)`;
      // Keep slab edges and shadows on the side that faces down on screen.
      el.style.setProperty("--sx", Math.sin(angle * rad).toFixed(3));
      el.style.setProperty("--sy", Math.cos(angle * rad).toFixed(3));
    };
    const tick = (now: number) => {
      const dt = Math.min(.05, (now - last) / 1000);
      last = now;
      if (dragX === null && !still.matches) {
        if (holding.current || now < settleUntil.current) angle += (nearest(angle, FRONT) - angle) * Math.min(1, dt * 4);
        else angle += dt * 20 * (1 - .6 * Math.cos((angle - FRONT) * rad));
        tilt += (wantTilt - tilt) * Math.min(1, dt * 5);
      }
      paint();
      frame = visible ? requestAnimationFrame(tick) : 0;
    };
    const start = () => { if (!frame && visible) { last = performance.now(); frame = requestAnimationFrame(tick); } };
    const down = (e: PointerEvent) => { dragX = e.clientX; host.setPointerCapture(e.pointerId); };
    const move = (e: PointerEvent) => {
      if (dragX !== null) { angle -= (e.clientX - dragX) * .5; dragX = e.clientX; return; }
      const r = host.getBoundingClientRect();
      wantTilt = TILT - 9 * ((e.clientY - r.top) / r.height - .5);
    };
    const up = () => { if (dragX !== null) settleUntil.current = 0; dragX = null; };
    const leave = () => { wantTilt = TILT; };
    const seen = new IntersectionObserver(([x]) => {
      visible = x.isIntersecting;
      if (visible) start(); else { cancelAnimationFrame(frame); frame = 0; }
    });
    seen.observe(host);
    host.addEventListener("pointerdown", down);
    host.addEventListener("pointermove", move);
    host.addEventListener("pointerup", up);
    host.addEventListener("pointercancel", up);
    host.addEventListener("pointerleave", leave);
    paint();
    start();
    return () => {
      cancelAnimationFrame(frame);
      seen.disconnect();
      host.removeEventListener("pointerdown", down);
      host.removeEventListener("pointermove", move);
      host.removeEventListener("pointerup", up);
      host.removeEventListener("pointercancel", up);
      host.removeEventListener("pointerleave", leave);
    };
  }, []);

  return <div className="model" aria-hidden="true" ref={box}>
    <div className="layers" ref={layers}>
      {[0,1,2,3].map(i=><i key={i} className="spark"/>)}
      {[3,2,1,0].map(i=><div key={i} className={"slab layer"+i+(i===active?" lit":"")}>
        {i===0 && <><img alt="" src={image} draggable={false}/><div className="laser"/></>}
        {i===1 && <><div className="circuits"/><div className="chip"><span>Patram</span><small>1.5 &nbsp; / &nbsp; 7B</small></div></>}
        {i===2 && <div className="equations">{["Σ","−","+","="].map(x=><b key={x}>{x}</b>)}</div>}
        {i===3 && <div className="routes"><b>Accept</b><b>Review</b><b>Abstain</b></div>}
      </div>)}
    </div>
  </div>;
}
