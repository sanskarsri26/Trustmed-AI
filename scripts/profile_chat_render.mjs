// Measure a warm clinical turn in an isolated local Chromium profile.
// Arguments are the local debugging port and the local Vite port.
const [debugPort = "9222", appPort = "5174"] = process.argv.slice(2);
for (const port of [debugPort, appPort]) {
  if (!/^\d{1,5}$/.test(port)) throw Error("Expected a local port number");
}
const debug = `http://127.0.0.1:${debugPort}`;
const tab = await (await fetch(`${debug}/json/new?about:blank`, {method: "PUT"})).json();
const ws = new WebSocket(tab.webSocketDebuggerUrl);
await new Promise(resolve => ws.addEventListener("open", resolve, {once: true}));
let sequence = 0;
const pending = new Map();
ws.onmessage = ({data}) => {
  const reply = JSON.parse(data);
  const done = pending.get(reply.id);
  if (done) { pending.delete(reply.id); done(reply); }
};
async function call(method, params = {}) {
  const id = ++sequence;
  const reply = new Promise(resolve => pending.set(id, resolve));
  ws.send(JSON.stringify({id, method, params}));
  const {result, error} = await reply;
  if (error) throw Error(method + " failed");
  return result;
}
async function evaluate(expression) {
  const reply = await call("Runtime.evaluate", {expression, returnByValue: true});
  if (reply.exceptionDetails) throw Error("Browser measurement failed");
  return reply.result.value;
}
async function waitFor(expression, seconds = 60) {
  const end = performance.now() + seconds * 1000;
  while (performance.now() < end) {
    if (await evaluate(expression)) return;
    await new Promise(resolve => setTimeout(resolve, 100));
  }
  throw Error("Browser milestone timed out");
}
try {
  await call("Page.navigate", {url: `http://127.0.0.1:${appPort}/consumer.html`});
  await waitFor('!!document.querySelector("#consumer-question")');
  await evaluate(`(() => {
    const select = document.querySelector("select");
    select.value = "live";
    select.dispatchEvent(new Event("change", { bubbles: true }));
    document.querySelector("#consumer-question").focus();
  })()`);
  await call("Input.insertText", {text: "What does an A1C test measure?"});
  await waitFor('!!document.querySelector("button[type=submit]:enabled")');
  await evaluate(`(() => {
    window.profile = {};
    const start = performance.now();
    const frame = () => {
      const elapsed = performance.now() - start;
      const status = document.querySelector(".consumer-waiting")?.textContent || "";
      if (status) window.profile.waiting_ms ??= elapsed;
      if (status.includes("Checking the answer")) window.profile.checking_ms ??= elapsed;
      if (document.querySelector(".consumer-error")) { window.profile.failed = true; return; }
      if (document.querySelector(".consumer-response-actions")) {
        window.profile.completed_ms = elapsed;
      } else requestAnimationFrame(frame);
    };
    requestAnimationFrame(frame);
    document.querySelector("button[type=submit]").click();
  })()`);
  await waitFor("window.profile.failed || window.profile.completed_ms", 300);
  const metrics = await evaluate("window.profile");
  if (metrics.failed || !metrics.checking_ms) throw Error("Verified browser progress missing");
  console.log(JSON.stringify(metrics));
} finally {
  ws.close();
  await fetch(`${debug}/json/close/${tab.id}`);
}
