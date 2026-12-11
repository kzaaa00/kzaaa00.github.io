#!/usr/bin/env python3
"""サイトの形を作る: ゲームのページを「ふつうのページ」にし、カテゴリのページとメニューを作る。

usage: python3 _tools/guide.py [repo_dir]      （これが site_build を呼ぶ。ふだんはこちら）
       python3 _tools/pages.py --preview <slug> <out.html> [repo_dir]   （確認用の1ファイル版）

ゲームのページ（<slug>/index.html・en/<slug>/index.html）:
  上から サイトのメニュー → ゲーム（タイトル画面）→ 遊び方・コツ → 制作ノート（あれば）→ 同じカテゴリのゲーム → フッター。
  「はじめる」を押すと、メニューや文章は消えて、今までと同じ全画面のゲームになる（結果画面と広告も今までどおり）。
  しくみ: <html class="tpDoc"> のあいだだけ、足した CSS がページを縦スクロールの文書にする。
  タイトル画面（#title）が hidden になったら tpDoc を外す。外れると足した要素は全部消え、#app は元のページと
  同じ置かれ方に戻る（#tpStage などは display:contents）。#app の大きさは文書のときも遊ぶときも同じ
  （100dvh × 最大480px）で、文書のときは #tpStage が上の --tp-h ぶんだけを見せている。
  ゲームの中身（#app の中と script）は1文字も変えない。

データ:
  _tools/guides_ja.py・guides_en.py … 遊び方・コツ・このゲームについて（今までどおり）
  _tools/site.json                   … カテゴリ（cats）と、ゲームごとのカテゴリ・公開日・英語版（games / en_only）
  _tools/notes_ja.json               … 制作ノート（ゲームごと。無いゲームは「このゲームについて」を出す）
  _tools/notes_en.json               … 英語版の制作ノート（英語の slug ごと。形は notes_ja.json と同じ）
  一覧のカード（題と説明）は index.html・en/index.html から読む。

何度実行しても同じ結果になる（前に入れたものを外してから入れ直す）。
"""
import base64, datetime, html, io, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = 'https://tapitta.com'
SKIP = {'omakase'}  # ゲームではない補助ページ（noindex）

L = {
    'ja': dict(
        home='/', logo_label='tapitta トップ', menu='サイトメニュー',
        nav=[('/', 'ゲーム'), ('/category/', 'カテゴリ'), ('/yomimono/', '読みもの'), ('/notes/', '制作ノート'), ('/about/', '運営者情報')],
        crumb='ゲーム一覧', play='遊び方', tips='うまくいくコツ', about='このゲームについて',
        notes='制作ノート', lede='このゲームを作ったときに決めたことと、試した数字の記録です。',
        date='公開', rel_any='ほかのゲーム', more_cat='{t}をすべて見る', more_all='ゲーム一覧を見る',
        foot=[('/', 'ゲーム一覧'), ('/yomimono/', '読みもの'), ('/notes/', '制作ノート'), ('/about/', 'このサイトについて・お問い合わせ'), ('/privacy/', 'プライバシーポリシー')],
        other=('English', 'en'), foot_label='フッター', boiler=(r'架空', 45)),
    'en': dict(
        home='/en/', logo_label='tapitta home', menu='Site menu',
        nav=[('/en/', 'Games'), ('/en/notes/', 'Making notes'), ('/en/about/', 'About')],
        crumb='All games', play='How to play', tips='Tips', about='About this game',
        notes='Making notes', lede='What was decided while making this game, and the numbers that were tested.', date='Released', rel_any='More games', more_cat='', more_all='See all games',
        foot=[('/en/', 'Games'), ('/en/notes/', 'Making notes'), ('/en/about/', 'About & contact'), ('/en/privacy/', 'Privacy')],
        other=('日本語', 'ja'), foot_label='Footer', boiler=(r'made up|fictional', 70)),
}

TOKENS = ''':root{--tp-bg:#f7f6f2;--tp-ink:#24262b;--tp-muted:#6f7480;--tp-card:#fff;--tp-line:#e3e1da;--tp-accent:#c8402c;--tp-stage:#1f2228}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--tp-bg:#1b1c1f;--tp-ink:#ecebe6;--tp-muted:#a3a7b0;--tp-card:#26282c;--tp-line:#3a3c41;--tp-accent:#ef6a52}}
:root[data-theme="dark"]{--tp-bg:#1b1c1f;--tp-ink:#ecebe6;--tp-muted:#a3a7b0;--tp-card:#26282c;--tp-line:#3a3c41;--tp-accent:#ef6a52}'''

TOP_CSS = '''.tpTop{background:var(--tp-card);border-bottom:1px solid var(--tp-line);color:var(--tp-ink);font-weight:500;line-height:1.7}
.tpTop .tpIn{max-width:960px;margin:0 auto;display:flex;align-items:center;justify-content:space-between;gap:12px;min-height:48px;padding-block:6px;padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px))}
.tpLogo{font-family:var(--display,inherit);font-weight:400;font-size:19px;line-height:1;color:var(--tp-ink);text-decoration:none}
.tpTop nav{display:flex;flex-wrap:wrap;justify-content:flex-end;gap:2px 14px;font-size:13px;font-weight:700}
.tpTop nav a{color:var(--tp-ink);text-decoration:none;padding:6px 0}
.tpTop nav a:hover,.tpLogo:hover{color:var(--tp-accent)}
.tpTop a:focus-visible{outline:3px solid var(--tp-accent);outline-offset:2px}
@media (max-width:460px){.tpTop .tpIn{flex-wrap:wrap;gap:0 12px;padding-block:8px 2px}.tpTop nav{width:100%;justify-content:flex-start;gap:0 12px}}
/* Small touches: the logo letters hop, and game cards lift and press like buttons. */
.tpLogo span{display:inline-block}
.tpLogo:hover span,.tpLogo:active span{animation:tpHop .45s ease calc(var(--i)*45ms) both}
@keyframes tpHop{35%{transform:translateY(-6px) rotate(-8deg)}70%{transform:translateY(1px)}}
ul.games>li>a,.tpCards a{transition:transform .15s ease,box-shadow .15s ease,border-color .15s}
@media (hover:hover){ul.games>li>a:hover,.tpCards a:hover{transform:translateY(-3px);box-shadow:0 6px 0 var(--tp-line)}}
ul.games>li>a:active,.tpCards a:active{transform:translateY(1px) scale(.98);box-shadow:none}
@media (prefers-reduced-motion:reduce){.tpLogo span{animation:none!important}ul.games>li>a,.tpCards a{transition:none;transform:none!important}}'''

