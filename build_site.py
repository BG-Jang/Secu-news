#!/usr/bin/env python3
"""
build_site.py — Secu-news 전면 개편 허브 (에디토리얼 스타일, baeksang.dev 참고)

build_hub.py의 parse_issue를 재사용하되, 랜딩(히어로+최신호+특집+숏폼)+아카이브+덱 뷰어
3모드를 갖춘 단일 index.html을 생성한다. 기존 build_hub.py는 건드리지 않는다.

사용법: python3 build_site.py issues/ -o index.html
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from build_hub import parse_issue, decode_entities_nokanji
import build_hub as _bh

# parse_issue → strip_tags → html_mod.unescape 경로에서 한자 엔티티 보존:
# strip_tags 자체를 한자 보존형으로 교체 (unescape 후처리로는 이미 디코딩돼so 불가)
import re as _re
import html as _html

def _strip_tags_nokanji(s: str) -> str:
    s = _re.sub(r"<br\s*/?>", " ", s, flags=_re.I)
    s = _re.sub(r"<[^>]+>", "", s)
    def repl(m):
        cp = int(m.group(1))
        if 0x4E00 <= cp <= 0x9FFF:
            return m.group(0)  # 한자는 엔티티 그대로 유지
        try:
            return _html.unescape(m.group(0))
        except ValueError:
            return m.group(0)
    s = _re.sub(r"&#(\d+);", repl, s)
    s = _re.sub(r"&([a-zA-Z]+);",
                lambda m: (_html.unescape("&"+m.group(1)+";")
                           if _html.unescape("&"+m.group(1)+";") != "&"+m.group(1)+";"
                           else m.group(0)),
                s)  # named entity만 디코딩 — 한자 숫자 엔티티는 보존
    return s.strip()

_bh.strip_tags = _strip_tags_nokanji

SLUG_KINDS = {"pm", "am", "privacy", "special", "issue"}


def headline(day: dict) -> str:
    """카드에 보일 제목. 표지 <h1>에서 끝의 날짜를 떼고 쓴다.
    일간 다이제스트처럼 <h1>이 일반 문구('…다이제스트')면 표지 핵심 수치 문구(.n)를 ' · '로 잇는다.
    .n이 숫자뿐이면(예: '539억') 쓰지 않는다."""
    title = _re.sub(r"\s*\d{4}[.\-]\s?\d{1,2}[.\-]\s?\d{1,2}\.?$", "", day.get("title", "")).strip()
    if title and "다이제스트" not in title:
        return title
    words = [m["n"] for m in day.get("meta", []) if _re.search(r"[가-힣A-Za-z]{2,}", m["n"])]
    if len(words) >= 2:
        return " · ".join(words[:3])
    return title or day.get("sub", "") or "보안 뉴스 다이제스트"


def collect(issue_dir: Path, shorts_dir: Path | None):
    days = []
    for p in sorted(issue_dir.iterdir()):
        if p.suffix.lower() not in (".html", ".htm") or not p.is_file():
            continue
        parsed = parse_issue(p)
        if parsed:
            days.append(parsed)
            print(f"  + {parsed['date']}  {len(parsed['slides'])}장  ({p.name})")
    if not days:
        sys.exit("issues 폴더에서 읽을 수 있는 파일이 없습니다.")

    dedup = {}
    for day in days:
        dedup[(day["date"], day.get("slug", ""))] = day
    days = sorted(dedup.values(), key=lambda x: (x["date"], x.get("slug", "")), reverse=True)

    for day in days:
        day["head"] = headline(day)

    pool, order = {}, []
    for day in days:
        h = hashlib.sha1(day["_css"].encode()).hexdigest()[:8]
        if h not in pool:
            pool[h] = day["_css"]
            order.append(h)
        day["css"] = h
        del day["_css"]

    shorts = []
    if shorts_dir and shorts_dir.is_dir():
        for mp4 in sorted(shorts_dir.glob("*.mp4")):
            stem = mp4.stem
            jpg = mp4.with_suffix(".jpg")
            shorts.append({
                "mp4": f"shorts/{mp4.name}",
                "jpg": f"shorts/{jpg.name}" if jpg.exists() else "",
                "title": stem.replace("-", " ").replace("_", " "),
            })
    return days, pool, shorts


TEMPLATE = r"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover">
<title>Secu-news — 24시간 보안 뉴스 다이제스트 아카이브</title>
<meta name="description" content="매일 발행되는 한국어 보안 뉴스 다이제스트와 심층 특집 아카이브. __COUNT__개 호 · 최신 __LATEST__.">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Oswald:wght@500;700&family=JetBrains+Mono:wght@400;700&family=Noto+Sans+KR:wght@400;500;700;800&display=swap" rel="stylesheet">
<style>
:root{
  --paper:oklch(98% 0.012 45);--paper-3:oklch(92% 0.016 45);
  --ink:oklch(18% 0.012 45);--ink-2:oklch(32% 0.014 45);--ink-3:oklch(48% 0.012 45);
  --accent:oklch(42% 0.20 25);--rule:oklch(84% 0.010 45);
  --void:#14151a;--void-2:#1d1f26;
  color-scheme:light;
}
*{margin:0;padding:0;box-sizing:border-box}
html{scroll-behavior:smooth}
html,body{background:var(--paper);
  font-family:'Noto Sans KR','Inter',system-ui,-apple-system,sans-serif;
  -webkit-font-smoothing:antialiased;-webkit-tap-highlight-color:transparent}
body{overflow-x:hidden}
body.mode-deck{overflow:hidden;background:var(--void)}
a{color:inherit}

/* ---------- 헤더 ---------- */
header{max-width:720px;margin:0 auto;padding:26px 22px 0;
  display:flex;align-items:baseline;justify-content:space-between;gap:12px}
.brand{font-family:'Oswald','Noto Sans KR',sans-serif;font-weight:700;font-size:21px;
  letter-spacing:.02em;text-decoration:none;color:var(--ink)}
.brand b{color:var(--accent)}
nav{display:flex;gap:16px;font-family:'JetBrains Mono',monospace;font-size:11px;
  font-weight:700;letter-spacing:.14em;text-transform:uppercase}
nav a{text-decoration:none;color:var(--ink-3)}
nav a:hover{color:var(--accent)}

main{max-width:720px;margin:0 auto;padding:0 22px 60px}

/* ---------- 히어로 ---------- */
.hero{padding:44px 0 30px;border-bottom:3px solid var(--ink);position:relative}
.hero::after{content:"";position:absolute;left:0;right:0;bottom:4px;border-bottom:1px solid var(--ink)}
.hero-tag{font-family:'JetBrains Mono',monospace;font-size:11px;font-weight:700;
  letter-spacing:.2em;text-transform:uppercase;color:var(--accent)}
.hero h1{font-family:'Oswald','Noto Sans KR',sans-serif;font-weight:800;
  font-size:clamp(38px,9vw,58px);line-height:1.06;letter-spacing:-.015em;margin-top:14px}
.hero h1 em{font-style:normal;color:var(--accent)}
.hero-sub{font-size:15.5px;line-height:1.65;color:var(--ink-2);margin-top:16px;max-width:56ch}
.hero-stats{display:flex;gap:26px;margin-top:24px;flex-wrap:wrap}
.hstat .n{font-family:'Oswald',sans-serif;font-size:30px;font-weight:700;line-height:1}
.hstat .l{font-family:'JetBrains Mono',monospace;font-size:10px;letter-spacing:.12em;
  text-transform:uppercase;color:var(--ink-3);margin-top:6px}

/* ---------- 최신호 ---------- */
.latest{padding:30px 0;border-bottom:1px solid var(--rule)}
.sec-kicker{font-family:'JetBrains Mono',monospace;font-size:11px;font-weight:700;
  letter-spacing:.18em;text-transform:uppercase;color:var(--ink-3);margin-bottom:14px}
.latest-card{display:block;text-decoration:none;border:1.5px solid var(--ink);
  padding:22px 22px 20px;position:relative;background:#fff;transition:transform .15s ease}
.latest-card:hover{transform:translate(-2px,-2px);box-shadow:5px 5px 0 var(--ink)}
.latest-date{font-family:'JetBrains Mono',monospace;font-size:11.5px;font-weight:700;
  letter-spacing:.14em;color:var(--accent)}
.latest-h{font-size:21px;font-weight:800;line-height:1.35;margin-top:8px}
.latest-f{font-size:13.5px;line-height:1.6;color:var(--ink-2);margin-top:10px;
  display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden}
.latest-go{position:absolute;right:18px;bottom:16px;font-size:20px;color:var(--accent)}

/* ---------- 특집 그리드 ---------- */
.specials{padding:30px 0;border-bottom:1px solid var(--rule)}
.sp-grid{display:grid;grid-template-columns:1fr 1fr;gap:14px}
@media (max-width:560px){.sp-grid{grid-template-columns:1fr}}
.sp-card{display:block;text-decoration:none;border:1px solid var(--rule);background:#fff;
  padding:16px 16px 14px;transition:border-color .15s ease}
.sp-card:hover{border-color:var(--accent)}
.sp-kind{font-family:'JetBrains Mono',monospace;font-size:10px;font-weight:700;
  letter-spacing:.1em;color:var(--accent);text-transform:uppercase}
.sp-h{font-size:14.5px;font-weight:700;line-height:1.4;margin-top:7px;
  display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.sp-d{font-family:'JetBrains Mono',monospace;font-size:10.5px;color:var(--ink-3);margin-top:8px}
/* 카드 제목·요약: 한글 어절 단위 줄바꿈 */
.latest-h,.latest-f,.sp-h,.card-h,.card-sub{word-break:keep-all;overflow-wrap:anywhere}
.sp-more{display:inline-block;margin-top:14px;font-family:'JetBrains Mono',monospace;
  font-size:11.5px;font-weight:700;letter-spacing:.1em;color:var(--ink-3);text-decoration:none}
.sp-more:hover{color:var(--accent)}

/* ---------- 숏폼 ---------- */
.shorts{padding:30px 0;border-bottom:1px solid var(--rule)}
.shorts-row{display:flex;gap:14px;overflow-x:auto;padding-bottom:6px;
  scrollbar-width:thin}
.shorts-item{flex:0 0 172px;text-decoration:none}
.shorts-item video,.shorts-item img{width:172px;height:306px;object-fit:cover;
  background:#000;border:1px solid var(--rule);display:block}
.shorts-t{font-size:12px;font-weight:700;line-height:1.4;margin-top:8px;color:var(--ink)}

/* ---------- 아카이브 ---------- */
.archive{padding:30px 0}
.ix-search{width:100%;margin:6px 0 4px;padding:12px 14px;border:1.5px solid var(--rule);
  background:#fff;font-size:15px;font-family:inherit;color:var(--ink);border-radius:0}
.ix-search:focus{outline:none;border-color:var(--ink)}
.ix-search::placeholder{color:var(--ink-3)}
.ix-month{font-family:'JetBrains Mono',monospace;font-size:11px;font-weight:700;
  letter-spacing:.16em;color:var(--ink-3);margin:26px 0 4px;
  padding-bottom:6px;border-bottom:1px solid var(--rule)}
.card{display:flex;gap:16px;align-items:flex-start;width:100%;text-align:left;
  background:none;border:none;border-bottom:1px solid var(--rule);
  padding:14px 2px;cursor:pointer;font:inherit;color:inherit}
.card:active{background:var(--paper-3)}
.card-d{flex:0 0 62px}
.card-dd{font-family:'Oswald','Noto Sans KR',sans-serif;font-size:28px;font-weight:700;
  line-height:1;letter-spacing:-.02em}
.card-dow{font-family:'JetBrains Mono',monospace;font-size:10.5px;letter-spacing:.12em;
  color:var(--ink-3);margin-top:5px}
.card-body{flex:1;min-width:0}
.card-h{font-size:14px;font-weight:700;line-height:1.45;color:var(--ink)}
.card-sub{font-size:12.5px;line-height:1.5;color:var(--ink-2);margin-top:5px;
  display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.card-meta{display:flex;flex-wrap:wrap;gap:6px;margin-top:9px}
.chip{font-family:'JetBrains Mono',monospace;font-size:10px;font-weight:700;
  letter-spacing:.06em;padding:3px 7px;border:1px solid var(--rule);color:var(--ink-3)}
.card-go{flex:0 0 auto;align-self:center;color:var(--ink-3);font-size:18px}
.ix-empty{padding:40px 0;text-align:center;color:var(--ink-3);font-size:14px}
#morebtn{display:block;width:100%;margin-top:18px;padding:12px;background:none;
  border:1.5px solid var(--ink);font:inherit;font-size:13.5px;font-weight:700;
  color:var(--ink);cursor:pointer}
#morebtn:hover{background:var(--ink);color:var(--paper)}

/* ---------- 푸터 ---------- */
footer{max-width:720px;margin:0 auto;padding:22px;border-top:3px solid var(--ink);
  font-family:'JetBrains Mono',monospace;font-size:10.5px;letter-spacing:.1em;
  color:var(--ink-3);line-height:1.9}
footer b{color:var(--accent)}

/* ---------- 덱 뷰어 ---------- */
#deck{display:none;position:fixed;inset:0;overflow:hidden;background:var(--void);z-index:50}
body.mode-deck #deck{display:block}
.slide{position:absolute;inset:0;margin:0 auto;width:100%;max-width:600px;height:100%;
  opacity:0;pointer-events:none;transition:opacity .32s ease}
.slide.is-active{opacity:1;pointer-events:auto}
.notes{display:none}
.trend-card{margin-top:16px;padding-left:14px;border-left:3px solid var(--accent)}
.trend-kicker{font-size:14.5px;font-weight:700;line-height:1.4;color:var(--ink)}
.trend-body{font-size:12.8px;line-height:1.55;color:var(--ink-2);margin-top:5px}
.pbar{position:fixed;top:0;left:0;height:3px;width:0;background:var(--accent);
  z-index:62;transition:width .3s ease}
.navzone{position:fixed;top:0;bottom:52px;width:22%;z-index:58;cursor:pointer}
.navzone.l{left:0}.navzone.r{right:0}
.botbar{position:fixed;left:0;right:0;bottom:0;height:52px;z-index:61;
  display:flex;align-items:center;justify-content:space-between;padding:0 10px;
  background:linear-gradient(to top,rgba(20,21,26,.92),rgba(20,21,26,0))}
.back{display:flex;align-items:center;gap:6px;background:rgba(255,255,255,.92);
  border:none;padding:8px 14px 8px 11px;font:inherit;font-size:13px;font-weight:700;
  color:var(--ink);cursor:pointer;border-radius:999px;box-shadow:0 1px 6px rgba(0,0,0,.28)}
.daylabel{font-family:'JetBrains Mono',monospace;font-size:11px;font-weight:700;
  letter-spacing:.12em;color:rgba(255,255,255,.6);padding-right:4px}
.counter{position:absolute;left:0;right:0;text-align:center;pointer-events:none;
  font-family:'JetBrains Mono',monospace;font-size:12px;letter-spacing:.14em;
  color:rgba(255,255,255,.72);transition:opacity .4s ease}
</style>
</head>
<body>

<header>
  <a class="brand" href="#/">SEC<b>U</b>-NEWS</a>
  <nav>
    <a href="#latest">최신호</a>
    <a href="#specials">특집</a>
    <a href="#shorts">숏폼</a>
    <a href="#archive">아카이브</a>
  </nav>
</header>

<main>
  <section class="hero">
    <div class="hero-tag">24-HOUR SECURITY DIGEST · KOREA</div>
    <h1>매일 아침,<br>보안 뉴스가 <em>한 권</em>으로.</h1>
    <p class="hero-sub">관공서부터 금융망까지 — 하루에 일어난 해킹·유출·취약점 이슈를 세로형 덱으로 정리해 발행합니다. 전 호를 무료로 보관하며, 심층 특집과 숏폼 영상도 같은 곳에서 제공합니다.</p>
    <div class="hero-stats">
      <div class="hstat"><div class="n">__COUNT__</div><div class="l">보관된 호</div></div>
      <div class="hstat"><div class="n">__SPECIALS__</div><div class="l">심층 특집</div></div>
      <div class="hstat"><div class="n">__SHORTS__</div><div class="l">숏폼 영상</div></div>
    </div>
  </section>

  <section class="latest" id="latest">
    <div class="sec-kicker">최신호</div>
    <div id="latestbox"></div>
  </section>

  <section class="specials" id="specials">
    <div class="sec-kicker">심층 특집</div>
    <div class="sp-grid" id="spgrid"></div>
    <a class="sp-more" href="#archive">전체 아카이브 보기 →</a>
  </section>

  <section class="shorts" id="shorts">
    <div class="sec-kicker">숏폼 — 세로 영상</div>
    <div class="shorts-row" id="shortsrow"></div>
  </section>

  <section class="archive" id="archive">
    <div class="sec-kicker">아카이브 — 전체 __COUNT__호</div>
    <input id="q" class="ix-search" type="search" placeholder="날짜, CVE, 키워드로 찾기" autocomplete="off">
    <div id="list"></div>
  </section>
</main>

<footer>
  SEC<b>U</b>-NEWS · AI 자동 큐레이션 아카이브<br>
  이 페이지 주소 하나만 공유하면 되며, 새 호가 올라오면 같은 주소가 갱신됩니다.
</footer>

<div id="deck">
  <div class="pbar" id="pbar"></div>
  <div class="navzone l" data-dir="-1"></div>
  <div class="navzone r" data-dir="1"></div>
  <div class="botbar">
    <button class="back" id="back">← 목록</button>
    <div class="counter" id="counter"></div>
    <div class="daylabel" id="daylabel"></div>
  </div>
  <style id="daycss"></style>
  <style id="rspcss">/*__RSPCSS__*/</style>
</div>

<script>
(function(){
'use strict';
var DAYS = /*__DAYS__*/[];
var CSSPOOL = /*__CSSPOOL__*/{};
var SHORTS = /*__SHORTS__*/[];
var MONTH_KO = ['1월','2월','3월','4월','5월','6월','7월','8월','9월','10월','11월','12월'];
var SLUG_KO = {pm:'저녁판', am:'아침판', privacy:'개인정보 결산', special:'특집', issue:'이슈 특집'};
function dayKey(d){ return d.slug ? d.date+'-'+d.slug : d.date }
function esc(s){var d=document.createElement('div');d.textContent=s==null?'':s;return d.innerHTML}
function fmt(d){var p=d.split('-');return p[0]+'. '+p[1]+'. '+p[2]}

var body = document.body;
var listEl = document.getElementById('list');
var qEl = document.getElementById('q');
var deckEl = document.getElementById('deck');
var dayCss = document.getElementById('daycss');
var pbar = document.getElementById('pbar');
var counter = document.getElementById('counter');
var dayLabel = document.getElementById('daylabel');

/* ---------- 최신호 ---------- */
(function(){
  var d = DAYS[0]; if(!d) return;
  var box = document.getElementById('latestbox');
  box.innerHTML =
    '<a class="latest-card" href="#/'+esc(dayKey(d))+'/1">'+
      '<div class="latest-date">'+fmt(d.date)+' '+esc(d.dow)+'요일'+(d.slug?' · '+esc(SLUG_KO[d.slug]||d.slug):'')+'</div>'+
      '<div class="latest-h">'+esc(d.head)+'</div>'+
      '<div class="latest-f">'+esc(d.foot)+'</div>'+
      '<div class="latest-go">›</div>'+
    '</a>';
})();

/* ---------- 특집 그리드 (special/issue/privacy 상위 6건) ---------- */
(function(){
  var grid = document.getElementById('spgrid');
  var sp = DAYS.filter(function(d){ return d.slug==='special'||d.slug==='issue'||d.slug==='privacy' }).slice(0,6);
  if(!sp.length){ document.getElementById('specials').style.display='none'; return; }
  grid.innerHTML = sp.map(function(d){
    return '<a class="sp-card" href="#/'+esc(dayKey(d))+'/1">'+
      '<div class="sp-kind">'+esc(SLUG_KO[d.slug]||d.slug)+'</div>'+
      '<div class="sp-h">'+esc(d.head)+'</div>'+
      '<div class="sp-d">'+fmt(d.date)+' · '+d.slides.length+'장</div>'+
    '</a>';
  }).join('');
})();

/* ---------- 숏폼 ---------- */
(function(){
  var row = document.getElementById('shortsrow');
  if(!SHORTS.length){ document.getElementById('shorts').style.display='none'; return; }
  row.innerHTML = SHORTS.map(function(s){
    var media = s.jpg
      ? '<img src="'+esc(s.jpg)+'" alt="" loading="lazy">'
      : '<video src="'+esc(s.mp4)+'" muted playsinline preload="metadata"></video>';
    return '<a class="shorts-item" href="'+esc(s.mp4)+'" target="_blank" rel="noopener">'+media+
      '<div class="shorts-t">'+esc(s.title)+'</div></a>';
  }).join('');
})();

/* ---------- 아카이브 목록 (점진 렌더) ---------- */
var PAGE = 30, shown = 0, filter = '';
function renderList(reset){
  if(reset){ shown = 0; listEl.innerHTML=''; }
  var f = (filter||'').trim().toLowerCase();
  var items = DAYS.filter(function(d){
    if(!f) return true;
    var hay = (d.date+' '+d.dow+' '+(d.slug||'')+' '+d.head+' '+d.sub+' '+d.foot+' '+d.slides.join(' ')).toLowerCase();
    return hay.indexOf(f) !== -1;
  });
  var slice = items.slice(shown, shown+PAGE);
  var out = [], lastMonth = '';
  slice.forEach(function(d){
    var p = d.date.split('-');
    var mk = p[0]+'-'+p[1];
    if(mk !== lastMonth){
      lastMonth = mk;
      out.push('<div class="ix-month">'+p[0]+' '+MONTH_KO[parseInt(p[1],10)-1]+'</div>');
    }
    var chips = (d.meta||[]).map(function(m){
      return '<span class="chip">'+esc(m.n)+' '+esc(m.l)+'</span>';
    }).join('');
    if(d.slug) chips = '<span class="chip" style="border-color:var(--accent);color:var(--accent)">'+esc(SLUG_KO[d.slug]||d.slug)+'</span>'+chips;
    out.push(
      '<button class="card" data-key="'+esc(dayKey(d))+'">'+
        '<div class="card-d"><div class="card-dd">'+p[1]+'.'+p[2]+'</div>'+
          '<div class="card-dow">'+esc(d.dow)+'요일</div></div>'+
        '<div class="card-body">'+
          '<div class="card-h">'+esc(d.head)+'</div>'+
          '<div class="card-sub">'+esc(d.foot)+'</div>'+
          (chips ? '<div class="card-meta">'+chips+'</div>' : '')+
        '</div>'+
        '<div class="card-go">›</div>'+
      '</button>');
  });
  listEl.insertAdjacentHTML('beforeend', out.join(''));
  shown += slice.length;
  var old = document.getElementById('morebtn'); if(old) old.remove();
  if(shown < items.length){
    listEl.insertAdjacentHTML('beforeend','<button id="morebtn">+ 더 보기 ('+(items.length-shown)+'호 남음)</button>');
    document.getElementById('morebtn').addEventListener('click', function(){ renderList(false) });
  }
  if(!items.length && shown===0) listEl.innerHTML = '<div class="ix-empty">일치하는 호가 없습니다.</div>';
}
listEl.addEventListener('click', function(e){
  var c = e.target.closest ? e.target.closest('.card') : null;
  if(c) location.hash = '#/'+c.dataset.key+'/1';
});
qEl.addEventListener('input', function(){ filter = qEl.value; renderList(true) });
renderList(true);

/* ---------- 덱 ---------- */
var cur=null, idx=0, slideEls=[], hinted=false;

function openDay(key, n){
  var d = null;
  for(var i=0;i<DAYS.length;i++){ if(dayKey(DAYS[i])===key){ d=DAYS[i]; break } }
  if(!d) return showIndex();
  if(cur !== key){
    cur = key;
    dayCss.textContent = CSSPOOL[d.css] || '';
    slideEls.forEach(function(el){ el.remove() });
    slideEls = [];
    var frag = document.createElement('div');
    frag.innerHTML = d.slides.join('');
    Array.prototype.slice.call(frag.children).forEach(function(el){
      deckEl.appendChild(el);
      slideEls.push(el);
    });
    dayLabel.textContent = d.date.replace(/-/g,'.') + (d.slug ? ' · '+(SLUG_KO[d.slug]||d.slug) : '');
  }
  body.className = 'mode-deck';
  show(n-1);
  if(!hinted){
    hinted = true;
    counter.textContent = '← 스와이프 →';
    setTimeout(function(){ show(idx) }, 2600);
  }
}
function show(i){
  if(!slideEls.length) return;
  i = Math.max(0, Math.min(slideEls.length-1, i));
  idx = i;
  slideEls.forEach(function(el,k){ el.classList.toggle('is-active', k===i) });
  pbar.style.width = ((i+1)/slideEls.length*100)+'%';
  counter.textContent = (i+1)+' / '+slideEls.length;
}
function go(delta){
  var next = idx + delta;
  if(next < 0 || next >= slideEls.length) return;
  setHash('#/'+cur+'/'+(next+1));
  show(next);
}
function showIndex(){
  cur = null;
  slideEls.forEach(function(el){ el.remove() });
  slideEls = [];
  dayCss.textContent = '';
  body.className = '';
  window.scrollTo(0,0);
}
var suppress = false;
function setHash(h){
  if(location.hash === h) return;
  suppress = true;
  try{ history.replaceState(null,'',h) }catch(e){ location.hash = h }
  setTimeout(function(){ suppress = false }, 0);
}
document.getElementById('back').addEventListener('click', function(){
  suppress = true;
  try{ history.replaceState(null,'','#/') }catch(e){}
  setTimeout(function(){ suppress=false }, 0);
  showIndex();
});
Array.prototype.slice.call(document.querySelectorAll('.navzone')).forEach(function(z){
  z.addEventListener('click', function(){ go(parseInt(z.dataset.dir,10)) });
});
document.addEventListener('keydown', function(e){
  if(body.className !== 'mode-deck') return;
  if(e.key === 'ArrowRight' || e.key === ' ') go(1);
  else if(e.key === 'ArrowLeft') go(-1);
  else if(e.key === 'Escape'){ location.hash = '#/' }
});
var sx=0, sy=0, tracking=false;
deckEl.addEventListener('touchstart', function(e){
  if(e.touches.length!==1) return;
  sx = e.touches[0].clientX; sy = e.touches[0].clientY; tracking = true;
}, {passive:true});
deckEl.addEventListener('touchend', function(e){
  if(!tracking) return; tracking = false;
  var t = e.changedTouches[0], dx = t.clientX-sx, dy = t.clientY-sy;
  if(Math.abs(dx) > 50 && Math.abs(dx) > Math.abs(dy)) go(dx < 0 ? 1 : -1);
}, {passive:true});
var mx = null;
deckEl.addEventListener('mousedown', function(e){ mx = e.clientX });
deckEl.addEventListener('mouseup', function(e){
  if(mx === null) return;
  var dx = e.clientX - mx; mx = null;
  if(Math.abs(dx) > 50) go(dx < 0 ? 1 : -1);
});

function fromHash(){
  var m = /^#\/([^/]+)\/(\d+)/.exec(location.hash);
  if(m && !suppress) openDay(decodeURIComponent(m[1]), parseInt(m[2],10));
  else if(!location.hash || location.hash === '#/' || location.hash === '#') showIndex();
}
window.addEventListener('hashchange', fromHash);
if(location.hash && location.hash !== '#/' ) fromHash();
})();
</script>
</body>
</html>
"""


