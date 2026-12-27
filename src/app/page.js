"use client";

import { useEffect, useState } from "react";

// 后端地址从 .env.local / .env.production 读取；留空时走相对路径（Nginx 反代）
const API_BASE = process.env.NEXT_PUBLIC_API_BASE ?? "";
function track(event, props = {}) {
  fetch(`${API_BASE}/api/track`, {
    method: "POST",
    credentials: "include",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ event, props }),
    keepalive: true,
  }).catch(() => {});
}
// ── 联调前先用本地占位数据，字段名与后端接口保持一致 ─────────────────
// GET  http://localhost:8000/api/profile
//   → { heroTitle, heroSubtitle }
const DEFAULT_PROFILE = {
  heroTitle: "关于我",
  heroSubtitle: "项目，创意，灵感，心得，我的作品",
};

// POST http://localhost:8000/api/analyze   body: { text }
//   → { text, score, label, pinyin }
const MOCK_RESULT = {
  score: 0.5,
  label: "偏平静",
  pinyin: "（模块 6 再说）",
};
// ───────────────────────────────────────────────────────────────────

export default function Home() {
  const [text, setText] = useState("今天的风很轻，适合把脑海里的想法慢慢写下来。");
  const [result, setResult] = useState(null);
  const [historyList, setHistoryList] = useState([]);

  
  // 以后联调时：profile 改成用 useState 存 GET /api/profile 的返回
  const profile = DEFAULT_PROFILE;

 useEffect(() => {
    let cancelled = false;

    async function load() {
      try {
        const resp = await fetch(`${API_BASE}/api/history`, {
          credentials: "include",
        });
        if (!resp.ok) return;
         const data = await resp.json();
        if (!cancelled) {
          setHistoryList(data);
          track("page_view", { historyCount: data.length });
        }
      } catch (err) {
        console.error("加载历史失败:", err);
      }
    }

    load();
    return () => {
      cancelled = true;
    };
  }, []);

  async function handleAnalyze() {
    const value = text.trim();
    if (!value) return;

    const textLen = value.length;
    track("analyze_submit", { textLen });

    try {
      const resp = await fetch(`${API_BASE}/api/analyze`, {
        method: "POST",
        credentials: "include",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text: value }),
      });

      if (!resp.ok) {
        track("analyze_fail", { status: resp.status, textLen });
        console.error("请求失败", resp.status, await resp.text());
        return;
      }

      const data = await resp.json();
      setResult(data);
      track("analyze_success", { textLen });
    } catch (err) {
      track("analyze_fail", { reason: "network", textLen });
      console.error("请求出错:", err);
    }
  }
  

  return (
    <div className="flex flex-1 flex-col bg-zinc-50 text-zinc-900 dark:bg-zinc-950 dark:text-zinc-100">
      <main className="mx-auto flex w-full max-w-3xl flex-col gap-5 px-6 py-10">
        {/* 顶部 hero：以后数据来自 GET /api/profile */}
        <header className="rounded-2xl border border-zinc-200 bg-white px-6 py-5 dark:border-zinc-800 dark:bg-zinc-900">
          <p className="text-xs font-semibold uppercase tracking-[0.2em] text-zinc-500">
            zero to tech
          </p>
          <h1 className="mt-2 text-2xl font-bold sm:text-3xl">{profile.heroTitle}</h1>
          <p className="mt-1 text-zinc-500">{profile.heroSubtitle}</p>
        </header>

        {/* 输入区 */}
        <section className="rounded-2xl border border-zinc-200 bg-white p-6 dark:border-zinc-800 dark:bg-zinc-900">
          <p className="text-xs font-semibold uppercase tracking-[0.2em] text-zinc-500">输入区</p>
          <h2 className="mt-1 text-lg font-semibold">贴一段中文</h2>

          <label htmlFor="text-input" className="mt-4 block text-sm text-zinc-500">
            文本内容
          </label>
          <textarea
            id="text-input"
            rows={5}
            value={text}
            onChange={(e) => setText(e.target.value)}
            placeholder="例如：生活没有标准答案，但每一天都值得认真感受。"
            className="mt-2 w-full resize-y rounded-xl border border-zinc-200 bg-zinc-50 px-3 py-2 text-base leading-relaxed outline-none focus:border-zinc-400 dark:border-zinc-700 dark:bg-zinc-950 dark:focus:border-zinc-500"
          />

          <button
            type="button"
            onClick={handleAnalyze}
            disabled={!text.trim()}
            className="mt-4 rounded-full bg-zinc-900 px-5 py-2.5 text-sm font-medium text-white transition-colors hover:bg-zinc-700 disabled:cursor-not-allowed disabled:opacity-40 dark:bg-zinc-100 dark:text-zinc-900 dark:hover:bg-zinc-300"
          >
            开始分析
          </button>
        </section>

        {/* 结果区：以后数据来自 POST /api/analyze */}
        <section className="rounded-2xl border border-zinc-200 bg-white p-6 dark:border-zinc-800 dark:bg-zinc-900">
          <p className="text-xs font-semibold uppercase tracking-[0.2em] text-zinc-500">结果区</p>
          <h2 className="mt-1 text-lg font-semibold">分析结果</h2>

          {result ? (
            <div className="mt-4 flex flex-col gap-4">
              <div>
                <p className="text-sm text-zinc-500">原文</p>
                <p className="mt-1 leading-relaxed">{result.text}</p>
              </div>
              <div>
                <p className="text-sm text-zinc-500">拼音</p>
                <p className="mt-1 tracking-wide">{result.pinyin}</p>
              </div>
              {/* ★ 新增：字符画 */}
              <div>
                <p className="text-sm text-zinc-500">字符画</p>
                <pre className="mt-1 overflow-x-auto font-mono text-[10px] leading-tight">{result.art}</pre>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div className="rounded-xl bg-zinc-50 p-4 dark:bg-zinc-800/60">
                  <p className="text-sm text-zinc-500">情感分数</p>
                  <p className="mt-1 font-mono text-2xl font-semibold">{result.score}</p>
                </div>
                <div className="rounded-xl bg-zinc-50 p-4 dark:bg-zinc-800/60">
                  <p className="text-sm text-zinc-500">情感判断</p>
                  <p className="mt-1 text-2xl font-semibold">{result.label}</p>
                </div>
              </div>
            </div>
          ) : (
            <p className="mt-4 text-sm text-zinc-500">点击「开始分析」，这里会显示结果。</p>
          )}
        </section>
      </main>
    </div>
  );
}