CARDS_CSS = '''.tpCards{list-style:none;padding:0;margin:14px 0 0;display:grid;gap:16px;grid-template-columns:repeat(auto-fill,minmax(240px,1fr))}
.tpCards a{display:block;height:100%;background:var(--tp-card);border:1px solid var(--tp-line);border-radius:12px;overflow:hidden;color:inherit;text-decoration:none}
.tpCards a:hover{border-color:var(--tp-accent)}
.tpCards img{display:block;width:100%;max-width:100%;height:auto;aspect-ratio:1200/630;object-fit:cover;background:var(--tp-line)}
.tpCards h3{font-size:15px;font-weight:900;line-height:1.45;margin:10px 12px 4px}
.tpCards p{font-size:13px;line-height:1.6;color:var(--tp-muted);margin:0 12px 12px}'''

# 文書のときの形: メニュー / [ゲーム 480px | 遊び方] / 制作ノート / 同じカテゴリのゲーム / フッター。900px 未満は1列。
# （英語版のページにも入るので、CSS の中には日本語のコメントを書かない）
DOC_CSS = '''/* Page layout: menu / [game 480px | how to play] / notes / related games / footer. One column under 900px. */
@media (prefers-color-scheme:dark){:root.tpDoc:not([data-theme="light"]){color-scheme:dark}}
:root.tpDoc[data-theme="dark"]{color-scheme:dark}
html:not(.tpDoc) .tpTop,html:not(.tpDoc) .tpIntro,html:not(.tpDoc) .tpBody,html:not(.tpDoc) .tpFoot{display:none}
html:not(.tpDoc) .tpPage,html:not(.tpDoc) .tpLead,html:not(.tpDoc) #tpStage{display:contents}
html.tpDoc,html.tpDoc body{height:auto;min-height:100%}
html.tpDoc body{overflow:visible;background:var(--tp-bg);overscroll-behavior:auto}
html.tpDoc #tpStage{--tp-h:400px;position:relative;width:100%;max-width:480px;margin:0 auto;height:var(--tp-h);overflow:hidden;background:var(--tp-stage)}
@supports (height:100svh){html.tpDoc #tpStage{--tp-h:clamp(330px,calc(100svh - 200px),440px)}
  html.tpDoc.inx #tpStage{--tp-h:clamp(330px,calc(100svh - 276px),440px)}}
html.tpDoc #app{touch-action:auto}
html.tpDoc #title{bottom:auto;height:var(--tp-h);touch-action:auto}
html.tpDoc.inx #title{padding-bottom:24px}
html.tpDoc #moreGames{display:none}
html.tpDoc canvas#hud{visibility:hidden} /* the in-play hint layer would overlap the title text */
.tpIntro,.tpBody{color:var(--tp-ink);font-weight:500;line-height:1.7;-webkit-user-select:text;user-select:text;padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px))}
.tpPage{max-width:960px;margin:0 auto}
.tpIntro{padding-block:16px 0;min-width:0}
.tpBody{padding-block:8px 40px}
.tpCrumb{margin:0 0 10px;font-size:12.5px;color:var(--tp-muted)}
.tpCrumb a{color:var(--tp-muted)}
.tpFacts{display:flex;flex-wrap:wrap;gap:6px 18px;margin:0 0 6px;padding:10px 0;border-block:1px solid var(--tp-line);font-size:13px}
.tpFacts div{display:flex;gap:6px}
.tpFacts dt{color:var(--tp-muted);font-weight:700}
.tpFacts dd{margin:0;font-weight:700}
.tpIntro h2,.tpBody h2{font-family:var(--display,inherit);font-weight:400;font-size:19px;line-height:1.4;margin:26px 0 8px;text-wrap:balance}
.tpBody>section>h2{font-size:22px;margin-top:40px;padding-top:26px;border-top:1px solid var(--tp-line)}
.tpNotes h3{font-size:16px;font-weight:900;line-height:1.5;margin:24px 0 4px}
.tpIntro p,.tpIntro li,.tpBody p,.tpBody li,.tpBody td,.tpBody th{font-size:15px;line-height:1.85}
.tpIntro ol,.tpIntro ul{margin:0;padding-left:1.4em}
.tpIntro li{margin:0 0 6px}
.tpIntro p,.tpBody p{margin:0 0 10px}
.tpNotes{max-width:680px}
.tpNotes .tpLede{color:var(--tp-muted);font-size:13.5px}
.tpShot{margin:14px 0 4px}
.tpShot img{display:block;width:100%;max-width:100%;height:auto;aspect-ratio:1200/630;object-fit:cover;border-radius:10px;border:1px solid var(--tp-line);background:var(--tp-line)}
.tpShot figcaption{font-size:12.5px;color:var(--tp-muted);margin-top:6px}
.tpRanks{width:100%;border-collapse:collapse;margin:6px 0 0}
.tpRanks th,.tpRanks td{text-align:left;padding:7px 0;border-bottom:1px solid var(--tp-line);vertical-align:top}
.tpRanks th{font-weight:900;padding-right:14px;white-space:nowrap;font-size:14px}
.tpRanks td{color:var(--tp-muted);font-variant-numeric:tabular-nums}
.tpMore{margin-top:16px}
.tpMore a{color:var(--tp-accent);font-weight:700}
.tpIntro a:focus-visible,.tpBody a:focus-visible,.tpFoot a:focus-visible{outline:3px solid var(--tp-accent);outline-offset:2px}
.tpFoot{border-top:1px solid var(--tp-line);font-size:13px;color:var(--tp-muted);font-weight:500;line-height:1.7}
.tpFoot .tpIn{max-width:960px;margin:0 auto;padding-block:16px 28px;padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px))}
.tpFoot nav{display:flex;flex-wrap:wrap;gap:4px 16px;margin-bottom:6px}
.tpFoot a{color:var(--tp-muted)}
html.inx .tpFoot .tpIn{padding-bottom:104px}
@media (min-width:900px){
  html.tpDoc .tpLead{display:grid;grid-template-columns:480px minmax(0,1fr);gap:36px;align-items:start;padding:28px 16px 0}
  html.tpDoc #tpStage{--tp-h:520px;border-radius:16px;margin:0}
  html.tpDoc .tpIntro{padding:0}
}'''

# タイトル画面が消えたら（＝遊びはじめたら）文書の形をやめる。戻ってきたら文書に戻す。
JS = '''<script>(function(){
  var d=document.documentElement,t=document.getElementById('title'),st=document.getElementById('tpStage');
  if(!t||!st)return;
  function fit(){if(!d.classList.contains('tpDoc'))return;st.style.removeProperty('--tp-h');for(var i=0;i<4&&t.scrollHeight>t.clientHeight+1;i++)st.style.setProperty('--tp-h',(t.scrollHeight+2)+'px');}
  function sync(){var doc=!t.hidden;if(doc===d.classList.contains('tpDoc')){fit();return;}
    d.classList.toggle('tpDoc',doc);window.scrollTo(0,0);if(doc)fit();
    try{window.dispatchEvent(new Event('resize'));}catch(e){}}
  new MutationObserver(sync).observe(t,{attributes:true,attributeFilter:['hidden']});
  addEventListener('resize',fit);try{document.fonts.ready.then(fit);}catch(e){}
  sync();
})();</script>'''


