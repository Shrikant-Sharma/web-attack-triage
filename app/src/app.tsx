import { useEffect, useRef, useState } from "react";
import { classes, type Run, type Scored } from "./run";
import { Editor, Icon, Scale } from "./editor";

async function api<T>(path = "", body?: unknown): Promise<T> {
  const reply = await fetch("/api/run" + path, body ? {
    method: "POST", headers: {"Content-Type":"application/json"}, body:JSON.stringify(body)
  } : {cache:"no-store"});
  if (!reply.ok) {
    const details = await reply.json() as {error?:string};
    throw Error(details.error || "Couldn't load the run.");
  }
  return await reply.json() as T;
}

function Marked({row}: {row: Scored}) {
  // Slice text nodes only. Even a literal script tag stays inert.
  let pos = 0;
  const pieces = [];
  for (const span of [...row.spans].sort((a,b) => a.start-b.start)) {
    pieces.push(row.text.slice(pos, span.start));
    pieces.push(<mark key={span.start}>{row.text.slice(span.start, span.end)}</mark>);
    pos = span.end;
  }
  return <code>{row.method} {pieces}{row.text.slice(pos)}</code>;
}

function CorrectionDialog({row, close, save}: {
  row: Scored; close: () => void; save: (label: string, reason: string) => Promise<void>
}) {
  const ref = useRef<HTMLDialogElement>(null);
  const [error, setError] = useState("");
  const [waiting, setWaiting] = useState(false);
  useEffect(() => {ref.current?.showModal();}, []);
  return <dialog ref={ref} onCancel={close} aria-labelledby="correction-title">
    <form onSubmit={async e => {
      e.preventDefault();
      const values = new FormData(e.currentTarget);
      setWaiting(true);
      try {await save(String(values.get("label")), String(values.get("reason")));}
      catch {setWaiting(false);setError("Select a new class and add a reason. Try again.");}
    }}>
      <h2 id="correction-title">Correct line {row.line}</h2>
      <p>The original score of {row.score} stays on the record.</p>
      <label>Correct class<select name="label" required defaultValue="">
        <option value="" disabled>Choose a class</option>
        {classes.filter(c=>c!==row.label).map(c=><option key={c} value={c}>{title(c)}</option>)}
      </select></label>
      <label>Reason<textarea rows={3} maxLength={500} name="reason" required placeholder="Why would you classify it differently?" /></label>
      {error && <p role="alert">{error}</p>}
      <footer><button type="button" onClick={close} disabled={waiting}>Cancel</button>
        <button className="primary" disabled={waiting}>Save correction</button></footer>
    </form>
  </dialog>;
}

const title = (text:string) => text.charAt(0).toUpperCase() + text.slice(1);

