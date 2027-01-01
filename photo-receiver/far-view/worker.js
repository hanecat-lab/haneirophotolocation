// カメラリモコンが送った写真を短い間だけ預かり、離れた場所の画面へすぐに出す。
//
// 送る側（iPhone。鍵が要る）
//   PUT    /api/<部屋>/photo/<番号>?at=<撮った時刻ms>&file=<107-9027>&set=<何組目か>   写真（JPEG）を1枚置く。file はカードの中の番号（なくてもよい）
//          &light=1 は、軽い画面のために縮めた写真。&last=1 は、もう片方の大きさを送らない印、&late=1 は、縮めた写真を先に送った印
//   POST   /api/<部屋>/beat   つながっている知らせ。中身は次のとおり（なくてもよい）
//          {"left": 残り, "total": 全部, "in": 撮るまでのms（数えていなければ null）, "look": 動き, "busy": 撮影中か,
//           "battery": カメラの電池（%。分からなければ null）, "trouble": 撮れなかった理由など（なければ空）,
//           "set": 何組目か（下の「組」）, "own": 確認用の画面の合言葉, "stars": 前に受け取った★の版（まだなら空）, "drop": ★を全部消すなら true,
//           "titles": {何組目か: その組の名前}, "closing": 締め切りを知らせる組（"old" 前の組、"all" 全部、空なら知らせない）,
//           "closeIn": 締め切りまでのms（過ぎていれば負の数。なければ null で、もうすぐとだけ知らせる）。過ぎたら、その組の★とベストは変えられない}
//          stars があれば、返事は {"viewers": "数/上限", "big": そのうちモニター用の画面の数, "own": 確認用の画面がつながっているか, "stars": 前の版の後に★かベストを変えた人の分だけ}
//   DELETE /api/<部屋>        終わり。写真を全部消す。?moved=1 を付けると、アドレスを使わなくなった印を残す（下の「前のアドレス」）
//          &own=<合言葉>&next=<新しい部屋> も付けると、確認用の画面だけは新しい部屋へ移す
// 見る側（アドレスを知っている人）
//   GET    /v/<部屋>                   見る専用のページ。元の大きさの写真を出す（モニター用と、撮る人の確認用）
//   GET    /b/<部屋>                   同じページの「軽い画面」。縮めた写真だけを受け取る
//   GET    /s/<部屋>                   軽い画面のうち、★だけを付けられるもの（一覧とベストはなく、前の組の写真も届かない）
//   GET    /api/<部屋>/watch?was=<前に見ていた撮影の番号>    新しい写真の知らせ（WebSocket）。★はここから届く
//          was が今の撮影と違えば「待機」になる（下の「待機」）。初めて開いた時と「接続し直す」を押した時は付けない
//          &light=1 を付けると軽い画面、&light=star を付けると★だけの軽い画面になる
//          &own=<合言葉>&since=<そのページを開いた時刻ms> を付けると、確認用の画面になる（下の「確認用」）
//          {"who": ブラウザごとの長いでたらめな文字, "name": 名前, "photo": 番号, "on": ★を付けるか}
//          "on" の代わりに "best": true / false で、ベストに選ぶ・外す。"swap": 番号 を付けると、その写真と入れ替える
//          返事は {"mine": 自分が★を付けた番号, "best": そのうちベストに選んだ番号, "n": 頼みに付いていた "n"（届いた印）}。ほかの人の★は、だれにも送らない
//          写真の一覧（photos）は、つないだ時と、減った時だけ入れる。1枚増えた時は、その1枚だけを add に入れる
//   GET    /api/<部屋>/photo/<番号>    写真。?light=1 なら縮めた写真（なければ元の写真）
//   GET    /api/<部屋>/thumbs?ids=<番号,番号,…>    一覧に並べる小さい写真を、まとめて60枚まで。
//          1行目が [[番号, 大きさ（ないものは0）, 写真の向き, 向きを直す前の横÷縦], …]、その後ろに中身が続く
//
// 組: iPhoneの「次の組へ」で1つ進む。見る側の画面は、つないだまま次の組へ替わる。直前の組の写真だけは、次に進むまで選べるように残し、
//     その前の組は消す。写真は1組300枚まで残し、あふれたら★のない古い写真から消す。大きさがあふれた時は、
//     元の大きさの写真だけを消し、縮めた写真を残す（モニター用にも、縮めた写真を出す）。ベストは1人が1組に10枚まで
//
// 待機: 撮影を終えるか、iPhoneから1時間連絡がないと、その時に開いていた画面は全部「待機」になる。見ている画面の数には入れず、
//       写真も知らせない。次の撮影が始まったことだけを知らせ、「接続し直す」を押すと戻る。いっぱいの時は、待機の画面から先に外す
//
// 確認用: 撮る人が自分で見るための1画面。合言葉はアドレスの # の後ろに入っていて、iPhoneの知らせにあるものと照らし合わせる。
//       次の撮影が始まると自動で戻り、上限とは別枠なので満員でも入れる。別の端末で開くと、後から開いた方に替わる
// 前のアドレス: iPhoneでアドレスを新しくすると、前の部屋には印だけを残し、開いている画面と後から開いた画面に、使わなくなったと知らせる。
//       新しいアドレスは知らせない（前の人に見せないために、新しくすることがある）。ただし、合言葉の合う確認用の画面には知らせ、
//       ページが自分で新しい部屋へ移る。印は90日で消す
// 満員: つないですぐ {"full": true} を知らせ、番号1013で切る。ページは、少し待ってつなぎ直す
//
// 部屋の名前は、iPhoneが作る長いでたらめな文字。鍵は、最初に使った鍵だけを以後も受け付ける。
import { DurableObject } from "cloudflare:workers";
import PAGE from "./page.html";

