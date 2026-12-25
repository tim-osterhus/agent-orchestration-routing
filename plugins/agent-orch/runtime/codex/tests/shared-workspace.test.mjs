// Offline regression for relays that share one workspace: a fake `codex app-server` stands in for the provider.
import { describe, test } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { execFileSync, spawn } from "node:child_process";
import { fileURLToPath } from "node:url";
import { terminateProcessTree } from "../scripts/lib/process.mjs";

const scripts = fileURLToPath(new URL("../scripts/", import.meta.url));
const posix = { skip: process.platform === "win32" ? "POSIX process fixture" : false };
const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

const FAKE_CODEX = `#!${process.execPath}
const fs = require("node:fs");
if (process.argv[2] !== "app-server" || process.argv[3]) { console.log("offline-codex"); process.exit(0); }
const log = (event) => fs.appendFileSync(process.env.FAKE_LOG, JSON.stringify({ pid: process.pid, ...event }) + "\\n");
const out = (message) => process.stdout.write(JSON.stringify(message) + "\\n");
const sandboxes = { "read-only": "readOnly", "workspace-write": "workspaceWrite", "danger-full-access": "dangerFullAccess" };
const hangs = process.env.FIRST_HANGS && !fs.existsSync(process.env.FAKE_LOG);
if (hangs) process.on("SIGTERM", () => {});
let n = 0;
const turns = new Map();
const startChild = () => {
  const child = { id: "tu-sub-" + ++n, status: "inProgress" };
  turns.set(child.id, setTimeout(() => {}, 60000));
  out({ method: "turn/started", params: { threadId: "th-sub", turn: child } });
};
log({ event: "start" });
require("node:readline").createInterface({ input: process.stdin }).on("line", (line) => {
  const { id, method, params = {} } = JSON.parse(line);
  if (id === undefined) return;
  if (hangs) return;
  if (method === "account/read") return out({ id, result: { account: { type: "chatgpt" }, requiresOpenaiAuth: true } });
  if (method === "turn/interrupt") {
    log({ event: "interrupt", turnId: params.turnId });
    if (!turns.has(params.turnId)) return out({ id, error: { code: -32600, message: "no active turn to interrupt" } });
    if (process.env.STUCK) return out({ id, result: {} });
    clearTimeout(turns.get(params.turnId));
    turns.delete(params.turnId);
    if (process.env.LATE_CHILD && params.threadId !== "th-sub") setTimeout(startChild, 200);
    out({ id, result: {} });
    return out({ method: "turn/completed", params: { threadId: params.threadId, turn: { id: params.turnId, status: "interrupted", items: [] } } });
  }
  if (method === "thread/start" || method === "thread/resume") {
    return out({ id, result: { thread: { id: params.threadId ?? "th-" + process.pid + "-" + ++n }, model: params.model, reasoningEffort: "high",
      approvalPolicy: "never", sandbox: { type: sandboxes[params.sandbox] } } });
  }
  if (method !== "turn/start") return out({ id, result: {} });
  const text = params.input[0].text;
  const turn = { id: "tu-" + process.pid + "-" + ++n, status: "inProgress" };
  log({ event: "turn", text });
  if (text.includes("NO REPLY")) return;
  if (text.includes("AT ONCE")) { // The reply and the end of the turn arrive together.
    return process.stdout.write([{ id, result: { turn } }, { method: "turn/completed", params: { threadId: params.threadId,
      turn: { ...turn, status: "completed", items: [] } } }].map((message) => JSON.stringify(message) + "\\n").join(""));
  }
  out({ id, result: { turn } });
  const begin = (run) => text.includes("LATE START") ? setTimeout(() => {
    out({ method: "turn/started", params: { threadId: params.threadId, turn } });
    run();
  }, 1500) : run();
  if (text.includes("SUBAGENT")) startChild();
  begin(() => turns.set(turn.id, setTimeout(() => {
    turns.delete(turn.id);
    log({ event: "done", text });
    const failed = text.includes("FAIL") ? { message: "You've hit your usage limit." } : null;
    if (!failed) {
      out({ method: "item/completed", params: { threadId: params.threadId, turnId: turn.id,
        item: { type: "agentMessage", id: "m", text: "done: " + text, phase: "final_answer" } } });
    }
    if (text.includes("SILENT END")) return;
    if (text.includes("LATE END")) {
      turns.set(turn.id, 0);
      return void setTimeout(() => { turns.delete(turn.id); log({ event: "end" });
        out({ method: "turn/completed", params: { threadId: params.threadId, turn: { ...turn, status: "completed", items: [] } } }); }, 800);
    }
    out({ method: "turn/completed", params: { threadId: params.threadId,
      turn: { ...turn, status: failed ? "failed" : "completed", items: [], error: failed } } });
  }, Number(/MS=(\\d+)/.exec(text)?.[1] ?? 50))));
}).on("close", () => { if (!process.env.STUCK && !hangs) process.exit(0); });
if (process.env.STUCK) process.on("SIGTERM", () => {});
`;