function Results({run, changeRun, update}: {run:Run;changeRun:(n:number)=>void;update:(r:Run)=>void}) {
  const [correcting,setCorrecting] = useState<Scored>();
  const [question,setQuestion] = useState("");
  const [error,setError] = useState("");
  const [asking,setAsking] = useState(false);
  const complete = run.phase === "complete" || run.phase === "failed";
  const bad = run.rows.filter(row=>row.unreadable).length;
  const byLine = new Map(run.corrections.map(c=>[c.line,c]));
  const path = "/" + run.id;
  return <section className="results" aria-labelledby="results-title">
    <div className="results-head">
      <div className="run-title"><h2 id="results-title">Run {run.id}</h2>
        {run.latest > run.oldest && <nav aria-label="Saved runs">
          <button aria-label="Previous run" disabled={run.id<=run.oldest || !complete} onClick={()=>changeRun(run.id-1)}>‹</button>
          <button aria-label="Next run" disabled={run.id===run.latest || !complete} onClick={()=>changeRun(run.id+1)}>›</button>
        </nav>}
        <span className="muted" role="status">{run.rows.length-bad} scored · {bad} unreadable</span>
      </div>
      {run.corrections.length > 0 && <a href={"/api/run"+path+"/corrections.csv"} download><Icon name="download"/> Download corrections</a>}
    </div>
    {run.rows.length > 0 && <div className="surface"><table>
      <thead><tr><th>Line</th><th>Score ↑</th><th>Class</th><th>Request</th><th>Review</th></tr></thead>
      <tbody>{run.rows.map(row => {
        const c = byLine.get(row.line);
        const idx = "score" in row ? classes.indexOf(row.label) : 4;
        return <tr key={row.line} data-line={row.line} className={"level-" + idx}>
          <td className="line-no">{row.line}</td>
          {"score" in row ? <>
            <td className="number">{row.score}</td>
            <td><span className="badge">{title(row.label)}</span></td>
            <td className="request"><Marked row={row}/>
              {c && <div className="correction"><b>Corrected to {title(c.label)}</b> · {c.reason}</div>}</td>
            <td><button className="wrong" disabled={!complete} onClick={()=>setCorrecting(row)} aria-label={"Wrong? Line "+row.line}>Wrong?</button></td>
          </> : <><td className="number">—</td><td><span className="badge">Unreadable</span></td>
            <td className="request"><code>{row.text || "(blank line)"}</code></td><td/></>}
        </tr>;
      })}</tbody>
    </table></div>}
    {run.rows.length > bad && <p className="muted">The method is shown for context. The model reads decoded, lower-case text without ordinary headers. Highlights show what increased the estimated risk.</p>}
    <section className="details">
      <h3><Icon name="search"/> Explanations</h3>
      {!complete && <p role="status">{run.phase === "explaining" ? "Scores saved. Preparing explanations…" : "Reading and scoring requests…"}</p>}
      {run.note && <p className="muted" role="status">{run.note}</p>}
      {complete && !run.note && !run.explanations.length && <p className="muted">
        {run.rows.length===bad ? "No readable requests in this run." : "All scored requests were clean. No explanation was requested."}</p>}
      {run.explanations.map(x => <article key={x.line}>
        <strong>Line {x.line}</strong><div><b>{title(x.kind)}</b><p>{x.meaning}</p><p><b>Next check</b> · {x.next}</p></div>
      </article>)}
    </section>
    {complete && <section className="chat surface">
      <h3><Icon name="chat"/> Ask about run {run.id}</h3>
      <p className="muted">Answers use only this saved run. Ask about a line, class counts or corrections.</p>
      <div aria-live="polite">{run.conversation.map((turn,i)=><div className="turn" key={i}><p>{turn.question}</p><p>{turn.answer}</p></div>)}</div>
      <form onSubmit={async e=>{
        e.preventDefault();
        if (!question.trim() || asking) return;
        setAsking(true);
        try {update(await api<Run>(path+"/ask",{question}));setQuestion("");setError("");}
        catch {setError("Couldn't save the question. Try again.");}
        finally {setAsking(false);}
      }}>
        <input aria-label="Question about this run" maxLength={500} placeholder="Which line has the lowest score?" value={question} onChange={e=>setQuestion(e.target.value)}/>
        <button className="primary" disabled={asking || !question.trim()}>Ask <Icon name="arrow"/></button>
      </form>
      {error && <p role="alert">{error}</p>}
    </section>}
    {correcting && <CorrectionDialog row={correcting} close={()=>setCorrecting(undefined)} save={async (label,reason)=>{
      update(await api<Run>(path+"/correct",{line:correcting.line,label,reason}));
      setCorrecting(undefined);
    }}/>}
  </section>;
}

export default function App() {
  const [dark,setDark] = useState(()=> localStorage.theme ? localStorage.theme === "dark" : matchMedia("(prefers-color-scheme: dark)").matches);
  const [run,setRun] = useState<Run|null>(null);
  const [busy,setBusy] = useState(true);
  const [error,setError] = useState("");
  const current = useRef(0);
  useEffect(()=>{document.documentElement.dataset.theme = dark ? "dark":"light";},[dark]);
  async function load(id = 0, input?:string) {
    const generation = ++current.current;
    setBusy(true);setError("");
    try {
      if (input) id = (await api<{id:number}>("",{input})).id;
      for (let i=0; i<180; i++) {
        const data = await api<Run|null>(id ? "/"+id : "");
        if (generation !== current.current) return;
        setRun(data);
        if (!data || data.phase === "complete" || data.phase === "failed") return;
        id = data.id;
        await new Promise(resolve=>setTimeout(resolve, i<4?250:1000));
      }
      setError("The run is still processing. Refresh to check it again.");
    } catch (e) {setError(e instanceof Error ? e.message : "Could not load the run.");}
    finally {if (generation === current.current) setBusy(false);}
  }
  useEffect(()=>{void load();return ()=>{current.current++;};},[]);
  return <>
    <header><div className="wrap top">
      <div className="brand"><Icon name="brand"/>Web Attack Triage</div>
      <button className="theme" onClick={()=>{localStorage.theme=dark?"light":"dark";setDark(!dark);}}
        aria-label={dark?"Use light mode":"Use dark mode"} title={dark?"Light mode":"Dark mode"}><Icon name={dark?"sun":"moon"}/></button>
    </div></header>
    <main className="wrap">
      <h1>Review web requests</h1>
      <p className="intro">Paste combined logs or raw HTTP requests. Remove credentials and personal details first. Saved runs are deleted after 30 days.</p>
      <Editor busy={busy} submit={input=>load(0,input)}/>
      {error && <p role="alert">{error}</p>}
      {run ? <Results key={run.id} run={run} changeRun={id=>load(id)} update={setRun}/> : <Scale/>}
    </main>
  </>;
}
