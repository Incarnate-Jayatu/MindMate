import { Meter, StatusChip } from "./ui";

/** One card per topic: status, score bar and the misunderstandings found so far. */
export default function TopicGrid({ items, insights }) {
  return (
    <div className="mt-6 grid gap-5 sm:grid-cols-2">
      {items.map((c) => {
        const mis = (insights?.misconceptions ?? []).filter((m) => m.concept_id === c.concept_id);
        return (
          <div key={c.concept_id} className="sheet p-5">
            <div className="flex items-center justify-between gap-2">
              <span className="font-display text-xl font-bold">{c.name}</span>
              <StatusChip status={c.status} />
            </div>
            <div className="mt-3 flex items-center gap-3">
              <div className="flex-1"><Meter score={c.score} status={c.status} /></div>
              <span className="text-sm text-pencil">
                {c.status === "unseen" ? 0 : Math.round(c.score * 100)}%
              </span>
            </div>
            {mis.length > 0 && (
              <ul className="mt-3 space-y-1.5 text-sm leading-relaxed">
                {mis.map((m) => <li key={m.id}><mark className="hl">{m.description}</mark></li>)}
              </ul>
            )}
          </div>
        );
      })}
    </div>
  );
}
