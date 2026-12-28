// カメラリモコンが送った写真を短い間だけ預かり、離れた場所の画面へすぐに出す。
//
// 送る側（iPhone。鍵が要る）
//   PUT    /api/<部屋>/photo/<番号>?at=<撮った時刻ms>&file=<107-9027>   写真（JPEG）を1枚置く。file はカードの中の番号（なくてもよい）
//   POST   /api/<部屋>/beat   つながっている知らせ。中身は次のとおり（なくてもよい）
//          {"left": 残り, "total": 全部, "in": 撮るまでのms（数えていなければ null）, "look": 動き, "busy": 撮影中か,
//           "battery": カメラの電池（%。分からなければ null）, "trouble": 撮れなかった理由など（なければ空）,
//           "own": 確認用の画面の合言葉, "stars": 前に受け取った★の版（まだなら空）, "drop": ★を全部消すなら true}
//          stars があれば、返事は {"viewers": "数/上限", "own": 確認用の画面がつながっているか, "stars": 前の版から変わっていれば、だれがどの写真に★を付けたか}
//   DELETE /api/<部屋>        終わり。写真を全部消す。?moved=1 を付けると、アドレスを使わなくなった印を残す（下の「前のアドレス」）
// 見る側（アドレスを知っている人）
//   GET    /v/<部屋>                   見る専用のページ
//   GET    /api/<部屋>/watch?was=<前に見ていた撮影の番号>    新しい写真の知らせ（WebSocket）。★はここから届く
//          was が今の撮影と違えば「待機」になる（下の「待機」）。初めて開いた時と「接続し直す」を押した時は付けない
//          &own=<合言葉>&since=<そのページを開いた時刻ms> を付けると、確認用の画面になる（下の「確認用」）
//          {"who": ブラウザごとの長いでたらめな文字, "name": 名前, "photo": 番号, "on": 付けるか}
//          返事は {"mine": 自分が★を付けた番号}。ほかの人の★は、だれにも送らない
//   GET    /api/<部屋>/photo/<番号>    写真
//
// 待機: 撮影を終えるか、iPhoneから1時間連絡がないと、その時に開いていた画面は全部「待機」になる。見ている画面の数には入れず、
//       写真も知らせない。次の撮影が始まったことだけを知らせ、「接続し直す」を押すと戻る。いっぱいの時は、待機の画面から先に外す
//
// 確認用: 撮る人が自分で見るための1画面。合言葉はアドレスの # の後ろに入っていて、iPhoneの知らせにあるものと照らし合わせる。
//       次の撮影が始まると自動で戻り、上限とは別枠なので満員でも入れる。別の端末で開くと、後から開いた方に替わる
// 前のアドレス: iPhoneでアドレスを新しくすると、前の部屋には印だけを残し、開いている画面と後から開いた画面に、使わなくなったと知らせる。
//       新しいアドレスは知らせない（前の人に見せないために、新しくすることがある）。印は90日で消す
// 満員: つないですぐ {"full": true} を知らせ、番号1013で切る。ページは、少し待ってつなぎ直す
//
// 部屋の名前は、iPhoneが作る長いでたらめな文字。鍵は、最初に使った鍵だけを以後も受け付ける。
import { DurableObject } from "cloudflare:workers";
import PAGE from "./page.html";