function workspace(t, extraEnv = {}) {
  const root = fs.realpathSync(fs.mkdtempSync(path.join(os.tmpdir(), "ao-")));
  for (const directory of ["repo", "bin", "t"]) fs.mkdirSync(path.join(root, directory));
  fs.writeFileSync(path.join(root, "bin/codex"), FAKE_CODEX, { mode: 0o755 });
  execFileSync("git", ["init", "-q", path.join(root, "repo")]);
  const cwd = path.join(root, "repo");
  const env = { PATH: `${root}/bin:${process.env.PATH}`, HOME: root, CODEX_HOME: root, TMPDIR: `${root}/t`,
    FAKE_LOG: `${root}/codex.log`, AGENT_ORCH_CODEX_DATA: `${root}/state`, AGENT_ORCH_CODEX_SESSION_ID: "S1", ...extraEnv };
  const run = (args, { input = "", session = "S1" } = {}) => new Promise((resolve) => {
    const child = spawn(process.execPath, args, { cwd, env: { ...env, AGENT_ORCH_CODEX_SESSION_ID: session } });
    let stdout = "";
    let stderr = "";
    child.stdout.on("data", (chunk) => { stdout += chunk; });
    child.stderr.on("data", (chunk) => { stderr += chunk; });
    child.stdin.end(input);
    child.on("close", (code) => {
      let json = null;
      try { json = JSON.parse(stdout); } catch { /* Reported through stdout. */ }
      resolve({ code, stdout, stderr, json });
    });
  });
  const dispatch = (name, waitMs, session, more = []) => run([`${scripts}codex-companion.mjs`, "task", "--json", "--detach", "--wait-ms", String(waitMs),
    "--model", "m", "--effort", "high", ...more, "--prompt-file", path.join(root, `${name}.md`)], { session });
  const log = () => fs.existsSync(env.FAKE_LOG) ? fs.readFileSync(env.FAKE_LOG, "utf8").trim().split("\n").map(JSON.parse) : [];
  const processes = (text) => execFileSync("ps", ["-axo", "pid=,command="], { encoding: "utf8" }).split("\n")
    .filter((line) => line.includes(root) && line.includes(text)).map((line) => Number.parseInt(line, 10));
  t.after(() => {
    for (const pid of processes("")) try { process.kill(pid, "SIGKILL"); } catch { /* Already gone. */ }
    fs.rmSync(root, { recursive: true, force: true, maxRetries: 5, retryDelay: 100 });
  });
  return {
    root, cwd, env, run, dispatch, log, processes,
    order: (name, text) => fs.writeFileSync(path.join(root, `${name}.md`), text),
    // Runs the server below another process, as the npm package can, so stopping its parent is not enough.
    addLauncher() {
      fs.renameSync(path.join(root, "bin/codex"), path.join(root, "bin/codex-server"));
      fs.writeFileSync(path.join(root, "bin/codex"), `#!${process.execPath}
        const child = require("node:child_process").spawn(__dirname + "/codex-server", process.argv.slice(2), { stdio: "inherit" });
        process.on("SIGTERM", () => child.kill("SIGTERM")); child.on("exit", (code) => process.exit(code ?? 1));`, { mode: 0o755 });
    },
    module: (code) => run(["--input-type=module", "-e", code]),
    stateDir: () => path.join(root, "state/state", fs.readdirSync(path.join(root, "state/state"))[0]),
    async finish(name, session, more) {
      for (let attempt = 0; attempt < 40; attempt += 1) {
        const result = await dispatch(name, 1000, session, more);
        if (result.json?.status !== "running") return result;
      }
      return assert.fail(`${name} never finished`);
    },
    async started(text) {
      for (let attempt = 0; attempt < 200; attempt += 1) {
        const turn = log().find((entry) => entry.text?.includes(text));
        if (turn) return turn;
        await sleep(50);
      }
      return assert.fail(`${text} never started`);
    },
    endSession: (session) => run([`${scripts}session-lifecycle-hook.mjs`, "SessionEnd"],
      { session, input: JSON.stringify({ session_id: session, cwd, hook_event_name: "SessionEnd" }) })
  };
}

