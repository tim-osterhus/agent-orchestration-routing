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
if (process.argv[2] !== "app-server") { console.log("offline-codex"); process.exit(0); }
const log = (event) => fs.appendFileSync(process.env.FAKE_LOG, JSON.stringify({ pid: process.pid, ...event }) + "\\n");
const out = (message) => process.stdout.write(JSON.stringify(message) + "\\n");
const sandboxes = { "read-only": "readOnly", "workspace-write": "workspaceWrite", "danger-full-access": "dangerFullAccess" };
let n = 0;
log({ event: "start" });
require("node:readline").createInterface({ input: process.stdin }).on("line", (line) => {
  const { id, method, params = {} } = JSON.parse(line);
  if (id === undefined) return;
  if (method === "thread/start") {
    return out({ id, result: { thread: { id: "th-" + process.pid + "-" + ++n }, model: params.model, reasoningEffort: "high",
      approvalPolicy: "never", sandbox: { type: sandboxes[params.sandbox] } } });
  }
  if (method !== "turn/start") return out({ id, result: {} });
  const text = params.input[0].text;
  const turn = { id: "tu-" + process.pid + "-" + ++n, status: "inProgress" };
  log({ event: "turn", text });
  out({ id, result: { turn } });
  setTimeout(() => {
    const failed = text.includes("FAIL") ? { message: "You've hit your usage limit." } : null;
    if (!failed) {
      out({ method: "item/completed", params: { threadId: params.threadId, turnId: turn.id,
        item: { type: "agentMessage", id: "m", text: "done: " + text, phase: "final_answer" } } });
    }
    out({ method: "turn/completed", params: { threadId: params.threadId,
      turn: { ...turn, status: failed ? "failed" : "completed", items: [], error: failed } } });
  }, Number(/MS=(\\d+)/.exec(text)?.[1] ?? 50));
}).on("close", () => process.exit(0));
`;

function workspace(t) {
  const root = fs.realpathSync(fs.mkdtempSync(path.join(os.tmpdir(), "ao-")));
  for (const directory of ["repo", "bin", "t"]) fs.mkdirSync(path.join(root, directory));
  fs.writeFileSync(path.join(root, "bin/codex"), FAKE_CODEX, { mode: 0o755 });
  execFileSync("git", ["init", "-q", path.join(root, "repo")]);
  const cwd = path.join(root, "repo");
  const env = { PATH: `${root}/bin:${process.env.PATH}`, HOME: root, CODEX_HOME: root, TMPDIR: `${root}/t`,
    FAKE_LOG: `${root}/codex.log`, AGENT_ORCH_CODEX_DATA: `${root}/state`, AGENT_ORCH_CODEX_SESSION_ID: "S1" };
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
  const dispatch = (name, waitMs, session) => run([`${scripts}codex-companion.mjs`, "task", "--json", "--detach", "--wait-ms", String(waitMs),
    "--model", "m", "--effort", "high", "--prompt-file", path.join(root, `${name}.md`)], { session });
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
    async finish(name, session) {
      for (let attempt = 0; attempt < 40; attempt += 1) {
        const result = await dispatch(name, 1000, session);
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

  test("a process outside its own group is still terminated", () => {
    const calls = [];
    const killImpl = (pid) => { calls.push(pid); if (pid < 0) throw Object.assign(new Error("no group"), { code: "ESRCH" }); };
    assert.equal(terminateProcessTree(4321, { killImpl, platform: "darwin" }).delivered, true);
    assert.deepEqual(calls, [-4321, 4321]);
  });
});
