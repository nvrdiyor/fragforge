/** FragForge: the streamer's in-game names (PUBG / CS2). With them the kill feed tells their own
 *  kills and deaths from other players' for sure; without them events stay marked as guesses. */
import { useEffect, useState } from "react";
import { api } from "../api";
import { useI18n } from "../i18n";
import { useToast } from "../toast";

type Nicks = { pubg: string; cs2: string };
const EMPTY: Nicks = { pubg: "", cs2: "" };
const GAMES = ["pubg", "cs2"] as const;

export function GameNicknames({ easy = false }: { easy?: boolean }) {
  const { t } = useI18n();
  const toast = useToast();
  const [saved, setSaved] = useState<Nicks | null>(null);
  const [nicks, setNicks] = useState<Nicks>(EMPTY);

  useEffect(() => {
    api
      .settings()
      .then((s) => {
        const n = { ...EMPTY, ...(s.game_nicknames ?? {}) };
        setSaved(n);
        setNicks(n);
      })
      .catch(() => setSaved(EMPTY));
  }, []);

  const dirty = saved != null && GAMES.some((g) => nicks[g].trim() !== saved[g]);
  const save = async () => {
    try {
      const s = await api.saveSettings({ game_nicknames: { pubg: nicks.pubg.trim(), cs2: nicks.cs2.trim() } });
      const n = { ...EMPTY, ...(s.game_nicknames ?? {}) };
      setSaved(n);
      setNicks(n);
      toast({ kind: "ok", text: t("common.saved") });
    } catch (e: any) {
      toast({ kind: "err", text: e.message, hint: e.hint });
    }
  };

  const body = (
    <>
      <div className={easy ? "muted ez-hint" : "field-hint"} style={{ marginBottom: 8 }}>
        {t("settings.game_nicks_desc")}
      </div>
      <div className="nick-grid">
        {GAMES.map((g) => (
          <label key={g} className="nick-field">
            <span className="muted">{t(`settings.game_nick_${g}`)}</span>
            <input
              className="input"
              dir="auto"
              maxLength={32}
              autoComplete="off"
              spellCheck={false}
              value={nicks[g]}
              disabled={saved == null}
              onChange={(e) => setNicks({ ...nicks, [g]: e.target.value })}
            />
          </label>
        ))}
      </div>
      <div className="save-line">
        <span className="muted">{t("settings.game_nicks_note")}</span>
        <button className="btn btn-primary btn-sm" disabled={!dirty} onClick={save}>
          {t("common.save")}
        </button>
      </div>
    </>
  );

  if (easy)
    return (
      <section className="card ez-set-card" aria-labelledby="ez-set-nicks">
        <h2 id="ez-set-nicks">{t("settings.game_nicks")}</h2>
        {body}
      </section>
    );
  return (
    <div>
      <div className="field-label" style={{ display: "block", marginBottom: 4 }}>
        {t("settings.game_nicks")}
      </div>
      {body}
    </div>
  );
}
