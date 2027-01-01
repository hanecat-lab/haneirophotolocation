"""
撮った写真を、離れた場所の画面で見られるように、ネットの置き場へ送る。camera_remote.py が使う部品。

置き場は far-view/ の中身を Cloudflare に登録したもの。そのアドレスを1行だけ書いた far_view.txt を
同じ場所に置くと、リモコンに「遠くへ送る」が出る。far_view.txt がなければ何も変わらない。

送るための鍵と、見る人に渡すアドレスは、最初に使うときにここで作り、far_view_state.json に残す。
撮る人が自分で見る「確認用」の画面には、同じアドレスの後ろに合言葉を付けたものを使う（1画面だけ。次の撮影も自動で出て、満員でも入れる）。
見る人が付けた★とベストは、つながっている知らせの返事で受け取る（だれが、どの写真に付けたか）。
見る画面には、元の大きさで出す「モニター用」と、縮めた写真だけを受け取る「軽い画面」（★だけのものと、ベストも選べるもの）がある。写真を縮めるのは、iPhoneに出ているリモコンの画面で、
縮めた写真を先に送る。画面が閉じていて縮められない時は、元の写真を軽い画面にも出す。
続けて何組も撮る時は「次の組へ」で区切る。見る画面はつないだまま替わり、直前の組だけは、次に区切るまで選べる。
組には名前を付けられる。先に登録しておくと、その組になった時に自動で付く。消す前に、選んだ人の数と最後に選ばれた時刻を見たり、締め切りまでの時間を軽い画面に出したりできる（時間が来たら選べなくする）。
このファイルを消すと、置き場は新しい鍵を受け付けない（wrangler.toml の OWNER を増やして登録し直す）。
"""

import errno
import http.client
import json
import os
import re
import secrets
import socket
import ssl
import threading
import time
from pathlib import Path
from urllib.parse import urlsplit

HERE = Path(__file__).resolve().parent
ADDRESS_FILE = HERE / "far_view.txt"
STATE_FILE = HERE / "far_view_state.json"
TIMEOUT = 20
BIG_TIMEOUT = 60            # 元の大きさの写真を送る時。別の列で送るので、長く待ってもほかを止めない
BEAT_SECONDS = 15           # つながっていることを、これだけの間隔で知らせる（見る側は45秒で「切れた」と出す）
IDLE_SECONDS = 3            # 撮り終わってこれだけ写真が来なければ、もう来ないと知らせる（カメラが写真を渡すまで、少し間が空く）
SMALL_SECONDS = 8           # 縮めた写真ができるのを待つ長さ
PAGE_SECONDS = 3            # リモコンの画面からこれだけ何も来なければ、閉じているとみなす
RETRY_SECONDS = (1, 2, 4, 8, 15)
QUEUE_BYTES = 100 * 1024 * 1024     # 電波の弱い間、まだ送れていない写真を覚えておく大きさ。あふれたら古い方から、元の写真、縮めた写真の順にあきらめる
MAX_BYTES = 8 * 1024 * 1024  # 置き場が受け取る写真1枚の上限（worker.js の MAX_BYTES に合わせる）
CLOSE_MINUTES = (1, 3, 5, 10)
COMING_MAX = 10             # 名前を先に登録できるのは、何組目までか
RESUME_SECONDS = 3600       # 送っている途中で落ちても、この間に起動し直せば続きから送る


class Denied(Exception):
    """置き場が、鍵や中身を理由に断った。送り直しても変わらない。"""


