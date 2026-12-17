// t6：页面工具（Playwright Chromium）+ axe + 手机宽度溢出 + 截图
import { createRequire } from "module"; import fs from "fs"; import { spawn } from "child_process"; import path from "path";
const require = createRequire(new URL("./tools/package.json", import.meta.url));
const { chromium } = require("playwright-core"); const AXE = fs.readFileSync(require.resolve("axe-core/axe.min.js"), "utf8");
const ROOT = new URL("..", import.meta.url).pathname; const SHOTS = path.join(ROOT, "screenshots", process.env.SHOT_DIR || "");
fs.mkdirSync(SHOTS, { recursive: true });
const BASE = process.env.BASE_URL || "http://127.0.0.1:8622/";
let srv = null;
if (!process.env.BASE_URL) { srv = spawn("python3", ["-m", "http.server", "8622", "--bind", "127.0.0.1"], { cwd: ROOT, stdio: "ignore" }); await new Promise(r => setTimeout(r, 900)); }
const exe = fs.readdirSync(process.env.HOME + "/.cache/ms-playwright").filter(d => d.startsWith("chromium-"))[0];
const browser = await chromium.launch({ executablePath: process.env.HOME + "/.cache/ms-playwright/" + exe + "/chrome-linux64/chrome" }).catch(() => chromium.launch({ executablePath: process.env.HOME + "/.cache/ms-playwright/" + exe + "/chrome-linux/chrome" }));
const checks = []; const ok = (n, c, x) => checks.push({ name: n, pass: !!c, ...(x || {}) });
const ctx = await browser.newContext({ viewport: { width: 1280, height: 900 }, acceptDownloads: true });
const page = await ctx.newPage(); const errs = [];
page.on("pageerror", e => errs.push(String(e))); page.on("console", m => { if (m.type() === "error") errs.push(m.text()); });
const resp = await page.goto(BASE, { waitUntil: "load" });
ok("页面 200", resp.status() === 200);
ok("模板 3 个", await page.locator("#pick option").count() === 3);
ok("竞品模板识别 3 个变量", await page.locator("#vars .flap").count() === 3);
ok("模板自查 4 项全过", await page.locator("#lint .lamp.on").count() === 4);
ok("渲染 3 条、缺变量 0", (await page.textContent("#promptSummary")).includes("共 3 条用例，缺变量 0 条"));
await page.click("#btnRun");
const head1 = await page.textContent("#result .board-head");
ok("竞品示例：全部通过 1/3", head1.includes("全部通过 1/3"), { got: head1 });
ok("B 的原因里有「异常处理」和「据统计」", (await page.textContent("#result tbody tr:nth-child(2)")).includes("异常处理") && (await page.textContent("#result tbody tr:nth-child(2)")).includes("据统计"));
await page.screenshot({ path: path.join(SHOTS, "02-tool-result.png"), fullPage: false, clip: await page.locator("#tool .tool").boundingBox() });
const [d1] = await Promise.all([page.waitForEvent("download"), page.click("#btnCsv")]);
const csv = fs.readFileSync(await d1.path(), "utf8");
ok("导出 CSV 含 FAIL 行", csv.includes("FAIL") && csv.split("\n").length >= 16, { lines: csv.split("\n").length });
const [d2] = await Promise.all([page.waitForEvent("download"), page.click("#btnMd")]);
ok("导出 Markdown", fs.readFileSync(await d2.path(), "utf8").includes("全部断言通过：1/3"));
const [d3] = await Promise.all([page.waitForEvent("download"), page.click("#btnJson")]);
ok("导出 JSON 可解析", JSON.parse(fs.readFileSync(await d3.path(), "utf8")).result.summary.cases === 3);
// 负样本：CSV 去掉「资料」列
await page.fill("#csv", "id,产品名\nX,车型丁");
await page.click("#btnRender");
ok("负样本：缺变量被标出", (await page.textContent("#promptSummary")).includes("缺变量 1 条") && (await page.locator("#prompts .flap.warn").count()) === 1, { negative: true });
// 切换到简历模板
await page.selectOption("#pick", "match"); await page.click("#btnRun");
ok("简历示例：全部通过 1/3", (await page.textContent("#result .board-head")).includes("全部通过 1/3"));
// 加一条断言后总数变化
await page.click("#btnAdd"); const n = await page.locator("#asserts li").count();
await page.fill("#av" + (n - 1), "建议"); await page.click("#btnRun");
ok("加断言后每条用例 5 项", (await page.textContent("#result tbody tr:first-child td:nth-child(3)")).includes("/5"));
ok("调用模型按钮是禁用的", await page.locator("button[disabled]").count() >= 1);
ok("「AI 生成」标注 ≥ 3 处", await page.locator(".ai-tag").count() >= 3);
ok("最后一节是 #verify", await page.evaluate(() => { const s = document.querySelectorAll("main > section"); return s[s.length - 1].id === "verify"; }));
const links = await page.$$eval("#tool .dl a", as => as.map(a => a.href));
let bad = 0; for (const l of links) { const r = await page.request.get(l); if (r.status() !== 200) bad++; }
ok("9 个脚本下载链接都是 200", links.length === 9 && bad === 0, { links: links.length, bad });
const imgs = await page.$$eval("img", is => is.map(i => i.getAttribute("src")));
let badImg = 0; for (const s of imgs.filter(x => !x.startsWith("data:"))) { const r = await page.request.get(new URL(s, BASE).href); if (r.status() !== 200) badImg++; }
await page.evaluate(() => document.querySelectorAll("img[loading=lazy]").forEach(i => { i.loading = "eager"; })); await page.waitForTimeout(1500);
const decoded = await page.$$eval("img", is => is.filter(i => !(i.complete && i.naturalWidth > 0)).length);
ok("所有图片 200 且解码成功", badImg === 0 && decoded === 0, { imgs: imgs.length, dataUri: imgs.filter(x => x.startsWith("data:")).length, notDecoded: decoded });
await page.addScriptTag({ content: AXE });
const ax = await page.evaluate(async () => { const r = await axe.run(document, { resultTypes: ["violations"] }); return { v: r.violations.map(v => ({ id: v.id, impact: v.impact, n: v.nodes.length, sample: v.nodes[0] && v.nodes[0].target.join(" ") })), ver: axe.version }; });
const axe = { critical: ax.v.filter(v => v.impact === "critical").length, serious: ax.v.filter(v => v.impact === "serious").length, moderate: ax.v.filter(v => v.impact === "moderate").length, minor: ax.v.filter(v => v.impact === "minor").length };
ok("axe：critical 和 serious 为 0", axe.critical + axe.serious === 0, { violations: ax.v });
ok("没有页面错误", errs.length === 0, { errs });
for (const [id, name] of [["github", "03-github"], ["verify", "10-verify"], ["brief", "01-brief"]]) { await page.locator("#" + id).scrollIntoViewIfNeeded(); await page.locator("#" + id).screenshot({ path: path.join(SHOTS, name + ".png") }).catch(() => {}); }
await page.evaluate(() => scrollTo(0, 0)); await page.waitForTimeout(800); await page.screenshot({ path: path.join(SHOTS, "00-hero.png") });
const m = await browser.newContext({ viewport: { width: 375, height: 800 }, deviceScaleFactor: 2 }); const mp = await m.newPage();
await mp.goto(BASE, { waitUntil: "load" }); await mp.click("#btnRun");
const overflow = await mp.evaluate(() => ({ scrollWidth: document.documentElement.scrollWidth, innerWidth: innerWidth }));
const wide = await mp.evaluate(() => [...document.querySelectorAll("main *")].filter(e => { const r = e.getBoundingClientRect(); return r.right > innerWidth + 1 && !e.closest(".tw,pre,details"); }).slice(0, 5).map(e => e.tagName + "." + e.className));
ok("375 px 不横向溢出", overflow.scrollWidth <= overflow.innerWidth, { ...overflow, wide });
await mp.waitForTimeout(700); await mp.screenshot({ path: path.join(SHOTS, "20-mobile-hero.png") });
await mp.locator("#tool").scrollIntoViewIfNeeded(); await mp.screenshot({ path: path.join(SHOTS, "21-mobile-tool.png") });
await browser.close(); if (srv) srv.kill();
const passed = checks.filter(c => c.pass).length;
const out = { summary: { checks: checks.length, passed, axe, axeVersion: ax.ver, overflow, base: BASE, browser: exe, at: new Date().toISOString() }, checks };
fs.writeFileSync(new URL(process.env.OUT || "./t6_out.json", import.meta.url), JSON.stringify(out, null, 1));
console.log("t6", passed + "/" + checks.length, JSON.stringify(axe), JSON.stringify(overflow));
for (const c of checks) if (!c.pass) console.log("FAIL", c.name, JSON.stringify(c).slice(0, 600));
