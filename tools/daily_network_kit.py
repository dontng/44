#!/usr/bin/env python3
"""Unified 408-style HTML builder, A4 PDF exporter, and auditor for daily-network 2026 (85 questions)."""

from __future__ import annotations

import argparse
import html as html_lib
import json
import os
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DN_DIR = ROOT / "daily-network" / "2026"
DATA_PATH = DN_DIR / "questions.json"
HTML_PATH = DN_DIR / "daily-network-2026.html"
PDF_PATH = DN_DIR / "daily-network-2026.pdf"
CROPS_DIR = DN_DIR / "crops"

TEMPLATE_CSS = """\
@font-face {
  font-family: "Noto Serif Exam";
  src: url("../../past_papers/fonts/NotoSerifSC-SemiBold.woff2") format("woff2");
  font-weight: 500;
  font-display: swap;
}

@page {
  size: A4;
  margin: 18mm 20mm 21mm 20mm;
  @bottom-center {
    content: "408 计算机网络每日一题全集（2026）　第 " counter(page) " 页（共 " counter(pages) " 页）";
    font-family: "Times New Roman", "Liberation Serif", "Noto Serif Exam", "Songti SC", "SimSun", "Noto Serif CJK SC", serif;
    font-size: 9.5pt;
    font-weight: 500;
    color: #000;
  }
}
@page cover {
  size: A4;
  margin: 16mm 20mm 18mm 20mm;
  @bottom-center {
    content: none;
  }
}

* {
  box-sizing: border-box;
}

html, body {
  margin: 0;
  padding: 0;
  background: #eef0f3;
  color: #000;
  font-family: "Times New Roman", "Liberation Serif", "Noto Serif Exam", "Songti SC", "SimSun", "Noto Serif CJK SC", serif;
  font-size: 10.5pt;
  font-weight: 500;
  line-height: 1.65;
}

.toolbar {
  position: sticky;
  top: 0;
  z-index: 100;
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 8px 14px;
  padding: 8px 18px;
  background: #1f2937;
  color: #f9fafb;
  font-family: "Heiti SC", "Noto Sans CJK SC", sans-serif;
  font-size: 13px;
}

.toolbar-left {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}

.toolbar-controls {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.toolbar select {
  padding: 4px 8px;
  border: 1px solid #6b7280;
  border-radius: 4px;
  background: #374151;
  color: #f9fafb;
  font-size: 12.5px;
  cursor: pointer;
}

.toolbar label.toggle-wrap {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 12.5px;
  cursor: pointer;
  user-select: none;
}

.toolbar .count-badge {
  font-size: 12px;
  color: #d1d5db;
  padding: 2px 6px;
  background: #111827;
  border-radius: 4px;
}

.toolbar button {
  padding: 5px 14px;
  border: 1px solid #9ca3af;
  border-radius: 4px;
  background: #fff;
  color: #111827;
  font-size: 13px;
  cursor: pointer;
}

.toolbar button:hover {
  background: #f3f4f6;
}

.exam-wrapper {
  width: 210mm;
  margin: 16px auto 32px;
  background: #fff;
  box-shadow: 0 2px 14px rgba(0, 0, 0, 0.12);
}

/* ===== Cover Page (Unified 408 Replica) ===== */
.cover-page {
  page: cover;
  break-after: page;
  min-height: 263mm;
  padding: 16mm 20mm 18mm 20mm;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
}

.cover-secret {
  font-family: "Heiti SC", "SimHei", "STHeiti", "Noto Sans CJK SC", sans-serif;
  font-size: 10.5pt;
  font-weight: 700;
  letter-spacing: 0.05em;
  margin: 0 0 12mm 0;
}

.cover-header {
  text-align: center;
  margin-bottom: 10mm;
}

.cover-year {
  font-size: 15pt;
  font-weight: 700;
  letter-spacing: 0.06em;
  margin: 0 0 6mm 0;
}

.cover-subject {
  font-family: "Heiti SC", "SimHei", "STHeiti", "Noto Sans CJK SC", sans-serif;
  font-size: 22pt;
  font-weight: 700;
  letter-spacing: 0.06em;
  margin: 0 0 5mm 0;
}

.cover-code {
  font-size: 12pt;
  margin: 0;
}

.cover-notice-title {
  text-align: center;
  font-family: "Heiti SC", "SimHei", "STHeiti", "Noto Sans CJK SC", sans-serif;
  font-size: 12.5pt;
  font-weight: 700;
  letter-spacing: 0.08em;
  margin: 6mm 0 5mm 0;
}

.cover-notice {
  margin: 0;
  padding-left: 1.8em;
  font-size: 10.2pt;
  line-height: 1.8;
  text-align: justify;
}

.cover-notice li {
  margin-bottom: 3pt;
}

.cover-stats-wrap {
  margin-top: 8mm;
}

.cover-stats-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 10pt;
  margin-top: 4pt;
}

.cover-footer-note {
  margin-top: auto;
  padding-top: 8mm;
  font-size: 9.5pt;
  text-align: center;
  color: #222;
}

/* ===== Exam Body ===== */
.exam-body {
  padding: 18mm 20mm 20mm 20mm;
}

.section-title {
  font-family: "Heiti SC", "SimHei", "STHeiti", "Noto Sans CJK SC", sans-serif;
  font-size: 11pt;
  font-weight: 700;
  line-height: 1.6;
  margin: 14pt 0 8pt 0;
  text-indent: 0;
  break-after: avoid;
}

.section-title:first-child {
  margin-top: 0;
}

.question {
  margin: 0 0 9pt 0;
}

.question.mcq {
  break-inside: avoid;
}

.question.hidden-by-filter {
  display: none !important;
}

.q-meta {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 4pt 8pt;
  margin: 0 0 2pt 0;
  font-family: "Heiti SC", "Noto Sans CJK SC", sans-serif;
  font-size: 8.2pt;
  line-height: 1.35;
  color: #4b5563;
}

body.hide-meta .q-meta-tag,
body.hide-meta .q-meta-links {
  display: none;
}

.q-meta-date {
  font-family: "Times New Roman", "Noto Serif Exam", serif;
  font-weight: 700;
  color: #111827;
}

.q-meta-tag {
  padding: 0.5pt 4.5pt;
  border: 0.6pt solid #9ca3af;
  border-radius: 2pt;
  background: #f9fafb;
  color: #1f2937;
}

.q-meta-tag.tag-hard {
  border-color: #111827;
  background: #f3f4f6;
  font-weight: 700;
}

.q-meta-tag.tag-hot {
  border-color: #374151;
}

.q-meta-links {
  margin-left: auto;
  display: inline-flex;
  gap: 8pt;
}

.q-meta-links a {
  color: #374151;
  text-decoration: none;
  border-bottom: 0.5pt dotted #6b7280;
}

.q-meta-links a:hover {
  color: #000;
  border-bottom-style: solid;
}

.q-stem {
  margin: 0 0 2.5pt 0;
  text-align: justify;
}

.q-num {
  font-weight: 500;
  margin-right: 0.25em;
}

.q-score {
  margin-right: 0.2em;
}

.q-items {
  margin: 2pt 0 3pt 1.8em;
  padding: 0;
  list-style: none;
}

.q-items.cols-2 {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  column-gap: 12pt;
}

.q-items.cols-4 {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  column-gap: 8pt;
}

.options {
  margin: 2pt 0 0 1.6em;
  display: grid;
  row-gap: 1.5pt;
  column-gap: 12pt;
}

.options.cols-4 {
  grid-template-columns: repeat(4, minmax(0, 1fr));
}

.options.cols-2 {
  grid-template-columns: repeat(2, minmax(0, 1fr));
}

.options.cols-1 {
  grid-template-columns: 1fr;
}

.option {
  display: flex;
  align-items: baseline;
  gap: 0.25em;
  min-width: 0;
}

.opt-label {
  flex: 0 0 auto;
}

.opt-text {
  flex: 1 1 auto;
  min-width: 0;
}

.opt-text svg {
  display: inline-block;
  vertical-align: middle;
  max-width: 100%;
  height: auto;
}

.subquestions {
  margin: 4pt 0 0 0;
  padding: 0;
  list-style: none;
}

.subquestions li {
  margin: 2.5pt 0;
  text-indent: 2em;
  text-align: justify;
}

.q-para {
  margin: 3pt 0;
  text-indent: 2em;
  text-align: justify;
}

.q-note {
  margin: 4.5pt 0 4pt 1.8em;
  padding: 4pt 8pt;
  border: 0.7pt solid #444;
  background: #fafafa;
  font-size: 9.4pt;
  line-height: 1.55;
  text-align: justify;
  break-inside: avoid;
}

/* Code blocks */
.code-box {
  margin: 5pt auto;
  padding: 6pt 10pt;
  border: 0.9pt solid #000;
  background: #fff;
  font-family: "Times New Roman", "Noto Sans Mono CJK SC", "Courier New", monospace;
  font-size: 9.8pt;
  line-height: 1.48;
  white-space: pre-wrap;
  word-break: break-word;
  break-inside: avoid;
}

/* Tables */
table.exam-table {
  border-collapse: collapse;
  margin: 6pt auto;
  font-size: 9.5pt;
  line-height: 1.45;
  max-width: 100%;
  break-inside: avoid;
}

table.exam-table th,
table.exam-table td {
  border: 0.8pt solid #000;
  padding: 3pt 6pt;
  text-align: center;
  vertical-align: middle;
}

table.exam-table th {
  font-weight: 700;
}

table.exam-table td.left,
table.exam-table th.left {
  text-align: left;
}

.table-caption {
  text-align: center;
  font-size: 9.8pt;
  margin: 5pt 0 2pt 0;
  break-after: avoid;
}

/* Figures & SVGs */
.figure {
  margin: 6pt auto;
  text-align: center;
  break-inside: avoid;
}

.figure svg {
  display: block;
  margin: 0 auto;
  max-width: 100%;
  height: auto;
}

.exam-body svg text {
  font-weight: 700;
}

.exam-body svg text[fill="#111"],
.exam-body svg text[fill="#171717"] {
  fill: #000;
}

.fig-caption {
  text-align: center;
  font-size: 9.8pt;
  margin: 3pt 0 0 0;
}

/* Math & inline helpers */
.math, var {
  font-family: "Times New Roman", "STIX Two Math", serif;
  font-style: italic;
}

code {
  font-family: inherit;
  font-size: inherit;
}

.blank {
  display: inline-block;
  min-width: 2.6em;
  border-bottom: 0.75pt solid #000;
  vertical-align: baseline;
}

.paren {
  display: inline-block;
  min-width: 2.4em;
  text-align: center;
}

sub, sup {
  font-size: 74%;
  line-height: 0;
}

@media print {
  html, body {
    background: #fff;
  }
  .toolbar {
    display: none !important;
  }
  .exam-wrapper {
    width: auto;
    margin: 0;
    box-shadow: none;
  }
  .cover-page {
    min-height: 263mm;
    padding: 0;
  }
  .exam-body {
    padding: 0;
  }
  .q-meta-links {
    display: none !important;
  }
  .q-meta-tag {
    border-color: #666;
    background: #fff;
    color: #000;
  }
}
"""


