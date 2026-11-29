import { useState } from "react";
import { Btn, CodeBlock, StatusChip } from "./ui";

function Verdict({ r }) {
  if (r.verdict === "accepted") {
    return (
      <div className="rounded-xl border-2 border-pass bg-[#d6f5e5] px-4 py-3">
        <p className="font-display text-xl font-bold text-pass">All {r.total} tests passed</p>
        {r.mastery && <p className="mt-1 flex items-center gap-2 text-sm">Topic progress <StatusChip status={r.mastery.status} /> {Math.round(r.mastery.score * 100)}%</p>}
      </div>
    );
  }
  if (r.verdict === "compile_error") {
    return (
      <div className="rounded-xl border-2 border-pen bg-[#ffe1df] px-4 py-3">
        <p className="font-display text-lg font-bold text-[#8f1d24]">It did not compile</p>
        <pre className="mt-2 overflow-x-auto whitespace-pre-wrap font-mono text-sm leading-relaxed">{r.message}</pre>
      </div>
    );
  }
  if (["needs_recursion", "rejected", "unavailable"].includes(r.verdict)) {
    return <div className="rounded-xl border-2 border-ink bg-[#fff4c2] px-4 py-3 text-[15px]">{r.message}</div>;
  }
  const f = r.fail;
  return (
    <div className="rounded-xl border-2 border-pen bg-[#ffe1df] px-4 py-3">
      <p className="font-display text-lg font-bold text-[#8f1d24]">{r.passed} of {r.total} tests passed</p>
      <p className="mt-1 text-[15px]">{r.message}</p>
      {f && (
        <div className="mt-3 space-y-2 text-sm">
          <CodeBlock code={(f.setup ? `${f.setup}\n` : "") + f.expr} />
          <p>Expected <code className="rounded bg-white px-1.5 py-0.5 font-mono">{f.expected === "" ? "(nothing)" : f.expected}</code>{" "}
            {f.got === null ? "but the program stopped before it printed an answer for this test." : <>but got <code className="rounded bg-white px-1.5 py-0.5 font-mono">{f.got === "" ? "(nothing)" : f.got}</code></>}
          </p>
        </div>
      )}
    </div>
  );
}

export default function CodeQuestion({ q, concept, onSubmit, onSolution, onSkip, onNext, busy }) {
  const [code, setCode] = useState(q.starter);
  const [result, setResult] = useState(null);
  const [running, setRunning] = useState(false);
  const [note, setNote] = useState("");
  const [hint, setHint] = useState(false);
  const [solution, setSolution] = useState(null);

  const run = async () => {
    setRunning(true);
    setNote("");
    try {
      setResult(await onSubmit(code));
    } catch (e) {
      setNote(e.status ? e.message : "Can't reach the server. Try again in a moment.");
    }
    setRunning(false);
  };

  const showSolution = async () => {
    try {
      setSolution((await onSolution()).solution);
    } catch (e) {
      setNote(e.status ? e.message : "Can't reach the server.");
    }
  };

  const onKeyDown = (e) => {
    if (e.key === "Tab") {
      e.preventDefault();
      const el = e.target, at = el.selectionStart;
      setCode(code.slice(0, at) + "  " + code.slice(el.selectionEnd));
      requestAnimationFrame(() => el.setSelectionRange(at + 2, at + 2));
    } else if ((e.ctrlKey || e.metaKey) && e.key === "Enter" && !running) {
      run();
    }
  };

  const examples = q.examples.map((x) => `${x.setup ? `${x.setup}\n` : ""}${x.expr}  // ${x.expected === "" ? "(nothing)" : x.expected}`).join("\n");

  return (
    <section className="sheet ruled">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <span className="font-display text-lg font-bold">{concept}</span>
          <span className="chip chip-learning">Code challenge</span>
        </div>
        <p className="text-sm text-pencil">{q.total_tests} hidden tests</p>
      </div>

      <h2 className="font-display text-2xl font-bold">{q.title}</h2>
      <p className="mt-2 leading-relaxed">{q.prompt}</p>
      <p className="mb-1.5 mt-4 text-sm text-pencil">Examples</p>
      <CodeBlock code={examples} />

      <label htmlFor="code" className="mb-1.5 mt-5 block text-sm text-pencil">Your code</label>
      <textarea id="code" className="code-editor" spellCheck={false} autoCapitalize="off" autoCorrect="off" value={code}
        onChange={(e) => setCode(e.target.value)} onKeyDown={onKeyDown} />
      <p className="mt-1.5 text-xs text-pencil">Tab indents, Ctrl+Enter runs. The usual headers (iostream, string, vector, stack, queue, algorithm, sstream, cmath, climits) are already included.</p>

      <div className="mt-4 flex flex-wrap items-center gap-4">
        <Btn onClick={run} disabled={running || busy}>{running ? "Running…" : "Run tests"}</Btn>
        {!hint && <button type="button" className="text-sm font-medium text-pencil underline underline-offset-4" onClick={() => setHint(true)}>Show a hint</button>}
        {result?.solved ? (
          <Btn ghost onClick={onNext} disabled={busy}>Next question</Btn>
        ) : (
          <button type="button" className="text-sm font-medium text-pencil underline underline-offset-4" onClick={onSkip} disabled={busy}>Skip this one</button>
        )}
      </div>

      {hint && <p className="note mt-4 text-[15px]"><span className="font-semibold">Hint:</span> {q.hint}</p>}
      {note && <p role="alert" className="mt-4 rounded-xl border-2 border-pen bg-[#ffe1df] px-4 py-3 text-sm font-medium text-[#8f1d24]">{note}</p>}
      {result && <div className="mt-4" aria-live="polite"><Verdict r={result} /></div>}

      {result?.can_show_solution && !solution && (
        <button type="button" className="mt-4 text-sm font-medium text-pencil underline underline-offset-4" onClick={showSolution}>Show a solution</button>
      )}
      {solution && (
        <div className="mt-4">
          <p className="mb-1.5 text-sm text-pencil">One way to solve it</p>
          <CodeBlock code={solution} />
        </div>
      )}
    </section>
  );
}
