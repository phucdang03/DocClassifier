import { spawn } from "node:child_process";
import { setTimeout as pause } from "node:timers/promises";
import { createServer, preview } from "vite";

export default async function setup() {
  const port = Number(process.env.UI_TEST_PORT);
  process.env.VITE_API_URL = "/api";
  process.env.DOC_API_PROXY = "http://127.0.0.1:" + port;
  const child = spawn("python", ["-m", "tests.dashboard_server"], {
    cwd: "../backend",
    env: { ...process.env, TEST_API_PORT: String(port) },
    stdio: ["pipe", "inherit", "inherit"],
  });
  const closed = new Promise((resolve) => {
    child.on("exit", resolve);
    child.on("error", resolve);
  });
  const built = process.env.UI_TEST_BUILD === "1";
  let vite;
  async function stop() {
    child.stdin.end();
    if (built && vite) {
      await new Promise((resolve) => vite.httpServer.close(resolve));
    } else {
      await vite?.close();
    }
    await closed;
  }
  try {
    for (let i = 0; i < 120; i++) {
      if (child.exitCode != null || !child.pid)
        throw Error("Không khởi động được backend kiểm thử");
      if (
        (await fetch(process.env.DOC_API_PROXY + "/ready").catch(() => null))
          ?.ok
      )
        break;
      if (i === 119) throw Error("Backend chưa sẵn sàng");
      await pause(500);
    }
    const options = { port: port + 8000, strictPort: true, host: "127.0.0.1" };
    if (built) {
      vite = await preview({ preview: options });
    } else {
      vite = await createServer({ server: options });
      await vite.listen();
    }
    return stop;
  } catch (e) {
    await stop();
    throw e;
  }
}