def build_cover_html(items: list[dict]) -> str:
    total = len(items)
    mcq_n = sum(1 for x in items if x["type"] == "mcq")
    wr_n = sum(1 for x in items if x["type"] == "written")
    svg_n = sum(len(re.findall(r"<svg\b", x["body_html"], re.I)) for x in items)

    diff_c = Counter(x["difficulty_vs_408"] for x in items)
    pred_c = Counter(x["predictive_value"] for x in items)
    chap_c = Counter(x["chapter"] for x in items)

    chap_order = ["网络层", "数据链路层", "跨层综合", "传输层", "应用层", "物理层", "概述"]
    chap_rows = "\n".join(
        f"          <tr><td class=\"left\">{c}</td><td>{chap_c[c]}</td><td>{chap_c[c]/total*100:.1f}%</td></tr>"
        for c in chap_order
    )

    diff_order = [
        ("低于真题", "基础巩固 / 概念快检"),
        ("对标真题", "408 主体难度"),
        ("略高于真题", "双约束 / 多步综合"),
        ("显著高于真题/工程拓展", "协议细节拓展"),
    ]
    diff_rows = "\n".join(
        f"          <tr><td class=\"left\">{d}</td><td>{diff_c[d]}</td><td>{diff_c[d]/total*100:.1f}%</td></tr>"
        for d, _ in diff_order
    )

    return f"""\
  <section class="cover-page" aria-label="题集封面">
    <div>
      <p class="cover-secret">408 考研 · 计算机网络专项练习</p>
      <header class="cover-header">
        <p class="cover-year">2027 年全国硕士研究生招生考试（408）备考资料</p>
        <h1 class="cover-subject">计算机网络每日一题全集</h1>
        <p class="cover-code">（湖科大教书匠 · 2026-09-07 至 2026-11-30 · 共 {total} 题）</p>
      </header>
      <p class="cover-notice-title">使用与排版说明</p>
      <ol class="cover-notice">
        <li>本合集完整收录湖科大教书匠 2026 年度发布的全部 {total} 期计算机网络每日一题，按 408 试卷版式分为「一、单项选择题（{mcq_n} 题）」与「二、综合应用题（{wr_n} 题）」，各部分内部按发布日期排序，免去逐张翻看截图的切换成本。</li>
        <li>全部题干、选项、表格与 {svg_n} 幅题图均按本仓 408 历年真题 HTML 规范重构为语义化文本与内联矢量 SVG，不含答案与解析，可直接用于限时刷题或导出 A4 PDF 打印。</li>
        <li>相对 2009–2026 年 408 历年真题评估：<strong>{diff_c['低于真题'] + diff_c['对标真题']} / {total} 题（{(diff_c['低于真题'] + diff_c['对标真题'])/total*100:.1f}%）</strong>处于低于或精准对标真题难度，仅 <strong>{diff_c['略高于真题'] + diff_c['显著高于真题/工程拓展']} 题（{(diff_c['略高于真题'] + diff_c['显著高于真题/工程拓展'])/total*100:.1f}%）</strong>略高于真题或含工程拓展；其中高频母题 {pred_c['高频母题']} 题、易错防坑 {pred_c['易错细节防坑']} 题、新大纲热点 {pred_c['精准预判/新大纲热点']} 题、工程/偏题拓展仅 {pred_c['偏题/工程拓展']} 题。</li>
        <li>完整难度对比、历年真题锚点与刷题优先级见同目录 <code>ANALYSIS.md</code>；逐题解析见同目录对应日期页面。</li>
      </ol>
      <div class="cover-stats-wrap">
        <div class="cover-stats-grid">
          <table class="exam-table" style="width:100%;margin:0;" aria-label="章节分布">
            <thead>
              <tr><th class="left">章节模块</th><th>题数</th><th>占比</th></tr>
            </thead>
            <tbody>
{chap_rows}
            </tbody>
          </table>
          <table class="exam-table" style="width:100%;margin:0;" aria-label="相对408真题难度分布">
            <thead>
              <tr><th class="left">相对 408 真题难度</th><th>题数</th><th>占比</th></tr>
            </thead>
            <tbody>
{diff_rows}
            </tbody>
          </table>
        </div>
      </div>
    </div>
    <p class="cover-footer-note">排版模板与字形子集沿用本仓 <code>past_papers/html/</code> 统一规范（Noto Serif CJK SC SemiBold + Times New Roman）</p>
  </section>"""


