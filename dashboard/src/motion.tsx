import { useEffect, useLayoutEffect, useRef, useState } from "react";
import "./motion.css";

const still = () => !("IntersectionObserver" in window) || matchMedia("(prefers-reduced-motion: reduce)").matches;

// The hook adds "reveal" itself, so nothing is hidden unless something is watching to show it.
export function useReveal<T extends HTMLElement = HTMLElement>(share = .15) {
  const ref = useRef<T>(null);
  useLayoutEffect(() => {
    const el = ref.current;
    if (!el || still()) return;
    el.classList.add("reveal");
    // Sections taller than the screen need a smaller share to stay reachable.
    const threshold = share * Math.min(1, innerHeight / (el.offsetHeight || 1));
    const seen = new IntersectionObserver(entries => {
      if (!entries.some(e => e.isIntersecting)) return;
      seen.disconnect();
      el.classList.add("in");
      el.dispatchEvent(new Event("reveal"));
    }, {threshold});
    seen.observe(el);
    return () => seen.disconnect();
  }, []);
  return ref;
}

export function Count({ to, decimals = 0, prefix = "", suffix = "" }: { to: number; decimals?: number; prefix?: string; suffix?: string }) {
  const ref = useRef<HTMLSpanElement>(null);
  const [part, setPart] = useState(1); // 1 is the exact final value
  useEffect(() => {
    const el = ref.current;
    if (!el || still()) return;
    let frame = 0, host: Element | null = null;
    const run = () => {
      const start = performance.now();
      const tick = (now: number) => {
        const t = Math.min(1, Math.max(0, now - start) / 900);
        setPart(1 - (1 - t) ** 3);
        if (t < 1) frame = requestAnimationFrame(tick);
      };
      setPart(0);
      frame = requestAnimationFrame(tick);
    };
    const seen = new IntersectionObserver(entries => {
      if (!entries.some(e => e.isIntersecting)) return;
      seen.disconnect();
      host = el.closest(".reveal:not(.in)"); // wait for a section that is still hidden
      if (host) host.addEventListener("reveal", run, {once: true});
      else run();
    });
    seen.observe(el);
    return () => { seen.disconnect(); host?.removeEventListener("reveal", run); cancelAnimationFrame(frame); setPart(1); };
  }, []);
  const show = (n: number) => prefix + n.toFixed(decimals) + suffix;
  // While counting, the hidden final value holds the width.
  return <span ref={ref} className={"count" + (part < 1 ? " counting" : "")} role="img" aria-label={show(to)}>
    {part < 1 && <span aria-hidden="true">{show(to)}</span>}
    <span aria-hidden="true">{show(part < 1 ? to * part : to)}</span>
  </span>;
}
