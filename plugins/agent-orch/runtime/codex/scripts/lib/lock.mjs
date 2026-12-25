// Added for agent-orch, not vendored: short per-workspace locks shared by separate relay processes. See ../../VENDORED.md.
import { randomUUID } from "node:crypto";
import fs from "node:fs";
import process from "node:process";

const RETRY_MS = 20;

function tryAcquire(file, staleMs) {
  const token = `${process.pid} ${randomUUID()}`;
  try {
    fs.writeFileSync(file, token, { flag: "wx" });
    return token;
  } catch (error) {
    // Windows can report a file that is being deleted as EPERM.
    if (error.code !== "EEXIST" && !(process.platform === "win32" && error.code === "EPERM")) throw error;
  }
  removeAbandoned(file, staleMs);
  return null;
}

// A dead owner is the normal sign. Age is only for a reused process ID, so a live owner that was
// suspended with the computer keeps its lock.
function removeAbandoned(file, staleMs) {
  try {
    const owner = fs.readFileSync(file, "utf8");
    const pid = Number.parseInt(owner, 10);
    let abandoned = Date.now() - fs.statSync(file).mtimeMs > staleMs;
    if (!abandoned && Number.isFinite(pid)) {
      try {
        process.kill(pid, 0);
      } catch (error) {
        abandoned = error.code === "ESRCH";
      }
    }
    if (abandoned && fs.readFileSync(file, "utf8") === owner) fs.unlinkSync(file);
  } catch {
    // Released or replaced meanwhile; the caller tries again.
  }
}

function release(file, token) {
  try {
    if (fs.readFileSync(file, "utf8") === token) fs.unlinkSync(file);
  } catch {
    // Already gone.
  }
}

export function withLockSync(file, run, { waitMs = 15_000, staleMs = 60_000 } = {}) {
  const deadline = Date.now() + waitMs;
  let token;
  while (!(token = tryAcquire(file, staleMs))) {
    if (Date.now() > deadline) throw new Error(`Timed out waiting for ${file}.`);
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
  let token;
  while (!(token = tryAcquire(file, staleMs))) {
    if (Date.now() > deadline) throw new Error(`Timed out waiting for ${file}.`);
    await new Promise((resolve) => setTimeout(resolve, RETRY_MS));
  }
  try {
    return await run();
  } finally {
    release(file, token);
  }
}
