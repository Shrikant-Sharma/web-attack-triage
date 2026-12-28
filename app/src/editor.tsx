import { useRef, useState } from "react";

const icons = {
  moon:"M21 13a9 9 0 1 1-10-10 8 8 0 0 0 10 10Z",
  sun:"M16 12a4 4 0 1 1-8 0 4 4 0 0 1 8 0M12 2v2m0 16v2M2 12h2m16 0h2M5 5l1.5 1.5m11 11L19 19M5 19l1.5-1.5m11-11L19 5",
  arrow:"M4 12h16m-7-7 7 7-7 7",
  play:"M7 4.5 19 12 7 19.5Z",
  code:"m7 7-5 5 5 5m10-10 5 5-5 5M14 4l-4 16",
  search:"M16 10a6 6 0 1 1-12 0 6 6 0 0 1 12 0m-2 4 6 6",
  chat:"M5 4h14a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H9l-5 3V6a2 2 0 0 1 1-2ZM8 9h9m-9 4h6",
  download:"M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5"
};

export function Icon({name}:{name:keyof typeof icons | "brand"}) {
  if (name === "brand") return <svg width="37" height="40" viewBox="0 0 37 40" aria-hidden="true">
    <path fill="#345bea" d="M18.5 1 35 7v11c0 10-8 17-16.5 21C10 35 2 28 2 18V7Z"/>
    <path fill="#2246cc" d="M18.5 1 35 7v11c0 10-8 17-16.5 21Z"/>
    <path d="M8 20h5l3-8 4.5 14 3-8H29" fill="none" stroke="white" strokeWidth="2.7" strokeLinejoin="round" strokeLinecap="round"/>
    <circle cx="29" cy="18" r="2.5" fill="#61ecda"/>
  </svg>;
  return <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d={icons[name]}/></svg>;
}

const example = [
  "GET /about HTTP/2",
  "GET /shop/item/21 HTTP/2",
  "GET /.env HTTP/1.1",
  "GET /search?q=o%27reilly+books HTTP/2",
  "GET /item?id=7%27%20OR%20%271%27= HTTP/1.1",
  "GET /blog/select-the-right-union-suit HTTP/2",
  "GET /download?file=..%2F..%2F HTTP/1.1",
  "GET /test.php HTTP/1.1",
  "GET /contact.php HTTP/1.1",
  "GET /images/blue.png HTTP/2"
].join("\n");

export function Editor({busy,submit}:{busy:boolean;submit:(input:string)=>void}) {
  const [input,setInput] = useState("");
  const ref = useRef<HTMLTextAreaElement>(null);
  const gutter = useRef<HTMLDivElement>(null);
  const count = input ? input.replace(/\n$/, "").split("\n").length : 0;
  return <form className="editor" onSubmit={e=>{e.preventDefault();if(input.trim()&&!busy)submit(input);}}>
    <div className="editor-head">
      <label htmlFor="logs"><Icon name="code"/>Request logs</label>
      <button type="button" className="example" onClick={()=>{
        setInput(example);ref.current?.focus();if(ref.current)ref.current.scrollTop=0;
      }}><Icon name="play"/>Try an example</button>
    </div>
    <div className="source">
      <div className="gutter" ref={gutter} aria-hidden="true">{Array.from({length:Math.max(7,Math.min(count+1,201))},(_,i)=>i+1).join("\n")}</div>
      <textarea id="logs" ref={ref} spellCheck={false} autoComplete="off" autoCapitalize="none" wrap="off"
        placeholder="Paste request logs here…" value={input} onChange={e=>setInput(e.target.value)}
        onScroll={e=>{if(gutter.current)gutter.current.scrollTop=e.currentTarget.scrollTop;}}/>
    </div>
    <div className="editor-foot">
      <span className={count>200?"over":""}>{count} / 200 lines <small>·</small> <span>4,000 characters per line</span></span>
      <button type="submit" disabled={busy || !input.trim()} className="primary">Analyze requests <Icon name="arrow"/></button>
    </div>
  </form>;
}

export function Scale() {
  return <section className="scale" aria-label="Score guide">
    <div className="scale-title"><h2>Score guide</h2><span>Lower scores mean higher risk.</span></div>
    <div className="bands">{["Attack","Likely attack","Likely clean","Clean"].map((label,i)=>
      <div key={label} className={"level-"+i}><strong>{["1–20","21–50","51–80","81–99"][i]}</strong> {label}</div>)}</div>
  </section>;
}
