// Modified by Tim Osterhus for agent-orch (2026-11-10): agent-orch broker environment names. See ../../VENDORED.md.
import fs from "node:fs";
import net from "node:net";
import os from "node:os";
import path from "node:path";
import process from "node:process";
import { spawn } from "node:child_process";
import { fileURLToPath } from "node:url";
import { createBrokerEndpoint, parseBrokerEndpoint } from "./broker-endpoint.mjs";
import { LOCK_TIMEOUT, withLock } from "./lock.mjs";
import { terminateProcessTree } from "./process.mjs";
import { resolveStateDir } from "./state.mjs";

export const PID_FILE_ENV = "AGENT_ORCH_CODEX_APP_SERVER_PID_FILE";
export const LOG_FILE_ENV = "AGENT_ORCH_CODEX_APP_SERVER_LOG_FILE";
const BROKER_STATE_FILE = "broker.json";
// A busy computer needs a few seconds to start two processes. A miss only costs the sharing.
const BROKER_START_MS = 5000;
const BROKER_LOCK_FILE = "broker.lock";
const BROKER_FAILURE_FILE = "broker.failed";

export function createBrokerSessionDir(prefix = "cxc-") {
  return fs.mkdtempSync(path.join(os.tmpdir(), prefix));
}

function connectToEndpoint(endpoint) {
  const target = parseBrokerEndpoint(endpoint);
  return net.createConnection({ path: target.path });
}

export async function waitForBrokerEndpoint(endpoint, timeoutMs = 2000) {
  const start = Date.now();
  while (Date.now() - start < timeoutMs) {
    const ready = await new Promise((resolve) => {
      const socket = connectToEndpoint(endpoint);
      socket.on("connect", () => {
        socket.end();
        resolve(true);
      });
      socket.on("error", () => resolve(false));
    });
    if (ready) {
      return true;
    }
    await new Promise((resolve) => setTimeout(resolve, 50));
  }
  return false;
}

/** Resolves false only if the broker refused because another client is using it. */
export async function sendBrokerShutdown(endpoint, { onlyIfIdle = false } = {}) {
  return await new Promise((resolve) => {
    let response = "";
    const stopped = () => resolve(true);
    const socket = connectToEndpoint(endpoint);
    socket.setEncoding("utf8");
    socket.on("connect", () => {
      socket.write(`${JSON.stringify({ id: 1, method: "broker/shutdown", params: { onlyIfIdle } })}\n`);
    });
    socket.on("data", (chunk) => {
      response += chunk;
      if (!response.includes("\n")) return;
      socket.end();
      let refused = false;
      try {
        refused = Boolean(JSON.parse(response.slice(0, response.indexOf("\n"))).error);
      } catch {
        // An unreadable reply still means the broker accepted the connection and is stopping.
      }
      resolve(!refused);
    });
    socket.on("error", stopped);
    socket.on("close", stopped);
  });
}

export function spawnBrokerProcess({ scriptPath, cwd, endpoint, pidFile, logFile, env = process.env }) {
  const logFd = fs.openSync(logFile, "a");
  const child = spawn(process.execPath, [scriptPath, "serve", "--endpoint", endpoint, "--cwd", cwd, "--pid-file", pidFile], {
    cwd,
    env,
    detached: true,
    stdio: ["ignore", logFd, logFd]
  });
  child.unref();
  fs.closeSync(logFd);
  return child;
}

function resolveBrokerStateFile(cwd) {
  return path.join(resolveStateDir(cwd), BROKER_STATE_FILE);
}

export function loadBrokerSession(cwd) {
  const stateFile = resolveBrokerStateFile(cwd);
  if (!fs.existsSync(stateFile)) {
    return null;
  }

  try {
    return JSON.parse(fs.readFileSync(stateFile, "utf8"));
  } catch {
    return null;
  }
}

export function saveBrokerSession(cwd, session) {
  const stateDir = resolveStateDir(cwd);
  fs.mkdirSync(stateDir, { recursive: true });
  fs.writeFileSync(resolveBrokerStateFile(cwd), `${JSON.stringify(session, null, 2)}\n`, "utf8");
}

export function clearBrokerSession(cwd) {
  const stateFile = resolveBrokerStateFile(cwd);
  if (fs.existsSync(stateFile)) {
    fs.unlinkSync(stateFile);
  }
}

async function isBrokerEndpointReady(endpoint) {
  if (!endpoint) {
    return false;
  }
  try {
    return await waitForBrokerEndpoint(endpoint, 150);
  } catch {
    return false;
  }
}

/** Removes a stopped broker's files, and its record unless another process already replaced it. */
export async function retireBrokerSession(cwd, session, { killProcess = null, waitMs } = {}) {
  fs.mkdirSync(resolveStateDir(cwd), { recursive: true });
  try {
    await withLock(path.join(resolveStateDir(cwd), BROKER_LOCK_FILE), () => {
      teardownBrokerSession({ ...session, killProcess });
      if (loadBrokerSession(cwd)?.endpoint === session.endpoint) clearBrokerSession(cwd);
    }, { waitMs });
  } catch (error) {
    // Whoever holds the lock is starting the next broker, and replaces the old record itself.
    if (error.code !== LOCK_TIMEOUT) throw error;
  }
}

