/**
 * Vitrine 3D executável: renderer Three.js completo (Scene, câmera, luzes,
 * WebGLRenderer, requestAnimationFrame, resize, cleanup/dispose), fallback
 * SVG sem WebGL e respeito a prefers-reduced-motion (quadro estático, sem
 * loop). GSAP anima a entrada do texto, também sob reduced-motion.
 */

import { useEffect, useRef, useState } from "react";
import * as THREE from "three";
import gsap from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";
import { useGSAP } from "@gsap/react";
import { createHeroArtifactModel } from "./createHeroArtifactModel";
import "./tokens.css";

gsap.registerPlugin(ScrollTrigger, useGSAP);

export interface HeroShowcaseProps {
  readonly title: string;
  readonly subtitle: string;
  readonly ctaLabel: string;
  readonly onExplore: () => void;
}

export function HeroShowcaseSection({
  title,
  subtitle,
  ctaLabel,
  onExplore,
}: HeroShowcaseProps) {
  const sectionRef = useRef<HTMLElement | null>(null);
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const [webglFailed, setWebglFailed] = useState<boolean>(false);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;

    let renderer: THREE.WebGLRenderer;
    try {
      renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true });
    } catch {
      setWebglFailed(true);
      return;
    }
    if (!renderer.getContext()) {
      renderer.dispose();
      setWebglFailed(true);
      return;
    }

    const scene = new THREE.Scene();
    const camera = new THREE.PerspectiveCamera(42, 4 / 3, 0.1, 100);
    camera.position.set(0, 0.4, 4.2);
    camera.lookAt(0, 0, 0);

    const ambient = new THREE.AmbientLight(0xffffff, 0.65);
    const keyLight = new THREE.DirectionalLight(0xe2e8f0, 1.35);
    keyLight.position.set(4, 6, 5);
    const rimLight = new THREE.DirectionalLight(0x38bdf8, 0.75);
    rimLight.position.set(-4, -2, -3);
    scene.add(ambient, keyLight, rimLight);

    const model = createHeroArtifactModel();
    scene.add(model.group);

    const reducedQuery = window.matchMedia("(prefers-reduced-motion: reduce)");
    let rafId = 0;
    let lastTimestamp: number | null = null;
    let disposed = false;

    function resize() {
      const width = canvas?.clientWidth ?? 0;
      const height = canvas?.clientHeight ?? 0;
      if (!canvas || width === 0 || height === 0) return;
      renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
      renderer.setSize(width, height, false);
      camera.aspect = width / height;
      camera.updateProjectionMatrix();
      if (reducedQuery.matches) {
        renderer.render(scene, camera); // quadro estático após resize
      }
    }

    function frame(timestamp: number) {
      if (disposed) return;
      const deltaSeconds =
        lastTimestamp === null
          ? 0.016
          : Math.min((timestamp - lastTimestamp) / 1000, 0.05);
      lastTimestamp = timestamp;
      if (!document.hidden) {
        model.tick(deltaSeconds, reducedQuery.matches);
        renderer.render(scene, camera);
      }
      rafId = window.requestAnimationFrame(frame);
    }

    function startOrStopLoop() {
      window.cancelAnimationFrame(rafId);
      lastTimestamp = null;
      if (reducedQuery.matches) {
        model.tick(0, true);
        renderer.render(scene, camera); // pose de repouso, sem loop
      } else {
        rafId = window.requestAnimationFrame(frame);
      }
    }

    function handleContextLost(event: Event) {
      event.preventDefault();
      window.cancelAnimationFrame(rafId);
      setWebglFailed(true);
    }

    const resizeObserver =
      typeof ResizeObserver !== "undefined" ? new ResizeObserver(resize) : null;
    resizeObserver?.observe(canvas);
    window.addEventListener("resize", resize);
    canvas.addEventListener("webglcontextlost", handleContextLost);
    reducedQuery.addEventListener("change", startOrStopLoop);

    resize();
    startOrStopLoop();

    return () => {
      disposed = true;
      window.cancelAnimationFrame(rafId);
      resizeObserver?.disconnect();
      window.removeEventListener("resize", resize);
      canvas.removeEventListener("webglcontextlost", handleContextLost);
      reducedQuery.removeEventListener("change", startOrStopLoop);
      scene.remove(model.group);
      model.dispose();
      scene.clear();
      renderer.dispose();
      // Sem forceContextLoss: o mesmo canvas pode remontar (StrictMode).
    };
  }, []);

  useGSAP(
    () => {
      const mm = gsap.matchMedia();
      mm.add("(prefers-reduced-motion: no-preference)", () => {
        const tl = gsap.timeline({
          defaults: { ease: "power2.out" },
          scrollTrigger: {
            trigger: sectionRef.current,
            start: "top 80%",
            once: true,
          },
        });
        tl.from(".hero-primary", { y: 12, autoAlpha: 0, duration: 0.45 })
          .from(".hero-secondary", { y: 8, autoAlpha: 0, duration: 0.32 }, "-=0.22")
          .from(".hero-ambient", { y: -10, autoAlpha: 0.25, duration: 0.5 }, "<");
      });
      return () => {
        mm.revert();
      };
    },
    { scope: sectionRef },
  );

  return (
    <section
      ref={sectionRef}
      aria-labelledby="showcase-heading"
      className="grid gap-8 rounded-xl border border-[var(--border-focus)] bg-[var(--bg-surface)] p-6 md:grid-cols-2"
    >
      <div className="flex flex-col justify-center gap-4">
        <h2
          id="showcase-heading"
          className="hero-primary text-3xl font-semibold tracking-tight text-[var(--text-primary)]"
        >
          {title}
        </h2>
        <p className="hero-secondary max-w-[65ch] text-base text-[var(--text-secondary)]">
          {subtitle}
        </p>
        <div className="hero-secondary">
          <button
            type="button"
            onClick={onExplore}
            className="min-h-11 min-w-11 rounded-md bg-[var(--action-primary)] px-5 text-sm font-medium text-[var(--action-primary-fg)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--border-focus)]"
          >
            {ctaLabel}
          </button>
        </div>
      </div>

      <div className="hero-ambient flex min-h-[360px] items-center justify-center rounded-lg bg-[var(--bg-elevated)]">
        {webglFailed ? (
          <div
            role="img"
            aria-label="Modelo 3D procedural representando o artefato central da vitrine (representação estática, WebGL indisponível)"
            className="flex h-[320px] w-full max-w-[480px] flex-col items-center justify-center gap-3 text-[var(--text-secondary)]"
          >
            <svg
              viewBox="0 0 200 160"
              width="200"
              height="160"
              aria-hidden="true"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
            >
              <circle cx="100" cy="70" r="34" />
              <ellipse cx="100" cy="70" rx="62" ry="20" transform="rotate(-18 100 70)" />
              <path d="M55 132h90M68 132l8-14h48l8 14" />
            </svg>
            <p className="text-sm">WebGL indisponível neste navegador.</p>
          </div>
        ) : (
          <canvas
            ref={canvasRef}
            role="img"
            aria-label="Modelo 3D procedural representando o artefato central da vitrine"
            className="h-[320px] w-full max-w-[480px]"
          />
        )}
      </div>
    </section>
  );
}
