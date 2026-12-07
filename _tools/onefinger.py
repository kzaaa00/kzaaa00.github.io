#!/usr/bin/env python3
"""同時押しの対策（12/7 こうへい「同時押しは、なんか対策しておいた方がよくない？…4本同時に押しても4回としてカウントされる」）。

ゲームのページの head に小さな script を1つ入れる。中身:
- 指が1本でも画面に触れている間は、ほかの指の pointerdown・touchstart・click などを、ゲームに届く前に止める
  （window の capture で一番先に受けるので、ゲーム側は何も変えなくてよい）。全部の指が離れたら、次の1本がまた数えられる。
- PC の Space・Enter は、押しっぱなしの連打（キーリピート）と、2つ同時押しを1回にする。
- マウスはそのまま。

usage:
  python3 -I onefinger.py <フォルダ> [...]   その下のゲームのページ（*/index.html）に入れる（何度実行しても同じ）。
  python3 -I onefinger.py --check <ファイル> [...]   入っていないページを出す（入っていなければ終了コード 1）。
ほかの道具からは ensure(html文) を使う。入れる場所は <meta name="viewport"> の直後（無ければ <head> の直後）。
中身を変えるときは v の数字を上げる（古い版は ensure が入れ替える）。正本は x-posts/_stock/onefinger.py。
各リポジトリの _tools/onefinger.py は写し（そろえておく）。
"""
import os
import re
import sys

MARK = 'onefinger:v1'
SNIPPET = "<script>/*onefinger:v1 (12/7) One finger at a time: while a finger is on the screen, other fingers do nothing until every finger is lifted; a held Space/Enter does not repeat and two of them do not count twice. Keep this first in the head.*/(function(){var W=window,bad={},tp=null,kd=null;function st(e){e.stopImmediatePropagation();if(e.cancelable)e.preventDefault()}function on(t,f,p){W.addEventListener(t,f,{capture:true,passive:!!p})}on('pointerdown',function(e){if(e.pointerType==='mouse')return;if(e.isPrimary){bad={};return}bad[e.pointerId]=1;st(e)});['pointermove','pointerup','pointercancel','pointerover','pointerout','pointerenter','pointerleave','gotpointercapture','lostpointercapture','click','auxclick','contextmenu'].forEach(function(t){on(t,function(e){if(e.pointerType&&e.pointerType!=='mouse'&&bad[e.pointerId]){e.stopImmediatePropagation();if(t!=='pointermove'&&e.cancelable)e.preventDefault()}})});on('touchstart',function(e){if(e.touches.length===e.changedTouches.length){tp=e.changedTouches[0].identifier;return}st(e)});function mv(e){for(var i=0;i<e.changedTouches.length;i++)if(e.changedTouches[i].identifier===tp)return;st(e)}on('touchmove',mv);on('touchend',function(e){mv(e);if(!e.touches.length)tp=null});on('touchcancel',function(e){mv(e);if(!e.touches.length)tp=null});function ky(c){return c==='Space'||c==='Enter'||c==='NumpadEnter'}on('keydown',function(e){if(!ky(e.code))return;if(e.repeat||(kd&&kd!==e.code)){st(e);return}kd=e.code});on('keyup',function(e){if(e.code===kd)kd=null});on('blur',function(){kd=null})})();</script>"
OLD = re.compile(r'<script>/\*onefinger:v\d+.*?</script>\n?', re.S)
VIEWPORT = re.compile(r'<meta name="viewport"[^>]*>\n?')
SKIP_DIRS = {'about', 'privacy', 'category', 'ads', '_tools', '_parts', '.git', 'node_modules'}


def has(s):
    return MARK in s


def ensure(s):
    """ページの文 s に対策の script を入れた文を返す（入っていればそのまま、古い版なら入れ替える）。"""
    line = SNIPPET + '\n'
    if OLD.search(s):
        return OLD.sub(lambda m: line, s, count=1)
    m = VIEWPORT.search(s)
    if m:
        end = m.end()
        if not s[m.start():end].endswith('\n'):
            line = '\n' + SNIPPET
        return s[:end] + line + s[end:]
    m = re.search(r'<head[^>]*>\n?', s, re.I)
    if not m:
        return s
    return s[:m.end()] + line + s[m.end():]


def is_game(s):
    """入れる先: 指やキーで遊ぶページ（addEventListener があって <canvas か button があるもの）。"""
    return 'addEventListener(' in s and ('<canvas' in s or '<button' in s or '<svg' in s)


def pages(root):
    for d, dirs, names in os.walk(root):
        dirs[:] = sorted(x for x in dirs if x not in SKIP_DIRS and not x.startswith('.'))
        rel = os.path.relpath(d, root)
        if rel == '.' or rel == 'en':   # トップの一覧は入れない
            continue
        if 'index.html' in names:
            yield os.path.join(d, 'index.html')


def main(argv):
    if argv[:1] == ['--check']:
        bad = [p for p in argv[1:] if not has(open(p, encoding='utf-8').read())]
        for p in bad:
            print('入っていない: ' + p)
        return 1 if bad else 0
    for root in argv or ['.']:
        for p in pages(root):
            s = open(p, encoding='utf-8').read()
            if not is_game(s):
                continue
            new = ensure(s)
            if new != s:
                with open(p, 'w', encoding='utf-8', newline='') as f:
                    f.write(new)
                print('入れた: ' + os.path.relpath(p, root))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