class FarSender:
    """photos() は新しい順の (番号, 中身)。番号は撮った時刻（ミリ秒）。

    plan() は (残りの回数, 全部の回数, 撮る時刻か None, カウントダウンの動き, 撮影や受け取りの途中か,
    カメラの電池（%）か None, 撮れなかった理由など)。
    撮る時刻は time.monotonic() のもので、1回目のカウントダウンの間だけ入れる。
    file_of(番号) は、カードの中での "107-9027" の形の番号（分からなければ空）。
    on_stars() には、★が変わるたびに [(人の見分け, 名前, [(番号, file_of の形, 付いているか), …], {ベストの番号: 何組目か}), …] を渡す。
    ★を変えた人の分だけが入っている。
    """

    def __init__(self, address: str, photos, plan, stop: threading.Event, file_of=lambda number: "", on_stars=lambda people: None):
        self.address, self.photos, self.plan, self.stop = address, photos, plan, stop
        self.file_of, self.on_stars = file_of, on_stars
        self.url = urlsplit(address)
        self.lane = threading.local()       # 接続は列ごとに持つ（知らせと縮めた写真の列、元の大きさの写真の列）
        self.big_lock = threading.Lock()    # 元の大きさの写真を送っている間、持っている
        self.stars_rev = ""     # 最後に受け取った★の版
        self.drop_stars = False     # 置き場の★も消すよう頼まれたか
        self.wake = threading.Event()
        self.lock = threading.Lock()
        self.done = set()       # 送ったか、送らないと決めた写真の番号
        self.queue = {}         # まだ送り終えていない写真。番号 → {"data": 中身, "set": 何組目か, "at": 覚えた時刻,
                                #   "small": 縮めた写真, "sent": 縮めた写真を送ったか, "plain": 縮められなかったか,
                                #   "gone": 元の写真をあきらめたか（縮めた写真で代える）}
        self.page_at = 0.0      # 写真を縮めるリモコンの画面から、最後に連絡が来た時刻
        self.plain = 0          # 縮められず、元の写真だけを送った枚数
        self.big = None         # 見ている画面のうち、モニター用の画面の数
        self.big_of = None      # それを聞いた時の viewers。変わっていたら聞き直す
        self.lost = 0           # 覚えきれず、どちらの大きさでも送れなかった枚数
        self.queue_lock = threading.Lock()
        self.sent = 0
        self.viewers = None     # 見ている画面の (数, 上限)。まだ分からなければ None
        self.own_open = False   # 確認用の画面がつながっているか
        self.fails = 0          # 続けて失敗した回数
        self.big_fails = 0      # 元の大きさの写真の列で、続けて失敗した回数
        self.offline = False    # 最後の失敗は、iPhoneがネットにつながっていないためか
        self.too_big = 0        # 大きすぎて置き場に断られた写真の大きさ（バイト）。次に元の大きさで送れたら0に戻す
        self.denied = False
        self.beat_at, self.saved_at = 0.0, 0.0
        self.told, self.told_busy = None, False     # 最後に知らせた中身と、途中かどうか
        self.busy_at = 0.0      # 最後に撮影や受け取りの途中だった時刻
        self.trip = 0.0         # 知らせ1回の、行って帰るまでの秒数
        try:
            self.state = json.loads(STATE_FILE.read_text("utf-8"))
            self.key, self.room = str(self.state["key"]), str(self.state["room"])
        except (OSError, ValueError, KeyError, TypeError):
            self.state = {}
            self.key, self.room = secrets.token_urlsafe(32), secrets.token_urlsafe(18)
        self.own = str(self.state.get("own") or secrets.token_urlsafe(12))      # 確認用の画面の合言葉
        self.on = bool(self.state.get("on"))
        self.ending = bool(self.state.get("ending"))
        self.set = int(self.state.get("set") or 1)          # 何組目か
        self.set_at = int(self.state.get("set_at") or 0)    # この組を始めた時刻（ミリ秒）。これより前の写真は、前の組に入れる
        self.told_set = 0       # 置き場に知らせた組
        self.began = int(self.state.get("began") or 0)      # この撮影を始めた時刻（ミリ秒）。組の名前を、前の撮影の分と混ぜないため
        self.titles = {int(number): str(name) for number, name in (self.state.get("titles") or {}).items()}     # 何組目か → 名前
        self.coming = {int(number): str(name) for number, name in (self.state.get("coming") or {}).items()}     # 先に登録した名前。何組目か → 名前（終えても残す）
        self.closing = str(self.state.get("closing") or "")     # 締め切りを知らせている組（"old" 前の組、"all" 全部）
        self.close_at = float(self.state.get("close_at") or 0)      # その締め切りの時刻（1970年からの秒数）
        self.picks = {}         # 人の見分け → {何組目か: (★の数, ベストの数, 最後に選んだ時刻か None)}
        self.only = bool(self.state.get("only"))    # 縮めた写真だけを送るか（モニター用を使わない）
        self.old = [str(room) for room in self.state.get("old") or []]      # 使わなくなったと、まだ知らせていない前のアドレス
        if self.on and not 0 <= time.time() - self.state.get("seen", 0) < RESUME_SECONDS:
            self.on, self.ending = False, True      # 前の撮影の続きではないので、残っている写真を消す

    @classmethod
    def load(cls, photos, plan, stop, *more):
        try:
            address = ADDRESS_FILE.read_text("utf-8").strip().rstrip("/")
        except (OSError, ValueError):
            return None
        return cls(address, photos, plan, stop, *more) if urlsplit(address).netloc else None

    def save(self):
        self.saved_at = time.monotonic()
        draft = STATE_FILE.with_name("far_view_state.new.json")     # 書いている途中で落ちても、鍵をなくさない
        draft.write_text(json.dumps({"key": self.key, "room": self.room, "own": self.own, "on": self.on, "only": self.only, "set": self.set, "set_at": self.set_at,
                                          "began": self.began, "titles": self.titles, "coming": self.coming, "closing": self.closing, "close_at": self.close_at,
                                          "ending": self.ending, "old": self.old, "seen": time.time()}), "utf-8")
        os.replace(draft, STATE_FILE)

    # ---- ブラウザから ----
    def start(self) -> bool:
        with self.lock:
            if self.on or self.ending:
                return self.on
            self.done = {number for number, _ in self.photos()}     # 始める前の写真は送らない
            self.sent, self.fails, self.big_fails, self.denied, self.told, self.viewers = 0, 0, 0, False, None, None
            self.stars_rev, self.drop_stars, self.own_open, self.too_big = "", False, False, 0
            self.queue, self.set, self.set_at, self.told_set, self.plain, self.lost, self.big = {}, 1, 0, 0, 0, 0, None
            self.began, self.titles, self.closing, self.picks = int(time.time() * 1000), {}, "", {}
            self.name_from_coming()
            self.on = True
            self.save()
        self.wake.set()
        return True

    def turn(self) -> bool:
        """次の組へ。まだ送っていない写真は、前の組として送る。"""
        with self.lock:
            if not self.on:
                return False
            self.waiting()
            self.set, self.set_at, self.sent = self.set + 1, int(time.time() * 1000), 0
            self.closing = ""
            self.name_from_coming()
            self.save()
        self.wake.set()
        return True

    def name_from_coming(self):
        """始まった組に、先に登録した名前を付ける。"""
        if self.coming.get(self.set):
            self.titles[self.set] = self.coming[self.set]

    def book(self, group: int, name: str) -> bool:
        """これからの組の名前を、先に登録する。空なら、登録をなくす。始まった組の名前は title で直す。"""
        with self.lock:
            if not (self.set if self.on else 0) < group <= COMING_MAX:
                return False
            self.coming[group] = " ".join(name.split())[:20]
            self.save()
        return True

    def title(self, group: int, name: str) -> bool:
        """組に名前を付ける。空なら、名前をなくす。見る人の画面に出ている、今の組と前の組だけ。"""
        with self.lock:
            if not self.on or group not in (self.set, self.set - 1) or group < 1:
                return False
            self.titles[group] = " ".join(name.split())[:20]
            self.save()
        self.wake.set()
        return True

    def close_soon(self, what: str, minutes: int = 5) -> bool:
        """minutes 分後に締め切る。軽い画面に残り時間を出し、時間が来たら選べなくする。what は "old"（前の組）か "all"（全部）。

        同じものをもう一度頼むと、やめる（締め切った後なら、また選べるようになる）。"""
        with self.lock:
            if not self.on or what not in ("old", "all") or what == "old" and self.set < 2 or minutes not in CLOSE_MINUTES:
                return False
            self.closing = "" if self.closing == what else what
            self.close_at = time.time() + minutes * 60 if self.closing else 0
            self.save()
        self.wake.set()
        return True

    def picked(self, group: int):
        """その組を選んだ人のまとめ。best はベストまで選んだ人、star は★だけの人の数、ago は最後に選ばれてからの秒数。"""
        found = [sets[group] for sets in list(self.picks.values()) if sets.get(group) and sets[group][0]]
        times = [sets[group][2] for sets in list(self.picks.values()) if sets.get(group) and sets[group][2]]
        return {"best": sum(best > 0 for _, best, _ in found), "star": sum(not best for _, best, _ in found),
                "ago": max(0, round(time.time() - max(times))) if times else None}

    def light_only(self) -> bool:
        """縮めた写真だけを送るかを替える。"""
        with self.lock:
            self.only = not self.only
            self.too_big = 0
            self.save()
        self.wake.set()
        return True

    # ---- 写真を縮める（リモコンの画面に頼む） ----
    def to_shrink(self) -> list:
        """まだ縮めていない写真の番号。新しい順。リモコンの画面が、様子を聞きに来るたびに呼ぶ。"""
        self.page_at = time.monotonic()
        return [number for number, photo in self.waiting() if not (photo["small"] or photo["sent"] or photo["plain"])] if self.on else []

    def shrunk(self, number: int, data: bytes):
        """縮めた写真を受け取る。空なら、縮められなかった。"""
        with self.queue_lock:
            photo = self.queue.get(number)
            if photo and not photo["sent"]:
                good = data[:3] == b"\xff\xd8\xff" and len(data) < len(photo["data"])
                photo["small"], photo["plain"] = data if good else b"", not good
        self.wake.set()

    def next_photo(self, small: bool):
        """今送れる写真の (番号, 写真)。small なら縮めた方、でなければ元の大きさの方。新しい方から。なければ None。"""
        now = time.monotonic()
        for number, photo in self.waiting():
            if (photo["small"] and (photo["gone"] or not photo["sent"]) if small else
                    not photo["gone"] and (photo["sent"] or photo["plain"] or not photo["small"]
                                           and (now - photo["at"] > SMALL_SECONDS or now - self.page_at > PAGE_SECONDS))):
                return number, photo
        return None

    def first(self, photo: dict) -> bool:
        """写真を送れたことを記す。縮めた方も元の方も、まだ送れていなかったなら True。"""
        with self.queue_lock:
            new, photo["sent"] = not photo["sent"], True
        return new

    def finish(self) -> bool:
        with self.lock:
            if self.on:
                self.on, self.ending, self.fails = False, True, 0
                self.save()
        self.wake.set()
        return True

    def renew(self, own: bool = False) -> bool:
        """人に渡すアドレスを作り直す。前のアドレスでは見られなくなり、開くとその案内が出る。確認用の画面だけは、新しい方へ自動で移る。

        own なら確認用の合言葉も替え、確認用の画面も移らないようにする（確認用を人に渡してしまった時のため）。"""
        with self.lock:
            if self.on or self.ending:
                return False
            self.old = [*self.old, self.room][-20:]
            self.fails = 0
            self.room = secrets.token_urlsafe(18)
            if own:
                self.own = secrets.token_urlsafe(12)
            self.save()
        self.wake.set()
        return True

    def waiting(self) -> list:
        """まだ送り終えていない写真の (番号, queue の中身)。新しい順。"""
        with self.queue_lock:
            for number, data in self.photos():
                if number not in self.done and number not in self.queue:
                    self.queue[number] = {"data": data, "set": self.set if number > self.set_at else self.set - 1,
                                          "at": time.monotonic(), "small": b"", "sent": False, "plain": False, "gone": False}
            size = sum(len(photo["data"]) + len(photo["small"]) for photo in self.queue.values())
            for number in sorted(self.queue)[:-1]:      # 縮めた写真があれば、元の写真だけをあきらめる
                photo = self.queue[number]
                if size > QUEUE_BYTES and photo["small"] and not photo["gone"]:
                    size -= len(photo["data"])
                    photo["data"], photo["gone"] = b"", True
            for number in sorted(self.queue)[:-1]:
                if size <= QUEUE_BYTES:
                    break
                photo = self.queue.pop(number)
                size -= len(photo["data"]) + len(photo["small"])
                self.lost += not photo["sent"]
                self.done.add(number)
            return [(number, self.queue[number]) for number in sorted(self.queue, reverse=True)]

    def forget(self, number: int):
        with self.queue_lock:
            self.done.add(number)
            self.queue.pop(number, None)

    def why(self) -> str:
        """送れない理由と、直し方。困っていなければ空。"""
        if self.denied:
            return "置き場に断られました。送るための鍵が合っていません"
        if self.fails > 1 and (self.on or self.ending) or self.big_fails > 1 and self.on:
            if self.offline:
                return "iPhoneがネットにつながっていません。モバイル通信を確かめてください"
            if self.fails > 1:
                return "電波が弱くて送れません。電波が戻ったら自動で送ります"
            return "電波が弱く、元の大きさの写真を送れません。「モニター用を使わない」にすると軽くなります"
        if self.on and self.too_big:
            return f"写真が大きすぎて送れません（{self.too_big / 1024 / 1024:.1f}MB）。カメラのJPEGをM・NORMALにしてください"
        return ""

    def failed(self, err: Exception):
        self.offline = isinstance(err, socket.gaierror) or getattr(err, "errno", None) in (errno.ENETUNREACH, errno.ENETDOWN, errno.EHOSTUNREACH)

    def brief(self) -> dict:
        """いつも画面に出す分。"""
        return {"on": self.on, "ending": self.ending, "bad": self.denied or self.fails > 1 and (self.on or self.ending) or self.big_fails > 1 and self.on, "why": self.why(),
                "waiting": len(self.waiting()) if self.on else 0,
                "viewers": self.viewers[0] if self.on and self.viewers else None, "own": self.on and self.own_open, "set": self.set, "only": self.only}

    def info(self) -> dict:
        """「遠くへ送る」を開いたときに出す分。"""
        waiting = len(self.waiting()) if self.on else 0
        if self.denied:
            note = "置き場に断られました。鍵が合っていないようです"
        elif self.ending:
            note = ("まだ消せていません。電波が戻ったら消します（消せなくても24時間で消えます）" if self.fails > 1
                    else "ネットの写真を消しています")
        elif not self.on:
            note = "" if not self.old else ("前のアドレスの画面には、電波が戻ったら知らせます" if self.fails > 1
                                            else "前のアドレスの画面に知らせています")
        elif self.fails > 1 or self.big_fails > 1:
            note = f"送れていません（まだの写真 {waiting}枚）。電波が戻ったら送ります"
        elif waiting:
            note = f"送っています（あと{waiting}枚）"
        else:
            note = f"{self.sent}枚送りました" if self.sent else "次の組を待っています。撮ると送ります" if self.set > 1 and self.told else "つながっています。撮ると送ります" if self.told else "置き場につないでいます"
        page, light, best = (f"{self.address}/{kind}/{self.room}" for kind in "vsb")
        if self.on and self.plain:
            note += f"。縮められなかった写真 {self.plain}枚は、軽い画面にも元の大きさで出しています"
        if self.on and self.lost:
            note += f"。電波が弱く、{self.lost}枚は送れませんでした"
        own = f"{page}#{self.own}"
        return {**self.brief(), "note": note, "address": page if self.on else "", "code": qr_path(page) if self.on else "",
                "lightAddress": light if self.on else "", "lightCode": qr_path(light) if self.on else "",
                "bestAddress": best if self.on else "", "bestCode": qr_path(best) if self.on else "",
                "big": self.big if self.on else None,
                "title": self.titles.get(self.set, ""), "oldTitle": self.titles.get(self.set - 1, ""), "closing": self.closing, "closeLeft": max(0, round(self.close_at - time.time())) if self.closing else None,
                "closeMinutes": CLOSE_MINUTES, "coming": [self.coming.get(group, "") for group in range(1, COMING_MAX + 1)],
                "picks": self.picked(self.set), "oldPicks": self.picked(self.set - 1) if self.set > 1 else None,
                "ownAddress": own if self.on else "", "ownCode": qr_path(own) if self.on else "",
                "limit": self.viewers[1] if self.viewers else None}

    # ---- 送る ----
    @property
    def link(self):
        return getattr(self.lane, "link", None)

    @link.setter
    def link(self, link):
        self.lane.link = link

    def call(self, method: str, path: str, body: bytes = b"", kind: str = "application/json", room: str = "", timeout: int = TIMEOUT) -> bytes:
        """1回分のやり取り。しばらく使わない間に切れた接続なら、つなぎ直して1度だけやり直す。"""
        while True:
            fresh = self.link is None
            try:
                if fresh:
                    self.link = (http.client.HTTPConnection(self.url.netloc, timeout=timeout)
                                 if self.url.scheme == "http" else
                                 http.client.HTTPSConnection(self.url.netloc, timeout=timeout,
                                                             context=ssl.create_default_context()))
                self.link.request(method, f"/api/{room or self.room}{path}", body,
                                  {"Authorization": "Bearer " + self.key, "Content-Type": kind})
                answer = self.link.getresponse()
                text = answer.read()
            except (OSError, http.client.HTTPException) as err:
                self.close()
                if fresh or isinstance(err, TimeoutError):
                    raise
                continue
            if answer.status in (403, 413, 415):
                raise Denied(answer.status)
            if answer.status != 200:
                self.close()
                raise ConnectionError(f"HTTP {answer.status}")
            self.read_viewers(text.decode("utf-8", "replace"))      # 写真への返事には、見ている画面の数が入る
            return text

    def read_viewers(self, text: str):
        found = re.fullmatch(r"(\d+)/(\d+)", text)
        if found:
            self.viewers = int(found[1]), int(found[2])

    def beat(self, **news):
        """つながっていることと今の様子を知らせ、見ている画面の数と、新しい★を受け取る。"""
        drop = self.drop_stars
        titles = {group: self.titles[group] for group in (self.set - 1, self.set) if self.titles.get(group)}
        answer = self.call("POST", "/beat", json.dumps({**news, "set": self.set, "own": self.own, "stars": self.stars_rev, "drop": drop,
                                                              "titles": titles, "closing": self.closing,
                                                              "closeIn": round((self.close_at - time.time()) * 1000) if self.closing else None}).encode())
        try:
            answer = json.loads(answer)
            self.read_viewers(answer["viewers"])
            self.own_open = answer.get("own") is True
            self.big = answer["big"] if isinstance(answer.get("big"), int) else None
            self.big_of = self.viewers
            stars = answer["stars"]
            if self.drop_stars and not drop:        # 待つ間に、消すよう頼まれた。古い★は受け取らない
                return
            self.drop_stars = False
            if drop:
                self.picks = {}
            if stars:
                for person in stars["people"]:
                    self.picks[str(person["key"])] = {
                        int(group): (int(on), int(best), None if ago is None else time.time() - ago)
                        for group, on, best, ago in person.get("sets") or []}
                self.on_stars([(str(person["key"]), " ".join(str(person["name"]).split())[:20],
                                [(int(number), str(file), bool(on)) for number, file, on in person["marks"]],
                                {int(number): int(group) for number, group in person.get("best") or []})
                               for person in stars["people"]])
                self.stars_rev = str(stars["rev"])
        except (ValueError, KeyError, TypeError):       # ★を知らない、前の置き場
            pass

    def close(self):
        if self.link:
            self.link.close()
        self.link = None

    def leave_old(self):
        """前のアドレスを1つ、使わなくなったことにする。残っている写真も消える。"""
        room = self.old[0]
        self.call("DELETE", f"?moved=1&own={self.own}&next={self.room}", room=room)
        with self.lock:
            self.old = [other for other in self.old if other != room]
            self.save()

    def step(self):
        """今やることを1つだけする。"""
        if self.ending:
            if self.big_lock.locked():      # 送っている途中の写真が、消した後に届かないように待つ
                return
            self.beat(left=0, total=0, busy=False)      # 終える直前に付いた★も、消す前に受け取る
            self.call("DELETE", "")
            with self.lock:
                self.ending = False
                self.save()
            self.close()
            print("遠くへ送るのを終え、ネットの写真を消しました", flush=True)
            return
        if not self.on:
            if self.old:
                self.leave_old()
            if not self.old and not self.on:
                self.close()
            return
        waiting = self.next_photo(True)
        left, total, shoot_at, look, busy, battery, trouble = self.plan()
        group = self.set
        now, news = time.monotonic(), (left, total, shoot_at, battery, trouble, group, self.closing, self.close_at,
                                       self.titles.get(group, ""), self.titles.get(group - 1, ""))
        if busy:
            self.busy_at = now
        busy = now - self.busy_at <= IDLE_SECONDS
        # カウントダウンの始まりは、たまった写真より先に知らせる
        counting = shoot_at is not None and shoot_at - now > 1 and (self.told is None or shoot_at != self.told[2])
        if waiting and not counting and group in (1, self.told_set):       # 組が替わったことは、写真より先に知らせる
            self.send_photo(*waiting, True)       # たまっているときは、新しい写真から見せる
            self.beat_at = time.monotonic()
        elif (news != self.told or now - self.beat_at > BEAT_SECONDS
                or self.told_busy and not busy or self.drop_stars or self.viewers != self.big_of):
            kept = self.link is not None
            # 届くまでの長さ（往復の半分）を引いて、見る側の数字を合わせる
            wait = None if shoot_at is None else max(0, round((shoot_at - now - self.trip / 2) * 1000))
            self.beat(**{"left": left, "total": total, "in": wait, "look": look, "busy": busy,
                         "battery": battery, "trouble": trouble})
            self.beat_at, self.told, self.told_busy, self.told_set = time.monotonic(), news, busy, group
            if kept:        # つなぎ直した分の長さは入れない
                self.trip = min(1.0, self.beat_at - now)
            if time.monotonic() - self.saved_at > 60:
                with self.lock:
                    if self.on:
                        self.save()
        elif self.old:      # 送っている間は、ほかにすることがない時に
            self.leave_old()

    def send_photo(self, number: int, photo: dict, small: bool):
        # この写真で終わりか。縮めた写真を送れた後で元の写真も送るのは、モニター用を使う時だけ。
        # 元の写真をあきらめた時は、もう送ってあっても、終わりの印を付けて送り直す（モニター用にも縮めた写真を出すため）
        last = small and (self.only or photo["gone"])
        if not small and photo["sent"] and self.only:       # 待つ間に、モニター用を使わないことにした
            return self.forget(number)
        data = photo["small"] if small else photo["data"]
        if not data:        # 選んでから送るまでの間に、元の写真をあきらめた
            return
        kind = "&light=1" + "&last=1" * last if small else "&late=1" * photo["sent"]
        began = time.monotonic()
        try:
            if len(data) > MAX_BYTES:       # 断られると分かっている写真に、電波を使わない
                raise Denied(413)
            self.call("PUT", f"/photo/{number}?at={number}&file={self.file_of(number)}&set={photo['set']}{kind}", data, "image/jpeg",
                      timeout=TIMEOUT if small else BIG_TIMEOUT)
        except Denied as err:
            if err.args[0] == 403:
                raise
            print(f"この写真は送れません（{len(data) / 1024:.0f}KB）", flush=True)
            if small:
                photo["sent"], photo["small"] = True, b""
                last = photo["gone"]
            elif photo["small"]:        # 大きすぎる写真は、縮めた写真で代える
                with self.queue_lock:
                    photo["data"], photo["gone"] = b"", True
                self.wake.set()
                return
            elif err.args[0] == 413:
                self.too_big = len(data)
        else:
            if self.first(photo):
                self.sent += photo["set"] == self.set
                self.plain += not small
            if not small:
                self.too_big = 0
            print(f"遠くへ{'縮めて' * small}送りました（{len(data) / 1024:.0f}KB、{time.monotonic() - began:.1f}秒）", flush=True)
        if last or not small:
            self.forget(number)

    def deny(self):
        self.denied = True
        with self.lock:
            self.on = self.ending = False
            self.save()

    def run_big(self):
        """元の大きさの写真だけを送る列。遅い電波で詰まっても、つながっている知らせと縮めた写真を止めない。"""
        while not self.stop.is_set():
            pause = 0.3
            with self.big_lock:
                # 組が替わったことは、写真より先に知らせる。on は big_lock を持ってから見る（終える時に、消した後で送らない）
                waiting = self.on and self.set in (1, self.told_set) and self.next_photo(False)
                if waiting:
                    try:
                        self.send_photo(*waiting, False)
                        self.big_fails = 0
                    except Denied:
                        self.deny()
                    except (OSError, http.client.HTTPException) as err:
                        self.failed(err)
                        self.big_fails += 1
                        if self.big_fails == 2:
                            print(f"元の大きさの写真を遠くへ送れません（{type(err).__name__}）。続けて試します", flush=True)
                        pause = RETRY_SECONDS[min(self.big_fails, len(RETRY_SECONDS)) - 1]
                elif not self.on:
                    self.close()
                    pause = 1
            self.stop.wait(pause)
        self.close()

    def run(self):
        if self.on:
            self.done = {number for number, _ in self.photos()}
        threading.Thread(target=self.run_big, daemon=True).start()
        while not self.stop.is_set():
            if not (self.on or self.ending or self.old) or self.denied:
                self.wake.wait(1)
                self.wake.clear()
                continue
            try:
                self.step()
                self.fails = 0
                pause = 0.3
            except Denied:
                self.deny()
                continue
            except (OSError, http.client.HTTPException) as err:
                self.failed(err)
                self.fails += 1
                if self.fails == 2:
                    print(f"遠くへ送れません（{type(err).__name__}）。続けて試します", flush=True)
                pause = RETRY_SECONDS[min(self.fails, len(RETRY_SECONDS)) - 1]
            self.wake.wait(pause)
            self.wake.clear()
        self.close()


