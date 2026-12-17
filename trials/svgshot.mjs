import { createRequire } from "module"; import fs from "fs";
const require = createRequire(new URL("./tools/package.json", import.meta.url));
const { chromium } = require("playwright-core");
const b = await chromium.launch({ executablePath: "/home/box/.cache/ms-playwright/chromium-1259/chrome-linux64/chrome" });
const p = await b.newPage({ viewport: { width: 900, height: 900 } });
for (const f of process.argv.slice(2)) { await p.goto("file://" + new URL("../media/" + f + ".svg", import.meta.url).pathname); await p.screenshot({ path: "/tmp/sb22/" + f + ".png", fullPage: true }); }
await b.close();