def render_question_article(q: dict, seq_num: int) -> str:
    q_type = q["type"]
    cls = "question mcq" if q_type == "mcq" else "question written"
    diff = q["difficulty_vs_408"]
    pred = q["predictive_value"]
    chap = q["chapter"]
    date = q["date"]
    topic = html_lib.escape(q["topic"])
    sug = html_lib.escape(q.get("suggested_time", ""))

    # Coarse alignment bucket for toolbar filter
    if diff in ("略高于真题", "显著高于真题/工程拓展") or pred == "偏题/工程拓展":
        bucket = "hard"
    elif pred == "精准预判/新大纲热点":
        bucket = "hot"
    else:
        bucket = "core"

    diff_cls = "q-meta-tag tag-hard" if diff in ("略高于真题", "显著高于真题/工程拓展") else "q-meta-tag"
    pred_cls = "q-meta-tag tag-hot" if pred == "精准预判/新大纲热点" else "q-meta-tag"

    chap_to_part = {
        "概述": "part01-overview-phy.md",
        "物理层": "part01-overview-phy.md",
        "数据链路层": "part02-datalink.md",
        "网络层": "part03-network.md",
        "传输层": "part04-transport-app.md",
        "应用层": "part04-transport-app.md",
        "跨层综合": "part05-cross-layer.md",
    }
    part_file = chap_to_part.get(chap, "README.md")
    links = [f'<a href="{part_file}">分册解析</a>']
    if q.get("video_url"):
        links.append(f'<a href="{html_lib.escape(q["video_url"])}" target="_blank" rel="noopener">原视频</a>')
    links_html = "".join(links)

    time_tag = f'<span class="q-meta-tag">约{sug}</span>' if sug else ""
    body = q["body_html"].replace("__NUM__", str(seq_num))

    return f"""\
      <article class="{cls}" id="q-{q['id']}" data-type="{q_type}" data-chapter="{html_lib.escape(chap)}" data-bucket="{bucket}">
        <div class="q-meta">
          <span class="q-meta-date">[{date}]</span>
          <span class="q-meta-tag">{html_lib.escape(chap)} · {topic}</span>
          <span class="{diff_cls}">{html_lib.escape(diff)}</span>
          <span class="{pred_cls}">{html_lib.escape(pred)}</span>
          {time_tag}
          <span class="q-meta-links">{links_html}</span>
        </div>
        {body}
      </article>"""


