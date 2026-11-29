import { useEffect, useState } from "react";
import { api, setUnauthorizedHandler } from "./api";
import KineticBackground from "./KineticBackground.jsx";
import { Avatar, GoogleButton } from "./auth";
import CodeQuestion from "./CodeQuestion";
import History from "./History";
import Home from "./Home";
import KnowledgeMap from "./KnowledgeMap";
import { getToken, setToken } from "./session";
import TopicGrid from "./TopicGrid";
import { Btn, Check, CodeBlock, Cross, DIFF_LABEL, LevelPicker, Logo, Meter, NAMES, StatusChip, TOPIC_IDS, TopicPicker, checkSize, splitPrompt } from "./ui";

const SERVER_DOWN = "Can't reach the server. If the site was idle, give it a minute to wake up, then try again.";

export default function App() {
  const [booting, setBooting] = useState(true);
  const [stage, setStage] = useState("start");
  const [name, setName] = useState("");
  const [user, setUser] = useState(null);
  const [qs, setQs] = useState([]);
  const [i, setI] = useState(0);
  const [choice, setChoice] = useState(null);
  const [res, setRes] = useState(null);
  const [expl, setExpl] = useState(null);
  const [map, setMap] = useState([]);
  const [busy, setBusy] = useState(false);
  const [mode, setMode] = useState("diag");
  const [focus, setFocus] = useState(null);
  const [allDone, setAllDone] = useState(false);
  const [target, setTarget] = useState(null);
  const [insights, setInsights] = useState(null);
  const [lastStage, setLastStage] = useState("start");
  const [err, setErr] = useState("");
  const [notice, setNotice] = useState("");
  const [selected, setSelected] = useState(TOPIC_IDS);
  const [concepts, setConcepts] = useState([]);
  const [googleId, setGoogleId] = useState(null);
  const [codeOn, setCodeOn] = useState(false);
  const [codeQ, setCodeQ] = useState(null);
  const [codeMode, setCodeMode] = useState("practice");
  const [skipped, setSkipped] = useState([]);
  const [hist, setHist] = useState(null);
  const [level, setLevel] = useState("mixed");

  const run = async (fn) => {
    setBusy(true);
    setErr("");
    setNotice("");
    try {
      await fn();
    } catch (e) {
      setErr(e?.status && e.status < 500 ? e.message : SERVER_DOWN);
    }
    setBusy(false);
  };

  const reset = () => {
    setChoice(null);
    setRes(null);
    setExpl(null);
  };

  // ---------------------------------------------------------------- loading screens
  const loadHome = async (u = user) => {
    const [me, m, ins] = await Promise.all([api.me(), api.map(u.id), api.insights(u.id)]);
    setUser(me);
    setMap(m);
    setInsights(ins);
    setSelected(m.filter((c) => c.selected !== false).map((c) => c.concept_id));
    setStage("home");
  };

  const loadMap = async () => {
    const [m, ins] = await Promise.all([api.map(user.id), api.insights(user.id)]);
    setMap(m);
    setInsights(ins);
    setStage("map");
  };

  const showResults = async (finished = false) => {
    const [m, ins] = await Promise.all([api.map(user.id), api.insights(user.id)]);
    setMap(m);
    setInsights(ins);
    setAllDone(finished);
    setStage("done");
  };

  // ---------------------------------------------------------------- boot: remember who is signed in
  useEffect(() => {
    setUnauthorizedHandler(() => {
      setToken(null);
      setUser(null);
      setStage("start");
      setErr("Your session ended. Please sign in again.");
    });
    api.concepts().then(setConcepts).catch(() => {});
    api.authConfig().then((c) => setGoogleId(c.google_client_id)).catch(() => {});
    api.codeStatus().then((c) => setCodeOn(c.enabled)).catch(() => {});
    (async () => {
      if (getToken()) {
        try {
          const me = await api.me();
          setUser(me);
          await loadHome(me);
        } catch (e) {
          if (!e?.status) setErr(SERVER_DOWN);
        }
      }
      setBooting(false);
    })();
    return () => setUnauthorizedHandler(null);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // ---------------------------------------------------------------- sign in / out, starting the check
  const adopt = (token, u) => {
    setToken(token);
    setUser(u);
  };

  const beginDiagnostic = async (u) => {
    const list = await api.diagnostic(u.id, level);
    reset();
    setMode("diag");
    setAllDone(false);
    setQs(list);
    setI(0);
    setStage("quiz");
  };

  const start = () =>
    run(async () => {
      const r = await api.createUser(name.trim() || "Student", selected);
      const u = { id: r.id, name: r.name, kind: "guest", attempts: 0 };
      adopt(r.token, u);
      await beginDiagnostic(u);
    });

  const startCheck = () =>
    run(async () => {
      await api.setTopics(user.id, selected);
      await beginDiagnostic(user);
    });

  const retakeCheck = () => run(() => beginDiagnostic(user));

  const onGoogle = (credential) =>
    run(async () => {
      const r = await api.google(credential);
      adopt(r.token, r.user);
      await loadHome(r.user);
    });

  const signOut = () => {
    setToken(null);
    setUser(null);
    setMap([]);
    setInsights(null);
    setSkipped([]);
    setErr("");
    setNotice("");
    reset();
    setStage("start");
    window.google?.accounts?.id?.disableAutoSelect?.();
  };

  // ---------------------------------------------------------------- multiple choice
  const q = qs[i];

  const submit = () =>
    run(async () => {
      const r = await api.attempt(user.id, q.id, choice);
      setRes(r);
      if (!r.correct) setExpl(await api.explain(user.id, q.id, choice));
    });

  const loadPractice = async (conceptId = target, skip = skipped) => {
    const r = await api.next(user.id, conceptId, skip, level === "mixed" ? "auto" : level);
    if (r.done) return showResults(true);
    setFocus(r);
    if (r.kind === "code") {
      setCodeQ(r.code_question);
      setCodeMode("practice");
      setStage("code");
      return undefined;
    }
    setQs([r.question]);
    setI(0);
    setStage("quiz");
    return undefined;
  };

  const next = () =>
    run(async () => {
      reset();
      if (mode === "practice") return loadPractice();
      if (i + 1 < qs.length) return setI(i + 1);
      return showResults();
    });

  const startPractice = (conceptId = null) =>
    run(async () => {
      reset();
      setMode("practice");
      setTarget(conceptId);
      setSkipped([]);
      await loadPractice(conceptId, []);
    });

  const finish = () => run(() => showResults());

  // ---------------------------------------------------------------- code challenges
  const loadCode = async (conceptId, skip = []) => {
    const r = await api.codeNext(user.id, conceptId, skip);
    if (!r.enabled) {
      setNotice("Code questions are switched off on this server.");
      return false;
    }
    if (!r.code_question) {
      setNotice("You have solved every code challenge in this topic.");
      return false;
    }
    setCodeQ(r.code_question);
    setCodeMode("challenge");
    setStage("code");
    return true;
  };

  const startCode = (conceptId) => run(() => loadCode(conceptId));

  const skipCode = () =>
    run(async () => {
      const nextSkipped = [...skipped, codeQ.id];
      setSkipped(nextSkipped);
      if (codeMode === "practice") return loadPractice(target, nextSkipped);
      return loadMap();
    });

  const afterCode = () =>
    run(async () => {
      if (codeMode === "practice") return loadPractice();
      if (!(await loadCode(codeQ.concept_id))) await loadMap();
      return undefined;
    });

  // ---------------------------------------------------------------- map, topics, history
  const openMap = () =>
    run(async () => {
      setLastStage(stage);
      await loadMap();
    });

  const openTopics = () =>
    run(async () => {
      setLastStage(stage);
      setSelected((await api.getTopics(user.id)).topics);
      setStage("topics");
    });

  const saveTopics = () =>
    run(async () => {
      await api.setTopics(user.id, selected);
      reset();
      setAllDone(false);
      await showResults();
    });

  const addTopic = (id) =>
    run(async () => {
      const current = map.filter((c) => c.selected !== false).map((c) => c.concept_id);
      const nextSel = [...new Set([...current, id])];
      await api.setTopics(user.id, nextSel);
      const [m, ins] = await Promise.all([api.map(user.id), api.insights(user.id)]);
      setMap(m);
      setInsights(ins);
      setSelected(nextSel);
    });

  const openHistory = () =>
    run(async () => {
      setHist(await api.history(user.id));
      setStage("history");
    });

  const goHome = () => run(() => loadHome());

  const restart = () => {
    reset();
    setI(0);
    goHome();
  };

  const parts = q ? splitPrompt(q.prompt) : null;
  const answered = i + (res ? 1 : 0);
  const waitingForTutor = res && !res.correct && !expl && busy;
  const shown = map.filter((c) => c.selected !== false);
  const textLink = "text-sm font-medium text-pencil underline underline-offset-4";

  if (booting) {
    return (
      <div className="mx-auto max-w-5xl px-5 py-24 text-center">
        <Logo />
        <p className="mt-4 font-display text-xl font-bold">Loading your progress…</p>
        <p className="mt-1 text-sm text-pencil">If the server was asleep this can take up to a minute.</p>
      </div>
    );
  }

  return (
    <>
      <KineticBackground />
      <div className="mx-auto max-w-5xl px-5 pb-20 relative z-10">
      <header className="flex flex-wrap items-center justify-between gap-3 py-6">
        <button type="button" className="flex items-center gap-3" onClick={user ? goHome : undefined} aria-label="MindMate home">
          <Logo />
          <span className="font-display text-2xl font-extrabold tracking-tight">MindMate</span>
        </button>
        {user && stage !== "start" && (
          <nav className="flex flex-wrap items-center gap-2" aria-label="Main">
            {stage !== "home" && <Btn ghost small onClick={goHome} disabled={busy}>Home</Btn>}
            {stage !== "map" && <Btn ghost small onClick={openMap} disabled={busy}>Knowledge map</Btn>}
            {stage !== "history" && <Btn ghost small onClick={openHistory} disabled={busy}>History</Btn>}
            {stage !== "topics" && <Btn ghost small onClick={openTopics} disabled={busy}>My topics</Btn>}
            <span className="ml-1 flex items-center gap-2">
              <Avatar user={user} size={32} />
              <button type="button" className={textLink} onClick={signOut}>Sign out</button>
            </span>
          </nav>
        )}
      </header>

      {err && (
        <p role="alert" className="mx-auto mb-5 max-w-2xl rounded-xl border-2 border-pen bg-[#ffe1df] px-4 py-3 text-sm font-medium text-[#8f1d24]">
          {err}
        </p>
      )}
      {notice && (
        <p role="status" className="mx-auto mb-5 max-w-2xl rounded-xl border-2 border-ink bg-sky px-4 py-3 text-sm font-medium">{notice}</p>
      )}

      {stage === "start" && (
        <section className="grid items-start gap-12 pt-4 md:grid-cols-[1.1fr_0.9fr]">
          <div>
            <h1 className="font-display text-4xl font-extrabold leading-[1.05] tracking-tight sm:text-6xl">
              Learn DSA in C++ by fixing the mistakes you actually make.
            </h1>
            <p className="mt-6 max-w-md text-lg leading-relaxed text-pencil">
              Pick the topics you want to practice. The check has one question per topic, and each wrong answer shows what you probably misunderstood, then explains it.
            </p>

            {googleId && (
              <div className="mt-8 max-w-md">
                <p className="mb-2 text-sm text-pencil">Sign in to keep your progress and history on every device.</p>
                <GoogleButton clientId={googleId} onCredential={onGoogle} />
                <p className="mb-1 mt-5 text-sm text-pencil">Or try it as a guest:</p>
              </div>
            )}

            <div className="mt-6 max-w-xl">
              <p className="font-hand mb-3 text-2xl text-pencil">pick your topics</p>
              <TopicPicker selected={selected} onChange={setSelected} concepts={concepts} />
            </div>
            <div className="mt-6 max-w-xl">
              <p className="mb-2 font-display text-lg font-bold">How hard should the check be?</p>
              <LevelPicker value={level} onChange={setLevel} />
              <p className="mt-3 text-sm text-pencil">The check has {checkSize(selected.length)} questions (always at least 3).</p>
            </div>
            <form
              className="mt-8 flex max-w-md flex-col gap-3 sm:flex-row"
              onSubmit={(e) => {
                e.preventDefault();
                if (!busy && selected.length > 0) start();
              }}
            >
              <label htmlFor="name" className="sr-only">Your name</label>
              <input id="name" className="field" placeholder="Your name" maxLength={40} value={name} onChange={(e) => setName(e.target.value)} />
              <Btn type="submit" disabled={busy || selected.length === 0} className="shrink-0">{busy ? "Starting…" : "Start the check"}</Btn>
            </form>
          </div>

          <div className="sheet md:rotate-[1.5deg]" aria-hidden="true">
            <p className="mb-3 text-sm text-pencil">Arrays</p>
            <CodeBlock code={"int a[5] = {1, 2};\ncout << a[4];"} />
            <p className="mb-3 mt-4 font-display text-lg font-bold">What does this print?</p>
            <div className="space-y-2">
              <div className="opt opt-wrong"><span className="badge"><Cross /></span>Garbage value</div>
              <div className="opt opt-right"><span className="badge"><Check /></span>0</div>
            </div>
            <p className="mt-4 text-[15px] leading-relaxed">
              <span className="font-semibold">Likely misunderstanding:</span>{" "}
              <mark className="hl">Thinks unfilled slots hold garbage</mark>
            </p>
          </div>
        </section>
      )}

      {stage === "home" && user && (
        <Home user={user} map={map} insights={insights} concepts={concepts} selected={selected} setSelected={setSelected}
          level={level} setLevel={setLevel} googleId={googleId} onGoogle={onGoogle} onStartCheck={startCheck} onRetake={retakeCheck}
          onPractice={() => startPractice()} busy={busy} />
      )}

      {stage === "quiz" && q && (
        <div className="mx-auto max-w-2xl">
          {mode === "diag" && (
            <div className="mb-5 flex gap-1.5" role="progressbar" aria-label="Progress" aria-valuemin={0} aria-valuemax={qs.length} aria-valuenow={answered}>
              {qs.map((_, k) => (
                <span key={k} className={`seg ${k < answered ? "seg-done" : k === i ? "seg-now" : ""}`} />
              ))}
            </div>
          )}

          <section className="sheet ruled">
            <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <span className="font-display text-lg font-bold">{NAMES[q.concept_id] ?? q.concept_id}</span>
                {mode === "practice" && focus && <StatusChip status={focus.status} />}
                <span className="chip chip-unseen">{DIFF_LABEL[q.difficulty]}</span>
              </div>
              <p className="text-sm text-pencil">{mode === "diag" ? `Question ${i + 1} of ${qs.length}` : "Practice"}</p>
            </div>

            {parts.code && <CodeBlock code={parts.code} />}
            {parts.question && <p className={`font-display text-xl font-bold ${parts.code ? "mt-4" : ""}`}>{parts.question}</p>}

            <div className="mt-4 space-y-2.5" role="group" aria-label="Answer choices">
              {q.options.map((o) => {
                const done = !!res;
                const picked = choice === o.key;
                const isAnswer = done && o.key === res.answer_key;
                const isWrong = done && picked && !res.correct;
                const cls = isAnswer ? "opt-right" : isWrong ? "opt-wrong" : picked ? "opt-picked" : "";
                return (
                  <button key={o.key} type="button" disabled={done} onClick={() => setChoice(o.key)} className={`opt ${cls}`}>
                    <span className="badge">{isAnswer ? <Check /> : isWrong ? <Cross /> : o.key}</span>
                    <span>{o.text}</span>
                  </button>
                );
              })}
            </div>

            {res && (
              <div className="mt-6 space-y-4" aria-live="polite">
                <p className={`font-display text-3xl font-extrabold ${res.correct ? "text-pass" : "text-pen"}`}>
                  {res.correct ? "Correct" : "Not quite"}
                </p>
                <div className="flex items-center gap-3">
                  <StatusChip status={res.mastery.status} />
                  <div className="w-32"><Meter score={res.mastery.score} status={res.mastery.status} /></div>
                  <span className="text-sm text-pencil">{Math.round(res.mastery.score * 100)}%</span>
                </div>
                {res.misconception && (
                  <p className="text-[15px] leading-relaxed">
                    <span className="font-semibold">Likely misunderstanding:</span>{" "}
                    <mark className="hl">{res.misconception.description}</mark>
                  </p>
                )}
                {waitingForTutor && <div className="note text-sm text-pencil">Your tutor is writing an explanation…</div>}
                {expl && (
                  <div className="note">
                    <p className="whitespace-pre-wrap text-[15px] leading-relaxed">{expl.explanation}</p>
                    <p className="mt-2 text-xs text-pencil">
                      {expl.source === "ai" ? "AI tutor" : `Basic explanation${expl.note ? ` (${expl.note})` : ""}`}
                    </p>
                  </div>
                )}
              </div>
            )}

            <div className="mt-6 flex items-center gap-4">
              {!res ? (
                <Btn onClick={submit} disabled={!choice || busy}>{busy ? "Checking…" : "Check answer"}</Btn>
              ) : (
                <>
                  <Btn onClick={next} disabled={busy}>
                    {mode === "practice" ? "Next question" : i + 1 < qs.length ? "Next question" : "See results"}
                  </Btn>
                  {mode === "practice" && (
                    <button type="button" className={textLink} onClick={finish} disabled={busy}>Finish</button>
                  )}
                </>
              )}
            </div>
          </section>
        </div>
      )}

      {stage === "code" && codeQ && (
        <div className="mx-auto max-w-3xl">
          <CodeQuestion key={codeQ.id} q={codeQ} concept={NAMES[codeQ.concept_id] ?? codeQ.concept_id} busy={busy}
            onSubmit={(code) => api.codeSubmit(user.id, codeQ.id, code)} onSolution={() => api.codeSolution(user.id, codeQ.id)}
            onSkip={skipCode} onNext={afterCode} />
        </div>
      )}

      {stage === "map" && insights && (
        <div className="mx-auto max-w-2xl">
          <KnowledgeMap map={map} insights={insights} busy={busy} codeOn={codeOn} onPractice={(id) => startPractice(id)}
            onAddTopic={addTopic} onCode={startCode} onBack={() => (lastStage === "map" || lastStage === "start" ? goHome() : setStage(lastStage))} />
        </div>
      )}

      {stage === "history" && hist && <History data={hist} />}

      {stage === "topics" && (
        <div className="mx-auto max-w-2xl">
          <h2 className="font-display text-3xl font-extrabold tracking-tight">Choose your topics</h2>
          <p className="mt-2 text-pencil">Practice only uses the topics you pick. Your progress on the others is kept.</p>
          <section className="sheet mt-5">
            <TopicPicker selected={selected} onChange={setSelected} concepts={concepts} />
          </section>
          <div className="mt-6 flex items-center gap-5">
            <Btn onClick={saveTopics} disabled={busy || selected.length === 0}>Save topics</Btn>
            <button type="button" className={textLink} onClick={() => (lastStage === "topics" || lastStage === "start" ? goHome() : setStage(lastStage))}>
              Cancel
            </button>
          </div>
        </div>
      )}

      {stage === "done" && (
        <div className="mx-auto max-w-3xl">
          <h2 className="font-display text-4xl font-extrabold tracking-tight">Here's where you stand</h2>
          <p className="mt-2 text-pencil">
            {shown.filter((c) => c.status === "mastered").length} of {shown.length} topics mastered.
            {!allDone && " Practice a topic to move its bar."}
          </p>
          <TopicGrid items={shown} insights={insights} />
          <p className="mb-2 mt-8 text-sm font-semibold">Difficulty</p>
          <LevelPicker value={level} onChange={setLevel} />
          <div className="mt-6 flex flex-wrap items-center gap-5">
            {allDone ? (
              <p className="font-display text-xl font-bold text-pass">Every topic is mastered. Nice work.</p>
            ) : (
              <Btn onClick={() => startPractice()} disabled={busy}>{mode === "practice" ? "Continue practice" : "Start practice"}</Btn>
            )}
            <button type="button" className={textLink} onClick={openTopics} disabled={busy}>Change topics</button>
            <button type="button" className={textLink} onClick={restart}>Back to home</button>
          </div>
        </div>
      )}
      </div>
    </>
  );
}