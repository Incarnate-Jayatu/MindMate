import { Avatar, GoogleButton } from "./auth";
import TopicGrid from "./TopicGrid";
import { Btn, LevelPicker, TopicPicker, checkSize } from "./ui";

export default function Home({ user, map, insights, concepts, selected, setSelected, level, setLevel, googleId, onGoogle, onStartCheck, onRetake, onPractice, busy }) {
  const shown = map.filter((c) => c.selected !== false);
  const mastered = shown.filter((c) => c.status === "mastered").length;
  const first = (user.name || "there").split(" ")[0];
  const fresh = user.attempts === 0;
  const rec = insights?.recommended;

  return (
    <div className="mx-auto max-w-3xl">
      <div className="flex items-center gap-4">
        <Avatar user={user} size={56} />
        <div>
          <h2 className="font-display text-3xl font-extrabold tracking-tight">
            {fresh ? `Hi ${first}, let's find your starting point` : `Welcome back, ${first}`}
          </h2>
          <p className="mt-1 text-pencil">
            {fresh ? "Pick the topics you want, then take a short check." : `${mastered} of ${shown.length} topics mastered · ${user.attempts} answers so far`}
          </p>
        </div>
      </div>

      {fresh ? (
        <section className="sheet mt-6">
          <TopicPicker selected={selected} onChange={setSelected} concepts={concepts} />
          <p className="mb-2 mt-6 font-display text-lg font-bold">How hard should the check be?</p>
          <LevelPicker value={level} onChange={setLevel} />
          <p className="mt-3 text-sm text-pencil">The check has {checkSize(selected.length)} questions (always at least 3).</p>
          <div className="mt-5">
            <Btn onClick={onStartCheck} disabled={busy || selected.length === 0}>{busy ? "Starting…" : "Start the check"}</Btn>
          </div>
        </section>
      ) : (
        <>
          <section className="sheet mt-6">
            {rec ? (
              <div>
                <p className="text-sm text-pencil">Next up</p>
                <p className="font-display text-2xl font-bold"><mark className="hl">{rec.name}</mark></p>
                <p className="mt-1 text-sm text-pencil">{rec.reason}</p>
              </div>
            ) : (
              <p className="font-display text-xl font-bold text-pass">Every topic is mastered. Nice work.</p>
            )}
            <p className="mb-2 mt-5 text-sm font-semibold">Difficulty</p>
            <LevelPicker value={level} onChange={setLevel} />
            <div className="mt-5 flex flex-wrap items-center gap-3">
              {rec && <Btn onClick={onPractice} disabled={busy}>Continue practice</Btn>}
              <Btn ghost onClick={onRetake} disabled={busy}>Start a check ({checkSize(shown.length)} questions)</Btn>
            </div>
          </section>
          <TopicGrid items={shown} insights={insights} />
        </>
      )}

      {user.kind === "guest" && googleId && (
        <section className="sheet mt-8">
          <p className="font-display text-lg font-bold">Keep your progress on every device</p>
          <p className="mb-3 mt-1 text-sm text-pencil">You are using MindMate as a guest. Sign in with Google and everything you have done so far moves into your account.</p>
          <GoogleButton clientId={googleId} onCredential={onGoogle} />
        </section>
      )}
    </div>
  );
}
