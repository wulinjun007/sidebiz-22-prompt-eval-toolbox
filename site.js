/* site.js — 站点层交互：滚动进度、入场显影、数字滚动、导航高亮、仓库筛选、Hero 轻微视差。
   不依赖任何库；所有动效只改 transform / opacity，prefers-reduced-motion 下全部关闭。 */
(function () {
  "use strict";
  var doc = document.documentElement;
  var reduceQuery = window.matchMedia("(prefers-reduced-motion: reduce)");
  function prefersReduce() { return reduceQuery.matches; }
  function $(s, r) { return (r || document).querySelector(s); }
  function $$(s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); }

  /* ---------- 滚动进度条 ---------- */
  var bar = $("#progressBar");
  var ticking = false;
  function updateProgress() {
    ticking = false;
    if (!bar) return;
    var max = doc.scrollHeight - window.innerHeight;
    var p = max > 0 ? Math.min(1, Math.max(0, window.scrollY / max)) : 0;
    bar.style.transform = "scaleX(" + p.toFixed(4) + ")";
  }
  window.addEventListener("scroll", function () {
    if (!ticking) { ticking = true; window.requestAnimationFrame(updateProgress); }
  }, { passive: true });
  window.addEventListener("resize", updateProgress, { passive: true });
  updateProgress();

  /* ---------- 数字滚动（只做一次） ---------- */
  function animateCount(el) {
    if (el.dataset.counted === "1") return;
    el.dataset.counted = "1";
    var target = parseFloat(el.dataset.count);
    if (isNaN(target) || prefersReduce()) { return; }
    var dur = 900, start = null;
    el.textContent = "0";
    function step(ts) {
      if (start === null) start = ts;
      var t = Math.min(1, (ts - start) / dur);
      var eased = 1 - Math.pow(1 - t, 4);
      el.textContent = String(Math.round(target * eased));
      if (t < 1) window.requestAnimationFrame(step);
      else el.textContent = String(target);
    }
    window.requestAnimationFrame(step);
  }
  function countInside(root) {
    if (root.hasAttribute && root.hasAttribute("data-count")) animateCount(root);
    $$("[data-count]", root).forEach(animateCount);
  }

  /* ---------- 入场显影 ---------- */
  var reveals = $$("[data-reveal]");
  function revealAll() {
    reveals.forEach(function (el) { el.classList.add("in"); countInside(el); });
  }
  if (!("IntersectionObserver" in window) || prefersReduce()) {
    revealAll();
  } else {
    var revealIO = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (!entry.isIntersecting) return;
        entry.target.classList.add("in");
        countInside(entry.target);
        revealIO.unobserve(entry.target);
      });
    }, { rootMargin: "0px 0px -7% 0px", threshold: 0.08 });
    reveals.forEach(function (el) { revealIO.observe(el); });
    // 兜底：2.5 秒后仍未显影的（极旧浏览器或异常）直接显示，避免内容被隐藏
    window.setTimeout(function () {
      reveals.forEach(function (el) {
        if (!el.classList.contains("in") && el.getBoundingClientRect().top < window.innerHeight) {
          el.classList.add("in"); countInside(el);
        }
      });
    }, 2500);
  }

  /* ---------- 导航高亮 ---------- */
  var navLinks = $$(".nav-links a");
  var tracked = navLinks.map(function (a) { return $(a.getAttribute("href")); }).filter(Boolean);
  function setActive(id) {
    navLinks.forEach(function (a) {
      var on = a.getAttribute("href") === "#" + id;
      a.classList.toggle("active", on);
      if (on) a.setAttribute("aria-current", "true"); else a.removeAttribute("aria-current");
    });
  }
  if ("IntersectionObserver" in window && tracked.length) {
    var navIO = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) setActive(entry.target.id);
      });
    }, { rootMargin: "-42% 0px -52% 0px", threshold: 0 });
    tracked.forEach(function (s) { navIO.observe(s); });
  }

  /* ---------- 仓库筛选 ---------- */
  $$("[data-filter-group]").forEach(function (group) {
    var target = $(group.getAttribute("data-filter-group"));
    if (!target) return;
    var rows = $$("[data-filter-item]", target);
    var buttons = $$(".chip-btn", group);
    buttons.forEach(function (btn) {
      btn.addEventListener("click", function () {
        var f = btn.getAttribute("data-filter");
        buttons.forEach(function (b) {
          var on = b === btn;
          b.classList.toggle("active", on);
          b.setAttribute("aria-pressed", on ? "true" : "false");
        });
        rows.forEach(function (row) {
          var show = f === "all" || row.getAttribute("data-status") === f;
          row.hidden = !show;
          row.classList.toggle("is-hidden", !show);
        });
      });
    });
  });

  /* ---------- Hero 轻微视差（仅精确指针设备） ---------- */
  var visual = $("#heroVisual");
  var bench = visual && $(".bench", visual);
  var finePointer = window.matchMedia("(hover: hover) and (pointer: fine)").matches;
  if (visual && bench && finePointer && !prefersReduce()) {
    var raf = null, nx = 0, ny = 0;
    function applyTilt() {
      raf = null;
      bench.style.setProperty("--ry", (nx * 6).toFixed(2) + "deg");
      bench.style.setProperty("--rx", (-ny * 4).toFixed(2) + "deg");
    }
    visual.addEventListener("pointermove", function (e) {
      var r = visual.getBoundingClientRect();
      nx = Math.max(-0.5, Math.min(0.5, (e.clientX - r.left) / r.width - 0.5));
      ny = Math.max(-0.5, Math.min(0.5, (e.clientY - r.top) / r.height - 0.5));
      if (!raf) raf = window.requestAnimationFrame(applyTilt);
    });
    visual.addEventListener("pointerleave", function () {
      nx = 0; ny = 0;
      if (!raf) raf = window.requestAnimationFrame(applyTilt);
    });
  }
})();