FILTER_JS = """\
  <script>
    (function () {
      const fType = document.getElementById('filter-type');
      const fChap = document.getElementById('filter-chapter');
      const fBucket = document.getElementById('filter-bucket');
      const toggleMeta = document.getElementById('toggle-meta');
      const counter = document.getElementById('visible-count');
      const articles = Array.from(document.querySelectorAll('article.question'));
      const secMcq = document.getElementById('sec-mcq');
      const secWr = document.getElementById('sec-written');

      function applyFilters() {
        const t = fType.value;
        const c = fChap.value;
        const b = fBucket.value;
        let vis = 0, visMcq = 0, visWr = 0;
        for (const el of articles) {
          const ok =
            (t === 'all' || el.dataset.type === t) &&
            (c === 'all' || el.dataset.chapter === c) &&
            (b === 'all' || el.dataset.bucket === b);
          el.classList.toggle('hidden-by-filter', !ok);
          if (ok) {
            vis++;
            if (el.dataset.type === 'mcq') visMcq++;
            else visWr++;
          }
        }
        secMcq.style.display = visMcq > 0 ? '' : 'none';
        secWr.style.display = visWr > 0 ? '' : 'none';
        counter.textContent = '显示 ' + vis + ' / ' + articles.length + ' 题';
      }

      fType.addEventListener('change', applyFilters);
      fChap.addEventListener('change', applyFilters);
      fBucket.addEventListener('change', applyFilters);
      toggleMeta.addEventListener('change', function () {
        document.body.classList.toggle('hide-meta', !toggleMeta.checked);
      });
      applyFilters();
    })();
  </script>"""


