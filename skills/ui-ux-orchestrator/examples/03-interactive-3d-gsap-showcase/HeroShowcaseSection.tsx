import { useEffect, useRef } from "react";
import gsap from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";
import { useGSAP } from "@gsap/react";
import { createHeroArtifactModel } from "./createHeroArtifactModel";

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

  useEffect(() => {
    const model = createHeroArtifactModel();
    const reducedQuery = window.matchMedia("(prefers-reduced-motion: reduce)");
    model.tick(0.016, reducedQuery.matches);

    return () => {
      model.dispose();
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
    { scope: sectionRef }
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
            className="rounded-md bg-[var(--action-primary)] px-4 py-2 text-sm font-medium text-[var(--action-primary-fg)] focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[var(--border-focus)]"
          >
            {ctaLabel}
          </button>
        </div>
      </div>

      <div className="hero-ambient flex min-h-[360px] items-center justify-center rounded-lg bg-[var(--bg-elevated)]">
        <canvas
          ref={canvasRef}
          role="img"
          aria-label="Modelo 3D procedural representando o artefato central da vitrine"
          className="h-[320px] w-full max-w-[480px]"
        />
      </div>
    </section>
  );
}