// ページの版。中身が変われば変わる。開いたままの古いページは、これを見て自分で読み直す
const PAGE_VERSION = [...PAGE].reduce((sum, letter) => Math.imul(sum ^ letter.codePointAt(0), 16777619) >>> 0, 2166136261).toString(36);
const PAGE_NOW = PAGE.replace("__PAGE_VERSION__", PAGE_VERSION);

const KEEP_PHOTOS = 300;                // 1組に残す写真
const KEEP_BYTES = 700 * 1024 * 1024;   // 残っている組を合わせた大きさ。置き場は1部屋1GBまで
const MAX_BEST = 10;
const MAX_THUMBS = 60;
const KEEP_MS = 24 * 60 * 60 * 1000;
const MAX_BYTES = 8 * 1024 * 1024;      // 写真1枚の上限
const PIECE = 1024 * 1024;              // 1件に入れられる大きさに限りがあるので、分けてしまう
const MAX_VIEWERS = 30;
const QUIET_MS = 75 * 1000;            // これだけ合図のない画面は、電波が切れたとみなして数えない（隠れたタブの合図は1分に1回ほど）
const REST_MS = 60 * 60 * 1000;         // iPhoneからこれだけ連絡がなければ、撮影は終わったとみなす（far_send.py の RESUME_SECONDS に合わせる）
const MOVED_MS = 90 * 24 * 60 * 60 * 1000;     // 使わなくなったアドレスの印を残す長さ
const MAX_CLAIMS = 3;                   // 合言葉をまだ確かめられない間（撮影と撮影の間）に、別枠で待てる画面の数
const OWN = /^[A-Za-z0-9_-]{16,40}$/;
const mark = (viewer) => viewer.deserializeAttachment() || {};     // 画面ごとの控え {at, who, rest: 待機のわけ, own: 確認用の合言葉, since}
const MAX_PEOPLE = 100, MAX_MARKS = 2000;      // ★を付けられる人数と、1人が付けられる枚数
const LOOKS = ["iris", "edge"];         // カウントダウンの動き（絞り・光のふち）
const MAX_WAIT = 10 * 60 * 1000;        // 撮るまでの長さの上限
const LATE_MS = 3000;                   // 締め切りの間際に押した★が届くまで、待つ長さ

const SAFE = {
  "Cache-Control": "no-store",          // 終わったあと、見た人の機器に写真を残させない
  "X-Robots-Tag": "noindex, nofollow",
  "Referrer-Policy": "no-referrer",
  "X-Content-Type-Options": "nosniff",
};
const PAGE_HEADERS = {
  ...SAFE,
  "Content-Type": "text/html; charset=utf-8",
  "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; "
    + "img-src blob:; connect-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'",
};
const text = (body, status = 200) => new Response(body, { status, headers: SAFE });

// 組の名前。知らせに入っているのは、今の組と直前の組の分
const oneLine = (value) => [...String(value || "").replace(/[\p{C}\p{Z}]+/gu, " ").trim()].slice(0, 20).join("");
const titlesOf = (value) => Object.fromEntries(Object.entries(value && typeof value === "object" ? value : {}).slice(0, 4)
  .filter(([set]) => setNumber(set)).map(([set, name]) => [set, oneLine(name)]));
const setNumber = (value) => Number.isInteger(Number(value)) && value > 0 && value < 10000 ? Number(value) : 0;      // 組を知らない前の版は0