def build(issue_dir: Path, shorts_dir: Path | None) -> str:
    days, pool, shorts = collect(issue_dir, shorts_dir)
    data = json.dumps(days, ensure_ascii=False, separators=(",", ":"))
    css_pool = json.dumps(pool, ensure_ascii=False, separators=(",", ":"))
    shorts_json = json.dumps(shorts, ensure_ascii=False, separators=(",", ":"))
    page = TEMPLATE
    page = page.replace("/*__DAYS__*/[]", data)
    page = page.replace("/*__CSSPOOL__*/{}", css_pool)
    page = page.replace("/*__SHORTS__*/[]", shorts_json)
    # 덱 반응형 오버라이드 — 호별 CSS(#daycss) 뒤에 들어가 지난 호까지 덮는다
    page = page.replace("/*__RSPCSS__*/", (Path(__file__).parent / "deck-responsive.css").read_text(encoding="utf-8"))
    n_specials = sum(1 for d in days if d.get("slug") in ("special", "issue", "privacy"))
    page = page.replace("__COUNT__", str(len(days)))
    page = page.replace("__SPECIALS__", str(n_specials))
    page = page.replace("__SHORTS__", str(len(shorts)))
    page = page.replace("__LATEST__", days[0]["date"].replace("-", "."))
    return page


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("issues", type=Path)
    ap.add_argument("--shorts", type=Path, default=None)
    ap.add_argument("-o", "--output", type=Path, required=True)
    args = ap.parse_args()
    shorts_dir = args.shorts if args.shorts else args.issues.parent / "shorts"
    page = build(args.issues, shorts_dir)
    args.output.write_text(page, encoding="utf-8")
    print(f"wrote {args.output} ({len(page):,} bytes)")