#!/usr/bin/env python3
"""ゲームページを「ふつうのページ」の形にする（試作）。

usage: python3 _tools/docpage.py <slug> --out <file> [--preview]
  上から サイトのメニュー → ゲーム（今のタイトル画面）→ 遊び方・コツ → 制作ノート → 似たゲーム → フッター。
  「はじめる」を押すと、メニューや文章は消えて、今までと同じ全画面のゲームになる（結果画面も今までどおり）。
  文章は _tools/guides_ja.py（遊び方・コツ）と _tools/notes_ja.py（制作ノート・分類・似たゲーム）。
  --preview は確認用の1ファイル版（広告とアクセス計測を外し、画像を埋め込み、リンクを tapitta.com 向けにする）。

しくみ: <html class="tpDoc"> のあいだだけ、下の CSS がページを縦スクロールの文書にする。
タイトル画面（#title）が hidden になったら tpDoc を外す。外れると追加した要素は全部消え、
#app は元のページと同じ置かれ方に戻る（#tpStage などは display:contents）。
#app の大きさは文書のときも遊ぶときも同じ（100dvh × 最大480px）なので、ゲーム側の作り直しはいらない。
文書のときは #tpStage が上の --tp-h ぶんだけを見せている。
"""
import argparse, base64, html, io, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import guide  # noqa: E402

SITE = 'https://tapitta.com'