function lastBrokerFailure(cwd) {
  try {
    return Number(fs.readFileSync(path.join(resolveStateDir(cwd), BROKER_FAILURE_FILE), "utf8"));
  } catch {
    return 0;
  }
}

/** Resolves null when no broker can be shared; the caller then uses its own server. */
export async function ensureBrokerSession(cwd, options = {}) {
  const existing = loadBrokerSession(cwd);
  if (existing && (await isBrokerEndpointReady(existing.endpoint))) {
    return existing;
  }
  // Relays dispatched together must share one broker; only the recorded one is ever stopped.
  fs.mkdirSync(resolveStateDir(cwd), { recursive: true });
  const askedAt = Date.now();
  try {
    return await withLock(path.join(resolveStateDir(cwd), BROKER_LOCK_FILE), () =>
      // A start that failed while this caller waited would most likely fail again.
      lastBrokerFailure(cwd) >= askedAt ? null : startBrokerSession(cwd, options)
    );
  } catch (error) {
    if (error.code !== LOCK_TIMEOUT) throw error;
    return null;
  }
}

// The broker leads its own group. A server that ignores SIGTERM would otherwise outlive it.
async function forceGroupExit(pid) {
  if (process.platform === "win32" || !Number.isFinite(pid)) return;
  try {
    for (let waited = 0; waited < 1000; waited += 50) {
      process.kill(-pid, 0);
      await new Promise((resolve) => setTimeout(resolve, 50));
    }
    process.kill(-pid, "SIGKILL");
  } catch {
    // The group is gone.
  }
}

async function startBrokerSession(cwd, options) {
  const existing = loadBrokerSession(cwd);
  if (existing && (await isBrokerEndpointReady(existing.endpoint))) {
    return existing;
  }

  if (existing) {
    teardownBrokerSession({
      endpoint: existing.endpoint ?? null,
      pidFile: existing.pidFile ?? null,
      logFile: existing.logFile ?? null,
      sessionDir: existing.sessionDir ?? null,
      pid: existing.pid ?? null,
      killProcess: options.killProcess ?? null
    });
    clearBrokerSession(cwd);
  }

  const sessionDir = createBrokerSessionDir();
  const endpointFactory = options.createBrokerEndpoint ?? createBrokerEndpoint;
  const endpoint = endpointFactory(sessionDir, options.platform);
  const pidFile = path.join(sessionDir, "broker.pid");
  const logFile = path.join(sessionDir, "broker.log");
  const scriptPath =
    options.scriptPath ??
    fileURLToPath(new URL("../app-server-broker.mjs", import.meta.url));

  const child = spawnBrokerProcess({
    scriptPath,
    cwd,
    endpoint,
    pidFile,
    logFile,
    env: options.env ?? process.env
  });

  const ready = await waitForBrokerEndpoint(endpoint, options.timeoutMs ?? BROKER_START_MS);
  if (!ready) {
    teardownBrokerSession({
      endpoint,
      pidFile,
      logFile,
      sessionDir,
      pid: child.pid ?? null,
      killProcess: options.killProcess ?? terminateProcessTree
    });
    await forceGroupExit(child.pid);
    fs.writeFileSync(path.join(resolveStateDir(cwd), BROKER_FAILURE_FILE), String(Date.now()));
    return null;
  }

  const session = {
    endpoint,
    pidFile,
    logFile,
    sessionDir,
    pid: child.pid ?? null
  };
  saveBrokerSession(cwd, session);
  return session;
}

export function teardownBrokerSession({ endpoint = null, pidFile, logFile, sessionDir = null, pid = null, killProcess = null }) {
  if (Number.isFinite(pid) && killProcess) {
    try {
      killProcess(pid);
    } catch {
      // Ignore missing or already-exited broker processes.
    }
  }

  if (pidFile && fs.existsSync(pidFile)) {
    fs.unlinkSync(pidFile);
  }

  if (logFile && fs.existsSync(logFile)) {
    fs.unlinkSync(logFile);
  }

  if (endpoint) {
    try {
      const target = parseBrokerEndpoint(endpoint);
      if (target.kind === "unix" && fs.existsSync(target.path)) {
        fs.unlinkSync(target.path);
      }
    } catch {
      // Ignore malformed or already-removed broker endpoints during teardown.
    }
  }

  const resolvedSessionDir = sessionDir ?? (pidFile ? path.dirname(pidFile) : logFile ? path.dirname(logFile) : null);
  if (resolvedSessionDir && fs.existsSync(resolvedSessionDir)) {
    try {
      fs.rmdirSync(resolvedSessionDir);
    } catch {
      // Ignore non-empty or missing directories.
    }
  }
}
