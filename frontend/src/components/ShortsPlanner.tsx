import { useEffect, useState } from "react";
import { api, req, urls, type Job } from "../api";
import { fmtTime } from "../format";
import { useI18n } from "../i18n";
import { useJobs } from "../jobs";
import { useMeta } from "../meta";

type Rating = "low" | "medium" | "high";
type Cut = { id: string; start: number; end: number; score: number; title: string };
type Plan = { groups: Cut[][]; files: string[] };

export default function ShortsPlanner({ id, analyzing }: { id: string; analyzing: boolean }) {
  const { t } = useI18n();
  const meta = useMeta();
  const { jobs, finishedTick } = useJobs();
  const [rating, setRating] = useState<Rating>("high");
  const [count, setCount] = useState(1);
  const [lang, setLang] = useState("auto");
  const [plan, setPlan] = useState<Plan | null>(null);
  const [preview, setPreview] = useState<Cut | null>(null);
  const [error, setError] = useState("");
  const [sending, setSending] = useState(false);
  const base = "/api/easy/projects/" + encodeURIComponent(id) + "/shorts";
  const active = jobs.find(j => j.project_id === id && j.params.shorts && ["running", "queued"].includes(j.status));
  const latest = jobs.filter(j => j.project_id === id && j.params.shorts).sort((a,b) => b.created - a.created)[0];
  useEffect(() => {
    let current = true;
    setPlan(null);
    setPreview(null);
    setError("");
    req<Plan>("GET", base + "?rating=" + rating + "&count=" + count)
      .then(p => { if (current) setPlan(p); })
      .catch(e => { if (current) setError(String(e.message)); });
    return () => { current = false; };
  }, [base, rating, count, finishedTick, analyzing]);
  async function submit(action: () => Promise<Job>) {
    setSending(true);
    setError("");
    try { await action(); } catch (e) { setError((e as Error).message); }
    finally { setSending(false); }
  }
  const disabled = analyzing || !!active || sending;
  return <section className="ez-create" aria-label={t("shorts.title")}>
    <h2>{t("shorts.title")}</h2>
    <div className="ez-head-meta">
      <label>{t("shorts.rating")} <select value={rating} onChange={e => setRating(e.target.value as Rating)}>
        {(["high", "medium", "low"] as const).map(k => <option key={k} value={k}>{t("shorts." + k)}</option>)}
      </select></label>
      <label>Shorts <select value={count} onChange={e => setCount(Number(e.target.value))}>
        <option value={1}>1</option><option value={2}>2</option>
      </select></label>
    </div>
    {plan?.groups.map((group, i) => <div key={i}>
      <strong>Short {i + 1} · {fmtTime(group.reduce((s,c) => s + c.end - c.start, 0))}</strong>
      <ol>{group.map(c => <li key={c.id}><b>{c.score}/100</b> · <button type="button" className="btn" onClick={() => setPreview(c)}>▶ {fmtTime(c.start)} – {fmtTime(c.end)}</button> · {c.title}</li>)}</ol>
    </div>)}
    {preview && <video key={preview.id} controls autoPlay preload="metadata" style={{ width: "100%", maxHeight: 320 }}
      src={urls.source(id) + "#t=" + preview.start + "," + preview.end} />}
    {plan && !plan.groups.length && !analyzing && <p>{t("shorts.empty")}</p>}
    <button className="btn btn-primary" disabled={disabled || !plan?.groups.length}
      onClick={() => submit(() => req<Job>("POST", base, { rating, count, groups: plan?.groups }))}>
      {t("shorts.render")} {active?.progress != null && Math.round(active.progress * 100) + "%"}
    </button>
    {plan?.files.map((name,i) => <a className="btn" href={base + "/" + name} key={name} download>{t("shorts.download")} · {plan.files.length-i}</a>)}
    <details><summary>{t("shorts.redo")}</summary>
      <label>{t("new.language")} <select value={lang} onChange={e => setLang(e.target.value)}>
        <option value="auto">{t("new.lang_auto")}</option>
        {meta?.languages.map(l => <option key={l.code} value={l.code}>{l.native_name}</option>)}
      </select></label> <button className="btn" disabled={disabled} onClick={() => submit(() => api.transcribe(id, lang, true))}>{t("shorts.redo")}</button>
    </details>
    {(error || latest?.status === "error") && <p role="alert">{error || latest?.error?.message}</p>}
  </section>;
}