CSS = '''<!--tpDocCss:v1--><style>
/* 文書のときの形: メニュー / [ゲーム 480px | 遊び方] / 制作ノート / 似たゲーム / フッター。900px 未満は1列。 */
:root{--tp-bg:#f7f6f2;--tp-ink:#24262b;--tp-muted:#6f7480;--tp-card:#fff;--tp-line:#e3e1da;--tp-accent:#c8402c;--tp-stage:#1f2228}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--tp-bg:#1b1c1f;--tp-ink:#ecebe6;--tp-muted:#a3a7b0;--tp-card:#26282c;--tp-line:#3a3c41;--tp-accent:#ef6a52}
  :root.tpDoc:not([data-theme="light"]){color-scheme:dark}}
:root[data-theme="dark"]{--tp-bg:#1b1c1f;--tp-ink:#ecebe6;--tp-muted:#a3a7b0;--tp-card:#26282c;--tp-line:#3a3c41;--tp-accent:#ef6a52}
:root.tpDoc[data-theme="dark"]{color-scheme:dark}

html:not(.tpDoc) .tpTop,html:not(.tpDoc) .tpIntro,html:not(.tpDoc) .tpBody,html:not(.tpDoc) .tpFoot{display:none}
html:not(.tpDoc) .tpPage,html:not(.tpDoc) .tpLead,html:not(.tpDoc) #tpStage{display:contents}

html.tpDoc,html.tpDoc body{height:auto;min-height:100%}
html.tpDoc body{overflow:visible;background:var(--tp-bg);overscroll-behavior:auto}
.tpTop,.tpIntro,.tpBody{color:var(--tp-ink);font-weight:500;line-height:1.7}
html.tpDoc #tpStage{--tp-h:400px;position:relative;width:100%;max-width:480px;margin:0 auto;height:var(--tp-h);overflow:hidden;background:var(--tp-stage)}
@supports (height:100svh){html.tpDoc #tpStage{--tp-h:clamp(330px,calc(100svh - 200px),440px)}
  html.tpDoc.inx #tpStage{--tp-h:clamp(330px,calc(100svh - 276px),440px)}}
html.tpDoc #app{touch-action:auto}
html.tpDoc #title{bottom:auto;height:var(--tp-h);touch-action:auto}
html.tpDoc.inx #title{padding-bottom:24px}
html.tpDoc #moreGames{display:none}

.tpTop{background:var(--tp-card);border-bottom:1px solid var(--tp-line)}
.tpTop .tpIn{max-width:960px;margin:0 auto;display:flex;align-items:center;justify-content:space-between;gap:12px;min-height:48px;padding-block:6px;padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px))}
.tpLogo{font-family:"Dela Gothic One","Hiragino Sans",sans-serif;font-size:19px;line-height:1;color:var(--tp-ink);text-decoration:none}
.tpTop nav{display:flex;flex-wrap:wrap;justify-content:flex-end;gap:2px 14px;font-size:13px;font-weight:700}
.tpTop nav a{color:var(--tp-ink);text-decoration:none;padding:6px 0}
.tpTop nav a:hover,.tpLogo:hover{color:var(--tp-accent)}
.tpPage{max-width:960px;margin:0 auto}
.tpIntro,.tpBody{-webkit-user-select:text;user-select:text;padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px))}
.tpIntro{padding-block:16px 0;min-width:0}
.tpBody{padding-block:8px 40px}
.tpCrumb{margin:0 0 10px;font-size:12.5px;color:var(--tp-muted)}
.tpCrumb a{color:var(--tp-muted)}
.tpFacts{display:flex;flex-wrap:wrap;gap:6px 18px;margin:0 0 6px;padding:10px 0;border-block:1px solid var(--tp-line);font-size:13px}
.tpFacts div{display:flex;gap:6px}
.tpFacts dt{color:var(--tp-muted);font-weight:700}
.tpFacts dd{margin:0;font-weight:700}
.tpIntro h2,.tpBody h2{font-family:"Dela Gothic One","Hiragino Sans",sans-serif;font-weight:400;font-size:19px;line-height:1.4;margin:26px 0 8px;text-wrap:balance}
.tpBody>section>h2{font-size:22px;margin-top:40px;padding-top:26px;border-top:1px solid var(--tp-line)}
.tpNotes h3{font-size:16px;font-weight:900;line-height:1.5;margin:24px 0 4px}
.tpIntro p,.tpIntro li,.tpBody p,.tpBody li,.tpBody td,.tpBody th{font-size:15px;line-height:1.85}
.tpIntro ol,.tpIntro ul{margin:0;padding-left:1.4em}
.tpIntro li{margin:0 0 6px}
.tpBody p{margin:0 0 10px}
.tpNotes{max-width:680px}
.tpNotes .tpLede{color:var(--tp-muted);font-size:13.5px}
.tpShot{margin:14px 0 4px}
.tpShot img{display:block;width:100%;max-width:100%;height:auto;aspect-ratio:1200/630;object-fit:cover;border-radius:10px;border:1px solid var(--tp-line);background:var(--tp-line)}
.tpShot figcaption{font-size:12.5px;color:var(--tp-muted);margin-top:6px}
.tpRanks{width:100%;border-collapse:collapse;margin:6px 0 0}
.tpRanks th,.tpRanks td{text-align:left;padding:7px 0;border-bottom:1px solid var(--tp-line);vertical-align:top}
.tpRanks th{font-weight:900;padding-right:14px;white-space:nowrap;font-size:14px}
.tpRanks td{color:var(--tp-muted);font-variant-numeric:tabular-nums}
.tpCards{list-style:none;padding:0;margin:14px 0 0;display:grid;gap:16px;grid-template-columns:repeat(auto-fill,minmax(240px,1fr))}
.tpCards a{display:block;height:100%;background:var(--tp-card);border:1px solid var(--tp-line);border-radius:12px;overflow:hidden;color:inherit;text-decoration:none}
.tpCards a:hover{border-color:var(--tp-accent)}
.tpCards img{display:block;width:100%;max-width:100%;height:auto;aspect-ratio:1200/630;object-fit:cover;background:var(--tp-line)}
.tpCards h3{font-size:15px;font-weight:900;line-height:1.45;margin:10px 12px 4px}
.tpCards p{font-size:13px;line-height:1.6;color:var(--tp-muted);margin:0 12px 12px}
.tpMore{margin-top:16px}
.tpMore a{color:var(--tp-accent);font-weight:700}
.tpTop a:focus-visible,.tpIntro a:focus-visible,.tpBody a:focus-visible,.tpFoot a:focus-visible{outline:3px solid var(--tp-accent);outline-offset:2px}
.tpFoot{border-top:1px solid var(--tp-line);font-size:13px;color:var(--tp-muted);font-weight:500;line-height:1.7}
.tpFoot .tpIn{max-width:960px;margin:0 auto;padding-block:16px 28px;padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px))}
.tpFoot nav{display:flex;flex-wrap:wrap;gap:4px 16px;margin-bottom:6px}
.tpFoot a{color:var(--tp-muted)}
html.inx .tpFoot .tpIn{padding-bottom:104px}
@media (min-width:900px){
  html.tpDoc .tpLead{display:grid;grid-template-columns:480px minmax(0,1fr);gap:36px;align-items:start;padding:28px 16px 0}
  html.tpDoc #tpStage{--tp-h:520px;border-radius:16px;margin:0}
  html.tpDoc .tpIntro{padding:0}
  html.tpDoc .tpIntro h2:first-of-type{margin-top:20px}
}
</style><!--/tpDocCss-->'''

