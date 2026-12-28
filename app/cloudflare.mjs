import {execFileSync} from "node:child_process";
import {fileURLToPath} from "node:url";

function wrangler(...args) {
  const cli = fileURLToPath(new URL("./node_modules/wrangler/bin/wrangler.js", import.meta.url));
  const result = execFileSync(process.execPath, [cli, ...args], {
    encoding: "utf8", stdio: ["ignore", "pipe", "pipe"], windowsHide: true,
    env: {...process.env, WRANGLER_SEND_METRICS:"false", CI:"true"}
  });
  return JSON.parse(result);
}

// Only the official API receives the current Wrangler login. Never print errors with request details.
export function client(model) {
  const {accounts} = wrangler("whoami", "--json");
  if (accounts?.length !== 1 || !accounts[0].id) throw Error("Expected one account.");
  const session = wrangler("auth", "token", "--json").token;
  if (!session || /\s/.test(session)) throw Error("Check Wrangler login.");
  const url = "https://api.cloudflare.com/client/v4/accounts/" + accounts[0].id + "/ai/run/" + model;
  return async input => {
    const res = await fetch(url, {method:"POST", redirect:"error", signal:AbortSignal.timeout(60000),
      headers:{Authorization:"Bearer " + session, "Content-Type":"application/json"},
      body:JSON.stringify(input)});
    const {success, result, errors} = await res.json();
    if (!res.ok || !success) {
      const code = Number(errors?.[0]?.code);
      const limited = res.status === 429 || /quota|neuron|limit|allocation/i.test(errors?.[0]?.message ?? "");
      throw Object.assign(Error("Workers AI rejected this request."), {status:res.status,code,limited});
    }
    return result;
  };
}