def esc(s):
    return html.escape(s, quote=False)


def read(p):
    return open(p, encoding='utf-8').read()


def load_json(p, default):
    return json.load(open(p, encoding='utf-8')) if os.path.isfile(p) else default


def cards_of(text, lang):
    """一覧ページのカード（上から＝新しい順）: slug -> (題, 説明)。題と説明は HTML のまま。"""
    pre = '/' if lang == 'ja' else '/en/'
    out = {}
    for m in re.finditer(r'<li><a href="' + pre + r'([a-z0-9-]+)/">\s*<img[^>]*>\s*<h2>(.*?)</h2>\s*<p>(.*?)</p>', text, flags=re.S):
        out[m.group(1)] = (m.group(2), m.group(3))
    return out


def fmt_date(d, lang):
    y, m, dd = (int(x) for x in d.split('-'))
    if lang == 'ja':
        return '%d年%d月%d日' % (y, m, dd)
    return '%s %d, %d' % ('Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()[m - 1], dd, y)


class Ctx:
    """サイト全体の情報（カテゴリ、公開日、日英の対応、カード、制作ノート）。"""

    def __init__(self, repo, index=None):
        self.repo = repo
        self.site = load_json(os.path.join(repo, '_tools', 'site.json'), {'cats': [], 'games': {}, 'en_only': {}})
        self.notes = {'ja': load_json(os.path.join(repo, '_tools', 'notes_ja.json'), {}),
                      'en': load_json(os.path.join(repo, '_tools', 'notes_en.json'), {})}
        index = index or {}
        self.cards = {'ja': cards_of(index.get('ja') or read(os.path.join(repo, 'index.html')), 'ja'),
                      'en': cards_of(index.get('en') or read(os.path.join(repo, 'en', 'index.html')), 'en')}
        self.cat = {c['id']: c for c in self.site['cats']}
        self.ja_of = {g['en']: s for s, g in self.site['games'].items() if g.get('en')}

    def info(self, lang, slug):
        """(カテゴリid, 公開日, もう一方の言語の slug)。分からないものは None。"""
        if lang == 'ja':
            g = self.site['games'].get(slug) or {}
            return g.get('cat'), g.get('date'), g.get('en')
        ja = self.ja_of.get(slug)
        if ja:
            g = self.site['games'][ja]
            return g.get('cat'), g.get('en_date') or g.get('date'), ja
        g = self.site.get('en_only', {}).get(slug) or {}
        return g.get('cat'), g.get('date'), None

    def in_cat(self, lang, cat):
        """そのカテゴリのゲーム（一覧と同じ順）。cat が None なら全部。"""
        return [s for s in self.cards[lang] if s not in SKIP and (cat is None or self.info(lang, s)[0] == cat)]

    def related(self, lang, slug, cat, n=3):
        """同じカテゴリで、一覧の順でこの作品の次に並ぶ n 本（最後まで行ったら先頭へ）。リンクがどの作品にも行き渡る。"""
        pool = self.in_cat(lang, cat) if cat else []
        if len([s for s in pool if s != slug]) < 2:
            pool, cat = self.in_cat(lang, None), None
        if slug in pool:
            i = pool.index(slug)
            pool = pool[i + 1:] + pool[:i]
        return [s for s in pool if s != slug][:n], cat


def strip(s):
    import guide
    return guide.strip(s)


def app_span(s):
    m = re.search(r'<div id="app"[^>]*>', s)
    if not m:
        raise ValueError('no #app')
    i, depth = m.end(), 1
    for t in re.finditer(r'<(/?)div\b[^>]*>', s[i:]):
        depth += -1 if t.group(1) else 1
        if depth == 0:
            return m.start(), i + t.end()
    raise ValueError('#app not closed')


def url_of(lang, slug=None):
    return SITE + ('/' if lang == 'ja' else '/en/') + (slug + '/' if slug else '')


def head_links(pairs, self_lang):
    """canonical と、日本語版・英語版の対応（hreflang）。pairs = {'ja': url, 'en': url}（片方だけでもよい）。"""
    out = ['<link rel="canonical" href="%s">' % pairs[self_lang]]
    if len(pairs) == 2:
        out += ['<link rel="alternate" hreflang="%s" href="%s">' % (k, pairs[k]) for k in ('ja', 'en')]
        out.append('<link rel="alternate" hreflang="x-default" href="%s">' % pairs['ja'])
    return '\n'.join(out)


def top_bar(lang):
    l = L[lang]
    return ('<header class="tpTop"><div class="tpIn"><a class="tpLogo" href="%s" aria-label="%s">%s</a><nav aria-label="%s">%s</nav></div></header>'
            % (l['home'], l['logo_label'], ''.join('<span style="--i:%d">%s</span>' % (i, c) for i, c in enumerate('tapitta')), l['menu'], ''.join('<a href="%s">%s</a>' % (h, esc(t)) for h, t in l['nav'])))


def card_li(lang, slug, card, tag='h3'):
    pre = '/' if lang == 'ja' else '/en/'
    return ('<li><a href="%s%s/"><img src="%s%s/play.png" alt="" width="1200" height="630" loading="lazy"><%s>%s</%s><p>%s</p></a></li>'
            % (pre, slug, pre, slug, tag, card[0], tag, card[1]))


def build_page(s, lang, slug, g, ctx):
    """ゲームのページを新しい形にする。s はキットの形でも、もう新しい形でもよい。"""
    import guide
    s = guide.strip(s)
    if not g:
        return s
    l = L[lang]
    cat, date, other = ctx.info(lang, slug)
    c = ctx.cat.get(cat)
    n = ctx.notes[lang].get(slug) or {}
    pairs = {lang: url_of(lang, slug)}
    if other:
        pairs[l['other'][1]] = url_of(l['other'][1], other)

    top = '<!--tpDocTop-->' + top_bar(lang) + '\n<main class="tpPage"><div class="tpLead"><div id="tpStage"><!--/tpDocTop-->\n'
    b = ['\n<!--tpDocBody--></div>\n<div class="tpIntro">']
    crumb = '<a href="%s">%s</a>' % (l['home'], l['crumb'])
    if c and lang == 'ja':
        crumb += ' › <a href="/category/%s/">%s</a>' % (c['id'], esc(c['ja_title']))
    b.append('<p class="tpCrumb">%s</p>' % crumb)
    facts = [tuple(x) for x in n.get('facts', [])] + ([(l['date'], fmt_date(date, lang))] if date else [])
    if facts:
        b.append('<dl class="tpFacts">' + ''.join('<div><dt>%s</dt><dd>%s</dd></div>' % (esc(k), esc(v)) for k, v in facts) + '</dl>')
    b.append('<h2>%s</h2><ol>' % l['play'] + ''.join('<li>%s</li>' % esc(x) for x in g['play']) + '</ol>')
    b.append('<h2>%s</h2><ul>' % l['tips'] + ''.join('<li>%s</li>' % esc(x) for x in g['tips']) + '</ul>')
    if not n.get('notes'):
        pat, short = l['boiler']  # 「登場するものは架空です」だけの段落は、タイトル画面にもあるのでくり返さない
        about = [x for x in g['about'] if not (re.search(pat, x) and len(x) < short)]
        if about:
            b.append('<h2>%s</h2>' % l['about'] + ''.join('<p>%s</p>' % esc(x) for x in about))
    b.append('</div></div>\n<div class="tpBody">')
    if n.get('notes'):
        b.append('<section class="tpNotes" id="notes"><h2>%s</h2>' % l['notes'] + ('<p class="tpLede">%s</p>' % l['lede'] if l['lede'] else ''))
        if n.get('shot'):
            pre = '/' if lang == 'ja' else '/en/'
            b.append('<figure class="tpShot"><img src="%s%s/play.png" alt="%s" width="1200" height="630" loading="lazy"><figcaption>%s</figcaption></figure>'
                     % (pre, slug, html.escape(n['shot']), esc(n.get('shot_cap', ''))))
        for head, paras in n['notes']:
            b.append('<h3>%s</h3>' % esc(head) + ''.join('<p>%s</p>' % esc(x) for x in paras))
        if n.get('ranks'):
            head, rows = n['ranks']
            b.append('<h3>%s</h3><table class="tpRanks"><tbody>' % esc(head)
                     + ''.join('<tr><th scope="row">%s</th><td>%s</td></tr>' % (esc(a), esc(v)) for a, v in rows) + '</tbody></table>')
        b.append('</section>')
    rel, rcat = ctx.related(lang, slug, cat)
    if rel:
        rc = ctx.cat.get(rcat)
        b.append('<section class="tpRel"><h2>%s</h2><ul class="tpCards">' % (esc(rc[lang + '_title']) if rc else l['rel_any']))
        b.extend(card_li(lang, r, ctx.cards[lang][r]) for r in rel)
        if rc and lang == 'ja':
            more = '<a href="/category/%s/">%s</a>' % (rc['id'], esc(l['more_cat'].format(t=rc['ja_title'])))
        else:
            more = '<a href="%s">%s</a>' % (l['home'], l['more_all'])
        b.append('</ul><p class="tpMore">%s</p></section>' % more)
    foot = ''.join('<a href="%s">%s</a>' % (h, esc(t)) for h, t in l['foot'])
    olang = l['other'][1]
    foot += '<a href="%s" lang="%s">%s</a>' % (('/' if olang == 'ja' else '/en/') + (other + '/' if other else ''), olang, l['other'][0])
    b.append('</div></main>\n<footer class="tpFoot"><div class="tpIn"><nav aria-label="%s">%s</nav>© 2026 kzaaa00</div></footer>\n' % (l['foot_label'], foot)
             + JS + '<!--/tpDocBody-->')
    a, z = app_span(s)
    s = s[:a] + top + s[a:z] + ''.join(b) + s[z:]
    css = ('<!--tpDocCss:v2-->' + head_links(pairs, lang) + '\n<style>\n' + TOKENS + '\n' + TOP_CSS + '\n' + CARDS_CSS + '\n' + DOC_CSS + '\n</style><!--/tpDocCss-->')
    s = s.replace('</head>', css + '\n</head>', 1)
    s = re.sub(r'<html\b([^>]*)>', lambda m: '<html%s class="tpDoc">' % m.group(1), s, count=1)
    return s


# ---- ゲーム以外のページ（トップ、このサイトについて、プライバシー）にメニューと言語のタグを入れる ----

def shell(s, lang, pairs, cats_html='', top=False):
    s = re.sub(r'<!--tpHead-->.*?<!--/tpHead-->\n?', '', s, flags=re.S)
    s = re.sub(r'<!--tpTop-->.*?<!--/tpTop-->\n?', '', s, flags=re.S)
    s = re.sub(r'<!--tpCats-->.*?<!--/tpCats-->\n?', '', s, flags=re.S)
    head = ('<!--tpHead-->' + head_links(pairs, lang) + '\n<style>\n' + TOKENS + '\n' + TOP_CSS + '\n'
            '.tpCats{display:flex;flex-wrap:wrap;gap:8px;margin:18px 0 0;padding:0;list-style:none}\n'
            '.tpCats a{display:block;background:var(--tp-card);border:1px solid var(--tp-line);border-radius:999px;padding:6px 14px;font-size:14px;font-weight:700;color:var(--tp-ink);text-decoration:none}\n'
            '.tpCats a:hover{border-color:var(--tp-accent)}\n.tpCats small{color:var(--tp-muted);font-weight:500;margin-left:6px}\n'
            '</style><!--/tpHead-->')
    s = s.replace('</head>', head + '\n</head>', 1)
    s = s.replace('<body>\n', '<body>\n<!--tpTop-->' + top_bar(lang) + '<!--/tpTop-->\n', 1)
    s = re.sub(r'<!--tpPick-->.*?<!--/tpPick-->\n?', '', s, flags=re.S)
    if cats_html or top:
        if s.count('<ul class="games">\n') != 1:
            raise ValueError('一覧に <ul class="games"> の行が1つだけある形でない')
        ins = ('<!--tpCats-->' + cats_html + '<!--/tpCats-->\n') if cats_html else ''
        if top:
            ins += '<!--tpPick-->' + picker(lang) + '<!--/tpPick-->\n'
        s = s.replace('<ul class="games">\n', ins + '<ul class="games">\n', 1)
    return s


# トップの「おまかせ」ボタン。一覧のカードからランダムに1本選んで、スロットのように題名を回してから止める。
PICK_TXT = {
    'ja': ('おまかせ', 'どれで遊ぶか、おまかせで決める', 'もう一回まわす', '遊ぶ →'),
    'en': ('Random pick', "Can't choose? Spin for a game", 'Spin again', 'Play →'),
}
PICK_CSS = '''.tpPick{margin:18px 0 0;display:flex;flex-wrap:wrap;align-items:center;gap:12px}
.tpPickBtn{font:inherit;font-weight:900;font-size:15px;border:0;border-radius:999px;background:var(--tp-accent);color:#fff;padding:10px 18px;cursor:pointer;box-shadow:0 4px 0 rgba(0,0,0,.28);transition:transform .08s,box-shadow .08s;touch-action:manipulation}
.tpPickBtn:active{transform:translateY(3px);box-shadow:0 1px 0 rgba(0,0,0,.28)}
.tpPickBtn:focus-visible{outline:3px solid var(--tp-ink);outline-offset:3px}
.tpPickOut{flex:1 1 260px;min-height:52px;display:flex;align-items:center;font-weight:900;font-size:14px;line-height:1.4;color:var(--tp-ink)}
.tpPickOut[hidden]{display:none}
.tpPickOut.spin{color:var(--tp-muted)}
.tpPickOut a{display:flex;align-items:center;gap:10px;width:100%;background:var(--tp-card);border:2px solid var(--tp-accent);border-radius:12px;padding:6px 12px 6px 6px;color:var(--tp-ink);text-decoration:none;animation:tpPop .35s ease}
.tpPickOut img{width:76px;height:40px;object-fit:cover;border-radius:6px;flex:none;background:var(--tp-line)}
.tpPickOut .t{flex:1}
.tpPickOut .go{color:var(--tp-accent);white-space:nowrap}
@keyframes tpPop{0%{transform:scale(.92)}60%{transform:scale(1.03)}100%{transform:none}}
@media (prefers-reduced-motion:reduce){.tpPickOut a{animation:none}}'''
PICK_JS = '''(function(){var b=document.querySelector('.tpPickBtn'),o=document.querySelector('.tpPickOut');if(!b||!o)return;
var red=window.matchMedia&&matchMedia('(prefers-reduced-motion: reduce)').matches,busy=0;
b.addEventListener('click',function(){var g=[].slice.call(document.querySelectorAll('ul.games>li>a[href]')).map(function(a){var h=a.querySelector('h2'),i=a.querySelector('img');return{u:a.getAttribute('href'),t:h?h.textContent.trim():'',i:i?i.getAttribute('src'):''}}).filter(function(x){return x.t});
if(busy||!g.length)return;busy=1;var n=red?1:16,k=0,last=-1,pick;o.hidden=false;o.className='tpPickOut spin';o.setAttribute('aria-busy','true');
(function step(){var j;do{j=Math.floor(Math.random()*g.length)}while(g.length>1&&j===last);last=j;pick=g[j];o.textContent=pick.t;k++;if(k<n)setTimeout(step,45+k*k*1.4);else done()})();
function done(){o.className='tpPickOut';o.textContent='';var a=document.createElement('a'),im=document.createElement('img'),t=document.createElement('span'),go=document.createElement('span');
a.href=pick.u;im.src=pick.i;im.alt='';t.className='t';t.textContent=pick.t;go.className='go';go.textContent=b.getAttribute('data-go');a.appendChild(im);a.appendChild(t);a.appendChild(go);o.appendChild(a);o.removeAttribute('aria-busy');b.textContent=b.getAttribute('data-again');busy=0}});})();'''


def picker(lang):
    label, btn, again, go = PICK_TXT[lang]
    return ('<style>%s</style><section class="tpPick" aria-label="%s"><button type="button" class="tpPickBtn" data-again="%s" data-go="%s">%s</button>'
            '<div class="tpPickOut" aria-live="polite" hidden></div></section><script>%s</script>'
            % (PICK_CSS, esc(label), esc(again), esc(go), esc(btn), PICK_JS))


def yomi_box():
    """トップの「読みもの」。新しい記事3本の題名だけを並べる（画像なし、一覧の上に小さく）。"""
    path = os.path.join(HERE, 'yomimono_ja.json')
    if not os.path.isfile(path):
        return ''
    arts = sorted(json.load(open(path, encoding='utf-8')), key=lambda a: a['date'], reverse=True)[:3]
    li = ''.join('<li><a href="/yomimono/%s/">%s</a><small>%s</small></li>' % (a['slug'], esc(a['title']), jdate(a['date'])) for a in arts)
    return ('<style>.tpYomi{margin:18px 0 0;background:var(--tp-card);border:1px solid var(--tp-line);border-radius:14px;padding:12px 16px}'
            '.tpYomi h2{margin:0 0 6px;font-size:14px;color:var(--tp-muted);font-weight:700}.tpYomi h2 a{float:right;font-size:13px;color:var(--tp-accent)}'
            '.tpYomi ul{margin:0;padding:0;list-style:none}.tpYomi li{padding:5px 0;border-top:1px solid var(--tp-line);font-size:14px;line-height:1.5}'
            '.tpYomi li:first-child{border-top:0}.tpYomi li a{color:var(--tp-ink);font-weight:700;text-decoration:none}.tpYomi li a:hover{color:var(--tp-accent)}'
            '.tpYomi small{display:block;color:var(--tp-muted);font-size:12px}</style>'
            '<section class="tpYomi" aria-label="読みもの"><h2>読みもの<a href="/yomimono/">すべて見る</a></h2><ul>%s</ul></section>' % li)


def cats_nav(ctx):
    items = ''.join('<li><a href="/category/%s/">%s<small>%d本</small></a></li>' % (c['id'], esc(c['ja']), len(ctx.in_cat('ja', c['id'])))
                    for c in ctx.site['cats'])
    return '<nav aria-label="カテゴリ"><ul class="tpCats">%s</ul></nav>' % items


PAGE = '''<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Dela+Gothic+One&family=Zen+Maru+Gothic:wght@500;700;900&display=swap" rel="stylesheet">
<title>{title}{sep}tapitta</title>
<meta name="description" content="{desc}">
<meta property="og:type" content="website">
<meta property="og:title" content="{title}{sep}tapitta">
<meta property="og:description" content="{desc}">
<meta property="og:url" content="{url}">
<meta name="twitter:card" content="summary">
<link rel="canonical" href="{url}">
<style>
:root{{--display:"Dela Gothic One","Hiragino Sans",sans-serif;--body:"Zen Maru Gothic","Hiragino Sans",sans-serif}}
{tokens}
*{{box-sizing:border-box}}
body{{margin:0;background:var(--tp-bg);color:var(--tp-ink);font-family:var(--body);font-weight:500;line-height:1.7}}
{top_css}
{cards_css}
.wrap{{max-width:960px;margin:0 auto;padding-block:20px 48px;padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px))}}
.tpCrumb{{margin:0 0 6px;font-size:12.5px;color:var(--tp-muted)}}
.tpCrumb a{{color:var(--tp-muted)}}
h1{{font-family:var(--display);font-weight:400;font-size:clamp(24px,5vw,32px);line-height:1.3;margin:0 0 8px;text-wrap:balance}}
.lead{{margin:0;max-width:680px;font-size:15px;line-height:1.85}}
.lead a{{color:var(--tp-accent);font-weight:700}}
.count{{margin:14px 0 0;font-size:13px;color:var(--tp-muted);font-weight:700}}
.tpCards h2{{font-size:15px;font-weight:900;line-height:1.45;margin:10px 12px 4px}}
.cat{{padding:22px 0;border-top:1px solid var(--tp-line)}}
.cat:first-of-type{{margin-top:22px}}
.cat h2{{font-family:var(--display);font-weight:400;font-size:20px;line-height:1.4;margin:0 0 6px}}
.cat h2 a{{color:var(--tp-ink);text-decoration:none}}
.cat h2 a:hover{{color:var(--tp-accent)}}
.cat h2 small{{font-family:var(--body);font-size:13px;font-weight:700;color:var(--tp-muted);margin-left:10px}}
.cat p{{margin:0;max-width:680px;font-size:15px;line-height:1.85}}
.cat .ex{{margin-top:8px;font-size:13.5px;color:var(--tp-muted)}}
.cat .ex a,.others a{{color:var(--tp-accent);font-weight:700}}
.others{{margin:28px 0 0;font-size:14px;display:flex;flex-wrap:wrap;gap:6px 18px}}
.art{{max-width:720px}}
.art .meta{{margin:0 0 14px;font-size:12.5px;color:var(--tp-muted)}}
.art h2{{font-size:19px;font-weight:900;line-height:1.5;margin:34px 0 8px;padding-top:18px;border-top:1px solid var(--tp-line)}}
.art p{{margin:0 0 12px;font-size:15.5px;line-height:1.95}}
.art figure{{margin:14px 0 16px}}
.art figure img{{display:block;width:100%;height:auto;border:1px solid var(--tp-line);border-radius:10px;background:#fff}}
.art figcaption{{margin-top:6px;font-size:12.5px;color:var(--tp-muted)}}
.art .ex{{margin-top:26px;padding:14px 16px;background:var(--tp-card);border:1px solid var(--tp-line);border-radius:12px;font-size:14.5px;display:flex;flex-wrap:wrap;gap:6px 18px}}
.art .ex a,.yl a.more{{color:var(--tp-accent);font-weight:700}}
.yl{{list-style:none;padding:0;margin:22px 0 0;display:grid;gap:16px;grid-template-columns:repeat(auto-fill,minmax(280px,1fr))}}
.yl a.card{{display:block;height:100%;background:var(--tp-card);border:1px solid var(--tp-line);border-radius:12px;overflow:hidden;color:inherit;text-decoration:none}}
.yl a.card:hover{{border-color:var(--tp-accent)}}
.yl img{{display:block;width:100%;height:auto;aspect-ratio:16/9;object-fit:cover;object-position:top;background:#fff}}
.yl h2{{font-size:16px;font-weight:900;line-height:1.5;margin:10px 14px 4px}}
.yl .meta{{margin:0 14px 4px;font-size:12px;color:var(--tp-muted)}}
.yl p{{margin:0 14px 14px;font-size:13.5px;line-height:1.7;color:var(--tp-muted)}}
.nt{{padding:22px 0;border-top:1px solid var(--tp-line)}}
.nt:first-of-type{{margin-top:22px}}
.nt h2{{font-size:18px;font-weight:900;line-height:1.45;margin:0 0 2px}}
.nt h2 a{{color:var(--tp-ink);text-decoration:none}}
.nt h2 a:hover{{color:var(--tp-accent)}}
.nt .meta{{margin:0 0 8px;font-size:12.5px;color:var(--tp-muted)}}
.nt p{{margin:0;max-width:680px;font-size:15px;line-height:1.85}}
.nt ul{{margin:8px 0 0;padding-left:1.2em;max-width:680px;font-size:14px;color:var(--tp-muted)}}
.nt .ex{{margin-top:8px;font-size:13.5px}}
.nt .ex a{{color:var(--tp-accent);font-weight:700}}
footer{{margin-top:40px;padding-top:16px;border-top:1px solid var(--tp-line);font-size:13px;color:var(--tp-muted)}}
footer a{{color:var(--tp-muted);margin-right:16px}}
a:focus-visible{{outline:3px solid var(--tp-accent);outline-offset:2px}}
</style>
</head>
<body>
{top}
<div class="wrap">
<main>
{body}
</main>
<footer>{foot}<br>© 2026 kzaaa00</footer>
</div>
<script src="/ads/ads.js" defer></script>
</body>
</html>
'''


def page_html(title, desc, url, body, lang='ja', alt=None):
    l = L[lang]
    foot = ''.join('<a href="%s">%s</a>' % (h, esc(t)) for h, t in l['foot'])
    olang = l['other'][1]
    foot += '<a href="%s" lang="%s">%s</a>' % (alt or ('/' if olang == 'ja' else '/en/'), olang, l['other'][0])
    return PAGE.format(title=esc(title), desc=html.escape(desc), url=url, tokens=TOKENS, top_css=TOP_CSS, cards_css=CARDS_CSS,
                       top=top_bar(lang), body=body, lang=lang, sep='｜' if lang == 'ja' else ' | ', foot=foot)


NOTES_TXT = {
    'ja': dict(title='制作ノート', crumb=('/', 'ゲーム一覧'),
               desc='tapitta のミニゲームを作ったときに決めたこと、ボツにした案、公開前に試した数字をまとめた制作ノートの一覧です。',
               lead='tapitta のゲームは、どれも「題材を選ぶ」「判定を決める」「満点がどれくらい出るかを計算で確かめる」という順で作っています。各ゲームのページの下に、そのとき決めたことやボツにした案、公開前に試した数字を「制作ノート」としてのせています。ここでは、そのノートを新しいゲームから順に並べました。',
               count='%d本（新しい順）', read='制作ノートを読む', play='遊んでみる'),
    'en': dict(title='Making notes', crumb=('/en/', 'All games'),
               desc='Notes on how each tapitta mini game was made: the decisions, the dropped ideas and the numbers tested before release.',
               lead='Every tapitta game is made the same way: pick a theme, decide how the score works, then check by calculation how often a perfect score happens. Each game page ends with making notes on those decisions, the ideas that were dropped and the numbers tested before release. This page lists all of them, newest game first.',
               count='%d games (newest first)', read='Read the making notes', play='Play it'),
}


def notes_pages(ctx):
    """rel path -> 文。/notes/ と /en/notes/（制作ノートの一覧）。"""
    out = {}
    for lang, base in (('ja', ''), ('en', 'en/')):
        t, pre = NOTES_TXT[lang], '/' + base
        slugs = [s for s in ctx.in_cat(lang, None) if (ctx.notes[lang].get(s) or {}).get('notes')]
        secs = []
        for s in slugs:
            n = ctx.notes[lang][s]
            cat, date, _ = ctx.info(lang, s)
            c = ctx.cat.get(cat)
            meta = [c[lang + '_title']] if c and c.get(lang + '_title') else []
            if date:
                meta.append(fmt_date(date, lang))
            first = n['notes'][0][1][0]
            secs.append('<section class="nt"><h2><a href="%s%s/#notes">%s</a></h2>%s<p>%s</p><ul>%s</ul><p class="ex"><a href="%s%s/#notes">%s</a></p></section>'
                        % (pre, s, ctx.cards[lang][s][0], ('<p class="meta">%s</p>' % esc(' · '.join(meta))) if meta else '', esc(first),
                           ''.join('<li>%s</li>' % esc(h) for h, _ in n['notes']), pre, s, t['read']))
        body = ('<p class="tpCrumb"><a href="%s">%s</a></p>\n<h1>%s</h1>\n<p class="lead">%s</p>\n<p class="count">%s</p>\n%s'
                % (t['crumb'][0], esc(t['crumb'][1]), esc(t['title']), esc(t['lead']), t['count'] % len(slugs), '\n'.join(secs)))
        out[base + 'notes/index.html'] = page_html(t['title'], t['desc'], SITE + pre + 'notes/', body, lang,
                                                   '/en/notes/' if lang == 'ja' else '/notes/')
    return out


def category_pages(ctx):
    """rel path -> 文。/category/ と /category/<id>/。"""
    out = {}
    cats = ctx.site['cats']
    secs = []
    for c in cats:
        slugs = ctx.in_cat('ja', c['id'])
        ex = '、'.join('<a href="/%s/">%s</a>' % (s, ctx.cards['ja'][s][0].rstrip('。')) for s in slugs[:3])
        secs.append('<section class="cat"><h2><a href="/category/%s/">%s</a><small>%d本</small></h2><p>%s</p><p class="ex">たとえば: %s</p></section>'
                    % (c['id'], esc(c['ja_title']), len(slugs), esc(c['ja_lead']), ex))
        body = ('<p class="tpCrumb"><a href="/">ゲーム一覧</a> › <a href="/category/">カテゴリ</a></p>\n<h1>%s</h1>\n<p class="lead">%s</p>\n<p class="count">%d本（新しい順）</p>\n<ul class="tpCards">\n%s\n</ul>\n<p class="others">%s</p>'
                % (esc(c['ja_title']), esc(c['ja_lead']), len(slugs),
                   '\n'.join(card_li('ja', s, ctx.cards['ja'][s], 'h2') for s in slugs),
                   ''.join('<a href="/category/%s/">%s</a>' % (o['id'], esc(o['ja_title'])) for o in cats if o['id'] != c['id'])))
        out['category/%s/index.html' % c['id']] = page_html(c['ja_title'], c['ja_lead'], SITE + '/category/%s/' % c['id'], body)
    body = ('<p class="tpCrumb"><a href="/">ゲーム一覧</a></p>\n<h1>カテゴリ</h1>\n<p class="lead">tapitta のゲームを、指の使い方で4つに分けています。どれも1回が数秒から数十秒で、登録なしですぐ遊べます。</p>\n'
            + '\n'.join(secs))
    out['category/index.html'] = page_html('カテゴリ', 'tapitta のミニゲームを、タイミング・力加減・なぞる・見きわめの4つに分けた一覧です。', SITE + '/category/', body)
    return out


# ---- 読みもの（記事）。_tools/yomimono_ja.json から /yomimono/ と /yomimono/<slug>/ を作る ----

def jdate(d):
    y, m, dd = d.split('-')
    return '%d年%d月%d日' % (int(y), int(m), int(dd))


def yomimono_pages(ctx):
    path = os.path.join(HERE, 'yomimono_ja.json')
    if not os.path.isfile(path):
        return {}
    arts = sorted(json.load(open(path, encoding='utf-8')), key=lambda a: a['date'], reverse=True)
    out = {}
    items = []
    for a in arts:
        base = '/yomimono/%s/' % a['slug']
        b = ['<article class="art"><p class="tpCrumb"><a href="/yomimono/">読みもの</a></p>',
             '<h1>%s</h1>' % esc(a['title']),
             '<p class="meta">%s · kzaaa00</p>' % jdate(a['date']),
             '<p>%s</p>' % esc(a['lead'])]
        for head, fig, paras in a['sections']:
            b.append('<h2>%s</h2>' % esc(head))
            if fig:
                b.append('<figure><img src="%s%s" alt="%s" width="%d" height="%d" loading="lazy" decoding="async"><figcaption>%s</figcaption></figure>'
                         % ('' if fig['img'].startswith('/') else base, fig['img'], esc(fig['alt']), fig['w'], fig['h'], esc(fig['cap'])))
            b.extend('<p>%s</p>' % esc(x) for x in paras)
        g = a.get('game')
        ex = []
        if g and g in ctx.cards['ja']:
            ex += ['<a href="/%s/">「%s」を遊ぶ</a>' % (g, esc(ctx.cards['ja'][g][0])), '<a href="/%s/#notes">このゲームの制作ノート</a>' % g]
        ex += ['<a href="%s">%s</a>' % (h, esc(t)) for h, t in a.get('links', [])]
        ex.append('<a href="/yomimono/">読みものの一覧</a>')
        b.append('<p class="ex">%s</p>' % ''.join(ex))
        b.append('</article>')
        out['yomimono/%s/index.html' % a['slug']] = page_html(a['title'], a['desc'], SITE + base, '\n'.join(b), 'ja')
        items.append('<li><a class="card" href="%s"><img src="%s%s" alt="" width="1200" height="675" loading="lazy"><h2>%s</h2><p class="meta">%s</p><p>%s</p></a></li>'
                     % (base, base, a['thumb'], esc(a['title']), jdate(a['date']), esc(a['lead'])))
    body = ('<p class="tpCrumb"><a href="/">ゲーム一覧</a></p>\n<h1>読みもの</h1>\n'
            '<p class="lead">ゲームを作る中で試したこと、比べたことを、記事としてまとめています。各ゲームのページにある<a href="/notes/">制作ノート</a>より、一歩ふみこんだ話です。</p>\n'
            '<ul class="yl">\n%s\n</ul>' % '\n'.join(items))
    out['yomimono/index.html'] = page_html('読みもの', 'tapitta のゲームを作る中で試したこと、比べたことをまとめた記事の一覧です。', SITE + '/yomimono/', body, 'ja')
    return out


def edit_sitemap(text, ctx):
    want = ['  <url><loc>%s/category/</loc></url>' % SITE] + ['  <url><loc>%s/category/%s/</loc></url>' % (SITE, c['id']) for c in ctx.site['cats']]
    want += ['  <url><loc>%s/notes/</loc></url>' % SITE, '  <url><loc>%s/en/notes/</loc></url>' % SITE]
    yp = os.path.join(HERE, 'yomimono_ja.json')
    if os.path.isfile(yp):
        want += ['  <url><loc>%s/yomimono/</loc></url>' % SITE] + ['  <url><loc>%s/yomimono/%s/</loc></url>' % (SITE, a['slug']) for a in json.load(open(yp, encoding='utf-8'))]
    lines = [l for l in text.split('\n') if not re.match(r'\s*<url><loc>' + re.escape(SITE) + r'(/category/|/notes/|/en/notes/|/yomimono/)', l)]
    i = lines.index('</urlset>')
    lines[i:i] = want
    return '\n'.join(lines)


def site_build(repo, index=None):
    """サイト全体を作り直す。変わったファイル（リポジトリからの相対パス）の一覧を返す。"""
    import guide
    ctx = Ctx(repo, index)
    plan = {}
    for lang, base in (('ja', ''), ('en', 'en/')):
        for slug, g in guide.load('guides_' + lang).G.items():
            rel = base + slug + '/index.html'
            if slug in SKIP or not g or not os.path.isfile(os.path.join(repo, rel)):
                continue
            plan[rel] = build_page(read(os.path.join(repo, rel)), lang, slug, g, ctx)
    both = lambda path: {'ja': SITE + '/' + path, 'en': SITE + '/en/' + path}
    for path in ('', 'about/', 'privacy/'):
        for lang, base in (('ja', ''), ('en', 'en/')):
            rel = base + path + 'index.html'
            cur = (index or {}).get(lang) if path == '' and index else None
            cur = cur or read(os.path.join(repo, rel))
            plan[rel] = shell(cur, lang, both(path), (cats_nav(ctx) + yomi_box()) if (path == '' and lang == 'ja') else '', top=(path == ''))
    plan.update(category_pages(ctx))
    plan.update(notes_pages(ctx))
    plan.update(yomimono_pages(ctx))
    plan['sitemap.xml'] = edit_sitemap(read(os.path.join(repo, 'sitemap.xml')), ctx)
    changed = []
    for rel, new in sorted(plan.items()):
        full = os.path.join(repo, rel)
        if os.path.isfile(full) and read(full) == new:
            continue
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, 'w', encoding='utf-8', newline='') as f:
            f.write(new)
        changed.append(rel)
    return changed