const KEEP_PHOTOS = 20;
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
const MAX_PEOPLE = 100, MAX_MARKS = 1000;      // ★を付けられる人数と、1人が付けられる枚数
const LOOKS = ["iris", "edge"];         // カウントダウンの動き（絞り・光のふち）
const MAX_WAIT = 10 * 60 * 1000;        // 撮るまでの長さの上限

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
    const found = pathname.match(/^\/(v|api)\/([A-Za-z0-9_-]{20,64})(?:\/(watch|beat|photo)(?:\/(\d{1,16}))?)?$/);
    if (!found) return text("not found", 404);
    const [, kind, name, what, id] = found;
    const { method } = request;
    if (kind === "v") return what || method !== "GET" ? text("not found", 404) : new Response(PAGE, { headers: PAGE_HEADERS });

    const room = env.ROOM.getByName("room:" + name);
    if (method === "GET" && what === "watch") {
      // ほかのサイトのページからは、つながせない
      const origin = request.headers.get("Origin");
      if (origin && origin !== new URL(request.url).origin) return text("not allowed", 403);
      return request.headers.get("Upgrade") === "websocket" ? room.fetch(request) : text("websocket only", 426);
    }
    if (method === "GET" && what === "photo" && id) {
      const photo = await room.photo(Number(id));
      return photo ? new Response(photo, { headers: { ...SAFE, "Content-Type": "image/jpeg" } }) : text("not found", 404);
    }

    if (!["PUT", "POST", "DELETE"].includes(method)) return text("not found", 404);
    if (!(await fromOwner(request, env))) return text("not allowed", 403);
    if (method === "PUT" && what === "photo" && id) {
      if (Number(request.headers.get("Content-Length") || 0) > MAX_BYTES) return text("too large", 413);
      await room.incoming();        // 中身が届き終わる前に、写真が来ることを知らせる
      const data = await request.arrayBuffer();
      const head = new Uint8Array(data, 0, Math.min(3, data.byteLength));
      if (data.byteLength > MAX_BYTES) return text("too large", 413);
      if (head[0] !== 0xff || head[1] !== 0xd8 || head[2] !== 0xff) return text("jpeg only", 415);
      await room.addPhoto(Number(id), Number(searchParams.get("at")) || Date.now(), data,
        /^\d{3}-\d{4}$/.test(searchParams.get("file")) ? searchParams.get("file") : "");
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
      });
      const viewers = await room.viewers();
      if (typeof beat?.stars !== "string") return text(viewers);
      return text(JSON.stringify({ viewers, own: await room.ownOpen(), stars: await room.stars(beat.stars, beat.drop === true) }));
    }
    if (method === "DELETE" && !what) {
      await room.end(searchParams.get("moved") === "1");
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
    return (await this.store.get("info")) || { photos: [], left: 0, total: 0, seen: 0 };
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
    return { ...info, moved: false, session: crypto.randomUUID() };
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

  async incoming() {
    this.incomingAt = Date.now();
    await this.tell();
  }

  async addPhoto(id, at, data, file) {
    this.incomingAt = 0;
    const info = await this.contact();
    const photo = { id, at, file, put: Date.now(), pieces: Math.ceil(data.byteLength / PIECE) };
    const pieces = Object.fromEntries(this.names(photo).map((name, i) => [name, data.slice(i * PIECE, (i + 1) * PIECE)]));
    // 同じ番号は置き換える。遅れて届いても、撮った順（番号順）に並べる
    const all = [...info.photos.filter((p) => p.id !== id), photo].sort((a, b) => a.id - b.id);
    const gone = all.splice(0, Math.max(0, all.length - KEEP_PHOTOS));
    await this.store.put(pieces);
    await this.remove(gone);
    await this.save({ ...info, photos: all, seen: Date.now() });
    await this.tell();
  }

  async photo(id) {
    const photo = (await this.info()).photos.find((p) => p.id === id);
    if (!photo) return null;
    const pieces = await this.store.get(this.names(photo));
    return new Blob(this.names(photo).map((name) => pieces.get(name))).arrayBuffer();
  }

  async remove(photos) {
    const names = photos.flatMap((p) => this.names(p));
    for (let i = 0; i < names.length; i += 128) await this.store.delete(names.slice(i, i + 128));   // 一度に128件まで
  }

  async beat(news) {
    this.incomingAt = 0;        // iPhoneは1つずつ送るので、知らせが来たなら写真は途中ではない
    await this.save({ ...(await this.contact()), ...news, seen: Date.now() });
    if (news.own) this.settle(news.own);
    await this.tell();
  }

  async end(moved = false) {
    this.incomingAt = 0;
    await this.store.deleteAlarm();
    await this.store.deleteAll();
    if (moved) {
      await this.store.put("info", { photos: [], left: 0, total: 0, seen: 0, moved: true });
      await this.store.setAlarm(Date.now() + MOVED_MS);
      for (const viewer of this.ctx.getWebSockets()) viewer.serializeAttachment({ ...mark(viewer), own: "", rest: "moved" });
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
    await this.tell();
  }

  // ---- ★ ----
  // 外した★も「外した」と残す。iPhoneが、前に受け取った★を消せるように
  async stars(known, drop) {
    if (drop) {
      await this.store.delete("stars");
      for (const viewer of this.ctx.getWebSockets()) if (viewer.deserializeAttachment()?.who) this.answer(viewer, []);
      return { rev: "", people: [] };
    }
    const stars = await this.store.get("stars");
    if (!stars || stars.rev === known) return null;
    return { rev: stars.rev, people: Object.values(stars.people).map(({ key, name, no, marks }) => ({
      key, name: name || `画面${no}`, marks: Object.entries(marks).map(([id, { file, on }]) => [Number(id), file, on]),
    })) };
  }

  async webSocketMessage(viewer, message) {
    if (mark(viewer).rest) return;
    let ask;
    try { ask = message.length <= 500 && JSON.parse(message); } catch { return; }
    if (!/^[A-Za-z0-9_-]{16,40}$/.test(ask?.who)) return;
    const { who } = ask, key = (await digest(who)).slice(0, 12);
    const name = [...String(ask.name || "").replace(/[\p{C}\p{Z}]+/gu, " ").trim()].slice(0, 20).join("");
    viewer.serializeAttachment({ ...mark(viewer), at: Date.now(), who });
    const stars = (await this.store.get("stars")) || { people: {} };
    const photo = (await this.info()).photos.find((p) => p.id === ask.photo);
    const old = stars.people[who], count = Object.keys(stars.people).length;
    const person = old || { key, name, no: count + 1, marks: {} };
    let changed = !!old && old.name !== name;
    person.name = name;
    if (photo && (old || (ask.on === true && count < MAX_PEOPLE)) && !!person.marks[photo.id]?.on !== (ask.on === true)
        && (person.marks[photo.id] || Object.keys(person.marks).length < MAX_MARKS)) {
      person.marks[photo.id] = { file: photo.file || "", on: ask.on === true };
      stars.people[who] = person;
      changed = true;
    }
    if (changed) await this.store.put("stars", { ...stars, rev: crypto.randomUUID() });
    const mine = Object.entries(person.marks).filter(([, mark]) => mark.on).map(([id]) => Number(id));
    for (const other of this.ctx.getWebSockets()) if (other.deserializeAttachment()?.who === who) this.answer(other, mine);
  }

  answer(viewer, mine) {
    try { viewer.send(JSON.stringify({ mine })); } catch { /* もう閉じている */ }
  }

  // ---- 見る側への知らせ ----
  // 待機の画面へは、写真のことは何も知らせず、次の撮影が始まったか（live）だけを伝える
  restState(info, why, own) {
    return this.blank({ rest: why, live: !!this.session(info), own: !!own });
  }

  blank(more) {
    return JSON.stringify({ ...more, ended: true, photo: null, photos: [], sending: false, battery: null, trouble: "",
      left: 0, total: 0, count: null, busy: false, ago: null });
  }

  state(info, own) {
    const { photos, left, total, seen, shootAt, look, busy, battery, trouble } = info;
    const last = photos.at(-1), now = Date.now();
    return JSON.stringify({
      photo: last ? { id: last.id, at: last.at } : null,
      photos: photos.map(({ id, at }) => ({ id, at })).reverse(),       // 新しい順
      sending: !!this.incomingAt, battery: battery || null, trouble: trouble || "", left, total, session: this.session(info), own: !!own,
      count: shootAt > now ? { in: shootAt - now, look } : null, busy: !!busy,
      ago: seen ? now - seen : null,      // iPhoneから最後に届いてからの長さ
    });
  }

  async tell() {
    const info = await this.info(), state = this.state(info);
    for (const viewer of this.ctx.getWebSockets()) {
      const { rest, own } = mark(viewer);
      try { viewer.send(rest ? this.restState(info, rest, own) : own ? this.state(info, own) : state); } catch { /* もう閉じている */ }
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

  // 確認用の画面がつながっているか
  ownOpen() {
    const from = Date.now() - QUIET_MS;
    return this.open().some((viewer) => mark(viewer).own && !mark(viewer).rest && this.heardAt(viewer) > from);
  }

  async fetch(request) {
    const info = await this.info(), session = this.session(info);
    const ask = new URL(request.url).searchParams, was = ask.get("was") || "", since = Number(ask.get("since")) || 0;
    let own = !info.moved && OWN.test(ask.get("own")) && (!info.own || ask.get("own") === info.own) ? ask.get("own") : "";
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
        server.send(rest ? this.restState(info, rest) : this.blank({ full: true }));
        server.close(1013, "full");
        return answer;
      }
      for (const viewer of spare.slice(0, over)) viewer.close(1013, "full");
    }
    this.ctx.acceptWebSocket(server);
    server.serializeAttachment({ at: Date.now(), rest, own, since });
    server.send(rest ? this.restState(info, rest, own) : this.state(info, own));
    return answer;
  }

  webSocketClose(viewer) {
    try { viewer.close(); } catch { /* もう閉じている */ }
  }
}