// JPEGの見出しを順に読む。start: SOIの場所。[印, 中身の始まり, 中身の終わり] を、画像の中身が始まる所まで返す
function* segments(bytes, start) {
  for (let at = start + 2; at + 4 <= bytes.length && bytes[at] === 0xff;) {
    const kind = bytes[at + 1], end = at + 2 + (bytes[at + 2] << 8 | bytes[at + 3]);
    if (end > bytes.length || end < at + 4) return;
    yield [kind, at + 4, end];
    if (kind === 0xda) return;
    at = end;
  }
}
// カメラが写真の見出しに入れた、小さい写真（いくつかあれば大きい方）と、写真の向き（Exifの1〜8）と、横÷縦
function smallPhoto(data) {
  const bytes = new Uint8Array(data);
  let small = null, turn = 1, shape = 1.5;
  for (const [kind, from, to] of segments(bytes, 0)) {
    if (kind >= 0xc0 && kind <= 0xc2 && to - from > 5) {        // 高さと幅が2バイトずつ
      const [high, wide] = [bytes[from + 1] << 8 | bytes[from + 2], bytes[from + 3] << 8 | bytes[from + 4]];
      if (high && wide) shape = Math.round(wide / high * 1000) / 1000;
    }
    if (kind !== 0xe1 || String.fromCharCode(...bytes.subarray(from, from + 4)) !== "Exif") continue;
    const view = new DataView(data, from + 6, to - from - 6), little = view.getUint16(0) === 0x4949;
    try {
      const table = view.getUint32(4, little);
      for (let i = 0; i < view.getUint16(table, little); i++) {
        const row = table + 2 + i * 12;
        if (view.getUint16(row, little) === 0x0112) turn = view.getUint16(row + 8, little);
      }
    } catch { /* 向きの分からない写真 */ }
    for (let at = from; at + 3 < to; at++) {
      if (bytes[at] !== 0xff || bytes[at + 1] !== 0xd8 || bytes[at + 2] !== 0xff) continue;
      let body = 0;
      for (const [part, , end] of segments(bytes.subarray(0, to), at)) if (part === 0xda) body = end;
      if (!body) continue;
      let end = body;
      while (end + 1 < to && !(bytes[end] === 0xff && bytes[end + 1] === 0xd9)) end++;
      if (end + 1 < to && end + 2 - at > (small?.byteLength || 0)) small = data.slice(at, end + 2);
    }
  }
  return { small, turn: turn >= 1 && turn <= 8 ? turn : 1, shape };
}

async function digest(value) {
  const sum = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(value));
  return [...new Uint8Array(sum)].map((b) => b.toString(16).padStart(2, "0")).join("");
}

async function fromOwner(request, env) {
  const key = (request.headers.get("Authorization") || "").replace(/^Bearer /, "");
  if (key.length < 32) return false;
  return env.ROOM.getByName("owner:" + env.OWNER).isOwner(await digest(key));
}

