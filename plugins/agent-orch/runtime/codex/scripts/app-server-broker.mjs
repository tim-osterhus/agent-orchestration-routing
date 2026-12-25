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
  let activeTurn = null;
  let lastCompletedTurnId = null;
  let abandonedTimer = null;
  const sockets = new Set();
  let stopping = false;

  function releaseStream() {
    clearTimeout(abandonedTimer);
    abandonedTimer = null;
    activeStreamSocket = null;
    activeStreamThreadIds = null;
    activeTurn = null;
  }

  function interruptAbandonedTurn() {
    const turn = activeTurn;
    if (!turn?.turnId) return;
    appClient.request("turn/interrupt", { threadId: turn.threadId, turnId: turn.turnId }).catch(() => {
      // Refused after the turn was seen running: it is over, though its end was never reported.
      // Refused before that, the turn may still start, and is interrupted then.
      if (activeTurn === turn && turn.running) releaseStream();
    });
  }

  // Nobody can receive this client's turn, but it may still be editing files. The broker stays busy
  // until the turn ends, so the next client cannot start beside it. A turn that does not end in time
  // is stopped with the app-server. Called again when a request that was pending is answered.
  function handleDeparture(socket) {
    if (stopping) return;
    if (activeRequestSocket !== socket && activeStreamSocket !== socket) {
      if (!activeRequestSocket && !activeStreamSocket) releaseStream();
      return;
    }
    const pending = activeRequestSocket === socket;
    if (!pending && !activeTurn) {
      releaseStream();
      return;
    }
    abandonedTimer ??= setTimeout(async () => {
      process.stderr.write("An abandoned turn did not stop; stopping broker.\n");
      await shutdown(server, { force: true });
      process.exit(1);
    }, ABANDONED_TURN_MS);
    if (!pending) interruptAbandonedTurn();
  }

  function routeNotification(message) {
    const target = activeRequestSocket ?? activeStreamSocket;
    if (!target) {
      return;
    }
    send(target, message);
    const notifiedThreadId = message.params?.threadId ?? null;
    if (message.method === "turn/started" && activeStreamThreadIds?.has(notifiedThreadId) && message.params?.turn?.id) {
      activeTurn = { threadId: notifiedThreadId, turnId: message.params.turn.id, running: true };
      if (abandonedTimer) interruptAbandonedTurn();
    } else if (activeTurn && message.params?.turnId === activeTurn.turnId) {
      activeTurn.running = true;
    }
    if (message.method === "turn/completed") {
      lastCompletedTurnId = message.params?.turn?.id ?? null;
    }
    if (message.method === "turn/completed" && activeStreamSocket === target) {
      const threadId = notifiedThreadId;
      if (!threadId || !activeStreamThreadIds || activeStreamThreadIds.has(threadId)) {
        releaseStream();
        if (activeRequestSocket === target) {
          activeRequestSocket = null;
        }
      }
    }
  }

  async function shutdown(server, { force = false } = {}) {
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
    if (force && process.platform !== "win32") {
      try {
        process.kill(-process.pid, "SIGKILL"); // The server can run below a launcher that just died.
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
              activeTurn = { threadId: result.reviewThreadId ?? message.params?.threadId, turnId };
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