def build_html() -> Path:
    items = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    mcqs = [x for x in items if x["type"] == "mcq"]
    writtens = [x for x in items if x["type"] == "written"]

    mcq_html = "\n\n".join(render_question_article(q, i) for i, q in enumerate(mcqs, start=1))
    wr_html = "\n\n".join(
        render_question_article(q, i) for i, q in enumerate(writtens, start=len(mcqs) + 1)
    )

    cover = build_cover_html(items)
    full_html = f"""\
<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <title>2027 408 计算机网络每日一题全集（85 题）</title>
  <style>
{TEMPLATE_CSS}
  </style>
</head>
<body>
  <nav class="toolbar" aria-label="题集筛选与打印">
    <div class="toolbar-left">
      <strong>2027 408 计网每日一题（全 {len(items)} 题）</strong>
      <span class="count-badge" id="visible-count">显示 {len(items)} / {len(items)} 题</span>
    </div>
    <div class="toolbar-controls">
      <select id="filter-type" aria-label="按题型筛选">
        <option value="all">全部题型 ({len(items)})</option>
        <option value="mcq">单项选择题 ({len(mcqs)})</option>
        <option value="written">综合应用题 ({len(writtens)})</option>
      </select>
      <select id="filter-chapter" aria-label="按章节筛选">
        <option value="all">全部章节</option>
        <option value="概述">概述</option>
        <option value="物理层">物理层</option>
        <option value="数据链路层">数据链路层</option>
        <option value="网络层">网络层</option>
        <option value="传输层">传输层</option>
        <option value="应用层">应用层</option>
        <option value="跨层综合">跨层综合</option>
      </select>
      <select id="filter-bucket" aria-label="按408定位筛选">
        <option value="all">全部定位</option>
        <option value="core">真题对标 / 高频防坑</option>
        <option value="hot">新大纲热点 / 预判</option>
        <option value="hard">略高于真题 / 工程拓展</option>
      </select>
      <label class="toggle-wrap">
        <input type="checkbox" id="toggle-meta" checked>
        <span>显示标签</span>
      </label>
      <button type="button" onclick="window.print()">打印 / 导出 A4 PDF</button>
    </div>
  </nav>
  <div class="exam-wrapper">
{cover}
    <main class="exam-body" aria-label="计算机网络每日一题正文">
      <h2 class="section-title" id="sec-mcq">一、单项选择题（第 1～{len(mcqs)} 题，按 2026 年发布日期排序）</h2>
{mcq_html}

      <h2 class="section-title" id="sec-written">二、综合应用题（第 {len(mcqs)+1}～{len(items)} 题，按 2026 年发布日期排序）</h2>
{wr_html}
    </main>
  </div>
{FILTER_JS}
</body>
</html>
"""
    HTML_PATH.write_text(full_html, encoding="utf-8")
    return HTML_PATH


