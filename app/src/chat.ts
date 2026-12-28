import type { Run, Scored } from "./run";

const classes = ["likely attack", "likely clean", "attack", "clean"];

export function answer(run: Run, question: string): string {
  const q = question.toLowerCase().trim();
  const scored = run.rows.filter((r): r is Scored => "score" in r);
  const list = (rows: {line:number}[]) => rows.length ? " Lines " + rows.map(r => r.line).join(", ") + "." : "";
  const unknown = "I can only use this run. Ask about a line number, the worst score, class counts or corrections.";
  const requested = /\brun\s*#?\s*(\d+)/.exec(q);
  if (requested && Number(requested[1]) !== run.id) return unknown;

  const match = /(?:\b(?:line|row|request)\s*(?:number\s*)?#?\s*|#)(\d+)\b/.exec(q.replace(/\brun\s*#?\s*\d+/, ""));
  const worst = /\b(worst|riskiest|lowest score|highest risk|most suspicious|most dangerous)\b/.test(q);
  if (match || worst) {
    const row = match ? run.rows.find(r => r.line === Number(match[1]))
      : scored.sort((a,b) => a.score - b.score || a.line - b.line)[0];
    if (!row) return match ? "That line is not in this run." : "No requests were scored in this run.";
    if (!("score" in row)) return `Line ${row.line} was unreadable and has no score.`;
    const info = run.explanations.find(e => e.line === row.line);
    const correction = run.corrections.filter(c => c.line === row.line).at(-1);
    let text = `Line ${row.line} scored ${row.score} (${row.label}).`;
    if (correction) text += ` The latest correction is ${correction.label}. Reason given — ${correction.reason}`;
    if (info) text += ` ${info.kind} — ${info.meaning} ${info.next}`;
    else if (/\b(why|explain|explanation)\b/.test(q)) text += " No explanation is saved for this line.";
    return text;
  }

  if (/\b(corrections?|corrected|changes?|wrong|feedback)\b/.test(q)) {
    const changed = Array.from(new Map(run.corrections.map(c => [c.line, c])).values());
    return `Saved corrections — ${run.corrections.length} across ${changed.length} lines.` + list(changed);
  }
  if (/\b(unreadable|unparsed|invalid|malformed|skipped)\b/.test(q)) {
    const bad = run.rows.filter(r => r.unreadable);
    return `Unreadable lines — ${bad.length}.` + list(bad);
  }
  if (/\b(flagged|suspicious|risky|dangerous|review)\b/.test(q)) {
    const flagged = scored.filter(r => r.score <= 50);
    return `Attack or likely attack — ${flagged.length}.` + list(flagged);
  }
  const label = classes.find(c => new RegExp("\\b" + c + "s?\\b").test(q));
  if (label) {
    const rows = scored.filter(r => r.label === label);
    return `Model class “${label}” — ${rows.length}.` + list(rows);
  }
  if (/\b(summary|summari[sz]e|breakdown|counts?|classes|how many (?:requests|lines|rows)|total|overview)\b/.test(q)) {
    const counts = classes.map(c => scored.filter(r => r.label === c).length + " " + c);
    return `${scored.length} requests scored. ${counts.join(", ")}. Unreadable — ${run.rows.length - scored.length}.`;
  }
  return unknown;
}

function cell(value: string | number) {
  const text = String(value);
  // CSV quotes alone do not prevent evaluation by spreadsheets.
  const prefix = /^[\s\p{Cc}\p{Cf}]*[=+@\-＝＋＠－]|^[\t\r\n]/u.test(text) ? "'" : "";
  return '"' + prefix + text.replaceAll('"', '""') + '"';
}

export function csv(run: Run): string {
  const records = [["run","line","score","original_class","corrected_class","reason"].join(",")];
  for (const correction of run.corrections) {
    const row = run.rows.find(r => r.line === correction.line);
    if (!row || !("score" in row)) continue;
    records.push([run.id,row.line,row.score,row.label,correction.label,correction.reason].map(cell).join(","));
  }
  return records.join("\r\n") + "\r\n";
}
