import { spawn } from "node:child_process";
import { mkdtemp, rm } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { setTimeout as delay } from "node:timers/promises";

const baseURL = process.env.PLAYWRIGHT_BASE_URL ?? "http://127.0.0.1:8001";

export default async function globalSetup() {
  if (process.env.PLAYWRIGHT_BASE_URL) return;

  const python = process.env.PYTHON ?? (process.platform === "win32" ? ".\\venv\\Scripts\\python.exe" : "python");
  const testDataDir = await mkdtemp(join(tmpdir(), "portfolio-playwright-"));
  const server = spawn(python, ["e2e/run_server.py"], {
    cwd: process.cwd(),
    env: {
      ...process.env,
      SECRET_KEY: process.env.SECRET_KEY ?? "playwright-test-secret-not-for-production",
      DEBUG: "False",
      HTTPS_ONLY: "True",
      RATELIMIT_TRUSTED_PROXY_COUNT: "1",
      ALLOWED_HOSTS: "127.0.0.1,localhost",
      EMAIL_TIMEOUT: "2",
      REDIS_URL: "",
      DATABASE_NAME: join(testDataDir, "playwright.sqlite3"),
      CLOUDINARY_URL: "cloudinary://test-key:test-secret@djjuqafvy",
    },
    stdio: ["ignore", "pipe", "pipe"],
  });

  let output = "";
  let spawnError;
  server.stdout.on("data", (chunk) => (output += chunk.toString()));
  server.stderr.on("data", (chunk) => (output += chunk.toString()));
  server.on("error", (error) => (spawnError = error));

  const stopServer = async () => {
    try {
      if (server.exitCode === null && server.signalCode === null) {
        server.kill();
        await Promise.race([
          new Promise((resolve) => server.once("exit", resolve)),
          delay(5000),
        ]);
      }
    } finally {
      await rm(testDataDir, { recursive: true, force: true });
    }
  };

  try {
    await delay(500);
    if (spawnError || server.exitCode !== null) {
      throw new Error(`Django test server exited during startup.\n${output}\n${spawnError ?? ""}`);
    }

    const deadline = Date.now() + 120_000;
    while (Date.now() < deadline) {
      if (spawnError || server.exitCode !== null) {
        throw new Error(`Django test server exited during startup.\n${output}\n${spawnError ?? ""}`);
      }

      try {
        const response = await fetch(baseURL, { signal: AbortSignal.timeout(1000) });
        if (response.ok) {
          await response.body?.cancel();
          return stopServer;
        }
      } catch {
        // The server has not started listening yet.
      }

      await delay(250);
    }

    throw new Error(`Django test server did not become ready at ${baseURL}.\n${output}`);
  } catch (error) {
    await stopServer();
    throw error;
  }
}
