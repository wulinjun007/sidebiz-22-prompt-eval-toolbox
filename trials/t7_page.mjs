// t7：改版页面工具（Playwright Chromium）+ axe + 375px 溢出 + 减少动效 + 筛选 + 截图
// 用法：
//   NODE_PATH=<node_modules> node trials/t7_page.mjs
//   BASE_URL=https://wulinjun007.github.io/sidebiz-22-prompt-eval-toolbox/ OUT=trials/t7_live_out.json SHOTS=live node trials/t7_page.mjs
import { createRequire } from "module";
import fs from "fs";
import path from "path";
import { spawn } from "child_process";
import { fileURLToPath } from "url";

const require = createRequire(import.meta.url);
let chromium, AXE;
try {
  ({ chromium } = require("playwright-core"));
  AXE = fs.readFileSync(require.resolve("axe-core/axe.min.js"), "utf8");
} catch (e) {
  const alt = process.env.TOOLS_NODE_MODULES;
  if (!alt) throw new Error("缺少 playwright-core / axe-core：先设置 NODE_PATH 或 TOOLS_NODE_MODULES（见 trials/tools/package.json）");
  const req2 = createRequire(path.join(alt, "package.json"));
  ({ chromium } = req2("playwright-core"));
  AXE = fs.readFileSync(req2.resolve("axe-core/axe.min.js"), "utf8");
}

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const SHOTS = path.join(ROOT, "screenshots", process.env.SHOTS || "");
fs.mkdirSync(SHOTS, { recursive: true });
const BASE = process.env.BASE_URL || "http://127.0.0.1:8622/";
const OUT = process.env.OUT || "trials/t7_out.json";

function findChrome() {
  if (process.env.CHROME_PATH) return process.env.CHROME_PATH;
  const home = process.env.HOME || "";
  const candidates = [];
  const macBase = path.join(home, "Library/Caches/ms-playwright");
  if (fs.existsSync(macBase)) {
    for (const dir of fs.readdirSync(macBase).filter(d => d.startsWith("chromium-")).sort().reverse()) {
      candidates.push(path.join(macBase, dir, "chrome-mac-arm64/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing"));
      candidates.push(path.join(macBase, dir, "chrome-mac/Chromium.app/Contents/MacOS/Chromium"));
    }
  }
  const linBase = path.join(home, ".cache/ms-playwright");
  if (fs.existsSync(linBase)) {
    for (const dir of fs.readdirSync(linBase).filter(d => d.startsWith("chromium-")).sort().reverse()) {
      candidates.push(path.join(linBase, dir, "chrome-linux64/chrome"));
      candidates.push(path.join(linBase, dir, "chrome-linux/chrome"));
    }
  }
  candidates.push("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome");
  candidates.push("/usr/bin/google-chrome", "/usr/bin/chromium", "/usr/bin/chromium-browser");
  const hit = candidates.find(p => p && fs.existsSync(p));
  if (!hit) throw new Error("找不到 Chromium / Chrome，可用 CHROME_PATH 指定");
  return hit;
}

let srv = null;
if (!process.env.BASE_URL) {
  srv = spawn("python3", ["-m", "http.server", "8622", "--bind", "127.0.0.1"], { cwd: ROOT, stdio: "ignore" });
  await new Promise(r => setTimeout(r, 1000));
}