# ===== アドレスのQRコード（37×37、誤り訂正L。106文字まで） =====
QR_SIZE, QR_DATA, QR_CHECK = 37, 108, 26


def _check_bytes(data: bytes) -> bytes:
    """誤り訂正の26バイト（リード・ソロモン符号）。"""
    power, x = [], 1
    for _ in range(255):
        power.append(x)
        x = x << 1 ^ (0x11D if x & 0x80 else 0)
    log = {value: i for i, value in enumerate(power)}

    def times(a, b):
        return power[(log[a] + log[b]) % 255] if a and b else 0

    poly = [1]
    for i in range(QR_CHECK):
        poly = [a ^ times(b, power[i]) for a, b in zip(poly + [0], [0] + poly)]
    rest = list(data) + [0] * QR_CHECK
    for i in range(len(data)):
        first = rest[i]
        for j, value in enumerate(poly):
            rest[i + j] ^= times(value, first)
    return bytes(rest[-QR_CHECK:])


def qr_rows(text: str) -> list:
    """黒を1とした、37行37列。"""
    raw = text.encode()
    if len(raw) > 106:
        raise ValueError("長すぎます")
    bits = f"0100{len(raw):08b}" + "".join(f"{b:08b}" for b in raw) + "0000"
    data = int(bits, 2).to_bytes(len(bits) // 8, "big")
    data += bytes((0xEC, 0x11) * QR_DATA)[:QR_DATA - len(data)]
    stream = "".join(f"{b:08b}" for b in data + _check_bytes(data)) + "0" * 7
    n = QR_SIZE
    grid = [[None] * n for _ in range(n)]

    def put(row, column, value):
        if 0 <= row < n and 0 <= column < n:
            grid[row][column] = int(value)

    for top, start in ((0, 0), (0, n - 7), (n - 7, 0)):       # 3つの角の目印と、まわりの白
        for r in range(-1, 8):
            for c in range(-1, 8):
                ring = max(abs(r - 3), abs(c - 3))
                put(top + r, start + c, ring in (0, 1, 3))
    for i in range(8, n - 8):
        grid[6][i] = grid[i][6] = 1 - i % 2
    for r in range(-2, 3):
        for c in range(-2, 3):
            put(30 + r, 30 + c, max(abs(r), abs(c)) != 1)
    mask_info = 0b01 << 3       # 誤り訂正L、模様0
    rest = mask_info << 10
    for i in range(14, 9, -1):
        if rest >> i & 1:
            rest ^= 0b10100110111 << i - 10
    info = (mask_info << 10 | rest) ^ 0b101010000010010
    for i in range(15):
        bit = info >> i & 1
        row = i if i < 6 else i + 1 if i < 8 else n - 15 + i
        put(row, 8, bit)
        column = n - 1 - i if i < 8 else 7 if i == 8 else 14 - i
        put(8, column, bit)
    grid[n - 8][8] = 1
    at, up = 0, True
    for right in (*range(n - 1, 6, -2), 5, 3, 1):
        for row in range(n - 1, -1, -1) if up else range(n):
            for column in (right, right - 1):
                if grid[row][column] is None:
                    grid[row][column] = int(stream[at]) ^ ((row + column) % 2 == 0)
                    at += 1
        up = not up
    return grid


def qr_path(text: str) -> str:
    """45×45の枠に置く、SVGの線。黒い所を横につなげる。"""
    parts = []
    for y, row in enumerate(qr_rows(text)):
        x = 0
        while x < QR_SIZE:
            width = 0
            while x + width < QR_SIZE and row[x + width]:
                width += 1
            if width:
                parts.append(f"M{x + 4} {y + 4}h{width}v1h-{width}z")
            x += width + 1
    return "".join(parts)
