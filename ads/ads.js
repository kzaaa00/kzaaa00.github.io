/* tapitta の広告枠（全ページ共通）。
   広告会社を変えるときは、下の SLOTS だけ直せばよい（ゲームの HTML は触らない）。
   - result: ゲームの結果画面、「もう一回」「Xで共有」の下（「画像を保存」「ほかのゲームで遊ぶ」より上）
   - list:   一覧ページ、6本目のあと
   各枠の値:
     null                                    … 広告なし
     {type:'admax',   id:'忍者AdMaxの広告枠ID'}
     {type:'imobile', pid:1, mid:2, asid:3}   … i-mobile の広告スポット
     {type:'adsense', slot:'AdSenseの広告ユニットID'}
     [ {...}, {...} ]                         … 配列なら表示のたびにどれか1つ（併用・比較用）
   遊んでいる最中は出さない。結果画面が開くたびに読み込み直す（AdMax・i-mobile。AdSense は最初の1回だけ）。 */
(function () {
  var ADMAX_RESULT = { type: 'admax', id: 'eb89faf517e68b4d7d00f6f53c60414c' };  // 忍者AdMax「tapitta結果画面」
  var ADMAX_LIST   = { type: 'admax', id: '5c6f97434182620655874aee677c16c6' };  // 忍者AdMax「tapitta一覧ページ」
  // i-mobile の枠。fallback は i-mobile に出す広告がなかったときに代わりに出す AdMax の枠ID。
  var IMOBILE_RESULT = { type: 'imobile', pid: 85815, mid: 598917, asid: 1955100, fallback: ADMAX_RESULT.id }; // i-mobile「tapitta結果画面」
  var IMOBILE_LIST   = { type: 'imobile', pid: 85815, mid: 598917, asid: 1955101, fallback: ADMAX_LIST.id };   // i-mobile「tapitta一覧ページ」
  // 日本語版は AdMax のみ（12/1 本人の判断）。11/30〜12/1 に AdMax 4/5・i-mobile 1/5 で併用したが、
  // 広告を出した回あたりの収益は両社ほぼ同じで、i-mobile は支払い最低額 3,000円に届く前に AdSense へ移る見込みのため。
  // i-mobile に戻すときは、配列に IMOBILE_RESULT / IMOBILE_LIST を足す（配列なら表示のたびにどれか1つを選ぶ。i-mobile が空なら AdMax）。
  var SLOTS = {
    result: ADMAX_RESULT,
    list:   ADMAX_LIST
  };
  // 画面の下に貼りつく広告（12/9 本人の依頼で、遊ばれていないゲームで試す）。結果画面が出ている間だけ出す（遊んでいる間は出さない）。
  // id が空のあいだは何も出さない。AdMax の「スマホ 320×50」の枠（ふつうのバナー。AdMax 側のオーバーレイ設定は使わない）の ID を入れる。
  // 試すゲームを増やすときは STICKY_PAGES に足す。やめるときは id を '' にする。
  var STICKY = { type: 'admax', id: '19c43dde1f7f25ffa73da591748cd2b6' };  // 忍者AdMax「tapitta下固定」（スマホ 320×50）
  var STICKY_PAGES = /^\/(koppu)\//;
  // 英語版（/en/ 以下）の枠。i-mobile は日本向けなので、AdSense の審査が通るまでは AdMax。
  // AdSense の審査が通ったら ADSENSE_OK を true にするだけで、英語版は AdSense に切り替わる。
  var ADSENSE_OK = false;
  var ADSENSE_EN_RESULT = { type: 'adsense', slot: '7190462288' };  // AdSense「tapitta-en-result」
  var ADSENSE_EN_LIST   = { type: 'adsense', slot: '3812782067' };  // AdSense「tapitta-en-list」
  var SLOTS_EN = {
    result: ADSENSE_OK ? ADSENSE_EN_RESULT : ADMAX_RESULT,
    list:   ADSENSE_OK ? ADSENSE_EN_LIST : ADMAX_LIST
  };
  var EN = /^\/en\//.test(location.pathname);
  if (EN) SLOTS = SLOTS_EN;
  var AD_LABEL = EN ? 'Advertisement' : '広告';
  var ADSENSE_CLIENT = 'ca-pub-2540616238933875';
  var NO_ADS = /\/(ai-tegara-binta|ronten-binta|potechi)\//;

  // X アプリの中のブラウザでは、結果画面の上の余白を詰める（12/9 本人の依頼。広告もその分上に上がる）。
  // 各ゲームは上に「10〜18px＋画面上の切り欠きの分（safe-area）」をあけているが、X アプリの中では
  // ページが切り欠きより下から始まるのに切り欠きの分も足されて、上に約50pxのすき間ができていた。
  // X アプリの中（html.inx）だけ、上は 10px にする。戻すときはこの5行を消す。
  if (document.documentElement.classList.contains('inx')) {
    var inxTop = document.createElement('style'); inxTop.id = 'tpInxTop';
    inxTop.textContent = 'html.inx #result{padding-top:10px!important}';
    document.head.appendChild(inxTop);
  }

  // アクセス計測（GoatCounter、Cookieなし）。ページ表示と、広告の表示・タップの目安を数える。
  var GC = 'https://tapitta.goatcounter.com/count';
  var gcQueue = [];
  function track(name) {
    var ev = { path: name, title: location.pathname, event: true };
    if (window.goatcounter && window.goatcounter.count) window.goatcounter.count(ev); else gcQueue.push(ev);
  }
  (function () {
    if (!/tapitta\.com$/.test(location.hostname)) return;   // 手元での確認は数えない
    var sc = document.createElement('script');
    sc.async = true; sc.src = 'https://gc.zgo.at/count.js'; sc.setAttribute('data-goatcounter', GC);
    sc.onload = function () {
      var t = setInterval(function () {
        if (!window.goatcounter || !window.goatcounter.count) return;
        clearInterval(t);
        while (gcQueue.length) window.goatcounter.count(gcQueue.shift());
      }, 200);
    };
    document.head.appendChild(sc);
  })();
  // 広告の中（別サイトの枠）をタップしてページから離れたら「タップの目安」として数える
  window.addEventListener('blur', function () {
    setTimeout(function () {
      var a = document.activeElement;
      if (a && a.tagName === 'IFRAME') {
        var w = a.closest && a.closest('.tpAd,.tpSticky');
        if (w) track('ad-tap-' + w.getAttribute('data-slot'));
      }
    }, 0);
  });

  // i-mobile が空で AdMax に切り替えた回数（小窓から知らせが来る）
  window.addEventListener('message', function (ev) {
    if (ev.origin !== location.origin || !ev.data || ev.data.tpAdFallback !== 'admax') return;
    var fs = document.querySelectorAll('.tpAd iframe');
    for (var i = 0; i < fs.length; i++) if (fs[i].contentWindow === ev.source) {
      track('ad-fallback-' + fs[i].closest('.tpAd').getAttribute('data-slot'));
    }
  });

  // ゲームの中の計測：ページを開いた人のうち、何人が始めて、結果まで行き、もう一回・共有を押したか（ゲームごと）。
  // ボタンと結果画面の id は全ゲーム共通（#startBtn・#result・#retry・#shareX）なので、ここだけで全部に効く。
  // 数が増えすぎないよう、1回のページ表示につき「始めた・結果が出た・もう一回」は最初の1回だけ数える（共有は押すたび）。
  // GoatCounter では play-start-<ゲーム名>・play-result-…・play-retry-…・play-share-… の名前で出る（英語版は en-<ゲーム名>）。
  // ここで何か起きても広告とゲームには影響しないよう、全体を try で囲む。
  try { (function () {
    var slug = location.pathname.replace(/index\.html$/, '').replace(/^\/|\/$/g, '').replace(/\//g, '-');
    if (!slug) return;                                        // 一覧ページは対象外
    var once = {};
    function hit(kind, every) {
      try {
        if (!every) { if (once[kind]) return; once[kind] = true; }
        track('play-' + kind + '-' + slug);
      } catch (e) {}
    }
    var IDS = { startBtn: 'start', retry: 'retry', shareX: 'share' };
    document.addEventListener('click', function (e) {
      var b = e.target && e.target.closest && e.target.closest('#startBtn,#retry,#shareX');
      if (b) hit(IDS[b.id], b.id === 'shareX');
    }, true);
    function watch() {
      var result = document.getElementById('result');
      if (!result || !document.getElementById('startBtn')) return;   // ゲームのページだけ
      function check() { if (!result.hidden) hit('result'); }
      new MutationObserver(check).observe(result, { attributes: true, attributeFilter: ['hidden'] });
      check();
    }
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', watch); else watch();
  })(); } catch (e) {}

  if (NO_ADS.test(location.pathname)) return;

  function pick(v) { return Array.isArray(v) ? v[Math.floor(Math.random() * v.length)] : v; }

  function style() {
    if (document.getElementById('tpAdStyle')) return;
    var s = document.createElement('style'); s.id = 'tpAdStyle';
    s.textContent = '.tpAd{margin:28px auto 8px;text-align:center;width:100%;max-width:336px}' +
      '.tpAd small{display:block;font-size:10px;letter-spacing:.1em;color:#8a8f99;margin-bottom:4px}' +
      '.tpAd .tpAdBox{min-height:250px;display:flex;align-items:center;justify-content:center}' +
      // 結果画面のボタンの列の中に置くとき。上のボタンとは 12+16=28px、下のボタンとは 20+12=32px あける（誤タップ防止）
      '.btns .tpAdHost{width:100%}.btns .tpAdHost .tpAd{margin:16px auto 20px}' +
      // 画面の下に貼りつく広告。X アプリの中では、下に X の「×・URL・再読み込み」のバー（約65px）があり、その上に出すと
      // 「もう一回」「Xで共有」に重なる（誤タップのもと）ので、画面の上に貼りつける（結果画面の中身はその分下げる）
      '.tpSticky{position:fixed;left:0;right:0;bottom:0;z-index:9000;display:flex;justify-content:center;align-items:center;' +
      'padding:4px 0 calc(4px + env(safe-area-inset-bottom,0px));background:rgba(255,255,255,.96);box-shadow:0 -2px 8px rgba(0,0,0,.15)}' +
      'html.inx .tpSticky{top:0;bottom:auto;padding:4px 0;box-shadow:0 2px 8px rgba(0,0,0,.15)}' +
      'html.inx .tpSticky .tpStickyX{top:auto;bottom:-14px}' +
      '.tpSticky[hidden]{display:none}' +
      '.tpSticky small{position:absolute;left:6px;top:2px;font-size:9px;color:#8a8f99;letter-spacing:.1em}' +
      '.tpSticky .tpStickyX{position:absolute;right:4px;top:-14px;width:28px;height:28px;border-radius:50%;border:0;background:#5a5f69;color:#fff;font:700 15px/28px sans-serif;padding:0;cursor:pointer;box-shadow:0 1px 3px rgba(0,0,0,.3)}' +
      // 広告に隠れないよう、結果画面の下をその分あける
      '#result.tpHasSticky{padding-bottom:calc(86px + 62px)!important}' +
      'html.inx #result.tpHasSticky{padding-top:72px!important;padding-bottom:86px!important}';
    document.head.appendChild(s);
  }

  function load(src) {
    if (document.querySelector('script[src="' + src + '"]')) return;
    var sc = document.createElement('script'); sc.async = true; sc.src = src; sc.charset = 'utf-8';
    document.head.appendChild(sc);
  }

  // 広告を1つ描く。refresh=true の枠は、呼ぶたびに中身を新しい広告に入れ替える。
  function render(host, cfg, name) {
    cfg = pick(cfg);
    if (!cfg || !host) return;
    style();
    var wrap = host.querySelector('.tpAd');
    if (wrap) {
      if (!canRefresh(cfg)) return;          // AdSense は勝手に入れ替えない
      wrap.lastChild.innerHTML = '';
    } else {
      wrap = document.createElement('div'); wrap.className = 'tpAd'; wrap.setAttribute('data-slot', name);
      wrap.innerHTML = '<small>' + AD_LABEL + '</small><div class="tpAdBox"></div>';
      host.appendChild(wrap);
    }
    track('ad-show-' + name);
    track('ad-show-' + name + '-' + cfg.type);   // 広告会社ごとの表示回数（単価の比較用）
    var box = wrap.lastChild;
    if (cfg.type === 'admax' || cfg.type === 'imobile') {
      // 小窓（同じサイトのページ）の中で読み込むので、毎回まっさらな広告になる
      var f = document.createElement('iframe');
      f.src = frameSrc(cfg);
      f.title = AD_LABEL; f.width = 300; f.height = 250; f.scrolling = 'no'; f.loading = 'eager';
      f.style.cssText = 'border:0;display:block;width:300px;height:250px;overflow:hidden';
      box.appendChild(f);
    } else if (cfg.type === 'adsense') {
      var a = document.createElement('ins');
      a.className = 'adsbygoogle'; a.style.cssText = 'display:inline-block;width:300px;height:250px';
      a.setAttribute('data-ad-client', ADSENSE_CLIENT); a.setAttribute('data-ad-slot', cfg.slot);
      box.appendChild(a);
      load('https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=' + ADSENSE_CLIENT);
      (window.adsbygoogle = window.adsbygoogle || []).push({});
    }
  }
  function canRefresh(cfg) { return cfg.type === 'admax' || cfg.type === 'imobile'; }
  function frameSrc(cfg) {
    return '/ads/frame.html?' + (cfg.type === 'admax' ? 'admax=' + cfg.id : 'imobile=' + cfg.pid + '-' + cfg.mid + '-' + cfg.asid + (cfg.fallback ? '&fallback=' + cfg.fallback : ''));
  }

  // 結果画面の広告を早く出すための下準備（12/9 本人の「広告が出るまでタイムラグがある」への対応）。
  // 前は結果画面が開いてから「広告の小窓 → 広告会社のスクリプト（別サイト・転送つき）→ 広告の問い合わせ → 広告の中身」を
  // 順番に初めて取りに行っていたので、特に1回目は、広告会社のサーバーとの接続を作るところから待っていた。
  // ゲームのページを開いて少したったら、広告会社のサーバーへ先につないでおき、小窓とスクリプトだけ先に取っておく（ブラウザのキャッシュに入る）。
  // 広告そのもの（問い合わせ・表示）は今までどおり結果画面が開いてからなので、見えない所で広告が表示されることはない。
  // やめるときは、init() の中の warmSoon(...) の行を消す。
  var WARM_HOSTS = {
    admax:   { conn: ['https://adm.shinobi.jp', 'https://admax.cnobi.jp'], dns: ['https://dmp.im-apps.net', 'https://sync.shinobi.jp'], js: 'https://adm.shinobi.jp/st/t.js' },
    imobile: { conn: ['https://imp-adedge.i-mobile.co.jp'], dns: [], js: 'https://imp-adedge.i-mobile.co.jp/script/v1/spot.js?20220104' }
  };
  var warmed = false;
  function warm(cfgs) {
    if (warmed) return; warmed = true;
    var done = {};
    function link(rel, href) {
      if (done[rel + href]) return; done[rel + href] = 1;
      var l = document.createElement('link'); l.rel = rel; l.href = href; document.head.appendChild(l);
    }
    function get(url, cross) {
      if (done[url] || !window.fetch) return; done[url] = 1;
      // 広告会社のスクリプトは、小窓の <script> と同じ形（no-cors・Cookie つき）で取ると、あとでキャッシュがそのまま使われる
      try { fetch(url, cross ? { mode: 'no-cors', credentials: 'include' } : {}).catch(function () {}); } catch (e) {}
    }
    var all = [];
    cfgs.forEach(function (c) { all = all.concat(Array.isArray(c) ? c : [c]); });
    all.forEach(function (cfg) {
      if (!cfg || !canRefresh(cfg)) return;
      get(frameSrc(cfg), false);
      var kinds = cfg.type === 'imobile' && cfg.fallback ? ['imobile', 'admax'] : [cfg.type];
      kinds.forEach(function (k) {
        var h = WARM_HOSTS[k];
        h.conn.forEach(function (u) { link('preconnect', u); });
        h.dns.forEach(function (u) { link('dns-prefetch', u); });
        get(h.js, true);
      });
    });
  }
  function warmSoon(cfgs) {
    // ゲームの読み込みのじゃまをしないよう、ページの読み込みが終わってから
    function go() { setTimeout(function () { warm(cfgs); }, 300); }
    if (document.readyState === 'complete') go(); else window.addEventListener('load', go);
    // 読み込みの終わりより先に「はじめる」が押されたら、そこで始める
    document.addEventListener('click', function (e) {
      if (e.target && e.target.closest && e.target.closest('#startBtn')) warm(cfgs);
    }, true);
  }

  // 画面の下に貼りつく広告。結果画面が開くたびに新しい広告に入れ替える。×で閉じたら、そのページを開いている間は出さない。
  var sticky = null, stickyClosed = false;
  function showSticky(result) {
    if (!STICKY.id || !STICKY_PAGES.test(location.pathname) || stickyClosed) return;
    style();
    if (!sticky) {
      sticky = document.createElement('div'); sticky.className = 'tpSticky'; sticky.setAttribute('data-slot', 'sticky');
      sticky.innerHTML = '<small>' + AD_LABEL + '</small><div class="tpStickyBox"></div>' +
        '<button type="button" class="tpStickyX" aria-label="' + (EN ? 'Close ad' : '広告を閉じる') + '">×</button>';
      document.body.appendChild(sticky);
      sticky.lastChild.addEventListener('click', function () {
        stickyClosed = true; hideSticky(result); track('ad-close-sticky');
      });
    }
    var box = sticky.querySelector('.tpStickyBox'); box.innerHTML = '';
    var f = document.createElement('iframe');
    f.src = frameSrc(STICKY);
    f.title = AD_LABEL; f.width = 320; f.height = 50; f.scrolling = 'no'; f.loading = 'eager';
    f.style.cssText = 'border:0;display:block;width:320px;height:50px;overflow:hidden';
    box.appendChild(f);
    sticky.hidden = false;
    result.classList.add('tpHasSticky');
    track('ad-show-sticky');
  }
  function hideSticky(result) {
    if (sticky) { sticky.hidden = true; sticky.querySelector('.tpStickyBox').innerHTML = ''; }
    if (result) result.classList.remove('tpHasSticky');
  }

  function init() {
    // 一覧ページ
    var list = document.getElementById('adList');
    if (list) render(list, SLOTS.list, 'list');
    // ゲームの結果画面：開くたびに広告を読み直す（遊び直すと新しい広告）
    var result = document.getElementById('result');
    var btns = result && result.querySelector('.btns');
    if (!btns || !SLOTS.result) return;
    warmSoon([SLOTS.result, STICKY.id && STICKY_PAGES.test(location.pathname) ? STICKY : null]);
    var host = null, shown = false;
    function check() {
      if (result.hidden) { shown = false; hideSticky(result); return; }
      if (shown) return;
      shown = true;
      showSticky(result);
      if (!host) {
        host = document.createElement('div'); host.className = 'tpAdHost';
        // 12/7 本人の判断で少し上に寄せた：前はボタンの列の一番下で、スマホでは広告がスクロールしないと見えなかった。
        // 今は主なボタン（もう一回・Xで共有のうち後ろの方）のすぐ下。ボタンとの間は上の style() であける。
        var main = btns.querySelectorAll('#retry,#shareX,#jkShare');   // jkShare: ドミノなどの「Xで共有／引用で共有」の横並び
        var anchor = main.length ? main[main.length - 1] : null;
        if (anchor) anchor.parentNode.insertBefore(host, anchor.nextSibling);
        else btns.parentNode.insertBefore(host, btns.nextSibling);
      }
      render(host, SLOTS.result, 'result');
    }
    new MutationObserver(check).observe(result, { attributes: true, attributeFilter: ['hidden'] });
    check();
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
})();