def export_pdf() -> Path:
    from playwright.sync_api import sync_playwright

    if not HTML_PATH.exists():
        raise FileNotFoundError(f"Missing HTML: {HTML_PATH}")

    chromium_path = (
        os.environ.get("PAST_PAPERS_CHROMIUM")
        or shutil.which("google-chrome")
        or shutil.which("chromium")
    )
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=chromium_path)
        page = browser.new_page()
        page.goto(HTML_PATH.resolve().as_uri(), wait_until="load")
        page.evaluate("document.fonts.ready")
        page.pdf(
            path=str(PDF_PATH),
            prefer_css_page_size=True,
            print_background=True,
        )
        browser.close()
    return PDF_PATH


def crop_images() -> list[Path]:
    from playwright.sync_api import sync_playwright

    if not HTML_PATH.exists():
        raise FileNotFoundError(f"Missing HTML: {HTML_PATH}")
    if not DATA_PATH.exists():
        raise FileNotFoundError(f"Missing data: {DATA_PATH}")

    items = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    CROPS_DIR.mkdir(parents=True, exist_ok=True)

    chromium_path = (
        os.environ.get("PAST_PAPERS_CHROMIUM")
        or shutil.which("google-chrome")
        or shutil.which("chromium")
    )
    crop_css = """
    .toolbar, .q-meta, .cover-page, .section-title {
      display: none !important;
    }
    html, body {
      background: #ffffff !important;
      margin: 0 !important;
      padding: 0 !important;
    }
    .exam-wrapper {
      width: 675px !important;
      margin: 0 !important;
      box-shadow: none !important;
      background: #ffffff !important;
    }
    .exam-body {
      padding: 0 !important;
    }
    article.question {
      margin: 0 !important;
      padding: 12px 16px !important;
      background: #ffffff !important;
    }
    """

    outputs: list[Path] = []
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=chromium_path)
        page = browser.new_page(
            viewport={"width": 760, "height": 900},
            device_scale_factor=2,
        )
        page.goto(HTML_PATH.resolve().as_uri(), wait_until="load")
        page.evaluate("document.fonts.ready")
        page.add_style_tag(content=crop_css)
        page.evaluate("document.fonts.ready")

        for q in items:
            qid = q["id"]
            loc = page.locator(f"article.question#q-{qid}")
            loc.scroll_into_view_if_needed()
            out_path = CROPS_DIR / f"{qid}.png"
            loc.screenshot(path=str(out_path))
            outputs.append(out_path)

        browser.close()
    return outputs


