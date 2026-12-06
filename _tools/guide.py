#!/usr/bin/env python3
"""ゲームのページの文章と、サイトの形を作る。

usage: python3 _tools/guide.py [repo_dir]
  サイト全体を作り直す（_tools/pages.py の site_build）: ゲームのページを「メニュー → ゲーム → 遊び方・コツ →
  制作ノート → 同じカテゴリのゲーム → フッター」の形にし、カテゴリのページ、トップのメニュー、言語のタグを入れる。
  何度実行しても同じ結果になる。文章のないゲームは何もしない。
  文章は _tools/guides_ja.py（日本語版 <slug>/）と _tools/guides_en.py（英語版 en/<slug>/）。
  カテゴリ・公開日・英語版との対応は _tools/site.json、制作ノートは _tools/notes_ja.json。
  英語版を build_en.py で作り直したあとも、これをもう一度実行する。

この下の apply() は「キットの形」（タイトル画面の中に遊び方が入った、ゲーム1本で完結する形）を作る。
工房のキットと公開スクリプト（x-posts/_stock/tapitta/publish.py）がこの形を使うので、変えない。
公開されるページは、その上に pages.py が新しい形をかぶせたもの。

AdSense の審査（「有用性の低いコンテンツ」「パブリッシャーのコンテンツを含まない画面」）対策。
"""
import os, re, sys, html, importlib.util

HERE = os.path.dirname(os.path.abspath(__file__))

LABEL = {
    'ja': dict(hint='▼ 遊び方とコツ', play='遊び方', tips='うまくいくコツ', about='このゲームについて',
               nav=[('/', 'ほかのゲームを見る'), ('/about/', 'このサイトについて')], aria='遊び方と解説'),
    'en': dict(hint='▼ How to play & tips', play='How to play', tips='Tips', about='About this game',
               nav=[('/en/', 'More games'), ('/en/about/', 'About tapitta')], aria='How to play and notes'),
}

CSS = '''<!--tpGuideCss:v1--><style>
#title.tpG{justify-content:flex-start;overflow-y:auto;overflow-x:hidden;touch-action:pan-y;overscroll-behavior:contain;-webkit-overflow-scrolling:touch}
#title.tpG>.tpHero{flex:0 0 auto;width:100%;min-height:100%;display:flex;flex-direction:column;align-items:center;justify-content:center;position:relative;padding-bottom:40px;box-sizing:border-box}
#title .tpHint{position:absolute;left:50%;bottom:0;transform:translateX(-50%);font:700 12px/1.4 "Zen Maru Gothic","Hiragino Sans","Yu Gothic","Meiryo",sans-serif;color:inherit;opacity:.8;text-decoration:none;white-space:nowrap;padding:8px 12px}
#title .tpGuide{flex:0 0 auto;width:min(100%,420px);box-sizing:border-box;margin:12px auto 28px;padding:18px 18px 14px;background:#fffdf8;color:#2a2622;border-radius:14px;box-shadow:0 2px 14px rgba(0,0,0,.2);text-align:left;font:500 14px/1.85 "Zen Maru Gothic","Hiragino Sans","Yu Gothic","Meiryo",sans-serif;letter-spacing:0;-webkit-user-select:text;user-select:text;text-shadow:none}
#title .tpGuide h2{font:900 15px/1.5 "Zen Maru Gothic","Hiragino Sans","Yu Gothic","Meiryo",sans-serif;color:#2a2622;margin:18px 0 6px;padding:0 0 4px;border:0;border-bottom:2px solid #e8dfd2;text-align:left;letter-spacing:0;text-transform:none}
#title .tpGuide h2:first-child{margin-top:0}
#title .tpGuide p,#title .tpGuide li{font-size:14px;line-height:1.85;color:#2a2622;margin:0 0 8px;opacity:1;font-weight:500}
#title .tpGuide ol,#title .tpGuide ul{margin:0 0 8px;padding:0 0 0 1.4em}
#title .tpGuide .tpNav{display:flex;flex-wrap:wrap;gap:6px 16px;margin:14px 0 2px;font-size:13px}
#title .tpGuide a{color:#b3261e;font-weight:700;text-decoration:underline}
</style><!--/tpGuideCss-->'''

RESET = ('<script>(function(){var t=document.getElementById("title");if(!t)return;'
         'new MutationObserver(function(){if(!t.hidden)t.scrollTop=0;}).observe(t,{attributes:true,attributeFilter:["hidden"]});})();</script>')


