/** FragForge: shared labels for game events (kill counts, confirmed vs. uncertain AI guesses). */
import { useI18n } from "../i18n";

/** Game events whose value is a kill count. */
export const COUNT_CODES = new Set(["df_multikill", "pubg_multikill", "cs2_multikill", "cs2_ace", "cs2_clutch"]);
export const GAME_CODE = /^(lol|df|pubg|cs2)_/;

/** "Multikill ×3", "Quadra kill · Yasuo" */
export function gameReasonLabel(t: (k: string) => string, code: string, value?: string | null): string {
  const base = t(`reason.${code}`);
  if (!value) return base;
  if (COUNT_CODES.has(code)) return `${base} ×${value}`;
  if (code.startsWith("lol_")) return `${base} · ${value}`;
  return base;
}

/** FragForge: confirmed game events get a check, AI guesses their confidence ("~35%"). */
export function ConfMark({ confirmed, confidence }: { confirmed?: boolean; confidence?: number }) {
  const { t } = useI18n();
  if (confirmed === undefined) return null;
  const pct = Math.round(100 * (confidence ?? 0));
  if (confirmed)
    return (
      <span className="conf-mark conf-ok" title={t("game.confirmed_tip", { n: pct })}>
        <span aria-hidden="true">✓</span>
        <span className="visually-hidden">{t("game.confirmed")}</span>
      </span>
    );
  return (
    <span className="conf-mark conf-guess" title={t("game.uncertain_tip", { n: pct })}>
      {t("game.uncertain_short", { n: pct })}
    </span>
  );
}