export default {
  async fetch(request, env) {
    const { pathname, searchParams } = new URL(request.url);
    const found = pathname.match(/^\/(v|s|b|api)\/([A-Za-z0-9_-]{20,64})(?:\/(watch|beat|photo|thumbs)(?:\/(\d{1,16}))?)?$/);
    if (!found) return text("not found", 404);
    const [, kind, name, what, id] = found;
    const { method } = request;
    if (kind !== "api") return what || method !== "GET" ? text("not found", 404) : new Response(PAGE_NOW, { headers: PAGE_HEADERS });

    const room = env.ROOM.getByName("room:" + name);
    if (method === "GET" && what === "watch") {
      // ほかのサイトのページからは、つながせない
      const origin = request.headers.get("Origin");
      if (origin && origin !== new URL(request.url).origin) return text("not allowed", 403);
      return request.headers.get("Upgrade") === "websocket" ? room.fetch(request) : text("websocket only", 426);
    }
    if (method === "GET" && what === "photo" && id) {
      const photo = await room.photo(Number(id), searchParams.get("light") === "1");
      return photo ? new Response(photo, { headers: { ...SAFE, "Content-Type": "image/jpeg" } }) : text("not found", 404);
    }
    if (method === "GET" && what === "thumbs") {
      const ids = (searchParams.get("ids") || "").split(",").slice(0, MAX_THUMBS).map(Number);
      return new Response(await room.thumbs(ids), { headers: { ...SAFE, "Content-Type": "application/octet-stream" } });
    }

    if (!["PUT", "POST", "DELETE"].includes(method)) return text("not found", 404);
    if (!(await fromOwner(request, env))) return text("not allowed", 403);
    if (method === "PUT" && what === "photo" && id) {
      if (Number(request.headers.get("Content-Length") || 0) > MAX_BYTES) return text("too large", 413);
      const kind = { light: searchParams.get("light") === "1", last: searchParams.get("last") === "1", late: searchParams.get("late") === "1" };
      await room.incoming(kind);        // 中身が届き終わる前に、写真が来ることを知らせる
      const data = await request.arrayBuffer();
      const head = new Uint8Array(data, 0, Math.min(3, data.byteLength));
      if (data.byteLength > (kind.light ? PIECE : MAX_BYTES)) return text("too large", 413);
      if (head[0] !== 0xff || head[1] !== 0xd8 || head[2] !== 0xff) return text("jpeg only", 415);
      await room.addPhoto(Number(id), Number(searchParams.get("at")) || Date.now(), data,
        /^\d{3}-\d{4}$/.test(searchParams.get("file")) ? searchParams.get("file") : "", setNumber(searchParams.get("set")), kind);
      return text(await room.viewers());
    }
    if (method === "POST" && what === "beat") {
      const beat = await request.json().catch(() => ({}));
      const wait = Number(beat?.in) || 0;
      await room.beat({
        left: Number(beat?.left) || 0, total: Number(beat?.total) || 0, busy: beat?.busy === true,
        shootAt: wait > 0 && wait <= MAX_WAIT ? Date.now() + wait : 0,
        look: LOOKS.includes(beat?.look) ? beat.look : LOOKS[0],
        battery: beat?.battery >= 1 && beat.battery <= 100 ? Math.round(beat.battery) : null,
        trouble: String(beat?.trouble || "").slice(0, 80),
        own: OWN.test(beat?.own) ? beat.own : "",
        titles: titlesOf(beat?.titles), closing: ["old", "all"].includes(beat?.closing) ? beat.closing : "",
        closeAt: beat?.closing && Number.isFinite(beat.closeIn) ? Date.now() + beat.closeIn : 0,
      }, setNumber(beat?.set));
      const viewers = await room.viewers();
      if (typeof beat?.stars !== "string") return text(viewers);
      return text(JSON.stringify({ viewers, big: await room.bigOpen(), own: await room.ownOpen(), stars: await room.stars(beat.stars, beat.drop === true) }));
    }
    if (method === "DELETE" && !what) {
      const own = searchParams.get("own") || "", next = searchParams.get("next") || "";
      await room.end(searchParams.get("moved") === "1", OWN.test(own) && /^[A-Za-z0-9_-]{20,64}$/.test(next) && next !== name ? { own, next } : {});
      return text("ok");
    }
    return text("not found", 404);
  },
};

export class Room extends DurableObject {
  constructor(ctx, env) {
    super(ctx, env);
    this.store = ctx.storage;
    // 見る側の生存確認には、ここを起こさずに答える
    ctx.setWebSocketAutoResponse(new WebSocketRequestResponsePair("ping", "pong"));
  }

  // ---- 鍵の控え（部屋とは別の1件だけで使う） ----
  async isOwner(hash) {
    const known = await this.store.get("owner");
    if (known === undefined) await this.store.put("owner", hash);
    return known === undefined || known === hash;
  }

  // ---- 部屋 ----
  async info() {
    return (await this.store.get("info")) || { photos: [], left: 0, total: 0, seen: 0, set: 1 };
  }

  async save(info) {
    await this.store.put("info", info);
    if (this.started || (await this.store.getAlarm()) === null) await this.store.setAlarm(Date.now() + REST_MS);
    this.started = false;
  }

  // 今の撮影の番号。終わっていれば空
  session(info) {
    return info.session && info.seen + REST_MS > Date.now() ? info.session : "";
  }

  // iPhoneから連絡が来た時の、今の様子。前の撮影が終わっていれば、新しい撮影として始める
  async contact() {
    const info = await this.info();
    if (this.session(info)) return info;
    if (info.session) this.rest("quiet");       // 時間が来ても、まだ待機にしていなかった
    this.started = true;
    return { ...info, moved: false, next: "", session: crypto.randomUUID() };
  }

  // 今開いている画面を、全部待機にする
  rest(why) {
    for (const viewer of this.ctx.getWebSockets()) if (!mark(viewer).rest) viewer.serializeAttachment({ ...mark(viewer), rest: why });
  }

  // 合言葉が合う確認用の画面を、待機から戻す。合わない画面は、普通の画面として扱う
  settle(own) {
    for (const viewer of this.ctx.getWebSockets()) {
      const now = mark(viewer);
      if (now.own) viewer.serializeAttachment(now.own === own ? { ...now, rest: "" } : { ...now, own: "" });
    }
  }

  names(photo) {
    return Array.from({ length: photo.pieces }, (_, i) => `photo:${photo.id}:${i}`);
  }

