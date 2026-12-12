import { readFileSync } from "node:fs";
import { createContext, runInContext } from "node:vm";
import { join } from "node:path";

const source = readFileSync(process.argv[2], "utf8");
const input = readFileSync(0, "utf8").trimEnd();
const script = readFileSync(join(process.argv[3], "easyw.js"), "utf8");
const wasm = readFileSync(join(process.argv[3], "easyw.wasm"));

let done = false;
const context = createContext({
    WorkerGlobalScope: class WorkerGlobalScope {},
    location: { href: "https://easylang.online/apps/easyw.js" },
    URL, Response, WebAssembly, SharedArrayBuffer, Atomics,
    console, performance, setTimeout, clearTimeout, TextDecoder, TextEncoder,
    fetch: async (url) => {
        if (String(url) !== "https://easylang.online/apps/easyw.wasm") throw new Error("Unexpected runtime fetch");
        return new Response(wasm, { headers: { "Content-Type": "application/wasm" } });
    },
    postMessage: ([event, text]) => {
        if (event === "print") process.stdout.write(text);
        if (event === "done") done = true;
        if (event === "error") throw new Error("Easylang rejected the program");
    },
    Module: { onRuntimeInitialized: () => queueMicrotask(() => {
        context.onmessage({ data: ["init", null, "en"] });
        context.onmessage({ data: ["run", source + "\ninput_data\n" + input + "\n", 0, -1] });
        if (!done) process.exitCode = 1;
    }) }
});
context.self = context;
runInContext(script, context, { filename: "easyw.js" });