// Each test has its own workspace, so they can run together.
describe("shared workspace", { concurrency: 3 }, () => {
  test("processes registering jobs together keep every record", posix, async (t) => {
    const space = workspace(t);
    const code = `import { upsertJob, writeJobFile } from ${JSON.stringify(`${scripts}lib/state.mjs`)};
      for (let i = 0; i < 5; i += 1) { const id = process.pid + "-" + i; writeJobFile(process.cwd(), id, { id }); upsertJob(process.cwd(), { id, status: "running" }); }`;
    const results = await Promise.all(Array.from({ length: 6 }, () => space.run(["--input-type=module", "-e", code])));
    assert.deepEqual(results.map((result) => [result.code, result.stderr]), Array(6).fill([0, ""]));
    const files = fs.readdirSync(path.join(space.root, "state"), { recursive: true }).map(String);
    const state = JSON.parse(fs.readFileSync(path.join(space.root, "state", files.find((file) => file.endsWith("state.json"))), "utf8"));
    assert.equal(state.jobs.length, 30);
    assert.equal(files.filter((file) => /jobs\/.*\.json$/.test(file)).length, 30);
  });

  test("relays dispatched together all finish on one broker that session end stops", posix, async (t) => {
    const space = workspace(t);
    const names = ["a", "b", "c", "d"];
    for (const name of names) space.order(name, `JOB-${name} MS=1500`);
    const results = await Promise.all(names.map((name) => space.finish(name)));
    assert.deepEqual(results.map((result) => result.json?.rawOutput), names.map((name) => `done: JOB-${name} MS=1500`));
    assert.equal(space.processes("app-server-broker").length, 1);
    assert.equal((await space.endSession("S1")).code, 0);
    assert.equal(space.processes("app-server-broker").length, 0);
  });

  test("losing the app-server fails its turn and the next relay starts a new one", posix, async (t) => {
    const space = workspace(t);
    space.order("a", "FIRST MS=600000");
    await space.dispatch("a", 500);
    process.kill((await space.started("FIRST")).pid, "SIGKILL");
    const lost = await space.finish("a");
    assert.equal(lost.code, 1);
    assert.match(lost.json.error.message, /connection lost/i);
    space.order("b", "SECOND");
    assert.equal((await space.finish("b")).json.rawOutput, "done: SECOND");
  });

  test("ending one session leaves another session's turn running", posix, async (t) => {
    const space = workspace(t);
    space.order("a", "OTHER MS=4000");
    await space.dispatch("a", 500, "S2");
    await space.started("OTHER");
    assert.equal((await space.endSession("S1")).code, 0);
    assert.equal((await space.finish("a", "S2")).json.rawOutput, "done: OTHER MS=4000");
    assert.equal((await space.endSession("S2")).code, 0);
    assert.equal(space.processes("app-server-broker").length, 0);
  });

  test("a failed turn reports its reason and a lone prompt keeps its characters", posix, async (t) => {
    const space = workspace(t);
    space.order("a", "FAIL");
    assert.equal((await space.finish("a")).json.error.message, "You've hit your usage limit.");
    const prompt = `Fix the user's "login" bug in C:\\tmp  and don't stop`;
    await space.run([`${scripts}codex-companion.mjs`, "task", prompt]);
    assert.equal((await space.started("Fix the")).text, prompt);
  });

  test("ending a session stops its turn and keeps the broker for a relay waiting on it", posix, async (t) => {
    const space = workspace(t);
    space.order("a", "LEAVING MS=60000");
    space.order("b", "WAITING");
    await space.dispatch("a", 300, "S1");
    await space.started("LEAVING");
    const resume = ["--resume-thread", "th-old"];
    let waiting;
    for (let attempt = 0; attempt < 40 && !/busy/.test(waiting?.json?.description); attempt += 1) {
      waiting = await space.dispatch("b", 250, "S2", resume);
    }
    assert.match(waiting.json.description, /busy/);
    assert.equal((await space.endSession("S1")).code, 0);
    assert.equal((await space.finish("b", "S2", resume)).json.rawOutput, "done: WAITING");
    assert.deepEqual(space.log().filter((entry) => entry.event !== "start").map((entry) => entry.event), ["turn", "interrupt", "turn", "done"]);
    assert.equal((await space.endSession("S2")).code, 0);
    assert.equal(space.processes("app-server-broker").length, 0);
  });

  test("relays use their own server when no broker can start, and leave none behind", posix, async (t) => {
    const space = workspace(t, { FIRST_HANGS: "1" }); // Only the broker's server starts before the others are asked.
    const names = Array.from({ length: 8 }, (_, index) => `slow${index}`);
    for (const name of names) space.order(name, name);
    const results = await Promise.all(names.map((name) => space.finish(name)));
    assert.deepEqual(results.map((result) => result.json?.rawOutput), names.map((name) => `done: ${name}`));
    // Another broker would mean that a waiting relay repeated the failed start.
    assert.deepEqual([space.processes("app-server-broker"), space.processes("codex app-server")], [[], []]);
  });

  for (const [what, text] of [["ignores its interrupt", "STUCK MS=600000"], ["never gets a reply", "NO REPLY"]]) {
    test(`an abandoned turn that ${what} is stopped by force with its broker`, posix, async (t) => {
      const space = workspace(t, { STUCK: "1" });
      space.addLauncher();
      space.order("a", text);
      await space.dispatch("a", 300);
      const { pid } = await space.started(text);
      process.kill(space.processes("task-worker")[0], "SIGKILL");
      for (let attempt = 0; attempt < 100 && space.processes("app-server-broker").length > 0; attempt += 1) await sleep(200);
      assert.throws(() => process.kill(pid, 0), "the abandoned server outlived its broker");
      assert.deepEqual(space.processes("app-server-broker"), []);
    });
  }

  test("a departed client's sub-agents are stopped too, and a late end is not an interrupt", posix, async (t) => {
    const space = workspace(t);
    const resume = ["--resume-thread", "th-old"];
    space.order("late", "LATE END");
    assert.equal((await space.finish("late", "S1", resume)).json.rawOutput, "done: LATE END");
    space.order("a", "SUBAGENT MS=60000");
    await space.dispatch("a", 300, "S1", resume);
    await space.started("SUBAGENT");
    process.kill(space.processes("task-worker")[0], "SIGKILL");
    space.order("b", "NEXT");
    assert.equal((await space.finish("b", "S1", resume)).json.rawOutput, "done: NEXT");
    assert.deepEqual(space.log().map((entry) => entry.event),
      ["start", "turn", "done", "end", "turn", "interrupt", "interrupt", "turn", "done"]);
  });

  for (const [how, text, env] of [["is cancelled", "SUBAGENT MS=60000", {}], ["ends first", "SUBAGENT MS=300", {}],
    ["is interrupted while the sub-agent starts", "MAIN MS=60000", { LATE_CHILD: "1" }]]) {
    test(`a sub-agent is stopped when its main turn ${how}`, posix, async (t) => {
      const space = workspace(t, env);
      const resume = ["--resume-thread", "th-old"];
      space.order("a", text);
      const { json } = await space.dispatch("a", 300, "S1", resume);
      await space.started(text);
      if (how === "is cancelled") await space.run([`${scripts}codex-companion.mjs`, "cancel", json.jobId, "--json"]);
      else {
        if (how === "ends first") await sleep(600);
        for (const pid of space.processes("task-worker")) process.kill(pid, "SIGKILL");
      }
      space.order("b", "NEXT");
      assert.equal((await space.finish("b", "S1", resume)).json.rawOutput, "done: NEXT");
      const events = space.log().map((entry) => entry.text ?? entry.turnId?.replace(/^tu-\d+.*/, "main").replace(/^tu-sub.*/, "sub"));
      assert.ok(events.includes("sub") && events.indexOf("sub") < events.indexOf("NEXT"), events.join());
    });
  }

  test("session end leaves no server behind a launcher, and setup sees the login during a turn", posix, async (t) => {
    const space = workspace(t, { STUCK: "1" });
    space.addLauncher();
    space.order("a", "BUSY MS=600000");
    await space.dispatch("a", 300);
    const { pid } = await space.started("BUSY");
    const setup = await space.run([`${scripts}codex-companion.mjs`, "setup", "--json"]);
    assert.equal(setup.json?.auth?.loggedIn, true, setup.stdout + setup.stderr);
    assert.equal((await space.endSession("S1")).code, 0);
    const alive = () => { try { return process.kill(pid, 0); } catch { return false; } };
    for (let attempt = 0; attempt < 50 && alive(); attempt += 1) await sleep(100); // It ignores SIGTERM for 2 s.
    assert.equal(alive(), false, "the server outlived its session");
  });

  test("a turn whose end is never reported does not hold the broker", posix, async (t) => {
    const space = workspace(t);
    for (const [name, text] of [["a", "SILENT END"], ["b", "NEXT"]]) {
      space.order(name, text);
      assert.equal((await space.finish(name, "S1", ["--resume-thread", "th-old"])).json.rawOutput, `done: ${text}`);
    }
    assert.equal(space.processes("app-server-broker").length, 1);
    assert.deepEqual(space.log().map((entry) => entry.event), ["start", "turn", "done", "interrupt", "turn", "done"]);
  });

  test("a relay whose broker stops between lookup and use goes on alone", posix, async (t) => {
    const space = workspace(t);
    const result = await space.module(`import net from "node:net";
      import { saveBrokerSession } from ${JSON.stringify(`${scripts}lib/broker-lifecycle.mjs`)};
      import { CodexAppServerClient } from ${JSON.stringify(`${scripts}lib/app-server.mjs`)};
      const file = ${JSON.stringify(path.join(space.root, "b.sock"))}; let seen = 0;
      net.createServer((socket) => { seen += 1; if (seen > 1) socket.destroy(); }).listen(file, async () => {
        saveBrokerSession(process.cwd(), { endpoint: "unix:" + file });
        const client = await CodexAppServerClient.connect(process.cwd());
        console.log(JSON.stringify([client.transport, seen])); process.exit(0); });`);
    assert.deepEqual(result.json, ["direct", 2], result.stderr);
  });

  test("a turn abandoned before it starts is interrupted once it does", posix, async (t) => {
    const space = workspace(t);
    space.order("a", "LATE START MS=60000");
    await space.dispatch("a", 300);
    await space.started("LATE START");
    process.kill(space.processes("task-worker")[0], "SIGKILL");
    space.order("b", "NEXT");
    const resume = ["--resume-thread", "th-old"]; // A resumed thread waits for the broker.
    assert.equal((await space.finish("b", "S1", resume)).json.rawOutput, "done: NEXT");
    assert.deepEqual(space.log().filter((entry) => entry.event !== "start").map((entry) => entry.event),
      ["turn", "interrupt", "interrupt", "turn", "done"]);
  });

  test("a turn that ends with its first reply leaves the broker free", posix, async (t) => {
    const space = workspace(t);
    for (const name of ["a", "b"]) {
      space.order(name, `AT ONCE ${name}`);
      assert.equal((await space.finish(name, "S1", ["--resume-thread", "th-old"])).json.status, 0);
    }
    assert.deepEqual(space.log().map((entry) => entry.event), ["start", "turn", "turn"]);
  });

  test("a running job outlives any number of newer finished ones", posix, async (t) => {
    const space = workspace(t);
    const result = await space.module(`import { listJobs, upsertJob } from ${JSON.stringify(`${scripts}lib/state.mjs`)};
      upsertJob(process.cwd(), { id: "active", status: "running" });
      for (let i = 0; i < 55; i += 1) upsertJob(process.cwd(), { id: "x" + i, status: "completed" });
      const jobs = listJobs(process.cwd()); console.log(JSON.stringify([jobs.length, jobs.some((job) => job.id === "active")]));`);
    assert.deepEqual(result.json, [51, true], result.stderr);
  });

  test("retiring a broker keeps the record of the one that replaced it", posix, async (t) => {
    const space = workspace(t);
    const result = await space.module(`import { loadBrokerSession, retireBrokerSession, saveBrokerSession } from ${JSON.stringify(`${scripts}lib/broker-lifecycle.mjs`)};
      const [older, newer] = ["unix:/nowhere/old.sock", "unix:/nowhere/new.sock"].map((endpoint) => ({ endpoint }));
      const cwd = process.cwd(); saveBrokerSession(cwd, newer);
      await retireBrokerSession(cwd, older); const kept = loadBrokerSession(cwd)?.endpoint;
      await retireBrokerSession(cwd, newer); console.log(JSON.stringify([kept, loadBrokerSession(cwd)]));`);
    assert.deepEqual(result.json, ["unix:/nowhere/new.sock", null], result.stderr);
  });

  test("a lock belongs to its process however old it is, and not to a later process with its ID", posix, async (t) => {
    const space = workspace(t);
    const file = path.join(space.root, "x.lock");
    const claim = async (start) => {
      fs.writeFileSync(file, `${process.pid} ${start} token`);
      const old = new Date(Date.now() - 120_000);
      fs.utimesSync(file, old, old);
      const result = await space.module(`import { withLockSync } from ${JSON.stringify(`${scripts}lib/lock.mjs`)};
        let got = false; try { withLockSync(${JSON.stringify(file)}, () => { got = true; }, { waitMs: 400 }); } catch {} console.log(got);`);
      return result.json;
    };
    assert.equal(await claim(Math.round(performance.timeOrigin)), false);
    assert.equal(await claim(Math.round(performance.timeOrigin) - 3_600_000), true);
    // Another waiter is already replacing it: deleting too could remove the lock that waiter takes.
    fs.writeFileSync(`${file}.takeover`, "");
    assert.equal(await claim(Math.round(performance.timeOrigin) - 3_600_000), false);
    fs.utimesSync(`${file}.takeover`, 1, 1);
    assert.equal(await claim(Math.round(performance.timeOrigin) - 3_600_000), true);
  });

  test("setup reports the login when the recorded broker is gone", posix, async (t) => {
    const space = workspace(t);
    space.order("a", "ONE");
    await space.finish("a");
    process.kill(space.processes("app-server-broker")[0], "SIGKILL");
    const setup = await space.run([`${scripts}codex-companion.mjs`, "setup", "--json"]);
    assert.equal(setup.json?.auth?.loggedIn, true, setup.stdout + setup.stderr);
  });

  test("a process outside its own group is still terminated", () => {
    const calls = [];
    const killImpl = (pid) => { calls.push(pid); if (pid < 0) throw Object.assign(new Error("no group"), { code: "ESRCH" }); };
    assert.equal(terminateProcessTree(4321, { killImpl, platform: "darwin" }).delivered, true);
    assert.deepEqual(calls, [-4321, 4321]);
  });
});