def kit_shape(s, lang, g):
    """公開してあるページを、キットに入っている形（タイトル画面の中に遊び方）に戻したもの。公開スクリプトが見くらべに使う。"""
    import guide
    return guide.apply(s, lang, g)


def after_publish(repo, kit, langs, add):
    """公開スクリプト（x-posts/_stock/tapitta/publish.py）が、ファイルを書いたあとに呼ぶ。
    site.json に作品を足し（外し）、サイト全体を作り直す。変わったファイルの一覧を返す。
    kit.json の cat（timing / control / trace / judge）と notes（制作ノート。_tools/notes_ja.json と同じ形）を使う。"""
    p = os.path.join(repo, '_tools', 'site.json')
    site = load_json(p, {'cats': [], 'games': {}, 'en_only': {}})
    np_ = os.path.join(repo, '_tools', 'notes_ja.json')
    notes = load_json(np_, {})
    today = (datetime.datetime.utcnow() + datetime.timedelta(hours=9)).strftime('%Y-%m-%d')
    ja, en = langs.get('ja'), langs.get('en')
    cat = kit.get('cat') if kit.get('cat') in {c['id'] for c in site['cats']} else None
    if ja:
        if add:
            g = site['games'].setdefault(ja, {'cat': cat})
            g.setdefault('date', today)
            if cat:
                g['cat'] = cat
            if en:
                g['en'] = en
                g.setdefault('en_date', today)
            kn = (kit.get('notes') or {}).get('ja') if isinstance(kit.get('notes'), dict) else None
            if kn:
                notes[ja] = kn
        else:
            site['games'].pop(ja, None)
            notes.pop(ja, None)
    elif en:
        if add:
            g = site.setdefault('en_only', {}).setdefault(en, {'cat': cat, 'date': today})
            if cat:
                g['cat'] = cat
        else:
            site.get('en_only', {}).pop(en, None)
    changed = []
    for path, data in ((p, site), (np_, notes)):
        new = json.dumps(data, ensure_ascii=False, indent=1) + '\n'
        if not os.path.isfile(path) or read(path) != new:
            with open(path, 'w', encoding='utf-8', newline='') as f:
                f.write(new)
            changed.append(os.path.relpath(path, repo).replace(os.sep, '/'))
    return changed + site_build(repo)


