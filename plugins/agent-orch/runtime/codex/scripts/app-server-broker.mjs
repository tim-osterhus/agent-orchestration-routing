#!/usr/bin/env node
// Modified by Tim Osterhus for agent-orch (2026-11-10): agent-orch broker user agent. See ../VENDORED.md.

import fs from "node:fs";
import net from "node:net";
import path from "node:path";
import process from "node:process";

import { parseArgs } from "./lib/args.mjs";
import { BROKER_BUSY_RPC_CODE, CodexAppServerClient } from "./lib/app-server.mjs";
import { parseBrokerEndpoint } from "./lib/broker-endpoint.mjs";

// A client that opens a thread is about to run a turn on it. Holding the broker from here lets a
// second relay fall back to its own server instead of creating a thread it cannot start.
const RESERVING_METHODS = new Set(["thread/start", "thread/resume"]);
const STREAMING_METHODS = new Set(["turn/start", "review/start", "thread/compact/start"]);
// How long an interrupted turn whose client left may take to end before the app-server is stopped.
const ABANDONED_TURN_MS = 10_000;
const INTERRUPT_AFTER_MS = 1000;
const SETTLE_MS = 500;

function buildStreamThreadIds(method, params, result) {
  const threadIds = new Set();
  if (params?.threadId) {
    threadIds.add(params.threadId);
  }
  if (result?.thread?.id) {
    threadIds.add(result.thread.id);
  }
  if (method === "review/start" && result?.reviewThreadId) {
    threadIds.add(result.reviewThreadId);
  }
  return threadIds;
}

function buildJsonRpcError(code, message, data) {
  return data === undefined ? { code, message } : { code, message, data };
}

function send(socket, message) {
  if (socket.destroyed) {
    return;
  }
  socket.write(`${JSON.stringify(message)}\n`);
}

function isInterruptRequest(message) {
  return message?.method === "turn/interrupt";
}

function writePidFile(pidFile) {
  if (!pidFile) {
    return;
  }
  fs.mkdirSync(path.dirname(pidFile), { recursive: true });
  fs.writeFileSync(pidFile, `${process.pid}\n`, "utf8");
}