  // その画面に出してよい写真か。元の大きさで出す画面には、元の写真が届くまで出さない（元の写真を送らない時は、縮めた写真を出す）
  ready(photo, light) {
    return light || photo.pieces > 0 || !!photo.last;
  }

  // 次の組へ進む。直前の組より前の写真は消す
  async turn(info, set) {
    const now = info.set || 1;
    if (set <= now) return { ...info, set: now };
    await this.remove(info.photos.filter((p) => (p.set || 1) < set - 1));
    return { ...info, set, photos: info.photos.filter((p) => (p.set || 1) >= set - 1) };
  }

  // あふれた分。★のない写真を先に、同じなら前の組、古い写真の順に選ぶ。gone は消す写真、thin は元の大きさの方だけを消す写真
  async extra(all, set) {
    const now = all.filter((p) => (p.set || 1) === set).length;
    let many = now - KEEP_PHOTOS, bytes = all.reduce((sum, p) => sum + p.size + (p.light || 0), 0) - KEEP_BYTES;
    if (many <= 0 && bytes <= 0) return { gone: [], thin: [] };
    const liked = new Set((await this.people()).flatMap((person) => Object.keys(person.marks).filter((id) => person.marks[id].on).map(Number)));
    const gone = [], thin = [], order = all.slice(0, -1).sort((a, b) => liked.has(a.id) - liked.has(b.id) || (a.set || 1) - (b.set || 1) || a.id - b.id);
    for (const photo of order) {
      if (many <= 0 || (photo.set || 1) !== set) continue;
      gone.push(photo);
      bytes -= photo.size + (photo.light || 0);
      many--;
    }
    for (const photo of order) {
      if (bytes <= 0) break;
      if (gone.includes(photo) || photo.light && !photo.pieces) continue;
      (photo.light ? thin : gone).push(photo);
      bytes -= photo.size;
    }
    return { gone, thin };
  }

  async incoming({ late }) {
    this.incomingAt = Date.now();
    this.late = late;           // 軽い画面には、もう縮めた写真が出ている
    await this.tell();
  }

  async addPhoto(id, at, data, file, set, { light, last, late }) {
    this.incomingAt = 0;
    const info = await this.turn(await this.contact(), set);
    if (set && set < info.set - 1) return this.tell();         // もう消した組の写真が、遅れて届いた
    const old = info.photos.find((p) => p.id === id);
    if (light) {
      const photo = { pieces: 0, size: 0, turn: 1, ...old, id, at, file, put: Date.now(), set: set || info.set, light: data.byteLength, last };
      await this.store.put(`light:${id}`, data);
      return this.keep(info, photo, "all");
    }
    const { small, turn, shape } = smallPhoto(data);
    const photo = { ...old, id, at, file, put: Date.now(), pieces: Math.ceil(data.byteLength / PIECE), size: data.byteLength, set: set || info.set, turn, shape };
    const pieces = Object.fromEntries(this.names(photo).map((name, i) => [name, data.slice(i * PIECE, (i + 1) * PIECE)]));
    await this.store.put(small ? { ...pieces, [`small:${id}`]: small } : pieces);
    await this.keep(info, photo, late && old?.light ? "big" : "all");
  }

  // 写真を一覧に入れて知らせる。同じ番号は置き換える。遅れて届いても、撮った順（番号順）に並べる
  async keep(info, photo, to) {
    const { id } = photo;
    const all = [...info.photos.filter((p) => p.id !== id), photo].sort((a, b) => a.id - b.id);
    const { gone, thin } = await this.extra(all, info.set);
    await this.remove(gone);
    await this.drop(thin.flatMap((p) => this.names(p)));
    await this.save({ ...info, photos: all.filter((p) => !gone.includes(p)).map((p) => thin.includes(p) ? { ...p, pieces: 0, size: 0, last: true } : p), seen: Date.now() });
    await this.tell(gone.length > 0 || photo, to);
  }

  async photo(id, light) {
    const photo = (await this.info()).photos.find((p) => p.id === id);
    if (!photo) return null;
    if (photo.light && (light || !photo.pieces)) return this.store.get(`light:${id}`);
    const pieces = await this.store.get(this.names(photo));
    return new Blob(this.names(photo).map((name) => pieces.get(name))).arrayBuffer();
  }

  async thumbs(ids) {
    const { photos } = await this.info(), wanted = photos.filter((p) => ids.includes(p.id));
    const found = wanted.length ? await this.store.get(wanted.map((p) => `small:${p.id}`)) : new Map();
    const parts = wanted.map((p) => found.get(`small:${p.id}`) || new ArrayBuffer(0));
    return new Blob([JSON.stringify(wanted.map((p, i) => [p.id, parts[i].byteLength, p.turn || 1, p.shape || 1.5])) + "\n", ...parts]).arrayBuffer();
  }

