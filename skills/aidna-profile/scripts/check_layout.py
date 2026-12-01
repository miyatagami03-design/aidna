#!/usr/bin/env python3
"""チラシHTMLの崩れと不具合を機械的に確かめる。

使い方: python3 check_layout.py flyer.html [--png out.png] [--pdf out.pdf]
（Playwright と Chrome/Chromium が必要。無ければ何もせず終了する）

確かめること
- 小さすぎる文字（4mm＝約11pt未満）
- 紙の外へのはみ出し、箱からのはみ出し（文字が切れている）
- 文字同士の重なり
- @font-face で指定した書体が読み込めたか（失敗すると Noto のままになる）
- 大きな空き（横一列に何もない帯が紙の高さの12%以上）
- タイトル（いちばん大きい文字）が小さすぎないか、まわりに余白があるか
問題がなければ「OK」と出る。問題があれば一覧を出して終了コード1。
"""
import json
import shutil
import sys
from pathlib import Path

JS = r"""
() => {
  const MM = 96 / 25.4;
  const page = document.body.getBoundingClientRect();
  const W = Math.max(document.documentElement.scrollWidth, page.width);
  const H = Math.max(document.documentElement.scrollHeight, page.height);
  const out = {small: [], overflow: [], overlap: [], fonts: [], gaps: [], size: [W / MM, H / MM]};
  const texts = [];
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  while (walker.nextNode()) {
    const n = walker.currentNode;
    const t = n.textContent.trim();
    if (!t) continue;
    const el = n.parentElement;
    const cs = getComputedStyle(el);
    if (cs.visibility === 'hidden' || cs.display === 'none' || +cs.opacity === 0) continue;
    const r = document.createRange(); r.selectNodeContents(n);
    const rects = [...r.getClientRects()].filter(b => b.width > 0 && b.height > 0);
    if (!rects.length) continue;
    const inSvg = !!el.closest('svg');
    // SVG内の文字は拡大縮小されるので、実際に描かれた高さから大きさを見積もる
    const fs = inSvg ? Math.min(...rects.map(b => b.height)) / MM * 0.85 : parseFloat(cs.fontSize) / MM;
    if (fs < 4.0) out.small.push({text: t.slice(0, 24), mm: +fs.toFixed(2)});
    for (const b of rects) {
      if (b.right > W + 1 || b.bottom > H + 1 || b.left < -1 || b.top < -1)
        out.overflow.push({text: t.slice(0, 24), why: '紙の外'});
      texts.push({t: t.slice(0, 16), b, el});
    }
  }
  for (const el of document.querySelectorAll('body *')) {
    const cs = getComputedStyle(el);
    if (cs.overflow === 'visible') continue;
    if (el.scrollHeight > el.clientHeight + 2 || el.scrollWidth > el.clientWidth + 2) {
      if (el.innerText && el.innerText.trim())
        out.overflow.push({text: el.innerText.trim().slice(0, 24), why: '箱から切れている'});
    }
  }
  for (let i = 0; i < texts.length; i++) for (let j = i + 1; j < texts.length; j++) {
    const a = texts[i], c = texts[j];
    if (a.el === c.el || a.el.contains(c.el) || c.el.contains(a.el)) continue;
    const ix = Math.min(a.b.right, c.b.right) - Math.max(a.b.left, c.b.left);
    const iy = Math.min(a.b.bottom, c.b.bottom) - Math.max(a.b.top, c.b.top);
    const small = Math.min(a.b.width * a.b.height, c.b.width * c.b.height);
    if (ix > 2 && iy > 2 && ix * iy > small * 0.25) out.overlap.push([a.t, c.t]);
  }
  for (const f of document.fonts) out.fonts.push({family: f.family.replace(/"/g, ''), weight: f.weight, status: f.status});
  // 使っているのに @font-face で読み込んでいない書体（黙って Noto に置き換わる）
  const declared = new Set(out.fonts.filter(f => f.status === 'loaded').map(f => f.family));
  const sys = /^(noto (sans|serif) cjk jp|ipa.*|arial|helvetica|georgia|times new roman|courier new|sans-serif|serif|monospace|system-ui|-apple-system)$/i;
  out.undeclared = [];
  for (const x of texts) {
    const first = getComputedStyle(x.el).fontFamily.split(',')[0].replace(/["']/g, '').trim();
    if (!declared.has(first) && !sys.test(first) && !out.undeclared.includes(first)) out.undeclared.push(first);
  }
  // 横帯の空き：テキスト・画像・塗り面のどれもない高さ
  const filled = new Array(Math.ceil(H)).fill(false);
  const mark = b => { for (let y = Math.max(0, Math.floor(b.top)); y < Math.min(H, Math.ceil(b.bottom)); y++) filled[y] = true; };
  texts.forEach(x => mark(x.b));
  for (const el of document.querySelectorAll('img,svg,video,canvas')) mark(el.getBoundingClientRect());
  for (const el of document.querySelectorAll('body *')) {
    const cs = getComputedStyle(el), b = el.getBoundingClientRect();
    const painted = (cs.backgroundColor && !/rgba\(0, 0, 0, 0\)|transparent/.test(cs.backgroundColor)) || cs.backgroundImage !== 'none';
    if (painted && b.width < W * 0.95) mark(b);  // 紙全体の背景は数えない
  }
  let run = 0, start = 0;
  for (let y = 0; y <= H; y++) {
    if (y < H && !filled[y]) { if (!run) start = y; run++; }
    else { if (run > H * 0.12) out.gaps.push({from_mm: +(start / MM).toFixed(0), to_mm: +((start + run) / MM).toFixed(0)}); run = 0; }
  }
  // タイトル（いちばん大きい文字）の大きさと、まわりとのすき間
  let title = null;
  for (const x of texts) {
    const f = parseFloat(getComputedStyle(x.el).fontSize);
    if (!title || f > title.f) title = {f, x};
  }
  out.title = null;
  if (title) {
    const tb = title.x.b, near = [];
    // タイトルと同じ見出しの塊（h1〜h3 や同じ段落）の中の文字は除く
    let block = title.x.el;
    while (block.parentElement && block.parentElement !== document.body &&
           parseFloat(getComputedStyle(block.parentElement).fontSize) === title.f) block = block.parentElement;
    const others = texts.filter(y => !block.contains(y.el) && !y.el.contains(block)).map(y => ({n: y.t, b: y.b}));
    for (const im of document.querySelectorAll('img')) others.push({n: '写真', b: im.getBoundingClientRect()});
    const gapMM = 5 * MM;
    for (const o of others) {
      const dx = Math.max(o.b.left - tb.right, tb.left - o.b.right, 0);
      const dy = Math.max(o.b.top - tb.bottom, tb.top - o.b.bottom, 0);
      if (Math.max(dx, dy) < gapMM && !(dx > 0 && dy > 0 && Math.hypot(dx, dy) >= gapMM)) near.push(o.n);
    }
    out.title = {text: title.x.t, mm: +(title.f / MM).toFixed(1), near: [...new Set(near)].slice(0, 5)};
  }
  out.overflow = [...new Map(out.overflow.map(o => [o.text + o.why, o])).values()];
  out.overlap = out.overlap.slice(0, 20);
  return out;
}
"""


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    html = Path(sys.argv[1]).resolve()
    png = pdf = None
    if '--png' in sys.argv:
        png = sys.argv[sys.argv.index('--png') + 1]
    if '--pdf' in sys.argv:
        pdf = sys.argv[sys.argv.index('--pdf') + 1]
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print('Playwright がないので確認できません。PNGを目で見て確かめてください。')
        return
    exe = next((p for p in ['/usr/bin/google-chrome', '/usr/bin/chromium', '/usr/bin/chromium-browser'] if shutil.which(p) or Path(p).exists()), None)
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=exe, args=['--no-sandbox']) if exe else p.chromium.launch(args=['--no-sandbox'])
        pg = b.new_page(viewport={'width': 794, 'height': 1123}, device_scale_factor=2)
        pg.goto(html.as_uri())
        pg.evaluate('document.fonts.ready')
        pg.wait_for_timeout(600)
        r = pg.evaluate(JS)
        if png:
            pg.screenshot(path=png, full_page=True)
        if pdf:
            pg.pdf(path=pdf, format='A4', print_background=True)
        b.close()
    problems = []
    for s in r['small']:
        problems.append(f"小さすぎる文字（{s['mm']}mm）：{s['text']}")
    for o in r['overflow']:
        problems.append(f"はみ出し（{o['why']}）：{o['text']}")
    for a, c in r['overlap']:
        problems.append(f"文字の重なり：「{a}」と「{c}」")
    for f in r['fonts']:
        if f['status'] != 'loaded':
            problems.append(f"書体が読み込めていない：{f['family']} {f['weight']}（{f['status']}）→ パスを確認")
    for fam in r.get('undeclared', []):
        problems.append(f"読み込んでいない書体を使っている：{fam}（@font-face で fonts/ のファイルを指定する）")
    t = r.get('title')
    if t:
        if t['mm'] < 22:
            problems.append(f"タイトルが小さい（{t['mm']}mm）：「{t['text']}」→ 文字の高さ22mm以上、紙の幅の6割以上にする")
        if t['near']:
            problems.append(f"タイトルのすぐ近く（5mm以内）に別の要素がある：{'、'.join(t['near'])} → タイトルのまわりに余白をとる")
    for g in r['gaps']:
        problems.append(f"大きな空き：上から{g['from_mm']}〜{g['to_mm']}mm に何もない")
    if problems:
        print('要修正：')
        for x in problems:
            print('- ' + x)
        sys.exit(1)
    print('OK（小さい文字・はみ出し・重なり・書体・大きな空き、問題なし）')


if __name__ == '__main__':
    main()