def audit() -> tuple[bool, list[str]]:
    issues: list[str] = []
    if not HTML_PATH.exists():
        return False, [f"Missing {HTML_PATH}"]
    h = HTML_PATH.read_text(encoding="utf-8")

    if 'class="cover-page"' not in h or 'class="exam-body"' not in h:
        issues.append("HTML missing cover-page or exam-body")
    if re.search(r"<img\b|<image\b|data:image/", h, re.I):
        issues.append("HTML contains raster <img>/<image>/data:image")
    if any(0xE000 <= ord(c) <= 0xF8FF for c in h):
        issues.append("HTML contains PUA chars")
    if "\ufffd" in h:
        issues.append("HTML contains U+FFFD")
    if "__NUM__" in h:
        issues.append("HTML still contains unreplaced __NUM__")
    ans_h = re.findall(r"(?:参考答案|答案速查|标准答案|正确答案)", h)
    if ans_h:
        issues.append(f"HTML has answer leak keywords: {ans_h}")

    svgs = re.findall(r"<svg\b.*?</svg>", h, re.S)
    for idx, s in enumerate(svgs):
        try:
            ET.fromstring(s)
        except Exception as e:
            issues.append(f"SVG #{idx} XML error: {e}")

    articles = re.findall(r'<article class="question\b', h)
    if len(articles) != 85:
        issues.append(f"Expected 85 question articles, got {len(articles)}")

    pages = 0
    if PDF_PATH.exists():
        if shutil.which("pdfinfo"):
            info = subprocess.check_output(["pdfinfo", str(PDF_PATH)], text=True)
            m_pages = re.search(r"Pages:\s+(\d+)", info)
            m_size = re.search(r"Page size:\s+([0-9.]+)\s*x\s*([0-9.]+)", info)
            pages = int(m_pages.group(1)) if m_pages else 0
            if m_size:
                w, ht = float(m_size.group(1)), float(m_size.group(2))
                if not (593 <= w <= 597 and 840 <= ht <= 844):
                    issues.append(f"PDF page size is not A4: {w}x{ht} pt")
        if shutil.which("pdftotext"):
            txt = subprocess.check_output(["pdftotext", str(PDF_PATH), "-"], text=True)
            if any(0xE000 <= ord(c) <= 0xF8FF for c in txt):
                issues.append("PDF contains PUA chars")
            if "\ufffd" in txt:
                issues.append("PDF contains U+FFFD")
    else:
        issues.append(f"Missing PDF: {PDF_PATH}")

    crop_ok = 0
    crop_total = 85
    if DATA_PATH.exists():
        items = json.loads(DATA_PATH.read_text(encoding="utf-8"))
        crop_total = len(items)
        for q in items:
            cp = CROPS_DIR / f"{q['id']}.png"
            if not cp.exists():
                issues.append(f"Missing crop: {cp}")
            elif cp.stat().st_size <= 2048:
                issues.append(f"Crop too small (<=2KB): {cp} ({cp.stat().st_size} bytes)")
            else:
                crop_ok += 1
    else:
        issues.append(f"Missing data: {DATA_PATH}")

    status = "PASS" if not issues else "FAIL"
    print(f"[{status}] daily-network-2026: Q={len(articles)}/85 | svgs={len(svgs)} | pdf_pages={pages} | crops={crop_ok}/{crop_total}")
    for iss in issues:
        print(f"  - {iss}")
    return len(issues) == 0, issues


def main() -> int:
    parser = argparse.ArgumentParser(description="Daily-network 2026 unified HTML/PDF kit")
    parser.add_argument("cmd", choices=["build", "export", "crop", "audit", "all"])
    args = parser.parse_args()

    if args.cmd in ("build", "all"):
        out = build_html()
        print(f"Built {out} ({out.stat().st_size:,} bytes)")
    if args.cmd in ("export", "all"):
        out = export_pdf()
        print(f"Exported {out} ({out.stat().st_size:,} bytes)")
    if args.cmd in ("crop", "all"):
        outs = crop_images()
        print(f"Cropped {len(outs)} images to {CROPS_DIR}")
    if args.cmd in ("audit", "all"):
        ok, _ = audit()
        return 0 if ok else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