  async remove(photos) {
    await this.drop(photos.flatMap((p) => [...this.names(p), `small:${p.id}`, `light:${p.id}`]));
  }

  async drop(names) {
    for (let i = 0; i < names.length; i += 128) await this.store.delete(names.slice(i, i + 128));   // 一度に128件まで
  }

  async beat(news, set) {
    this.incomingAt = 0;        // iPhoneは1つずつ送るので、知らせが来たなら写真は途中ではない
    const before = await this.contact(), resting = this.ctx.getWebSockets().some((viewer) => mark(viewer).own && mark(viewer).rest);
    const info = await this.turn(before, set);
    await this.save({ ...info, ...news, seen: Date.now() });
    if (news.own) this.settle(news.own);
    await this.tell(resting || info.set !== before.set);
  }

  async end(moved = false, to = {}) {
    this.incomingAt = 0;
    await this.store.deleteAlarm();
    await this.store.deleteAll();
    if (moved) {
      await this.store.put("info", { photos: [], left: 0, total: 0, seen: 0, set: 1, moved: true, ...to });
      await this.store.setAlarm(Date.now() + MOVED_MS);
      for (const viewer of this.ctx.getWebSockets()) viewer.serializeAttachment({ ...mark(viewer), own: "", rest: "moved", go: !!to.own && mark(viewer).own === to.own });
    } else this.rest("ended");
    await this.tell();
  }

  async alarm() {
    const now = Date.now();
    const info = await this.info();
    if (info.moved) return this.store.deleteAll();
    const old = info.photos.filter((p) => p.put + KEEP_MS <= now);
    const photos = info.photos.filter((p) => p.put + KEEP_MS > now);
    if (!photos.length && info.seen + KEEP_MS <= now) return this.end();
    const session = this.session(info);
    if (info.session && !session) this.rest("quiet");
    await this.remove(old);
    await this.store.put("info", { ...info, photos, session });
    await this.store.setAlarm(Math.min(session ? info.seen + REST_MS : Infinity, ...[info.seen, ...photos.map((p) => p.put)].map((at) => at + KEEP_MS)));
    await this.tell(true);
  }

  // ---- ★ ----
  // 1人分ずつしまう。外した★も「外した」と残す。iPhoneが、前に受け取った★を消せるように
  async people() {
    return [...(await this.store.list({ prefix: "star:" })).values()];
  }

  // iPhoneが前に受け取った後で変わった人の分だけを返す。版は「でたらめな文字.変わった回数」
  async stars(known, drop) {
    if (drop) {
      const names = [...(await this.store.list({ prefix: "star:" })).keys(), "stars"];
      for (let i = 0; i < names.length; i += 128) await this.store.delete(names.slice(i, i + 128));
      for (const viewer of this.ctx.getWebSockets()) if (mark(viewer).who) this.answer(viewer, [], []);
      return { rev: "", people: [] };
    }
    const now = await this.store.get("stars");
    if (!now) return null;
    const rev = `${now.key}.${now.rev}`, from = known.startsWith(now.key + ".") ? Number(known.slice(now.key.length + 1)) : 0;
    if (rev === known) return null;
    return { rev, people: (await this.people()).filter((person) => person.rev > from).map(({ key, name, no, marks }) => ({
      key, name: name || `画面${no}`, marks: Object.entries(marks).map(([id, { file, on }]) => [Number(id), file, on]),
      best: Object.entries(marks).filter(([, { best }]) => best).map(([id, { set }]) => [Number(id), set]),
      sets: this.counts(marks),
    })) };
  }

  // 1人が、どの組で何枚選んだか。[何組目か, ★の数, ベストの数, 最後に変えてからの秒数] を並べる
  counts(marks) {
    const sets = {};
    for (const { set, on, best, at } of Object.values(marks)) {
      const now = sets[set] ||= [set, 0, 0, 0];
      now[1] += !!on;
      now[2] += !!best;
      now[3] = Math.max(now[3], at || 0);
    }
    return Object.values(sets).map(([set, on, best, at]) => [set, on, best, at ? Math.round((Date.now() - at) / 1000) : null]);
  }

