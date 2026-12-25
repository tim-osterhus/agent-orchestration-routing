// Added for agent-orch, not vendored: short per-workspace locks shared by separate relay processes. See ../../VENDORED.md.
import { randomUUID } from "node:crypto";
import fs from "node:fs";
import { performance } from "node:perf_hooks";
import process from "node:process";

import { runCommand } from "./process.mjs";

export const LOCK_TIMEOUT = "AGENT_ORCH_LOCK_TIMEOUT";
const RETRY_MS = 20;
// Locks are normally held for milliseconds, so only an older one is worth a process lookup.
const LOOKUP_AFTER_MS = 1000;
// `ps` reports whole seconds and a process notes its own start slightly late.
const START_TOLERANCE_MS = 3000;
const GUARD_STALE_MS = 10_000;

function tryAcquire(file, waiter) {
  const token = `${process.pid} ${Math.round(performance.timeOrigin)} ${randomUUID()}`;
  try {
    fs.writeFileSync(file, token, { flag: "wx" });
    return token;
  } catch (error) {
    // Windows can report a file that is being deleted as EPERM.
    if (error.code !== "EEXIST" && !(process.platform === "win32" && error.code === "EPERM")) throw error;
  }
  removeAbandoned(file, waiter);
  return null;
}

function isRunning(pid) {
  try {
    process.kill(pid, 0);
    return true;
  } catch (error) {
    return error.code !== "ESRCH";
  }
}

/** When a running process started, or null where `ps` cannot tell (Windows, minimal Linux images). */
function startedAt(pid) {
  if (process.platform === "win32") return null;
  const result = runCommand("ps", ["-o", "lstart=", "-p", String(pid)], { env: { ...process.env, LC_ALL: "C", TZ: "UTC" } });
  const time = result.error || result.status !== 0 ? Number.NaN : Date.parse(`${result.stdout.trim()} UTC`);
  return Number.isFinite(time) ? time : null;
}

// The owner is gone if its process is, or if a later process now has its ID. Age proves nothing
// where that can be checked: a live owner may have been suspended with the computer.
function isAbandoned(owner, ageMs, waiter) {
  const [pid, ownerStart] = owner.split(" ").map(Number);
  if (!Number.isInteger(pid) || pid <= 0) return ageMs > waiter.staleMs; // Not written yet, or damaged.
  if (!isRunning(pid)) return true;
  if (ageMs <= LOOKUP_AFTER_MS) return false;
  if (waiter.lookedUp?.owner !== owner) waiter.lookedUp = { owner, start: startedAt(pid) };
  const { start } = waiter.lookedUp;
  if (start === null || !Number.isFinite(ownerStart)) return ageMs > waiter.staleMs;
  return start > ownerStart + START_TOLERANCE_MS;
}

function removeAbandoned(file, waiter) {
  try {
    const owner = fs.readFileSync(file, "utf8");
    const ageMs = Date.now() - fs.statSync(file).mtimeMs;
    if (isAbandoned(owner, ageMs, waiter)) takeOver(file, owner);
  } catch {
    // Released or replaced meanwhile; the caller tries again.
  }
}

// One waiter at a time compares and deletes. Otherwise a slower one could delete the lock that the
// next owner has just taken.
function takeOver(file, owner) {
  const guard = `${file}.takeover`;
  try {
    fs.writeFileSync(guard, "", { flag: "wx" });
  } catch {
    // Held for microseconds, so an old one was left by a process that died in between.
    if (Date.now() - fs.statSync(guard).mtimeMs > GUARD_STALE_MS) fs.unlinkSync(guard);
    return;
  }
  try {
    if (fs.readFileSync(file, "utf8") === owner) fs.unlinkSync(file);
  } finally {
    fs.unlinkSync(guard);
  }
}

function release(file, token) {
  try {
    if (fs.readFileSync(file, "utf8") === token) fs.unlinkSync(file);
  } catch {
    // Already gone.
  }
}

function timedOut(file) {
  return Object.assign(new Error(`Timed out waiting for ${file}.`), { code: LOCK_TIMEOUT });
}

export function withLockSync(file, run, { waitMs = 15_000, staleMs = 60_000 } = {}) {
  const deadline = Date.now() + waitMs;
  const waiter = { staleMs };
  let token;
  while (!(token = tryAcquire(file, waiter))) {
    if (Date.now() > deadline) throw timedOut(file);
    Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0, RETRY_MS);
  }
  try {
    return run();
  } finally {
    release(file, token);
  }
}

export async function withLock(file, run, { waitMs = 15_000, staleMs = 60_000 } = {}) {
  const deadline = Date.now() + waitMs;
  const waiter = { staleMs };
  let token;
  while (!(token = tryAcquire(file, waiter))) {
    if (Date.now() > deadline) throw timedOut(file);
    await new Promise((resolve) => setTimeout(resolve, RETRY_MS));
  }
  try {
    return await run();
  } finally {
    release(file, token);
  }
}
