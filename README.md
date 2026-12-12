# kzaaa00.github.io

トップページ（ゲーム一覧）: `index.html`。ゲームを足したら `index.html` の一覧にも1枚足す（ai-tegara-binta・ronten-binta・potechi は一覧に出さない）。
各ゲームには `_parts/moregames.html`（タイトル画面の左上「‹ 他のゲーム」と結果画面の「ほかのゲームで遊ぶ」）を `</body>` の直前に貼る。
ゲームのページは「サイトのメニュー → ゲーム（タイトル画面）→ 遊び方・うまくいくコツ → 制作ノート（あれば）→ 同じカテゴリのゲーム → フッター」の形（AdSense の審査で「有用性の低いコンテンツ」と判断されないため。12/6〜）。「はじめる」を押すと、今までと同じ全画面のゲームになる。
この形は `python3 _tools/guide.py` を実行すると全ページにかかる（何度実行しても同じ。中身は `_tools/pages.py`）。ゲームの中身（`#app` と script）は変えない。
- 遊び方・コツ・このゲームについて: `_tools/guides_ja.py`・`_tools/guides_en.py`
- カテゴリ・公開日・英語版との対応: `_tools/site.json`（カテゴリのページ `/category/` もここから作る）
- 制作ノート: `_tools/notes_ja.json`（実際の制作記録から書く。一般的な豆知識や、どのゲームにも言える文は書かない。AI でまとめて書いた一般的な記事は審査で逆効果なので入れない）
- 新作は公開スクリプト（x-posts/_stock/tapitta/publish.py）が、上の3つに足して `guide.py` と同じ作り直しをする。手で足したときは `python3 _tools/guide.py` を実行する。英語版を build_en.py で作り直したあとも実行する。
- 工房のキットには、今までどおり「タイトル画面の中に遊び方が入った形」（`guide.apply()`）で入れる。
中身のない補助ページ（omakase・potechi・ai-tegara-binta・ronten-binta）は `noindex` にして sitemap.xml に入れない。
AdSense のタグ（head の adsbygoogle.js）は、文章のあるページだけに入れる（omakase・ads/frame.html・広告なしのゲームには入れない）。`sitemap.xml` にもページを足す。
ほかに `about/`（このサイトについて・お問い合わせ）と `privacy/`（プライバシーポリシー）。