# タイトル画面が消えたら（＝遊びはじめたら）文書の形をやめる。戻ってきたら文書に戻す。
JS = '''<script>(function(){
  var d=document.documentElement,t=document.getElementById('title'),st=document.getElementById('tpStage');
  if(!t||!st)return;
  function fit(){if(!d.classList.contains('tpDoc'))return;st.style.removeProperty('--tp-h');if(t.scrollHeight>t.clientHeight+1)st.style.setProperty('--tp-h',t.scrollHeight+'px');}
  function sync(){var doc=!t.hidden;if(doc===d.classList.contains('tpDoc')){fit();return;}
    d.classList.toggle('tpDoc',doc);window.scrollTo(0,0);if(doc)fit();
    try{window.dispatchEvent(new Event('resize'));}catch(e){}}
  new MutationObserver(sync).observe(t,{attributes:true,attributeFilter:['hidden']});
  addEventListener('resize',fit);try{document.fonts.ready.then(fit);}catch(e){}
  sync();
})();</script>'''


def esc(s):
    return html.escape(s, quote=False)


def cards(repo):
    """一覧ページのカード: slug -> (題, 説明)。"""
    s = open(os.path.join(repo, 'index.html'), encoding='utf-8').read()
    out = {}
    for m in re.finditer(r'<li><a href="/([^"/]+)/">\s*<img[^>]*>\s*<h2>(.*?)</h2>\s*<p>(.*?)</p>', s, flags=re.S):
        out[m.group(1)] = (m.group(2), m.group(3))
    return out


def strip(s):
    s = re.sub(r'<!--tpDocCss:v\d+-->.*?<!--/tpDocCss-->\n?', '', s, flags=re.S)
    s = re.sub(r'<!--tpDocTop-->.*?<!--/tpDocTop-->\n?', '', s, flags=re.S)
    s = re.sub(r'<!--tpDocBody-->.*?<!--/tpDocBody-->\n?', '', s, flags=re.S)
    s = re.sub(r'(<html\b[^>]*?) class="tpDoc"', r'\1', s)
    return s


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


def apply(s, slug, g, n, card):
    s = strip(guide.strip(s))
    top = ('<!--tpDocTop--><header class="tpTop"><div class="tpIn"><a class="tpLogo" href="/">tapitta</a>'
           '<nav aria-label="サイトメニュー"><a href="/">ゲーム一覧</a><a href="/#category">カテゴリ</a><a href="/about/">サイトについて</a></nav></div></header>\n'
           '<main class="tpPage"><div class="tpLead"><div id="tpStage"><!--/tpDocTop-->\n')
    b = ['<!--tpDocBody--></div>\n<div class="tpIntro">']
    b.append(f'<p class="tpCrumb"><a href="/">ゲーム一覧</a> › <a href="/#category">{esc(n["cat"])}のゲーム</a></p>')
    b.append('<dl class="tpFacts">' + ''.join(f'<div><dt>{esc(k)}</dt><dd>{esc(v)}</dd></div>' for k, v in n['facts']) + '</dl>')
    b.append('<h2>遊び方</h2><ol>' + ''.join(f'<li>{esc(x)}</li>' for x in g['play']) + '</ol>')
    b.append('<h2>うまくいくコツ</h2><ul>' + ''.join(f'<li>{esc(x)}</li>' for x in g['tips']) + '</ul>')
    b.append('</div></div>\n<div class="tpBody">')
    b.append('<section class="tpNotes"><h2>制作ノート</h2>'
             '<p class="tpLede">このゲームを作ったときに決めたことと、試した数字の記録です。</p>')
    b.append(f'<figure class="tpShot"><img src="/{slug}/play.png" alt="{html.escape(n["shot"])}" width="1200" height="630" loading="lazy">'
             f'<figcaption>{esc(n["shot_cap"])}</figcaption></figure>')
    for head, paras in n['notes']:
        b.append(f'<h3>{esc(head)}</h3>' + ''.join(f'<p>{esc(x)}</p>' for x in paras))
    if n.get('ranks'):
        head, rows = n['ranks']
        b.append(f'<h3>{esc(head)}</h3><table class="tpRanks"><tbody>'
                 + ''.join(f'<tr><th scope="row">{esc(a)}</th><td>{esc(c)}</td></tr>' for a, c in rows) + '</tbody></table>')
    b.append('</section>')
    b.append(f'<section class="tpRel"><h2>{esc(n["rel_head"])}</h2><ul class="tpCards">')
    for r in n['related']:
        t, p = card[r]
        b.append(f'<li><a href="/{r}/"><img src="/{r}/play.png" alt="" width="1200" height="630" loading="lazy"><h3>{t}</h3><p>{p}</p></a></li>')
    b.append('</ul><p class="tpMore"><a href="/">ゲーム一覧を見る</a></p></section>')
    b.append('</div></main>\n<footer class="tpFoot"><div class="tpIn"><nav aria-label="フッター"><a href="/">ゲーム一覧</a>'
             '<a href="/about/">このサイトについて・お問い合わせ</a><a href="/privacy/">プライバシーポリシー</a>'
             '<a href="/en/" lang="en">English</a></nav>© 2026 kzaaa00</div></footer>\n' + JS + '<!--/tpDocBody-->')
    a, z = app_span(s)
    s = s[:a] + top + s[a:z] + '\n' + ''.join(b) + s[z:]
    s = s.replace('</head>', CSS + '\n</head>', 1)
    s = re.sub(r'<html\b([^>]*)>', lambda m: f'<html{m.group(1)} class="tpDoc">', s, count=1)
    return s


