import { useId } from "react";

// The FragForge mark: a forged, forward-leaning letter F with a crosshair locking on at its foot.
// Same geometry as installer/make_icons.py (64 x 64 grid, F leaned by 0.2) - change both together.
// (The previous SharkyClips shark-fin mark is not used anywhere in FragForge.)
export const F_PATH = "M20 12L55 12L49.4 20L27.4 20L25.8 28L42.8 28L37.4 35L24.4 35L21.8 48L17 52L12 52Z";
// The light edge across the top bar of the F (the "forged metal" highlight).
export const BEVEL_PATH = "M20.48 12.6L53.88 12.6L52.62 14.4L20.12 14.4Z";
// Ring + four ticks, centre (44.5, 45), radius 6.4, stroke 2.2.
export const CROSS_PATH =
  "M38.1 45a6.4 6.4 0 1 0 12.8 0a6.4 6.4 0 1 0 -12.8 0M44.5 41.4L44.5 34.8M44.5 48.6L44.5 55.2M40.9 45L34.3 45M48.1 45L54.7 45";
// Motion streaks behind the F while it slides in (launch screen only).
export const STREAK_PATH = "M9 16L-6 16M7 31L-10 31M5 46L-4 46";
// The mark fills x 12..55, y 12..55; this box centres it with a little air.
export const MARK_VIEWBOX = "8 8 51 51";

/** Header / small uses. Colours come from CSS (--mark-fin -> --mark-wave gradient), so it follows the theme. */
export function BrandMark({ size = 20 }: { size?: number }) {
  const id = useId().replace(/:/g, "");
  return (
    <svg width={size} height={size} viewBox={MARK_VIEWBOX} aria-hidden="true" className="brand-svg">
      <defs>
        <linearGradient id={`${id}-f`} x1="0.1" y1="0" x2="0.75" y2="1">
          <stop offset="0" style={{ stopColor: "var(--mark-fin)" }} />
          <stop offset="1" style={{ stopColor: "var(--mark-wave)" }} />
        </linearGradient>
      </defs>
      <path d={F_PATH} fill={`url(#${id}-f)`} />
      <path d={CROSS_PATH} fill="none" stroke="var(--mark-fin)" strokeWidth="2.6" strokeLinecap="round" />
    </svg>
  );
}

/** The full-colour mark (onboarding, About): gradient F, light bevel, crosshair; `animated`: the F
 * slides in and the crosshair locks on. */
export function FragForgeLogo({ animated = false, className }: { animated?: boolean; className?: string }) {
  const id = useId().replace(/:/g, "");
  return (
    <svg className={className} viewBox={MARK_VIEWBOX} aria-hidden="true">
      <defs>
        <linearGradient id={`${id}-f`} x1="0.1" y1="0" x2="0.75" y2="1">
          <stop offset="0" stopColor="#55E6FF" />
          <stop offset="1" stopColor="#7957FF" />
        </linearGradient>
      </defs>
      <g className={animated ? "logo-f" : undefined}>
        <path d={F_PATH} fill={`url(#${id}-f)`} />
        <path d={BEVEL_PATH} fill="#FFFFFF" opacity="0.5" />
      </g>
      <path
        className={animated ? "logo-cross" : undefined}
        d={CROSS_PATH}
        fill="none"
        stroke="var(--mark-fin, #55E6FF)"
        strokeWidth="2.2"
        strokeLinecap="round"
      />
    </svg>
  );
}

/** "FRAGFORGE" with the FORGE half in the brand gradient (header, launch screen). */
export function BrandWord({ className }: { className?: string }) {
  return (
    <span className={className}>
      Frag<span className="brand-forge">Forge</span>
    </span>
  );
}