# ---- 確認用の1ファイル版（Artifact に出して見せる用。広告と計測を外し、画像を埋め込む） ----

def data_uri(path, width):
    from PIL import Image
    im = Image.open(path).convert('RGB')
    im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    buf = io.BytesIO(); im.save(buf, 'JPEG', quality=82, optimize=True)
    return 'data:image/jpeg;base64,' + base64.b64encode(buf.getvalue()).decode()


def preview(s, repo, name):
    s = re.sub(r'<script[^>]*adsbygoogle[^>]*></script>\n?', '', s)
    s = re.sub(r'<script src="/ads/ads\.js"[^>]*></script>\n?', '', s)
    s = re.sub(r'<meta\b[^>]*>\n?', '', s)
    s = re.sub(r'<link rel="(?:preconnect|canonical|alternate)"[^>]*>\n?', '', s)
    s = re.sub(r'<title>.*?</title>', '', s, count=1, flags=re.S)
    s = re.sub(r'src="/((?:en/)?[a-z0-9-]+)/play\.png"', lambda m: 'src="%s"' % data_uri(os.path.join(repo, m.group(1), 'play.png'), 720), s)
    s = re.sub(r'href="/([^"]*)"', lambda m: 'href="%s/%s" target="_blank" rel="noopener"' % (SITE, m.group(1)), s)
    s = s.replace("a.href='/'", "a.href='%s/';a.target='_blank'" % SITE).replace("b.href='/'", "b.href='%s/';b.target='_blank'" % SITE)
    lang = (re.search(r'<html lang="([a-z]+)"', s) or [0, 'ja'])[1]
    s = re.sub(r'<!doctype html>\n?|</?html\b[^>]*>\n?|</?head>\n?|</?body>\n?', '', s, flags=re.I)
    return ('<title>%s</title>\n<meta name="claude:viewport-fit-sides" content="cover">\n'
            '<script>document.documentElement.classList.add("tpDoc");document.documentElement.lang="%s";</script>\n' % (name, lang)) + s


if __name__ == '__main__':
    sys.path.insert(0, HERE)
    a = sys.argv[1:]
    if len(a) >= 3 and a[0] == '--preview':
        repo = a[3] if len(a) > 3 else os.path.dirname(HERE)
        base = 'en/' if a[1].startswith('en/') else ''
        out = preview(read(os.path.join(repo, a[1], 'index.html')), repo, a[1].split('/')[-1] + ' ページ確認')
        os.makedirs(os.path.dirname(os.path.abspath(a[2])), exist_ok=True)
        open(a[2], 'w', encoding='utf-8').write(out)
        print('wrote', a[2], len(out))
    else:
        print(__doc__)