def data_uri(path, width):
    from PIL import Image
    im = Image.open(path).convert('RGB')
    im = im.resize((width, round(im.height * width / im.width)), Image.LANCZOS)
    buf = io.BytesIO(); im.save(buf, 'JPEG', quality=82, optimize=True)
    return 'data:image/jpeg;base64,' + base64.b64encode(buf.getvalue()).decode()


def preview(s, repo, name):
    """確認用の1ファイル版。<html>/<head>/<body> のタグを外し、外のファイルを読まない形にする。"""
    s = re.sub(r'<script[^>]*adsbygoogle[^>]*></script>\n?', '', s)
    s = re.sub(r'<script src="/ads/ads\.js"[^>]*></script>\n?', '', s)
    s = re.sub(r'<meta\b[^>]*>\n?', '', s)
    s = re.sub(r'<link rel="preconnect"[^>]*>\n?', '', s)
    s = re.sub(r'<title>.*?</title>', '', s, count=1, flags=re.S)
    s = re.sub(r'src="/([a-z0-9-]+)/play\.png"',
               lambda m: f'src="{data_uri(os.path.join(repo, m.group(1), "play.png"), 720)}"', s)
    s = re.sub(r'href="/([^"]*)"', lambda m: f'href="{SITE}/{m.group(1)}" target="_blank" rel="noopener"', s)
    s = s.replace("a.href='/'", f"a.href='{SITE}/';a.target='_blank'").replace("b.href='/'", f"b.href='{SITE}/';b.target='_blank'")
    s = re.sub(r'<!doctype html>\n?|</?html\b[^>]*>\n?|</?head>\n?|</?body>\n?', '', s, flags=re.I)
    head = (f'<title>{name}</title>\n<meta name="claude:viewport-fit-sides" content="cover">\n'
            '<script>document.documentElement.classList.add("tpDoc");document.documentElement.lang="ja";</script>\n')
    return head + s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('slug'); ap.add_argument('--out', required=True)
    ap.add_argument('--preview', action='store_true'); ap.add_argument('--repo', default=REPO)
    a = ap.parse_args()
    g = guide.load('guides_ja').G[a.slug]
    n = guide.load('notes_ja').N[a.slug]
    s = open(os.path.join(a.repo, a.slug, 'index.html'), encoding='utf-8').read()
    out = apply(s, a.slug, g, n, cards(a.repo))
    if a.preview:
        out = preview(out, a.repo, 'つり革ページ試作')
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    open(a.out, 'w', encoding='utf-8').write(out)
    print('wrote', a.out, len(out))


if __name__ == '__main__':
    main()