- [ai-tegara-binta](https://tapitta.com/ai-tegara-binta/)
- [kidoku](https://tapitta.com/kidoku/)
- [yugiri](https://tapitta.com/yugiri/)
- [renji](https://tapitta.com/renji/)
- [omakase](https://tapitta.com/omakase/)
- [shotoku](https://tapitta.com/shotoku/)
- [natto](https://tapitta.com/natto/)
- [jidoudoa](https://tapitta.com/jidoudoa/)
- [tape](https://tapitta.com/tape/)
- [tamago](https://tapitta.com/tamago/)
- [hanketsu](https://tapitta.com/hanketsu/)
- [label](https://tapitta.com/label/)
- [tsurikawa](https://tapitta.com/tsurikawa/)
- [hamigaki](https://tapitta.com/hamigaki/)
- [onigiri](https://tapitta.com/onigiri/)
- [kaisatsu](https://tapitta.com/kaisatsu/)
- [koppu](https://tapitta.com/koppu/)
- [potechi](https://tapitta.com/potechi/)
- [penguin](https://tapitta.com/penguin/)
- [orca](https://tapitta.com/orca/)
- [yuuhi](https://tapitta.com/yuuhi/)
- [ketchup](https://tapitta.com/ketchup/)
- [nenrei](https://tapitta.com/nenrei/)
- [tissue](https://tapitta.com/tissue/)
- [kakinotane](https://tapitta.com/kakinotane/)
- [shampoo](https://tapitta.com/shampoo/)
- [mochi](https://tapitta.com/mochi/)
- [nemurineko](https://tapitta.com/nemurineko/)
- [strawbukuro](https://tapitta.com/strawbukuro/)
- [curtain](https://tapitta.com/curtain/)
- [nekoball](https://tapitta.com/nekoball/)
- [soujiki](https://tapitta.com/soujiki/)
- [kobukuro](https://tapitta.com/kobukuro/)
- [pizza](https://tapitta.com/pizza/)
- [kagi](https://tapitta.com/kagi/)
- [mayuge](https://tapitta.com/mayuge/)
- [mikan](https://tapitta.com/mikan/)
- [necktie](https://tapitta.com/necktie/)
- [jump](https://tapitta.com/jump/)
- [maegami](https://tapitta.com/maegami/)
- [film](https://tapitta.com/film/)
- [isu](https://tapitta.com/isu/)
- [chiritori](https://tapitta.com/chiritori/)
- [domino](https://tapitta.com/domino/)
- [mezamashi](https://tapitta.com/mezamashi/)
- [butsuri-janken](https://tapitta.com/butsuri-janken/)
- [kutsushita](https://tapitta.com/kutsushita/)
- [ryu-no-hige](https://tapitta.com/ryu-no-hige/)
- [shuttle](https://tapitta.com/shuttle/)
- [wasabi](https://tapitta.com/wasabi/)
- [gikkuri](https://tapitta.com/gikkuri/)
- [koyubi](https://tapitta.com/koyubi/)
- [sune](https://tapitta.com/sune/)
- [meiro](https://tapitta.com/meiro/)
- [baketsu](https://tapitta.com/baketsu/)
- [fumuna](https://tapitta.com/fumuna/)
- [zuzu](https://tapitta.com/zuzu/)
- [tobioki](https://tapitta.com/tobioki/)
- [kao](https://tapitta.com/kao/)
- [hanme](https://tapitta.com/hanme/)
- [ojigi](https://tapitta.com/ojigi/)
- [poribukuro](https://tapitta.com/poribukuro/)
- [kamihikouki](https://tapitta.com/kamihikouki/)

## 英語版（/en/）

海外向けの英語版は `en/` 以下（https://tapitta.com/en/）。一覧 `en/index.html`、`en/about/`、`en/privacy/`。
各ゲームの `en/<slug>/index.html` は日本語版から自動で作る（手で直さない）。作り方と文言は共有フォルダの `x-posts/game/en/`:
`python3 build_en.py <このリポジトリ>` で日本語版の index.html に英語の文言（`strings_<slug>.py`）を当てて書き出す。日本語版を直したら作り直す。
広告は `ads/ads.js` の `SLOTS_EN`（今は日本語版と同じ枠）。

- [ketchup](https://tapitta.com/en/ketchup/)（日本語版 ketchup）
- [label](https://tapitta.com/en/label/)（日本語版 label）
- [tape](https://tapitta.com/en/tape/)（日本語版 tape）
- [egg](https://tapitta.com/en/egg/)（日本語版 tamago）
- [jumpphoto](https://tapitta.com/en/jumpphoto/)（日本語版 jump）
- [bangs](https://tapitta.com/en/bangs/)（日本語版 maegami）
- [protector](https://tapitta.com/en/protector/)（日本語版 film）
- [leanback](https://tapitta.com/en/leanback/)（日本語版 isu）
- [dustpan](https://tapitta.com/en/dustpan/)（日本語版 chiritori）
- [dominoes](https://tapitta.com/en/dominoes/)（日本語版 domino）
- [snooze](https://tapitta.com/en/snooze/)（日本語版 mezamashi）
- [socks](https://tapitta.com/en/socks/)（日本語版 kutsushita）
- [beeptest](https://tapitta.com/en/beeptest/)（日本語版 shuttle）
- [straightface](https://tapitta.com/en/straightface/)（日本語版 wasabi）
- [heavybox](https://tapitta.com/en/heavybox/)（日本語版 gikkuri）
- [pinkytoe](https://tapitta.com/en/pinkytoe/)（日本語版 koyubi）
- [pedalshin](https://tapitta.com/en/pedalshin/)（日本語版 sune）
- [bucketswing](https://tapitta.com/en/bucketswing/)（日本語版 baketsu）
- [toybricks](https://tapitta.com/en/toybricks/)（日本語版 fumuna）
- [juicebox](https://tapitta.com/en/juicebox/)（日本語版 zuzu）
- [bunkbed](https://tapitta.com/en/bunkbed/)（日本語版 tobioki）
- [yearbook](https://tapitta.com/en/yearbook/)（日本語版 hanme）
- [producebag](https://tapitta.com/en/producebag/)（日本語版 poribukuro）