def esc(s):
    return html.escape(s, quote=False)


def guide_html(lang, g, more=None):
    L = LABEL[lang]
    out = [f'<!--tpGuide--><section class="tpGuide" id="tpGuide" aria-label="{L["aria"]}">']
    out.append(f'<h2>{L["play"]}</h2><ol>' + ''.join(f'<li>{esc(x)}</li>' for x in g['play']) + '</ol>')
    out.append(f'<h2>{L["tips"]}</h2><ul>' + ''.join(f'<li>{esc(x)}</li>' for x in g['tips']) + '</ul>')
    out.append(f'<h2>{L["about"]}</h2>' + ''.join(f'<p>{esc(x)}</p>' for x in g['about']))
    if more and isinstance(more, tuple):  # 読みもの（見出し, [段落]）。いくつかあるときはそのリスト
        more = [more]
    for head, paras in more or []:
        out.append(f'<h2>{esc(head)}</h2>' + ''.join(f'<p>{esc(x)}</p>' for x in paras))
    out.append('<p class="tpNav">' + ''.join(f'<a href="{h}">{esc(t)}</a>' for h, t in L['nav']) + '</p>')
    out.append('</section>' + RESET + '<!--/tpGuide-->')
    return ''.join(out)


def strip(s):
    """前に入れたものを全部外す（元のページに戻す）。pages.py がかぶせた「サイトの形」も外す。"""
    s = re.sub(r'<!--tpDocCss:v\d+-->.*?<!--/tpDocCss-->\n?', '', s, flags=re.S)
    s = re.sub(r'<!--tpDocTop-->.*?<!--/tpDocTop-->\n?', '', s, flags=re.S)
    s = re.sub(r'\n?<!--tpDocBody-->.*?<!--/tpDocBody-->', '', s, flags=re.S)
    s = re.sub(r'(<html\b[^>]*?) class="tpDoc"', r'\1', s, count=1)
    s = re.sub(r'<!--tpGuideCss:v\d+-->.*?<!--/tpGuideCss-->\n?', '', s, flags=re.S)
    s = re.sub(r'<!--tpGuide-->.*?<!--/tpGuide-->', '', s, flags=re.S)
    s = re.sub(r'<!--tpHint-->.*?<!--/tpHero-->', '', s, flags=re.S)
    s = s.replace('<!--tpHero--><div class="tpHero">', '')
    s = s.replace('<div id="title" class="panel tpG">', '<div id="title" class="panel">')
    return s


def title_span(s):
    """<div id="title" class="panel"> の中身の範囲 (start, end) を返す。"""
    m = re.search(r'<div id="title" class="panel">', s)
    if not m:
        return None
    i, depth = m.end(), 1
    for t in re.finditer(r'<(/?)div\b[^>]*>', s[i:]):
        depth += -1 if t.group(1) else 1
        if depth == 0:
            return m.start(), i, i + t.start()
    raise ValueError('title panel not closed')


def apply(s, lang, g, more=None):
    s = strip(s)
    if not g:
        return s
    sp = title_span(s)
    if not sp:
        raise ValueError('no #title panel')
    open_at, a, b = sp
    inner = s[a:b]
    hint = f'<!--tpHint--><a class="tpHint" href="#tpGuide">{LABEL[lang]["hint"]}</a></div><!--/tpHero-->'
    new = ('<div id="title" class="panel tpG"><!--tpHero--><div class="tpHero">' + inner.rstrip() + '\n    '
           + hint + '\n    ' + guide_html(lang, g, more) + '\n  ')
    s = s[:open_at] + new + s[b:]
    s = s.replace('</head>', CSS + '\n</head>', 1)
    return s


def load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, name + '.py'))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


def load_lang(lang):
    """(G, R)。R は以前あった「読みもの」。やめたので、いつも空（build_en.py が呼ぶので残してある）。"""
    return load('guides_' + lang).G, {}


def _pages():
    if HERE not in sys.path:
        sys.path.insert(0, HERE)
    return load('pages')


def site_build(repo):
    return _pages().site_build(repo)


def kit_shape(s, lang, g):
    return _pages().kit_shape(s, lang, g)


def after_publish(repo, kit, langs, add):
    return _pages().after_publish(repo, kit, langs, add)


def main(repo):
    for rel in site_build(repo):
        print('updated', rel)


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(HERE))
