# 共通部品と診断ページ

## 方針

- 共通部品は `lib/` に置く。`lib/` を変えた時も公開されるよう、`auto-version.yml` の対象に `lib/**` を入れてある。
- 使うのは新しく作るアプリから。既存アプリ（Vlog-Studio・bokasi など）は今の実装のままにし、別の理由でそのアプリを直す時に1つずつ移す。
- 共通部品を変えると、使っている全アプリに同時に効く。変える前に、下の「使っているアプリ」を確認する。

## 部品の一覧

| ファイル | できること | 元にした実装 | 使っているアプリ |
|---|---|---|---|
| `lib/export-mp4.js` | 描いたコマを1枚ずつエンコードして MP4（音つきも可）にする | `Vlog-Studio.html`（なめらか書き出し）、`bokasi.html`（`ynFrameExport`） | なし（新しいアプリ向け） |
| `lib/opencv-4.9.0.js` | 画像の動きを追う（OpenCV 4.9.0 の配布物そのまま、約10MB） | `bokasi.html` に埋め込んでいたもの | `bokasi.html`（追従を始める時に読み込む） |
| `lib/face-yunet-2023mar/` | 横顔・小さい顔・暗い場所に強い顔検出（YuNet と ONNX Runtime Web 1.20.1 の配布物、約11.5MB。入口は `yunet-face-1.mjs`） | 新規 | `bokasi.html`（顔を探す時・追従を始める時に読み込む。読み込めない時は MediaPipe で探す） |

### lib/export-mp4.js

```js
import {createMp4Writer,probeMp4Support} from './lib/export-mp4.js';

const w=await createMp4Writer({width:1080,height:1920,fps:30,bitrate:8e6,audio:true});
if(!w.ok){
  // w.reason: no-video-encoder / module-load / no-video-codec / no-audio-encoder / no-audio-codec
  // ここで実時間の録画などに切り替える
}
for(let i=0;i<frameCount;i++){
  draw(i/30);                  // 動画の移動と描画はアプリ側
  await w.addFrame(canvas,i);  // エンコーダが詰まっている間は待つ
}
if(w.audioCodec) await w.addAudio(audioBuffer); // 48kHz の AudioBuffer。1回だけ
const {blob,stats}=await w.finish();
```

- 映像は H.264 High → Main → Baseline → VP9 の順で、端末が対応するものを使う（bokasi と同じ）。音は AAC → Opus。
- AAC は ADTS のヘッダーを外し、エンコーダが付ける description から AudioSpecificConfig を取り出す。取り出せなければ、サンプルレートとチャンネル数から作る（両アプリと同じ）。
- 部品が受け持たないこと: 動画を指定の時刻へ移動しそのコマか確かめること、画面が裏にある間に待つこと、音の読み込みと合成。これらは両アプリで中身が違うため、アプリ側に残す。
- `probeMp4Support()` は、書き出さずに使える方式だけを調べる（診断表示用）。

## 診断ページ

| ページ | 見られるもの |
|---|---|
| `sw-diag.html` | このサイトに登録された Service Worker（受け持つ範囲・状態）、保存領域の使用量、キャッシュごとの件数・合計・URLと大きさ。読むだけで、消したり変えたりはしない。「結果をコピー」で JSON をコピーできる |

### sw.js の保存の方針

実機（iPhone）で `sw-diag.html` を開くと、Event Flow 用のキャッシュ `event-flow-shell-v1` に、ほかのアプリのページ・GLB・`?diag` などのURL違い・今はないページが 71件・約127MB 入っていた。サイト全体を受け持つ `sw.js` が、読み込んだものを全部保存していたため。これを `v2` で次のように変えた（`v1` は自動で消える）。

| 対象 | 保存 | 出し方 |
|---|---|---|
| Event Flow（`./`・`index.html`・`event.html`・アイコン・manifest）、`Vlog-Studio.html`、`bokasi.html`、`photo-location.html` | `event-flow-shell-v2`。? 以降は無視して1件 | まずネット。3秒で返らなければ保存してある版を出し、ネットの分は裏で受け取って保存する |
| Vlog-Studio・bokasi・photo-location が読み込む外部の部品（esm.sh・jsdelivr・cdnjs・Google Fonts・tailwind・storage.googleapis.com・tfhub.dev・kaggle） | `offline-cdn-v1` | 保存してある版を先に使う |
| Google Fonts のフォント本体（fonts.gstatic.com） | `offline-cdn-v1` | 保存してある版を先に使う。iPhone では読み込んだページが分からないことがあるため、ページに関係なく保存する（ほかのアプリのフォントも入る） |
| `lib/opencv-4.9.0.js`・`lib/face-yunet-2023mar/`（bokasi の追従と顔検出の部品） | `offline-cdn-v1` | 保存してある版を先に使う。bokasi を開いた後に裏で受け取る。版を変える時はファイル名も変える |
| ほかのアプリのファイル | 保存しない | `sw.js` は関わらない |

- `Vlog-Studio.html`・`bokasi.html`・`photo-location.html` も `sw.js` を登録する（Event Flow を開いたことがない端末でも効くように）。
- 外部の部品は、初めて使った時に保存される。圏外で使う前に、電波の良い所で一度、書き出し・顔検出まで通しておく。
- `sw.js` は外部の部品とフォントをどう扱ったか（保存した・保存済みを使った・ページが分からず素通し など）と、ページを開いた操作を `sw-diag-log-v1` に最新300件まで記録し、`sw-diag.html` に版（`SW_VERSION`）と一緒に表示する。`sw.js` を変えたら `SW_VERSION` も変える。
- 圏外で使いたいページを増やす時は、`sw.js` の `OFFLINE_PAGES`（外部の部品も要るなら `CDN_CLIENT_PAGES` と `CDN_HOSTS`）に足す。