  async webSocketMessage(viewer, message) {
    if (mark(viewer).rest) return;
    let ask;
    try { ask = message.length <= 500 && JSON.parse(message); } catch { return; }
    if (!/^[A-Za-z0-9_-]{16,40}$/.test(ask?.who)) return;
    const { who } = ask, key = (await digest(who)).slice(0, 12);
    const name = oneLine(ask.name);
    viewer.serializeAttachment({ ...mark(viewer), at: Date.now(), who });
    const all = (await this.store.get("stars")) || { key: crypto.randomUUID(), rev: 0, count: 0 };
    const info = await this.info(), { photos } = info, photo = photos.find((p) => p.id === ask.photo);
    const old = await this.store.get("star:" + who);
    const person = old || { key, name, no: all.count + 1, marks: {} };
    let changed = !!old && old.name !== name;
    person.name = name;
    if (photo && !this.closed(info, photo) && (old || all.count < MAX_PEOPLE) && this.choose(person.marks, photo, ask)) changed = true;
    if (changed) {
      person.rev = all.rev + 1;
      await this.store.put({ ["star:" + who]: person, stars: { ...all, rev: person.rev, count: all.count + (old ? 0 : 1) } });
    }
    const mine = photos.filter((p) => person.marks[p.id]?.on).map((p) => p.id), best = mine.filter((id) => person.marks[id].best);
    const n = Number.isInteger(ask.n) ? ask.n : undefined;
    for (const other of this.ctx.getWebSockets()) if (mark(other).who === who) this.answer(other, mine, best, other === viewer ? n : undefined);
  }

  // その写真の組が、もう締め切られているか
  closed({ closing, closeAt, set }, photo) {
    return !!closeAt && Date.now() > closeAt + LATE_MS && (closing === "all" || closing === "old" && (photo.set || 1) < (set || 1));
  }

  // ★かベストを1枚分変える。変わらなければ false。ベストは★の中から選ぶものなので、★を外すとベストからも外れる
  choose(marks, photo, { on, best, swap }) {
    const old = marks[photo.id], next = { file: photo.file || "", set: photo.set || 1, at: Date.now(), on: best === true || (on === undefined ? !!old?.on : on === true) };
    next.best = next.on && (best === undefined ? !!old?.best : best === true);
    if (!!old?.on === next.on && !!old?.best === next.best) return false;
    if (!old && Object.keys(marks).length >= MAX_MARKS) return false;
    if (next.best && !old?.best) {
      const now = Object.values(marks).filter((mark) => mark.best && mark.set === next.set), out = marks[swap];
      if (now.length >= MAX_BEST) {
        if (!now.includes(out)) return false;
        out.best = false;
        out.at = Date.now();
      }
    }
    marks[photo.id] = next;
    return true;
  }

  answer(viewer, mine, best, n) {
    try { viewer.send(JSON.stringify({ mine, best, n })); } catch { /* もう閉じている */ }
  }

  // ---- 見る側への知らせ ----
  // 待機の画面へは、写真のことは何も知らせず、次の撮影が始まったか（live）だけを伝える
  restState(info, why, own, go) {
    return this.blank({ rest: why, live: !!this.session(info), own: !!own, ...(go && info.next && { next: info.next }) });
  }

  blank(more) {
    return JSON.stringify({ ...more, page: PAGE_VERSION, ended: true, photo: null, photos: [], sending: false, battery: null, trouble: "",
      left: 0, total: 0, count: null, busy: false, ago: null });
  }

  // news: true なら写真の一覧も、写真なら増えたその1枚も入れる。前の組の写真には old を付け、★だけの画面には入れない
  state(info, { own, light }, news) {
    const { set, left, total, seen, shootAt, look, busy, battery, trouble, titles, closing, closeAt } = info;
    const old = (p) => (p.set || 1) < (set || 1), row = (p) => ({ id: p.id, at: p.at, ...(old(p) && { old: true }) });
    const fits = (p) => this.ready(p, light) && !(light === "star" && old(p)), photos = info.photos.filter(fits), last = photos.findLast((p) => (p.set || 1) === (set || 1)), now = Date.now();
    return JSON.stringify({
      page: PAGE_VERSION,
      photo: last ? { id: last.id, at: last.at } : null,
      ...(news === true ? { photos: photos.map(row).reverse() } : news && fits(news) && { add: row(news) }),       // 新しい順
      set: set || 1, title: titles?.[set || 1] || "", oldTitle: titles?.[set - 1] || "",
      closing: light && closing && !(light === "star" && closing === "old") ? closing : "",       // モニター用と確認用には出さない
      close: closing && closeAt ? { what: closing, in: closeAt - now } : null,         // 選べなくするのは、どの画面も同じ
      sending: !!this.incomingAt && !(light && this.late), battery: battery || null, trouble: trouble || "", left, total, session: this.session(info), own: !!own,
      count: shootAt > now ? { in: shootAt - now, look } : null, busy: !!busy,
      ago: seen ? now - seen : null,      // iPhoneから最後に届いてからの長さ
    });
  }