async function main() {
  const [subcommand, ...argv] = process.argv.slice(2);
  if (subcommand !== "serve") {
    throw new Error("Usage: node scripts/app-server-broker.mjs serve --endpoint <value> [--cwd <path>] [--pid-file <path>]");
  }

  const { options } = parseArgs(argv, {
    valueOptions: ["cwd", "pid-file", "endpoint"]
  });

  if (!options.endpoint) {
    throw new Error("Missing required --endpoint.");
  }

  const cwd = options.cwd ? path.resolve(process.cwd(), options.cwd) : process.cwd();
  const endpoint = String(options.endpoint);
  const listenTarget = parseBrokerEndpoint(endpoint);
  const pidFile = options["pid-file"] ? path.resolve(options["pid-file"]) : null;
  writePidFile(pidFile);

  const appClient = await CodexAppServerClient.connect(cwd, { disableBroker: true });
  let activeRequestSocket = null;
  let activeStreamSocket = null;
  let activeStreamThreadIds = null;
  const turns = new Map(); // The client's unfinished turns by thread: { turnId, running }.
  let lastCompletedTurnId = null;
  let abandonedTimer = null;
  let interruptTimer = null;
  let interrupting = false;
  let settleTimer = null;
  let mainTurnEnded = false;
  const sockets = new Set();
  let stopping = false;

  function releaseStream() {
    clearTimeout(abandonedTimer);
    clearTimeout(interruptTimer);
    clearTimeout(settleTimer);
    settleTimer = null;
    mainTurnEnded = false;
    abandonedTimer = null;
    interruptTimer = null;
    interrupting = false;
    activeStreamSocket = null;
    activeStreamThreadIds = null;
    turns.clear();
  }

  // Called when a turn of a departed client ended. Sub-agents run on threads of their own, and one
  // may still have been starting, so the broker waits briefly before it lets the next client in.
  function releaseWhenSettled() {
    const settled = () => abandonedTimer && !activeRequestSocket && turns.size === 0;
    clearTimeout(settleTimer);
    settleTimer = settled() ? setTimeout(() => settled() && releaseStream(), SETTLE_MS) : null;
  }

  function interruptTurn(threadId) {
    const turn = turns.get(threadId);
    if (!turn?.turnId || stopping) return;
    appClient.request("turn/interrupt", { threadId, turnId: turn.turnId }).catch(() => {
      // Refused after the turn was seen running: it is over, though its end was never reported.
      // Refused before that, the turn may still start, and is interrupted then.
      if (turns.get(threadId) !== turn || !turn.running) return;
      turns.delete(threadId);
      releaseWhenSettled();
    });
  }

  // Nobody can receive this client's turns, but they may still be editing files. The broker stays busy
  // until they end, so the next client cannot start beside them. Turns that do not end in time are
  // stopped with the app-server. Called again when a request that was pending is answered.
  function handleDeparture(socket) {
    if (stopping) return;
    if (activeRequestSocket !== socket && activeStreamSocket !== socket) {
      if (!activeRequestSocket && !activeStreamSocket) releaseStream();
      return;
    }
    const pending = activeRequestSocket === socket;
    if (!pending && turns.size === 0) {
      releaseStream();
      return;
    }
    abandonedTimer ??= setTimeout(async () => {
      process.stderr.write("An abandoned turn did not stop; stopping broker.\n");
      await shutdown(server);
      process.exit(1);
    }, ABANDONED_TURN_MS);
    // A client that has its answer leaves before the end of the turn is reported. Let that arrive.
    interruptTimer ??= setTimeout(() => {
      interrupting = true;
      for (const threadId of turns.keys()) interruptTurn(threadId);
    }, INTERRUPT_AFTER_MS);
  }

  function routeNotification(message) {
    const target = activeRequestSocket ?? activeStreamSocket;
    if (!target) {
      return;
    }
    send(target, message);
    const threadId = message.params?.threadId ?? null;
    const turn = turns.get(threadId);
    if (message.method === "turn/started" && threadId && message.params?.turn?.id) {
      turns.set(threadId, { turnId: message.params.turn.id, running: true });
      if (activeStreamThreadIds?.has(threadId)) mainTurnEnded = false;
      if (interrupting) interruptTurn(threadId);
    } else if (turn && message.params?.turnId === turn.turnId) {
      turn.running = true;
    }
    if (message.method !== "turn/completed") {
      return;
    }
    lastCompletedTurnId = message.params?.turn?.id ?? null;
    turns.delete(threadId);
    if (abandonedTimer) {
      releaseWhenSettled();
      return;
    }
    if (activeStreamSocket !== target) {
      return;
    }
    if (!threadId || !activeStreamThreadIds || activeStreamThreadIds.has(threadId)) {
      mainTurnEnded = true;
    }
    if (mainTurnEnded && turns.size === 0) {
      releaseStream();
      if (activeRequestSocket === target) {
        activeRequestSocket = null;
      }
    }
  }

  async function shutdown(server) {
    stopping = true;
    // Stop listening first: a relay that finds no broker uses its own server. Clients still connected
    // are refused until the app-server is gone, so none can start again beside it.
    const closed = new Promise((resolve) => server.close(resolve));
    await appClient.close().catch(() => {});
    if (listenTarget.kind === "unix" && fs.existsSync(listenTarget.path)) {
      fs.unlinkSync(listenTarget.path);
    }
    if (pidFile && fs.existsSync(pidFile)) {
      fs.unlinkSync(pidFile);
    }
    if (process.platform !== "win32") {
      try {
        // The server can run below a launcher that just died. This also ends the broker.
        process.kill(-process.pid, "SIGKILL");
      } catch {
        // Started by hand, without a process group of its own.
      }
    }
    for (const socket of sockets) {
      socket.end();
      setTimeout(() => socket.destroy(), 500);
    }
    await closed;
  }

  appClient.setNotificationHandler(routeNotification);

  const server = net.createServer((socket) => {
    if (stopping) {
      socket.destroy();
      return;
    }
    sockets.add(socket);
    socket.setEncoding("utf8");
    let buffer = "";

    socket.on("data", async (chunk) => {
      buffer += chunk;
      let newlineIndex = buffer.indexOf("\n");
      while (newlineIndex !== -1) {
        const line = buffer.slice(0, newlineIndex);
        buffer = buffer.slice(newlineIndex + 1);
        newlineIndex = buffer.indexOf("\n");

        if (!line.trim()) {
          continue;
        }

        let message;
        try {
          message = JSON.parse(line);
        } catch (error) {
          send(socket, {
            id: null,
            error: buildJsonRpcError(-32700, `Invalid JSON: ${error.message}`)
          });
          continue;
        }

        if (message.id !== undefined && message.method === "initialize") {
          send(socket, {
            id: message.id,
            result: {
              userAgent: "agent-orch-codex-broker"
            }
          });
          continue;
        }

        if (message.method === "initialized" && message.id === undefined) {
          continue;
        }

        if (message.id !== undefined && message.method === "broker/shutdown") {
          // Every connected client counts, including one waiting for its turn.
          if (message.params?.onlyIfIdle && [...sockets].some((other) => other !== socket)) {
            send(socket, { id: message.id, error: buildJsonRpcError(BROKER_BUSY_RPC_CODE, "Shared Codex broker is busy.") });
            continue;
          }
          send(socket, { id: message.id, result: {} });
          await shutdown(server);
          process.exit(0);
        }

        if (message.id === undefined) {
          continue;
        }

        const allowInterruptDuringActiveStream =
          isInterruptRequest(message) && activeStreamSocket && activeStreamSocket !== socket && !activeRequestSocket;

        if (
          stopping ||
          ((activeRequestSocket && activeRequestSocket !== socket) || (activeStreamSocket && activeStreamSocket !== socket)) &&
          !allowInterruptDuringActiveStream
        ) {
          send(socket, {
            id: message.id,
            error: buildJsonRpcError(BROKER_BUSY_RPC_CODE, "Shared Codex broker is busy.")
          });
          continue;
        }

        if (allowInterruptDuringActiveStream) {
          try {
            const result = await appClient.request(message.method, message.params ?? {});
            send(socket, { id: message.id, result });
          } catch (error) {
            send(socket, {
              id: message.id,
              error: buildJsonRpcError(error.rpcCode ?? -32000, error.message)
            });
          }
          continue;
        }

        const isStreaming = STREAMING_METHODS.has(message.method);
        activeRequestSocket = socket;

        try {
          const result = await appClient.request(message.method, message.params ?? {});
          send(socket, { id: message.id, result });
          const turnId = result?.turn?.id ?? null;
          const alreadyCompleted = turnId !== null && turnId === lastCompletedTurnId;
          if ((isStreaming || RESERVING_METHODS.has(message.method)) && !alreadyCompleted) {
            activeStreamSocket = socket;
            activeStreamThreadIds = buildStreamThreadIds(message.method, message.params ?? {}, result);
            if (isStreaming) {
              mainTurnEnded = false;
              const threadId = result.reviewThreadId ?? message.params?.threadId;
              if (!turns.has(threadId)) turns.set(threadId, { turnId, running: false });
              if (interrupting) interruptTurn(threadId);
            }
          }
          if (activeRequestSocket === socket) {
            activeRequestSocket = null;
          }
        } catch (error) {
          send(socket, {
            id: message.id,
            error: buildJsonRpcError(error.rpcCode ?? -32000, error.message)
          });
          if (activeRequestSocket === socket) {
            activeRequestSocket = null;
          }
        }
        if (!sockets.has(socket)) handleDeparture(socket);
      }
    });

    const leave = () => {
      sockets.delete(socket);
      handleDeparture(socket);
    };
    socket.on("close", leave);
    socket.on("error", leave);
  });

  // Without its app-server the broker can only strand callers: disconnect them and let the next relay start anew.
  appClient.exitPromise.then(async () => {
    if (stopping) return;
    process.stderr.write(`Codex app-server exited; stopping broker. ${appClient.exitError?.message ?? ""}\n`);
    await shutdown(server);
    process.exit(1);
  });

  process.on("SIGTERM", async () => {
    await shutdown(server);
    process.exit(0);
  });

  process.on("SIGINT", async () => {
    await shutdown(server);
    process.exit(0);
  });

  server.listen(listenTarget.path);
}

main().catch((error) => {
  process.stderr.write(`${error instanceof Error ? error.message : String(error)}\n`);
  process.exit(1);
});