const checks = [];
const ok = (name, cond, extra) => checks.push({ name, pass: !!cond, ...(extra || {}) });
const browser = await chromium.launch({ executablePath: findChrome() });
let axeSummary = { critical: 0, serious: 0, moderate: 0, minor: 0 }, axeVersion = "", viol = [];
try {
  // ---------------- 桌面 ----------------
  const ctx = await browser.newContext({ viewport: { width: 1440, height: 900 }, acceptDownloads: true });
  const page = await ctx.newPage();
  const errs = [];
  page.on("pageerror", e => errs.push(String(e)));
  page.on("console", m => { if (m.type() === "error") errs.push(m.text()); });
  const resp = await page.goto(BASE, { waitUntil: "load" });
  await page.waitForTimeout(1400);

  ok("页面 200", resp && resp.status() === 200);
  ok("标题包含提示词评估台", (await page.title()).includes("提示词评估台"));
  ok("导航 6 个章节链接且锚点存在", await page.evaluate(() =>
    [...document.querySelectorAll(".nav-links a")].length === 6 && [...document.querySelectorAll(".nav-links a")].every(a => document.querySelector(a.getAttribute("href")))));
  ok("Hero 标题完成入场", await page.evaluate(() => {
    const h = document.querySelector(".hero h1"); const cs = getComputedStyle(h);
    return h.classList.contains("in") && parseFloat(cs.opacity) > 0.99;
  }));

  // 初始工具状态
  ok("模板 3 个", await page.locator("#pick option").count() === 3);
  ok("竞品模板识别 3 个变量", await page.locator("#vars .flap").count() === 3);
  ok("模板自查 4 项全过", await page.locator("#lint .lamp.on").count() === 4);
  ok("渲染 3 条、缺变量 0 条", (await page.textContent("#promptSummary")).includes("共 3 条用例，缺变量 0 条"));
  ok("初始结果区是空状态、导出隐藏", (await page.locator("#result .empty-state").count()) === 1 && await page.locator("#exports").isHidden());

  // 运行检查
  await page.click("#btnRun");
  await page.waitForTimeout(200);
  const head1 = await page.textContent("#result .board-head");
  ok("竞品示例：全部通过 1/3 且 33%", head1.includes("全部通过 1/3") && head1.includes("33%"), { got: head1 });
  ok("B 的原因里有「异常处理」和「据统计」", (await page.textContent("#result tbody tr:nth-child(2)")).includes("异常处理") && (await page.textContent("#result tbody tr:nth-child(2)")).includes("据统计"));
  ok("A 行通过 5/5", (await page.textContent("#result tbody tr:first-child td:nth-child(3)")).includes("5/5"));
  ok("每条断言拦截列表 5 项", await page.locator("#result .per li").count() === 5);
  ok("结果区有通过率环", await page.locator("#result .res-ring svg").count() === 1);
  ok("导出按钮出现", await page.locator("#exports").isVisible());

  // 导出
  const [d1] = await Promise.all([page.waitForEvent("download"), page.click("#btnCsv")]);
  const csv = fs.readFileSync(await d1.path(), "utf8");
  ok("导出 CSV 含 FAIL 行", csv.includes("FAIL") && csv.split("\n").length >= 16, { lines: csv.split("\n").length });
  const [d2] = await Promise.all([page.waitForEvent("download"), page.click("#btnMd")]);
  ok("导出 Markdown", fs.readFileSync(await d2.path(), "utf8").includes("全部断言通过：1/3"));
  const [d3] = await Promise.all([page.waitForEvent("download"), page.click("#btnJson")]);
  ok("导出 JSON 可解析", JSON.parse(fs.readFileSync(await d3.path(), "utf8")).result.summary.cases === 3);
  const [d4] = await Promise.all([page.waitForEvent("download"), page.click("#btnJsonl")]);
  ok("导出 prompts.jsonl 3 行", fs.readFileSync(await d4.path(), "utf8").trim().split("\n").length === 3);
  const [d5] = await Promise.all([page.waitForEvent("download"), page.click("#btnAsserts")]);
  ok("导出 assertions.json 5 条", JSON.parse(fs.readFileSync(await d5.path(), "utf8")).length === 5);

  // 负样本
  await page.fill("#csv", "id,产品名\nX,车型丁");
  await page.click("#btnRender");
  ok("负样本：缺变量被标出", (await page.textContent("#promptSummary")).includes("缺变量 1 条") && (await page.locator("#prompts .flap.warn").count()) === 1);

  // 切换模板与断言增删
  await page.selectOption("#pick", "match");
  await page.waitForTimeout(120);
  ok("切换模板后渲染 3 条、缺变量 0 条", (await page.textContent("#promptSummary")).includes("共 3 条用例，缺变量 0 条"));
  await page.click("#btnRun");
  ok("简历示例：全部通过 1/3", (await page.textContent("#result .board-head")).includes("全部通过 1/3"));
  await page.click("#btnAdd");
  const n = await page.locator("#asserts li").count();
  await page.fill("#av" + (n - 1), "建议");
  await page.click("#btnRun");
  await page.waitForTimeout(150);
  ok("加断言后每条用例 5 项", (await page.textContent("#result tbody tr:first-child td:nth-child(3)")).includes("/5"));
  await page.click('[data-del="' + (n - 1) + '"]');
  ok("删除断言后剩 4 条", await page.locator("#asserts li").count() === 4);

  // 作品集模板全过
  await page.selectOption("#pick", "copy");
  await page.click("#btnRun");
  const head3 = await page.textContent("#result .board-head");
  ok("作品集示例：全部通过 2/2、100%", head3.includes("全部通过 2/2") && head3.includes("100%"), { got: head3 });

  ok("调用模型按钮是禁用的", await page.locator("#tool button[disabled]").count() >= 1);
  const links = await page.$$eval("#tool .dl a", as => as.map(a => a.getAttribute("href")));
  let bad = 0;
  for (const l of links) { const r = await page.request.get(new URL(l, BASE).href); if (r.status() !== 200) bad++; }
  ok("9 个脚本下载链接都是 200", links.length === 9 && bad === 0, { links: links.length, bad });
  ok("最后一节是 #verify", await page.evaluate(() => { const s = document.querySelectorAll("main > section"); return s[s.length - 1].id === "verify"; }));
  ok("页面没有外链图片（图形全部手写）", await page.locator("img").count() === 0);

  // 仓库榜筛选
  ok("仓库榜 20 行", await page.locator("#repoBoard .lb-row").count() === 20);
  await page.click('[data-filter="实测通过"]');
  await page.waitForTimeout(100);
  ok("筛选实测通过 = 4 行", await page.locator("#repoBoard .lb-row:visible").count() === 4);
  await page.click('[data-filter="实测受限"]');
  ok("筛选实测受限 = 1 行", await page.locator("#repoBoard .lb-row:visible").count() === 1);
  await page.click('[data-filter="all"]');
  ok("筛选全部恢复 20 行", await page.locator("#repoBoard .lb-row:visible").count() === 20);
  await page.click(".repo-fold summary");
  await page.waitForTimeout(300);
  ok("展开 20 张仓库卡", await page.locator(".repo-fold .repo-card").count() === 20 && await page.locator(".repo-fold .repo-card").first().isVisible());
  await page.click(".repo-fold summary");

  // 滚动与入场
  const h = await page.evaluate(() => document.documentElement.scrollHeight);
  for (let y = 0; y < h; y += 700) { await page.evaluate(yy => window.scrollTo(0, yy), y); await page.waitForTimeout(70); }
  await page.waitForTimeout(300);
  await page.evaluate(() => window.scrollTo(0, Math.round(document.documentElement.scrollHeight * 0.45)));
  await page.waitForTimeout(350);
  const progress = await page.evaluate(() => getComputedStyle(document.getElementById("progressBar")).transform);
  const pa = parseFloat((progress.match(/matrix\(([^,]+)/) || [])[1] || "0");
  ok("滚动中途进度条在 0 和 1 之间", pa > 0.1 && pa < 0.95, { progress, pa });
  const notShown = await page.evaluate(() => [...document.querySelectorAll("[data-reveal]")].filter(el => !el.classList.contains("in") && !el.closest("details:not([open])")).length);
  ok("滚动后可见区域全部入场", notShown === 0, { notShown });
  ok("没有横向溢出（1440）", await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
  await page.evaluate(() => window.scrollTo(0, 0));
  await page.waitForTimeout(400);
  await page.screenshot({ path: path.join(SHOTS, "desktop-hero.png") });
  await page.locator("#tool").screenshot({ path: path.join(SHOTS, "desktop-tool.png") });
  await page.locator("#github").screenshot({ path: path.join(SHOTS, "desktop-github.png") });
  await page.locator("#global").screenshot({ path: path.join(SHOTS, "desktop-global.png") });

  // axe
  await page.addScriptTag({ content: AXE });
  const ax = await page.evaluate(async () => {
    const r = await axe.run(document, { resultTypes: ["violations"] });
    return { v: r.violations.map(v => ({ id: v.id, impact: v.impact, n: v.nodes.length, sample: v.nodes[0] && v.nodes[0].target.join(" ") })), ver: axe.version };
  });
  viol = ax.v; axeVersion = ax.ver;
  axeSummary = {
    critical: ax.v.filter(v => v.impact === "critical").length,
    serious: ax.v.filter(v => v.impact === "serious").length,
    moderate: ax.v.filter(v => v.impact === "moderate").length,
    minor: ax.v.filter(v => v.impact === "minor").length
  };
  ok("axe：critical 和 serious 为 0", axeSummary.critical + axeSummary.serious === 0, { violations: viol });
  ok("没有页面错误（桌面）", errs.length === 0, { errs });
  await ctx.close();

  // ---------------- 减少动效 ----------------
  const rctx = await browser.newContext({ viewport: { width: 1280, height: 800 }, reducedMotion: "reduce" });
  const rp = await rctx.newPage();
  await rp.goto(BASE, { waitUntil: "load" });
  await rp.waitForTimeout(300);
  const hiddenOnLoad = await rp.evaluate(() => [...document.querySelectorAll("[data-reveal]")].filter(el => parseFloat(getComputedStyle(el).opacity) < 0.99).length);
  ok("减少动效：内容直接显示、没有隐藏", hiddenOnLoad === 0, { hiddenOnLoad });
  await rp.click("#btnRun");
  ok("减少动效下工具仍可用", (await rp.textContent("#result .board-head")).includes("全部通过 1/3"));
  await rctx.close();

  // ---------------- 手机 375px ----------------
  const mctx = await browser.newContext({ viewport: { width: 375, height: 812 }, isMobile: true, hasTouch: true, deviceScaleFactor: 2 });
  const mp = await mctx.newPage();
  const merrs = [];
  mp.on("pageerror", e => merrs.push(String(e)));
  await mp.goto(BASE, { waitUntil: "load" });
  await mp.waitForTimeout(1000);
  const ov = await mp.evaluate(() => ({ scrollWidth: document.documentElement.scrollWidth, innerWidth: window.innerWidth }));
  ok("手机宽度 375 px 不溢出", ov.scrollWidth <= ov.innerWidth, ov);
  await mp.click("#btnRun");
  await mp.waitForTimeout(200);
  ok("手机端工具：结果表 3 行", await mp.locator("#result tbody tr").count() === 3);
  ok("手机端：结果表状态可读（通过 / 未通过）", (await mp.textContent("#result tbody")).includes("通过") && (await mp.textContent("#result tbody")).includes("未通过"));
  await mp.locator("#tool").scrollIntoViewIfNeeded();
  await mp.waitForTimeout(300);
  await mp.screenshot({ path: path.join(SHOTS, "mobile-hero.png") });
  await mp.evaluate(() => window.scrollTo(0, 0));
  await mp.waitForTimeout(300);
  await mp.screenshot({ path: path.join(SHOTS, "mobile-hero-top.png") });
  await mp.locator("#result").scrollIntoViewIfNeeded();
  await mp.waitForTimeout(200);
  await mp.screenshot({ path: path.join(SHOTS, "mobile-result.png") });
  ok("没有页面错误（手机）", merrs.length === 0, { merrs });
  await mctx.close();
} finally {
  await browser.close();
  if (srv) srv.kill();
}

const passed = checks.filter(c => c.pass).length;
const out = {
  at: new Date().toISOString(),
  base: BASE,
  browser: "chromium (playwright-core)",
  summary: { checks: checks.length, passed, axe: axeSummary, axeVersion, overflow: checks.find(c => c.name.includes("375")) || null },
  checks,
  axeViolations: viol
};
fs.writeFileSync(path.join(ROOT, OUT), JSON.stringify(out, null, 1) + "\n");
console.log("t7", passed + "/" + checks.length, "axe", JSON.stringify(axeSummary), "->", OUT);
for (const c of checks) if (!c.pass) console.log("FAIL:", c.name, JSON.stringify(c));
if (passed !== checks.length) process.exit(1);