  // to: "big" なら、増えた写真は元の大きさで出す画面だけに知らせる
  async tell(news = false, to = "all") {
    const info = await this.info(), made = {};
    for (const viewer of this.ctx.getWebSockets()) {
      const { rest, own, light, go } = mark(viewer), kind = `${!!own} ${light}`;
      if (!rest) made[kind] ||= this.state(info, { own, light }, news === true || !(light && to === "big") ? news : false);
      try { viewer.send(rest ? this.restState(info, rest, own, go) : made[kind]); } catch { /* もう閉じている */ }
    }
  }

  open() {
    return this.ctx.getWebSockets().filter((viewer) => viewer.readyState === WebSocket.OPEN);
  }

  heardAt(viewer) {
    return Math.max(mark(viewer).at || 0, Number(this.ctx.getWebSocketAutoResponseTimestamp(viewer)) || 0);
  }

  // 今見ている画面の数と、上限。待機と確認用の画面は数えない
  viewers() {
    const from = Date.now() - QUIET_MS;
    return `${this.open().filter((viewer) => !mark(viewer).rest && !mark(viewer).own && this.heardAt(viewer) > from).length}/${MAX_VIEWERS}`;
  }

  // そのうち、モニター用の画面の数
  bigOpen() {
    const from = Date.now() - QUIET_MS;
    return this.open().filter((viewer) => !mark(viewer).rest && !mark(viewer).own && !mark(viewer).light && this.heardAt(viewer) > from).length;
  }

  // 確認用の画面がつながっているか
  ownOpen() {
    const from = Date.now() - QUIET_MS;
    return this.open().some((viewer) => mark(viewer).own && !mark(viewer).rest && this.heardAt(viewer) > from);
  }

  async fetch(request) {
    const info = await this.info(), session = this.session(info);
    const ask = new URL(request.url).searchParams, was = ask.get("was") || "", since = Number(ask.get("since")) || 0, light = ["1", "star"].includes(ask.get("light")) ? ask.get("light") : "";
    let own = !info.moved && OWN.test(ask.get("own")) && (!info.own || ask.get("own") === info.own) ? ask.get("own") : "";
    const go = !!info.moved && !!info.next && !!info.own && ask.get("own") === info.own;         // 確認用の画面は、新しい部屋へ移す
    let rest = info.moved ? "moved" : was && was !== session && !(own && info.own && session) ? "ended" : "";      // 切れている間に、見ていた撮影が終わっていた
    if (own) {
      const claims = this.open().filter((viewer) => mark(viewer).own), same = claims.filter((viewer) => mark(viewer).own === own);
      if (same.some((viewer) => mark(viewer).since > since)) [own, rest] = ["", "taken"];       // もっと後に開いた画面がある
      else for (const viewer of same) {
        if (mark(viewer).since === since) viewer.close(1000, "again");      // 同じページの、切れたことに気づいていない方
        else {
          viewer.serializeAttachment({ ...mark(viewer), own: "", rest: "taken" });
          try { viewer.send(this.restState(info, "taken")); } catch { /* もう閉じている */ }
        }
      }
      if (!info.own && claims.length - same.length >= MAX_CLAIMS) own = "";
    }
    const [client, server] = Object.values(new WebSocketPair()), answer = new Response(null, { status: 101, webSocket: client });
    const others = this.open().filter((viewer) => !mark(viewer).own), over = own ? 0 : others.length - MAX_VIEWERS + 1;
    if (over > 0) {         // 見る人のために、待機の画面、合図の途絶えた画面の順に外す
      const from = Date.now() - QUIET_MS, old = others.sort((a, b) => this.heardAt(a) - this.heardAt(b));
      const spare = [...old.filter((viewer) => mark(viewer).rest), ...old.filter((viewer) => !mark(viewer).rest && this.heardAt(viewer) <= from)];
      if (rest || spare.length < over) {
        server.accept();
        server.send(rest ? this.restState(info, rest, "", go) : this.blank({ full: true }));
        server.close(1013, "full");
        return answer;
      }
      for (const viewer of spare.slice(0, over)) viewer.close(1013, "full");
    }
    this.ctx.acceptWebSocket(server);
    server.serializeAttachment({ at: Date.now(), rest, own, since, light, go });
    server.send(rest ? this.restState(info, rest, own, go) : this.state(info, { own, light }, true));
    return answer;
  }

  webSocketClose(viewer) {
    try { viewer.close(); } catch { /* もう閉じている */ }
  }
}
