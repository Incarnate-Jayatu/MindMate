import { Check, Cross, Meter } from "./ui";

function ago(iso) {
  const s = Math.max(0, (Date.now() - new Date(iso).getTime()) / 1000);
  if (s < 60) return "just now";
  if (s < 3600) return `${Math.floor(s / 60)} min ago`;
  if (s < 86400) return `${Math.floor(s / 3600)} h ago`;
  return `${Math.floor(s / 86400)} d ago`;
}

const Tile = ({ label, value }) => (
  <div className="sheet p-4 text-center">
    <p className="font-display text-3xl font-extrabold">{value}</p>
    <p className="mt-1 text-sm text-pencil">{label}</p>
  </div>
);

export default function History({ data }) {
  const s = data.summary;
  return (
    <div className="mx-auto max-w-3xl">
      <h2 className="font-display text-4xl font-extrabold tracking-tight">Your history</h2>
      <div className="mt-6 grid grid-cols-2 gap-4 sm:grid-cols-4">
        <Tile label="Questions answered" value={s.attempts} />
        <Tile label="Accuracy" value={s.accuracy === null ? "–" : `${s.accuracy}%`} />
        <Tile label="Code challenges solved" value={s.code_solved} />
        <Tile label="Days practiced" value={s.active_days} />
      </div>

      {data.by_topic.length > 0 && (
        <section className="sheet mt-6">
          <h3 className="font-display text-xl font-bold">By topic</h3>
          <ul className="mt-3 space-y-3">
            {data.by_topic.map((t) => (
              <li key={t.concept_id} className="flex items-center gap-3 text-sm">
                <span className="w-40 shrink-0 font-medium">{t.name}</span>
                <div className="flex-1"><Meter score={t.correct / t.attempts} status="learning" /></div>
                <span className="w-16 shrink-0 text-right text-pencil">{t.correct}/{t.attempts}</span>
              </li>
            ))}
          </ul>
        </section>
      )}

      <section className="sheet mt-6">
        <h3 className="font-display text-xl font-bold">Recent activity</h3>
        {data.recent.length === 0 ? (
          <p className="mt-2 text-sm text-pencil">Nothing yet. Answer a question and it will show up here.</p>
        ) : (
          <ul className="mt-3 divide-y-2 divide-grid">
            {data.recent.map((r, i) => (
              <li key={i} className="flex items-start gap-3 py-3">
                <span className={`badge mt-0.5 ${r.correct ? "badge-ok" : "badge-bad"}`}>
                  {r.correct ? <Check /> : <Cross />}
                </span>
                <div className="min-w-0 flex-1">
                  <p className="truncate text-[15px] font-medium">{r.title}</p>
                  <p className="text-sm text-pencil">
                    {r.concept} · {r.kind === "code" ? `code, ${r.passed}/${r.total} tests` : "multiple choice"} · {ago(r.ts)}
                  </p>
                  {r.misconception && <p className="mt-1 text-sm"><mark className="hl">{r.misconception}</mark></p>}
                </div>
              </li>
            ))}
          </ul>
        )}
      </section>
    </div>
  );
}
