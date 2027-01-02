#!/usr/bin/env python3
"""
Nikon Z5II をブラウザから操作する、シンプルなリモコン。

できること:
  1. カメラが見ている映像（ライブビュー）を全画面に出す
  2. 丸いボタンでシャッターを切る（ピントを合わせてから撮影）
  3. 撮った写真を全画面に出す（カメラ本体のシャッターで撮った写真も）
  4. 前の写真に戻る（横になぞる）、拡大する（2回たたく・2本指）
  5. セルフタイマー（2秒〜5分。もう一度丸いボタンを押すとやめる）。
     続けて撮る（3〜30回。間隔は、撮り終えて約2秒後か、5秒〜1分ごと）、撮る瞬間を音で知らせる、もできる（音は押した端末で鳴る）。
     5秒以上の間隔では、次までの秒数を出し、1回ごとに合図も鳴らす。15秒以上なら、触らない間は撮る5秒前まで映像を止める
     残り10秒からの動きは、絞りが閉じる・光のふちが減る、の2つから選ぶ（全部の画面に出る）
  6. 撮られる人のための、映像の左右反転。カメラを傾けると映像も一緒に傾き、縦に構えると縦になる
     （端末ごとに「横のまま」「縦のまま」「固定」も選べる。「縦のまま」は、縦画面いっぱいに横の映像を出し、
     ボタンや文字も回す。端末を横に持って見る。上側が左か右かは、iPhoneでは
     持ち方に合わせて自動で替わる。傾きを読めない端末では「上下」で替える。
     「固定」は、カメラをどう傾けても映像の枠を動かさず、いつも画面いっぱいに出す。縦画面での上下は、カメラの構え方に合わせて自動で替わる）
  7. 同じ構図で撮るために、前の写真を映像へ薄く重ねる
  8. 好きな写真に★を付け、★の写真だけを見返す（どの画面で付けても全部の画面に出る）
  9. 2枚を並べて比べる（拡大は2枚同時に動く）
 10. カメラの電池残量を出す（/view だけ。残り20%から赤くなる。20%と10%になったら文字でも知らせる）。押すと、向きの調査用の表示が下に出る
     数分使うと、最近の減り方から「あと約何分」も出す
 11. シャッタースピード・絞り・ISO感度を変える（/view だけ。カメラのダイヤルも使える）
 12. テスト記録（電池・接続の途切れ・映像の速さを自動で残し、終わりに結果を文字で出す。/view だけ）
 13. ピント枠を映像に出す。映像を押すと、そこへ枠を動かしてピントを合わせる（合うと緑になる）。
     「拡大」で枠のまわりを大きくする（3倍・6倍・24倍。6倍で、カメラの1画素がそのまま見える）。拡大中は、なぞると
     見る場所が動く。撮るときは自動で全体に戻る（操作は /view だけ。拡大した映像は全部の画面に出る）
     長く押すと、ピントを合わせてから6倍にする。拡大中は「手前」「奥」でピントを少しずつ動かせる。
     合わせたピントは固定され、撮るときに合わせ直さない（撮り終わるか、解除すると元に戻る）
 14. 1分間だれも触らなければ、映像を止めてカメラの電池を節約する。どの画面でも、押すと再開する
     （シャッターは止まったままでも押せる。タイマーの間と撮影中は止めない）
     「自動停止」を押すと、1分・30秒・なしに替わる（全部の画面に効く。起動し直すと1分に戻る）
 15. 写真を見ているとき「ピント」を押すと、撮ったときにピント枠があった場所を拡大する
     （映像が止まっている間にカメラ側で撮った写真は、枠の場所が分からないので押せない）
 16. 「写真だけ」を押すと、映像を止めたまま、撮った写真を次の1枚まで大きく出し続ける（電池の節約。全部の画面に効く）
     この画面のシャッターやタイマーを使う間だけ、映像が動く。起動し直すと切に戻る
 17. 「水平」を押すと、カメラの左右の傾きを、映像の中の線と数字で出す（1度未満で緑になる。/view だけ。端末ごとに覚える）
     横に構えているときは、前後の傾きも右の縦の目盛りに出す（縦に構えると、カメラが前後の傾きを送ってこない）
 18. 「遠くへ送る」を押すと、撮った写真をネットの置き場へ送り、離れた場所の画面に出す（/view だけ）
     同じ場所に far_send.py と、置き場のアドレスを書いた far_view.txt があるときだけ使える
     「自分の確認用」のQRコードで開いた1画面は、次の撮影も自動でつながり、満員でも入れる。ほかの画面とは分けて数える
     組に名前を付けると、見る人の画面と★一覧に出る。先に登録しておくと、その組になった時に自動で付く。選んだ人の数を見て、締め切りまでの時間を軽い画面に出すこともできる（時間が来たら選べなくなる）
 19. ★を付けた写真のファイル番号を「★一覧」に残す（/view だけ。起動し直しても残る。コピーできる）
     「遠くへ送る」の画面で付けた★は、人ごとに分けて並べ、最後に、2人以上が選んだ写真をまとめる
 20. カードの残り枚数を、電池残量の隣に出す（/view だけ。残り200枚・50枚・0枚で、文字でも知らせる）
 21. 「構図」を押すと、三分割線と、9:16・4:5・1:1の枠を映像に重ねる（端末ごとに覚える。撮った写真は切り抜かない）
 22. 写真を見ているとき、撮ったときのシャッタースピード・絞り・ISO感度を出す。2枚を比べるときは、違う値を黄色にする（/view だけ）
 23. 「白とび」を押すと、写真の白く飛んだ所を赤いしま模様で示す（/view だけ。端末ごとに覚える。写真そのものは変えない）
 24. ★を付けた写真は、リモコンを止めても残す（新しい100枚まで。次に起動したときも見返せる）
 25. いつもは使わないボタン（遠くへ送る・自動停止・テスト・反転・映像の向き）は「その他」にまとめる

使い方（iPhoneの a-Shell。テザリングはオンにしておく）:
  python3 ~/Documents/camera_remote.py
そのあと、iPhoneのWi-Fiにつないだ別の機器のブラウザで
  http://172.20.10.1:8765/view
を開く。撮影中は a-Shell を前面に出したままにする。
起動すると、iPhoneでも a-Shell の中のブラウザで同じ画面が開く（a-Shellが前面のままなので止まらない）。
開かせたくないときは --no-open を付ける。
写真中継の「撮影に戻る」は、押した時刻を --resume に付けて起動する。前のリモコンが動いたままだと、
この起動は順番待ちになり、止めた後に動き出してしまう。押してから時間がたっていれば、何もせずに終わる。
人に渡す機器では http://172.20.10.1:8765/watch を開く。シャッターのない、見る専用の画面になる。

写真中継（photo_receiver.py）と同じ住所を使う。a-Shellでは同時に1つしか
動かせないので、タブレット側のQRコードやボタン、止めるためのショートカットを
どちらでもそのまま使えるようにするため。

最初の1回だけ、camera_check.py でペア設定を済ませておくこと。
同じ場所に camera_check.py と photo_receiver.py が必要。
写真の原本はカメラのカードに残る。このプログラムが保存するのは、★を付けた写真の控えだけ（remote_photos フォルダ）。
★を外した写真の控えは、次に起動したときに消える。
カメラを連写設定にしていると、1回の合図で連写する。受け取って見せるのは、1回につき最初・真ん中・最後の3枚だけ。
見返せるのは、動いている間に撮った20枚と、★の写真。20枚からあふれたら、★のない古い写真から消える。

注意: 同じWi-Fiにつないだ人は誰でもこの画面を開き、シャッターを切れる。
"""

import argparse
import hashlib
import json
import math
import os
import queue
import re
import struct
import socket
import threading
import time
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import parse_qs, quote, urlsplit

from camera_check import (
    BUSY, CAPTURE, CLOSE_SESSION, DEVICE_READY, END_LIVE, GET_PROP, LIVE_IMAGE, OK, OPEN_SESSION,
    PROP_BATTERY, START_LIVE, Camera, InitRefused, candidates, code_text, load_state,
    read_packet, send_packet, try_connect, wait_ready)
from photo_receiver import (
    JUST_STARTED_SECONDS, ListenerBroken, ViewerServer, started_at)
try:
    from far_send import FarSender
except ImportError:         # 離れた場所へ送らないなら、なくてよい
    FarSender = None

HTTP_PORT = 8765
VERSION = hashlib.sha1(Path(__file__).read_bytes()).hexdigest()[:4]      # 今動いている版の見分け（中身が変われば変わる）
STORAGE_INFO = 0x1005       # カード1枚の、空きと残り枚数
GET_STORAGES, GET_OBJECT, LARGE_THUMB, GET_EVENT = 0x1004, 0x1009, 0x90C4, 0x90C7
# 「PCと接続」では標準の読み出し（1008・1009）が断られるため、
# Nikon独自の命令で大きさを聞き、少しずつ読む
OBJECT_SIZE, READ_PART, LIST_OBJECTS = 0x9421, 0x9431, 0x9434
READ_CHUNK = 1024 * 1024
EVENT_OBJECT_ADDED = 0x4002
AF_THEN_SHOOT, SHOOT_AS_IS = 0xFFFFFFFE, 0xFFFFFFFF      # ピントを合わせてから撮る、今のピントのまま撮る
OUT_OF_FOCUS, LENS_END, STEP_SMALL = 0xA002, 0xA00C, 0xA00E

FRAME_SECONDS = 1 / 30      # これより速く受け取っても見た目は変わらず、電池だけ減る
SLOW_SECONDS = 0.2          # なめらかな映像が要らない間（長いタイマーの待ち時間、写真を見ている間）の、映像の間隔
IDLE_SECONDS = 10           # 誰も見ていなければライブビューを止める
REST_SECONDS = (60, 30, 0)  # 見ていても、これだけ触らなければライブビューを止める。最初の値で始まる。0は止めない
KEEP_PHOTOS = 20            # 見返せるように覚えておく枚数
MAX_SMALL = 1024 * 1024     # 軽い画面のために縮めた写真の上限
KEEP_BYTES = 80 * 1024 * 1024   # 大きい写真が続いたときは、枚数より先にここで区切る
TIMER_SECONDS = (0, *range(2, 301))     # 0は、すぐ撮る
LOOKS = ("iris", "edge")    # 残り10秒からの動き（絞り・光のふち）
HOTSPOT_LINK = "shortcuts://run-shortcut?name=" + quote("テザリング")       # iPhoneで作っておくショートカットの名前
# 映像1コマごとに付く情報の、カメラの向きの場所と、値ごとの映像を時計回りに回す角度
# （Z5IIで確かめた。0は横、1は縦でボタンが上、2は縦でボタンが下）
HELD_AT, HELD = 37, {0: 0, 1: 270, 2: 90}
# 同じく、傾きの角度の場所。65536で1度。横で0度、左へ傾けると増え、縦でボタンが上なら90度、下なら270度
ANGLE_AT = 52
# 同じく、前後の傾き。0〜360度で、レンズを上に向けると増える。縦に構えている間は -1 が届く
TILT_AT = 56
THIRD_AT = 60       # 縦に構えたときの前後の傾き。シャッターボタンが上なら0、下なら180が水平で、横に構えている間は届かない
AUTO_AREAS = 197, 207       # 写真の記録にある、カメラがピントの場所を選ぶAFエリア（オートエリア、3D-トラッキング）
# 同じく、ピントの情報の場所。12番目から2バイトずつ、全体の幅・高さ、見えている範囲の幅・高さ・中心、枠の幅・高さ・位置
VIEW_AT, FOCUSED_AT = 12, 48        # 48番目は、ピントが合うと2
AF_DRIVE, MOVE_FRAME, MOVE_LENS = 0x90C1, 0x9205, 0x9204
NEARER, FARTHER = 1, 2      # MOVE_LENS の向き
LENS_MOST = 3000            # 一度に動かすピントの量の上限
FRAME_SLIP = 100            # 枠がこれより動いたら、カメラ側で動かしたとみなす（画素）
PROP_ZOOM, PROP_LIVE_SIZE = 0xD1BD, 0xD1AC
ZOOMS = (0, 2048, 1024, 256)    # 拡大したときに見える幅（画素）。0は全体。映像の幅は1024なので、1024で等倍。256が最大
LIVE_NORMAL, LIVE_LARGE = 2, 3      # 映像の幅は640と1024。大きい方は電池と通信を使うので、拡大中だけ
SHOT_COUNTS = (1, 3, 5, 10, 20, 30)     # 1回の注文でシャッターを切る回数
# 変えられる設定。シャッタースピードは、規格の番号（500D）だと値が丸められるのでNikon独自の番号を使う
GET_DESC, SET_PROP, PROP_MODE = 0x1014, 0x1016, 0x500E
SETTINGS = {"shutter": 0xD100, "aperture": 0x5007, "iso": 0x500F}
VALUE_SIZES = {3: 2, 4: 2, 5: 4, 6: 4}      # 値の種類ごとのバイト数
MODES = {1: "M", 2: "P", 3: "A", 4: "S", 0x8010: "AUTO"}
FIXED = {"shutter": ("P", "A", "AUTO"), "aperture": ("P", "S", "AUTO"), "iso": ("AUTO",)}   # カメラが決めるモード
SETTING_SECONDS = 0.4       # 設定を1つ聞き直す間隔（ダイヤルで変えたときに追いかけるため）
BATTERY_SECONDS = 60        # カメラの電池残量を聞き直す間隔
BATTERY_LOW = (10, 20)      # 残量がここまで減ったら、1回ずつ文字で知らせる（%）
CARD_LOW = (0, 50, 200)     # カードの残りがここまで減ったら、1回ずつ文字で知らせる（枚）
LONG_SECONDS = 2            # これ以上の露光は、残り時間を画面に出す
SHOT_SECONDS = 2 * 900 + 120    # 撮り終わるのを待つ長さ。一番長い露光（15分）と、同じだけかかるノイズ低減の分
WORKING = (BUSY, 0xA200, 0xA201, 0xA202)    # カメラが撮影中・処理中のときの返事
TWIN_SECONDS = 120          # RAW+JPEGの2つ目のファイルが、これより早く届いたら、同じ写真とみなす
QUIET_SECONDS = 0.7         # 次の写真がこれより早く届く間は、1回の連写とみなす
TEST_FILE = Path(__file__).resolve().parent / "remote_test.json"     # テスト記録。始めるたびに新しくなる
STARS_FILE = Path(__file__).resolve().parent / "remote_stars.json"   # ★を付けた写真のファイル番号
EYE_PARTS = {"vision_bundle.mjs": "text/javascript", "vision_wasm_internal.js": "text/javascript", "vision_wasm_internal.wasm": "application/wasm",
             "face.tflite": "application/octet-stream", "eyes.task": "application/octet-stream"}       # 瞳チェックの部品。eye_check.py が eye_parts/ に取り込む
SHELF_DIR = Path(__file__).resolve().parent / "remote_photos"      # ★を付けた写真の控え
SHELF_PHOTOS = 100          # 控えを残す枚数。あふれたら古い写真から消す（番号は★一覧に残る）
SHELF_BYTES = 400 * 1024 * 1024
TEST_ROW_SECONDS = 60       # 電池と映像の速さを残す間隔（細かく書くと、それ自体が電池を使う）
TEST_PAUSE_SECONDS = 10     # 1秒ごとの見回りがこれ以上空いたら、リモコンが止まっていたとみなす
TEST_RESUME_SECONDS = 3600  # 途中で落ちても、この間に起動し直せばテストを続ける
RESUME_SECONDS = 20         # 「撮影に戻る」を押してからこれより遅れて始まったら、順番待ちだった古い起動とみなす
BURST_GAP = 2               # 続けて撮るときの、撮り終えてから次までの秒数
GAPS = (BURST_GAP, 5, 10, 15, 30, 60)       # 選べる間隔。5秒からは、撮り始めから次の撮り始めまで
REST_GAP = 15               # 間隔がこれ以上なら、撮る合間に映像を止められる
READY_SECONDS = 5           # 合間に止めた映像を、次に撮る何秒前に始めるか。受け取りなども、ここまでに済ませる

stop = threading.Event()


class Shared:
    """カメラ係とブラウザ係が共有する、今の状態。"""

    def __init__(self):
        self.changed = threading.Condition()
        self.connected = False
        self.message = "カメラを探しています"
        self.notice = ""        # 1回だけ見せるお知らせ
        self.notice_id = 0
        self.failed = ""        # 最後の撮影で撮れなかった理由。次に撮るまで残す（離れた場所の画面に出す）
        self.shooting = False
        self.frame, self.frame_id = b"", 0
        self.photos = []        # 新しい順の (番号, 中身)
        self.liked = set()      # ★の付いた写真の番号
        self.names = {}         # 写真の番号 → カードの中での (フォルダーの番号, ファイルの番号)
        self.watched_at = 0.0
        self.fast_at = 0.0      # なめらかな映像を求められた最後の時刻
        self.touched_at = 0.0   # どこかの画面で触ったか、撮った最後の時刻
        self.rest_after = REST_SECONDS[0]   # 触らなければ映像を止めるまでの秒数。0は止めない
        self.resting = False    # 触っていないので、映像を止めているか
        self.photos_only = False    # 映像を出さず、撮った写真だけを見せるか（この画面から撮る間だけは映像を出す）
        self.explained = False
        self.shoot_at = None    # シャッターを切る時刻。注文がなければ None
        self.look = LOOKS[0]    # カウントダウンの動き。押した端末で選んだものを、全部の画面に出す
        self.turn = 0           # カメラを縦に構えたときに、映像を回す角度
        self.held = None        # カメラが送ってきた向きの値そのまま（調査用）
        self.angle = None       # カメラを左へ傾けた角度（右は負）。分からなければ None
        self.tilt = None        # レンズを上に向けた角度（下は負）。分からなければ None
        self.third = ""         # 縦に構えたときの前後の傾き（THIRD_AT の値のまま）
        self.view = ""          # 見えている範囲とピント枠（VIEW_AT の10個と、合っていれば1）
        self.aim = None         # ブラウザから頼まれた、枠を動かす先 (横, 縦, ピントも合わせるか, 合わせた後の拡大か None)
        self.nudge = 0          # 頼まれた、ピントを動かす量（手前は負）
        self.locked = False     # ピントを固定しているか（撮るときに合わせ直さない）
        self.green = False      # 今の枠の場所でピントが合ったか（拡大するとカメラの情報が消えるので覚えておく）
        self.lock_at = None     # 固定したときの枠の場所。まだ読めていなければ None
        self.live_size = None   # カメラに伝えた映像の大きさ。まだ伝えていなければ None
        self.zoom_wish, self.zoomed = None, 0   # 頼まれた拡大と、今こちらで拡大している値
        self.receiving = False  # 撮った写真を、まだ受け取っている途中
        self.exposure = None    # 長い露光の (始めた時刻, 秒数)。していなければ None
        self.left, self.total = 0, 0    # 残りの回数と、注文された回数
        self.gap = BURST_GAP    # 続けて撮る間隔（GAPS のどれか）
        self.mode = ""          # 撮影モード（M・S・A・P）。分からなければ空
        self.settings = {}      # 名前 → {"now": 今の値, "list": 選べる値, "ok": 変えられるか}
        self.wishes = {}        # ブラウザから頼まれた、名前 → 新しい値
        self.battery = None     # カメラの電池残量（%）。分からなければ None
        self.battery_told = 100     # 残りわずかだと最後に知らせた残量（%）。まだなら 100
        self.battery_left = None    # 電池があと何分もつか。まだ分からなければ None
        self.card = None        # カードの残り枚数。分からなければ None
        self.card_told = None   # 残りわずかだと最後に知らせた枚数。まだなら None
        self.spot = None        # 今のピント枠の (横, 縦, 全体の幅, 全体の高さ)。映像を止めている間は None
        self.shot_spots = {}    # まだ受け取っていない写真の番号 → 撮ったときの spot
        self.spots = {}         # 写真の番号 → ピントの場所 (横, 縦, 全体の幅, 全体の高さ)、写真の回し方（EXIFの値）、AFエリアの種類（写真の記録がなく映像の枠で代えたら 0）
        self.facts = {}         # 写真の番号 → 撮ったときの [露光の秒数, 絞り, ISO感度]。分からない値は None

    def set(self, **values):
        with self.changed:
            if values.get("notice"):
                self.notice_id += 1
                print(values["notice"], flush=True)
            if values.get("message") and values["message"] != self.message:
                print(values["message"], flush=True)
            for name, value in values.items():
                setattr(self, name, value)
            self.changed.notify_all()

    def touch(self):
        self.touched_at = time.monotonic()

    def add_photo(self, data: bytes, number: int = 0):
        """number は撮った順の番号。後から受け取った写真も、撮った順に並べる。"""
        with self.changed:
            kept = sorted([(number or int(time.time() * 1000), data)] + self.photos,
                          key=lambda item: -item[0])
            while len(kept) > 1 and (len(kept) > KEEP_PHOTOS
                                     or sum(len(d) for _, d in kept) > KEEP_BYTES):
                # ★のない一番古い写真から消す。全部★なら一番古い写真
                plain = [i for i in range(1, len(kept)) if kept[i][0] not in self.liked]
                kept.pop(plain[-1] if plain else -1)
            ids = {number for number, _ in kept} | shelf.numbers
            self.set(photos=kept, liked=self.liked & ids,
                     names={number: name for number, name in self.names.items() if number in ids},
                     spots={number: spot for number, spot in self.spots.items() if number in ids},
                     facts={number: fact for number, fact in self.facts.items() if number in ids})

    def roomy(self) -> bool:
        """続けて撮る合間で、次に撮るまで時間があるか。"""
        with self.changed:
            return (0 < self.left < self.total and self.shoot_at is not None
                    and self.shoot_at - time.monotonic() > READY_SECONDS)

    def take_order(self) -> bool:
        """撮る時刻になっていれば、注文を受け取って撮影中にする。"""
        with self.changed:
            if self.shoot_at is None or time.monotonic() < self.shoot_at:
                return False
            self.shoot_at, self.shooting, self.failed = None, True, ""
            self.left -= 1
            return True


shared = Shared()


def far_plan() -> tuple:
    """離れた場所の画面へ知らせる、撮影の予定。続けて撮るときのカウントダウンは、1回目だけ知らせる。"""
    with shared.changed:
        first = shared.shoot_at is not None and shared.left == shared.total
        return (shared.left, shared.total, shared.shoot_at if first else None, shared.look,
                shared.shooting or shared.receiving or shared.left > 0, shared.battery,
                shared.failed if shared.connected else "カメラとつながっていません")


far = FarSender and FarSender.load(lambda: shared.photos, far_plan, stop,
                                   lambda number: "-".join(f"{part:0{size}d}" for part, size in zip(shared.names.get(number, ()), (3, 4))),
                                   lambda people: stars.take(people, getattr(far, "began", 0)))


class TestLog:
    """屋外テストの記録。見回り（run）が1秒ごとに今の状態を見て、1分ごとと、何か起きたときだけ書き込む。

    時刻は time.time() で持つ。a-Shellが裏で止まっている間も進み、止まっていた長さが分かるため。
    """

    ANSWERS = {"see": ("画面", ("よく見えた", "見にくい", "見えない")),
               "sound": ("合図の音", ("よく聞こえた", "近くだけ", "聞こえない")),
               "heat": ("iPhoneの熱", ("普通", "温かい", "熱い"))}

    def __init__(self):
        self.lock = threading.RLock()
        self.data = {}          # 空なら、まだ一度もテストしていない
        self.running = False
        self.was_connected = False
        self._restart_row()

    def _restart_row(self):
        self.last = self.row_at = time.time()
        self.frame_id, self.frames, self.watched = shared.frame_id, 0, 0.0

    def load(self):
        """前回の記録を読む。途中で落ちたテストは続きから、古すぎれば最後に書いた時刻で終わりにする。"""
        try:
            data = json.loads(TEST_FILE.read_text("utf-8"))
            self._report(data)      # 壊れていれば、ここで分かる
        except (OSError, ValueError, KeyError, TypeError, IndexError, AttributeError):
            return
        with self.lock:
            self.data = data
            if data["end"]:
                return
            now, seen = time.time(), data["seen"]
            self._close_drop(seen)
            if now - seen > TEST_RESUME_SECONDS:
                data["end"] = seen
            else:
                data["stops"].append([seen, now - seen])
                self.running = True
                self._restart_row()
            self._save()

    def _save(self):
        self.data["seen"] = time.time() if self.running else self.data["end"] or time.time()
        try:            # 書いている途中で落ちても、前の記録を壊さない
            draft = TEST_FILE.with_name("remote_test.new.json")
            draft.write_text(json.dumps(self.data, ensure_ascii=False), "utf-8")
            os.replace(draft, TEST_FILE)
        except OSError as err:
            print(f"テスト記録を保存できません（{err}）", flush=True)

    def _close_drop(self, at: float):
        drops = self.data["drops"]
        if drops and drops[-1][1] is None:
            drops[-1][1] = max(0, at - drops[-1][0])

    def _add_row(self, now: float):
        self.data["rows"].append([now, shared.battery,
                                  round(self.frames / self.watched, 1) if self.watched >= 5 else None])
        self.row_at, self.frames, self.watched = now, 0, 0.0

    def start(self, iphone: int) -> bool:
        with self.lock:
            if self.running:
                return False
            now = time.time()
            self.data = {"start": now, "end": None, "seen": now, "iphone": [iphone, None], "rows": [],
                         "drops": [], "stops": [], "counts": {}, "answers": {}}
            self.running, self.was_connected = True, shared.connected
            self._restart_row()
            self._add_row(now)
            self._save()
            return True

    def finish(self, iphone: int, answers: dict) -> bool:
        with self.lock:
            if not self.running:
                return False
            self.tick()
            now = time.time()
            self._close_drop(now)
            self._add_row(now)
            self.data.update(end=now, answers=answers)
            self.data["iphone"][1] = iphone
            self.running = False
            self._save()
            return True

    def count(self, name: str):
        with self.lock:
            if self.running:
                self.data["counts"][name] = self.data["counts"].get(name, 0) + 1

    def tick(self):
        with self.lock:
            now = time.time()
            passed, self.last = now - self.last, now
            made, self.frame_id = shared.frame_id - self.frame_id, shared.frame_id
            if not self.running:
                return
            changed = False
            if passed >= TEST_PAUSE_SECONDS:
                self.data["stops"].append([now - passed, passed])
                changed = True
            elif (shared.connected and not shared.shooting and not shared.receiving
                    and not shared.resting and time.monotonic() - shared.fast_at < 2):      # なめらかに出しているはずの間だけ数える
                self.frames += made
                self.watched += passed
            connected = shared.connected
            if self.was_connected and not connected:
                self.data["drops"].append([now, None, shared.message])
                changed = True
            elif connected and not self.was_connected:
                self._close_drop(now)
                changed = True
            self.was_connected = connected
            if now - self.row_at >= TEST_ROW_SECONDS:
                self._add_row(now)
                changed = True
            if changed:
                self._save()

    def run(self):
        while not stop.wait(1):
            self.tick()

    def close(self):
        with self.lock:
            if self.running:
                self._save()

    def minutes(self):
        """テスト中なら始めてからの分、終わっていれば -1、一度もしていなければ None。"""
        with self.lock:
            return int((time.time() - self.data["start"]) / 60) if self.running else -1 if self.data else None

    def report(self) -> str:
        with self.lock:
            return self._report(self.data) if self.data else ""

    @staticmethod
    def _report(data: dict) -> str:
        begin, end = data["start"], data["end"] or time.time()

        def clock(at):
            return time.strftime("%H:%M", time.localtime(at))

        def length(seconds):
            seconds = round(seconds)
            return f"{seconds}秒" if seconds < 60 else f"{seconds // 60}分{seconds % 60}秒"

        def battery(name, first, last, seconds):
            if first is None or last is None:
                return f"{name}の電池: {'不明' if first is None else f'{first}%'}→{'不明' if last is None else f'{last}%'}"
            text, used = f"{name}の電池: {first}→{last}%", first - last
            if used > 0 and seconds >= 60:
                text += f"（満充電で約{seconds / used * 100 / 3600:.1f}時間{'・減りが少なく目安' if used < 5 else ''}）"
            elif used < 0:
                text += "（増えたため計算なし）"
            return text

        def total(items):
            return sum(end - item[0] if item[1] is None else item[1] for item in items)

        rows, drops, stops, counts = data["rows"], data["drops"], data["stops"], data["counts"]
        known = [(row[0], row[1]) for row in rows if row[1] is not None] or [(begin, None)]
        lines = [f"テスト記録 {time.strftime('%m/%d', time.localtime(begin))} {clock(begin)}〜{clock(end)}（{length(end - begin)}）",
                 battery("iPhone", *data["iphone"], end - begin),
                 battery("カメラ", known[0][1], known[-1][1], known[-1][0] - known[0][0])]
        lines.append(f"カメラとの途切れ: {len(drops)}回" + (f"（合計{length(total(drops))}）" if drops else ""))
        for at, seconds, why in drops[-5:]:
            lines.append(f"  {clock(at)} {'戻らず' if seconds is None else length(seconds)} {why}")
        lines.append(f"リモコンの停止: {len(stops)}回" + (f"（合計{length(total(stops))}）" if stops else ""))
        for at, seconds in stops[-5:]:
            lines.append(f"  {clock(at)} {length(seconds)}")
        step = max(1, math.ceil(len(rows) / 12))        # 長いテストでも1行に収める
        speeds = [[row[2] for row in rows[i:i + step] if row[2] is not None] for i in range(1, len(rows), step)]
        if any(speeds):
            lines.append(f"映像のコマ数/秒（約{step}分ごと）: "
                         + " ".join(f"{sum(part) / len(part):.0f}" if part else "-" for part in speeds))
        lines.append(f"撮影: 合図{counts.get('shots', 0)}回、撮れず{counts.get('failed', 0)}回、"
                     f"タイマー{counts.get('timers', 0)}回、カードに{counts.get('photos', 0)}枚")
        for key, (name, choices) in TestLog.ANSWERS.items():
            lines.append(f"{name}: {choices[data['answers'][key]] if key in data['answers'] else '未回答'}")
        return "\n".join(lines)


test_log = TestLog()


# ===== カメラ係 =====
class Stars:
    """★を付けた写真のファイル番号。写真そのものと違い、リモコンを止めても残す。

    1枚は [撮った日, フォルダーの番号, ファイルの番号]。手元の★と、「遠くへ送る」の画面で付けた人ごとの★を分けて持つ。
    """

    def __init__(self):
        self.lock = threading.Lock()
        self.rows = []          # 手元で付けた★
        self.far = {}           # 人の見分け → {"name": 名前, "rows": その人の★, "best": そのうちベストに選んだ [★, 何組目か, どの撮影か]}
        self.titles = {}        # (どの撮影か, 何組目か) → 組の名前。どの撮影かは、送り始めた時刻（ミリ秒）
        self.lost = set()       # 番号が分からず一覧に入れられないと、もう知らせた (人の見分け, 写真の番号)

    def load(self):
        try:
            data = json.loads(STARS_FILE.read_text("utf-8"))
            if isinstance(data, list):      # 手元の★だけだった頃の形
                data = {"mine": data, "far": {}}
            rows = self._rows(data["mine"])
            people = {str(key): {"name": str(person["name"]), "rows": self._rows(person["rows"]),
                                 "best": [[self._rows([row])[0], int(group), int(shoot)] for (row, group), shoot in
                                          zip(person.get("best", []), person.get("shoots") or [0] * len(person.get("best", [])))]}
                      for key, person in data["far"].items()}
            titles = {(int(shoot), int(group)): str(name) for shoot, group, name in data.get("titles") or []}
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            return
        with self.lock:
            self.rows, self.far, self.titles = rows, people, titles

    @staticmethod
    def _rows(rows) -> list:
        return [[str(day), int(folder), int(file)] for day, folder, file in rows]

    def _save(self, rows: list, people: dict) -> bool:
        used = {(shoot, group) for person in people.values() for _, group, shoot in person["best"]}
        latest = max((shoot for shoot, _ in self.titles), default=0)
        titles = {key: name for key, name in self.titles.items() if key in used or key[0] == latest}
        # best は、組の名前を知らない前の版でも読める形のままにする
        saved = {key: {**person, "best": [best[:2] for best in person["best"]], "shoots": [best[2] for best in person["best"]]}
                 for key, person in people.items()}
        try:            # 書いている途中で落ちても、前の一覧を壊さない
            draft = STARS_FILE.with_name("remote_stars.new.json")
            draft.write_text(json.dumps({"mine": rows, "far": saved, "titles": [[*key, name] for key, name in titles.items()]},
                                        ensure_ascii=False), "utf-8")
            os.replace(draft, STARS_FILE)
        except OSError as err:
            print(f"★一覧を保存できません（{err}）", flush=True)
            return False
        self.rows, self.far, self.titles = rows, people, titles
        return True

    def title(self, shoot: int, group: int, name: str):
        """組の名前を覚える。空なら忘れる。"""
        with self.lock:
            self.titles[shoot, group] = name
            if not name:
                del self.titles[shoot, group]
            self._save(self.rows, self.far)

    @staticmethod
    def row(number: int, folder: int, file: int) -> list:
        return [time.strftime("%Y-%m-%d", time.localtime(number / 1000)), folder, file]

    def mark(self, number: int, name: tuple, on: bool) -> bool:
        row = self.row(number, *name)
        with self.lock:
            return on == (row in self.rows) or self._save(
                sorted(self.rows + [row]) if on else [old for old in self.rows if old != row], self.far)

    def take(self, people: list, shoot: int = 0):
        """遠くの画面の★を受け取る。届くのは今回送った写真の分だけなので、前の撮影の分は残す。"""
        lost = {(key, number): name for key, name, marks, _ in people for number, file, on in marks if on and not file}
        fresh = [name for mark, name in lost.items() if mark not in self.lost]
        self.lost |= set(lost)
        if fresh:
            shared.set(notice=f"★ {fresh[0]} が選んだ写真は、ファイル番号が分からないため★一覧に入りません")
        with self.lock:
            after = dict(self.far)
            for key, name, marks, tops in people:
                before = after.get(key, {"rows": [], "best": []})
                rows, best = list(before["rows"]), list(before["best"])
                for number, file, on in marks:
                    if not re.fullmatch(r"\d{3}-\d{4}", file):
                        continue
                    row = self.row(number, *map(int, file.split("-")))
                    if on != (row in rows):
                        rows = rows + [row] if on else [old for old in rows if old != row]
                    best = [old for old in best if old[0] != row] + ([[row, tops[number], shoot]] if on and number in tops else [])
                after[key] = {"name": name, "rows": sorted(rows), "best": sorted(best)}
            if after != self.far:
                self._save(self.rows, after)

    def clear(self) -> bool:
        with self.lock:
            return self._save([], {})

    def _people(self) -> list:
        """★を付けた人の (名前, ★, ベスト)。手元が先頭。同じ名前の別の画面には、番号を付ける。"""
        people, used = [("自分", self.rows, [])] if self.rows else [], {"自分": 1}
        for person in self.far.values():
            if person["rows"]:
                used[person["name"]] = used.get(person["name"], 0) + 1
                again = used[person["name"]]
                people.append((person["name"] + (f" {again}" if again > 1 else ""), person["rows"], person["best"]))
        return people

    def count(self) -> int:
        with self.lock:
            return len({tuple(row) for _, rows, _ in self._people() for row in rows})

    def pickers(self, names: dict) -> dict:
        """写真の番号 → その写真に★を付けた、遠くの人の名前。"""
        with self.lock:
            people = [(name, rows) for name, rows, _ in self._people() if rows is not self.rows]
            found = {number: [name for name, rows in people if self.row(number, *file) in rows]
                     for number, file in names.items()} if people else {}
        return {number: who for number, who in found.items() if who}

    @staticmethod
    def _list(rows, line, gap: str) -> str:
        """撮った日とフォルダーごとに、ファイルの番号を並べる。"""
        groups = {}
        for row in rows:
            groups.setdefault((row[0], row[1]), []).append(line(row))
        return "\n".join(f"{int(day[5:7])}/{int(day[8:10])} フォルダー{folder}（{len(files)}枚）\n{gap.join(files)}"
                         for (day, folder), files in groups.items())

    def text(self) -> str:
        """人ごとのベストと★。最後に、2人以上が選んだ写真（多い順）。"""
        with self.lock:
            people = self._people()
        def plain(rows):
            return self._list(rows, lambda row: f"{row[2]:04d}", " ")

        many = any(group > 1 or (shoot, group) in self.titles for _, _, best in people for _, group, shoot in best)
        parts = []
        for name, rows, best in people:
            groups = {}         # 見出し → 写真。古い撮影の、早い組から
            for row, group, shoot in sorted(best, key=lambda one: (one[2], one[1], one[0])):
                groups.setdefault(self.titles.get((shoot, group)) or f"{group}組目", []).append(row)
            for title, chosen in groups.items():
                parts.append((f"{name}のベスト" + (f"（{title}）" if many else ""), plain(chosen)))
            parts.append((name, plain(rows)))
        if len(people) == 1 and people[0][0] == "自分":
            return parts[0][1]
        if len(people) > 1:
            who = {}
            for name, rows, _ in people:
                for row in rows:
                    who.setdefault(tuple(row), []).append(name)
            shared_rows = sorted((row for row in who if len(who[row]) > 1), key=lambda row: (row[:2], -len(who[row]), row[2]))
            parts.append(("2人以上が選んだ写真", self._list(
                shared_rows, lambda row: f"{row[2]:04d} ★{len(who[row])}（{'・'.join(who[row])}）", "\n") or "なし"))
        return "\n\n".join(f"■ {name}\n{body}" for name, body in parts)


stars = Stars()


class Shelf:
    """★を付けた写真の控え。リモコンを止めても残し、次に起動したときも見返せるようにする。

    写真1枚ごとのファイルと、★の写真だけを書いた目次（index.json）を持つ。★を外すと目次からすぐ外すが、
    ファイルは次の起動まで残す（押し間違えても付け直せて、見ている写真が急に消えないように）。
    「遠くへ送る」は shared.photos だけを見るので、前の撮影の写真をネットへ送ることはない。
    """

    def __init__(self):
        self.lock = threading.Lock()        # 持ったまま shared.changed を取ってよい（逆の順には取らない）
        self.kept = {}          # ★の写真の番号 → {"name": カードの中の番号, "facts": 設定の値, "spot": ピント枠}
        self.sizes = {}         # ファイルがある写真の番号 → 大きさ
        self.numbers = frozenset()      # sizes の番号。鍵なしで読めるように、丸ごと入れ替える

    @staticmethod
    def path(number: int) -> Path:
        return SHELF_DIR / f"{number}.jpg"

    def load(self):
        try:
            data = json.loads((SHELF_DIR / "index.json").read_text("utf-8"))
            kept = {int(number): {key: info[key] for key in ("name", "facts", "spot")} for number, info in data.items()}
            files = {int(file.stem): file for file in SHELF_DIR.glob("*.jpg") if file.stem.isdigit()}
            for number in files.keys() - kept.keys():       # 前に★を外した写真
                files[number].unlink()
            sizes = {number: files[number].stat().st_size for number in files.keys() & kept.keys()}
        except FileNotFoundError:
            return
        except (OSError, ValueError, KeyError, TypeError, AttributeError) as err:
            print(f"★の写真の控えを読めません（{type(err).__name__}）", flush=True)
            return
        with self.lock:
            self.kept, self.sizes = {number: kept[number] for number in sizes}, sizes
            self.numbers = frozenset(sizes)
            with shared.changed:
                shared.liked = shared.liked | self.numbers
                for number, info in self.kept.items():
                    for box, key in ((shared.names, "name"), (shared.facts, "facts"), (shared.spots, "spot")):
                        if info[key]:
                            box[number] = tuple(info[key])

    def _save(self):
        draft = SHELF_DIR / "index.new"     # 書いている途中で落ちても、前の目次を壊さない
        draft.write_text(json.dumps(self.kept), "utf-8")
        os.replace(draft, SHELF_DIR / "index.json")

    def follow(self, number: int):
        """この写真の控えを、今の★に合わせる。"""
        with self.lock:
            on = number in shared.liked
            if on == (number in self.kept):
                return
            try:
                if on:
                    if number not in self.sizes:
                        data = next((data for found, data in shared.photos if found == number), b"")
                        if not data:
                            return
                        SHELF_DIR.mkdir(exist_ok=True)
                        draft = SHELF_DIR / "photo.new"
                        draft.write_bytes(data)
                        os.replace(draft, self.path(number))
                        self.sizes[number] = len(data)
                    self.kept[number] = {"name": shared.names.get(number), "facts": shared.facts.get(number),
                                         "spot": shared.spots.get(number)}
                    self._trim()
                else:
                    del self.kept[number]
                self._save()
            except OSError as err:
                print(f"★の写真の控えを残せません（{err}）", flush=True)
                if on:
                    shared.set(notice="★は付きましたが、写真をiPhoneに残せませんでした")
            self.numbers = frozenset(self.sizes)

    def _trim(self):
        """多すぎる分を消す。★を外した写真、古い写真の順。"""
        order = sorted(self.sizes, key=lambda number: (number in self.kept, number))
        while len(order) > 1 and (len(order) > SHELF_PHOTOS or sum(self.sizes.values()) > SHELF_BYTES):
            number = order.pop(0)
            self.path(number).unlink(missing_ok=True)
            del self.sizes[number]
            self.kept.pop(number, None)
            with shared.changed:
                if all(found != number for found, _ in shared.photos):
                    shared.liked = shared.liked - {number}

    def clear(self):
        """全部の★が外れた。"""
        with self.lock:
            self.kept = {}
            if self.sizes:
                try:
                    self._save()
                except OSError as err:
                    print(f"★の写真の控えを消せません（{err}）", flush=True)

    def read(self, number: int) -> bytes:
        try:
            return self.path(number).read_bytes() if number in self.numbers else b""
        except OSError:
            return b""


shelf = Shelf()


class RemoteCamera(Camera):
    """お知らせの中身（写真の番号）も受け取るカメラ。"""

    def __init__(self, sock, guid):
        self.added = queue.Queue()
        self.number = 0
        self.seen = set()       # 同じお知らせが2つの経路で届くことがある
        super().__init__(sock, guid)

    def object_added(self, handle: int):
        if handle not in self.seen:
            self.seen.add(handle)
            self.number = max(self.number + 1, int(time.time() * 1000))
            self.added.put((handle, self.number, time.monotonic()))

    def _read_events(self):
        try:
            while True:
                kind, body = read_packet(self.evt)
                if kind == 13:
                    send_packet(self.evt, 14)
                elif kind == 8 and len(body) >= 10:
                    code, _, handle = struct.unpack_from("<HII", body)
                    if code == EVENT_OBJECT_ADDED:
                        self.object_added(handle)
        except (OSError, ValueError):
            pass
        self.closed = True

    def set_prop(self, prop: int, data: bytes) -> int:
        """設定を1つ書き込む。call は受け取り専用なので、送る形はここで組み立てる。"""
        number = self.transaction
        self.transaction = number + 1
        send_packet(self.cmd, 6, struct.pack("<IHII", 2, SET_PROP, number, prop))
        send_packet(self.cmd, 9, struct.pack("<IQ", number, len(data)))
        send_packet(self.cmd, 12, struct.pack("<I", number) + data)
        while True:
            kind, body = read_packet(self.cmd)
            if kind == 7:
                return struct.unpack_from("<H", body)[0]

    def poll_events(self):
        """お知らせ用の接続に届かない場合に備え、カメラにも直接聞く。"""
        code, data = self.call(GET_EVENT)
        if code != OK or len(data) < 2:
            return
        count = min(struct.unpack_from("<H", data)[0], (len(data) - 2) // 6)
        for i in range(count):
            event, handle = struct.unpack_from("<HI", data, 2 + 6 * i)
            if event == EVENT_OBJECT_ADDED:
                self.object_added(handle)


def exposure_seconds() -> float:
    """今のシャッタースピードで、実際に露光する秒数。バルブなどや、分からないときは 0。"""
    value = shared.settings.get("shutter", {}).get("now", 0)
    above, below = value >> 16, value & 0xFFFF
    if not above or not below or value >= 0xFFFFFFF0:
        return 0
    seconds = above / below
    # 1〜30秒は、表示より少し違う長さで撮られる（15秒は16秒、30秒は32秒）
    return 2 ** (round(3 * math.log2(seconds)) / 3) if 1 < seconds <= 30 else seconds


def wait_shot(camera: RemoteCamera, limit: float, pause: float) -> int:
    """撮り終わるまで待ち、結果の番号を返す。"""
    end = time.monotonic() + limit
    while True:
        code, _ = camera.call(DEVICE_READY)
        if code not in WORKING or time.monotonic() > end or stop.is_set():
            return code
        if camera.closed:
            raise ConnectionError("カメラが接続を切った")
        stop.wait(pause)


def shoot(camera: RemoteCamera):
    go_on, began = False, time.monotonic()
    seconds = exposure_seconds()
    long = seconds >= LONG_SECONDS and shared.mode in ("M", "S")
    bulb = shared.settings.get("shutter", {}).get("now", 0) >= 0xFFFFFFF0
    normal = camera.cmd.gettimeout() if long else None
    try:
        if long:        # 露光が終わるまで返事をしないカメラでも、切れたと間違えないように待つ
            camera.cmd.settimeout(normal + 2 * seconds)
            shared.set(exposure=(time.monotonic(), seconds))
        code, _ = camera.call(CAPTURE, SHOOT_AS_IS if shared.locked else AF_THEN_SHOOT, 0)    # カードに保存
        if code == OK:
            code = wait_shot(camera, 60 if bulb else SHOT_SECONDS, 0.25 if long else 0.05)
        if code == OUT_OF_FOCUS:
            shared.set(notice="ピントが合わず、撮れませんでした", failed="ピントが合わず、撮れませんでした")
        elif code != OK:
            shared.set(notice=f"撮れませんでした（{code_text(code)}）", failed=f"撮れませんでした（{code_text(code)}）")
        test_log.count("shots")
        if code != OK:
            test_log.count("failed")
        go_on = code in (OK, OUT_OF_FOCUS)      # カードがいっぱいなどのときは、続きもやめる
    finally:
        if long:
            camera.cmd.settimeout(normal)
        with shared.changed:
            more = go_on and shared.left > 0
            if not more:
                lock_focus(False)
            shared.set(shooting=False, exposure=None, left=shared.left if more else 0,
                       shoot_at=max(time.monotonic() + BURST_GAP, began + (shared.gap if shared.gap > BURST_GAP else 0))
                       if more else None)


class Refused(Exception):
    """カメラが写真の読み出しを断った。"""


def read_part(camera: RemoteCamera, handle: int, offset: int, size: int) -> bytes:
    data = b""
    while len(data) < size:
        at, want = offset + len(data), min(READ_CHUNK, size - len(data))
        for _ in range(20):         # 書き込み中などは、少し待って聞き直す
            code, part = camera.call(READ_PART, handle, at & 0xFFFFFFFF, at >> 32, want, 0)
            if code != BUSY:
                break
            time.sleep(0.1)
        if code != OK or not part:
            raise Refused(f"命令 {READ_PART:04X}: {code_text(code)}、{len(part)}バイト")
        data += part
    return data


def raw_preview_place(read) -> tuple:
    """RAW（NEF）の中にある、一番大きいJPEGの (位置, 長さ) を返す。"""
    head = read(0, 8)
    order = "<" if head[:2] == b"II" else ">"
    todo, best = [struct.unpack_from(order + "I", head, 4)[0]], (0, 0)
    for _ in range(12):             # 壊れたファイルで回り続けないため
        if not todo:
            break
        place = todo.pop(0)
        count = struct.unpack(order + "H", read(place, 2))[0]
        table = read(place + 2, count * 12)
        jpeg = {}
        for i in range(count):
            tag, _, number, value = struct.unpack_from(order + "HHII", table, i * 12)
            if tag in (0x201, 0x202):       # 中のJPEGの位置と長さ
                jpeg[tag] = value
            elif tag == 0x14A:              # 別の画像の目次
                todo += [value] if number == 1 else struct.unpack(
                    f"{order}{min(number, 8)}I", read(value, 4 * min(number, 8)))
        if jpeg.get(0x202, 0) > best[1] and 0x201 in jpeg:
            best = (jpeg[0x201], jpeg[0x202])
    return best


def raw_turn(read) -> int:
    """RAW（NEF）に書かれた、写真の回し方（1・3・6・8）。なければ 1。"""
    head = read(0, 8)
    order = "<" if head[:2] == b"II" else ">"
    place = struct.unpack_from(order + "I", head, 4)[0]
    count = struct.unpack(order + "H", read(place, 2))[0]
    table = read(place + 2, count * 12)
    for i in range(count):
        tag, _, _, value = struct.unpack_from(order + "HHIH", table, i * 12)
        if tag == 0x112:
            return value if value in (3, 6, 8) else 1
    return 1


def with_turn(jpeg: bytes, turn: int) -> bytes:
    """RAWの中のJPEGには向きが書かれておらず、縦の写真が横に寝てしまうので、向きを書き足す。"""
    if turn == 1 or jpeg[:2] != b"\xff\xd8" or photo_turn(jpeg) != 1:
        return jpeg
    exif = b"Exif\0\0II*\0" + struct.pack("<IHHHIHHI", 8, 1, 0x112, 3, 1, turn, 0, 0)
    return jpeg[:2] + b"\xff\xe1" + struct.pack(">H", len(exif) + 2) + exif + jpeg[2:]


def photo_facts(read) -> tuple:
    """写真に書き込まれた (露光の秒数, 絞り, ISO感度)。分からない値は None。read は、EXIF（RAWなら先頭）からの位置で読む。"""
    try:
        head = read(0, 8)
        order = {b"II": "<", b"MM": ">"}[head[:2]]

        def table(at):
            count = struct.unpack(order + "H", read(at, 2))[0]
            rows = read(at + 2, 12 * count)
            return {tag: (kind, raw) for tag, kind, _, raw in
                    (struct.unpack_from(order + "HHI4s", rows, 12 * i) for i in range(count))}

        found = table(struct.unpack(order + "I", head[4:])[0])
        found = table(struct.unpack(order + "I", found[0x8769][1])[0])     # 撮ったときの設定は、奥の目次にある

        def value(tag):
            kind, raw = found.get(tag, (0, b""))
            if kind == 3:
                return struct.unpack(order + "H", raw[:2])[0]
            if kind == 4:
                return struct.unpack(order + "I", raw)[0]
            if kind == 5:       # 分数
                above, below = struct.unpack(order + "II", read(struct.unpack(order + "I", raw)[0], 8))
                return round(above / below, 7) if below else None
            return None

        iso = value(0x8827)
        if iso == 65535:        # この欄に入りきらないほど大きい値は、別の欄にある
            iso = value(0x8832) or value(0x8831)
        return value(0x829A) or None, value(0x829D) or None, iso or None
    except (struct.error, KeyError, Refused):
        return None, None, None


def photo_focus(read):
    """カメラが写真に書き込んだ (横, 縦, 全体の幅, 全体の高さ, AFエリアの種類)。read は photo_facts と同じ。

    自動で選ぶ種類なのにカメラが場所を残していなければ ()。この記録そのものがなければ None。
    """
    try:
        def table(base, at, order):
            count = struct.unpack(order + "H", read(base + at, 2))[0]
            rows = read(base + at + 2, 12 * count)
            return {tag: (size, place) for tag, _, size, place in
                    (struct.unpack_from(order + "HHII", rows, 12 * i) for i in range(count))}

        def start(base):
            head = read(base, 8)
            order = {b"II": "<", b"MM": ">"}[head[:2]]
            return order, table(base, struct.unpack(order + "I", head[4:])[0], order)

        order, found = start(0)
        note = table(0, found[0x8769][1], order)[0x927C][1]
        if read(note, 6) != b"Nikon\0":
            return None
        order, found = start(note + 10)         # メーカー独自の記録は、ここを先頭として数える
        size, place = found[0xB7]
        data = read(note + 10 + place, min(size, 0x4B))
        if data[:2] != b"04":
            return None
        mode = data[5]
        wide, high, x, y = struct.unpack_from(order + "4H", data, 0x3E)
        if data[7] == 1 and 0 < x < wide and 0 < y < high:
            return x, y, wide, high, mode
        return () if mode in AUTO_AREAS else None
    except (struct.error, KeyError, IndexError, Refused):
        return None


def read_photo(camera: RemoteCamera, handle: int) -> tuple:
    """(写真のJPEG, 撮ったときの設定, ピントの場所) を返す。"""
    code, data = camera.call(OBJECT_SIZE, handle)
    if code != OK or len(data) < 4:
        raise Refused(f"命令 {OBJECT_SIZE:04X}: {code_text(code)}、{len(data)}バイト")
    size = int.from_bytes(data[:8], "little")

    def read(offset, length):
        return read_part(camera, handle, offset, length)

    head = read(0, min(size, 16))
    if head[:3] == b"\xff\xd8\xff":
        data = read(0, size)
        start = data.find(b"Exif\0\0", 0, 4096) + 6

        def inside(at, length):
            return data[start + at:start + at + length] if start >= 6 else b""

        return data, photo_facts(inside), photo_focus(inside)
    if head[:4] in (b"II*\0", b"MM\0*"):
        place, length = raw_preview_place(read)
        if length:
            return with_turn(read(place, length), raw_turn(read)), photo_facts(read), photo_focus(read)
    raise Refused(f"表示できない種類のファイル（先頭 {head.hex(' ')}）")


def explain_refusal(camera: RemoteCamera, handle: int):
    """どの方法も断られたとき、次の手を決める材料を1回だけ書き出す。"""
    if shared.explained:
        return
    shared.explained = True
    print(f"調査: 写真の番号 {handle:08X}")
    for op in (GET_OBJECT, LARGE_THUMB):
        code, data = camera.call(op, handle)
        print(f"調査: 命令 {op:04X}: {code_text(code)}、{len(data)}バイト")
    code, data = camera.call(GET_STORAGES)
    print(f"調査: カードの一覧: {code_text(code)} {data.hex(' ')}")
    count = min(struct.unpack_from("<I", data)[0], 4) if len(data) >= 4 else 0
    for storage in struct.unpack_from(f"<{count}I", data, 4) if count else ():
        code, found = camera.call(LIST_OBJECTS, storage)
        print(f"調査: カード {storage:08X} の写真の一覧: {code_text(code)}、{len(found)}バイト、"
              f"この番号は{'ある' if struct.pack('<I', handle) in found else 'ない'}、"
              f"末尾 {found[-16:].hex(' ')}")
    print("調査: ここまで", flush=True)


def photo_turn(data: bytes) -> int:
    """JPEGのEXIFにある、写真の回し方（1・3・6・8）。なければ 1。"""
    at = data.find(b"Exif\0\0", 0, 4096) + 6
    order = {b"II": "<", b"MM": ">"}.get(data[at:at + 2])
    if at < 6 or not order:
        return 1
    try:
        table = at + struct.unpack_from(order + "I", data, at + 4)[0]
        for i in range(struct.unpack_from(order + "H", data, table)[0]):
            tag, _, _, value = struct.unpack_from(order + "HHIH", data, table + 2 + 12 * i)
            if tag == 0x112:
                return value
    except struct.error:
        pass
    return 1


def photo_name(handle: int):
    """カメラが付けた写真の番号に含まれている、(フォルダーの番号, ファイルの番号)。違う形なら None（Z5IIで確かめた）。"""
    folder, file = handle >> 14 & 0x3FF, handle & 0x3FFF
    return (folder, file) if 100 <= folder <= 999 and file <= 9999 else None


def fetch_photo(camera: RemoteCamera, handle: int, number: int):
    shared.set(message="写真を受け取り中")
    began = time.monotonic()
    try:
        data, facts, focus = read_photo(camera, handle)
        if any(facts):
            shared.facts[number] = facts
        spot = shared.shot_spots.pop(number, None)
        if focus is not None:       # 写真の記録を優先する。映像の枠は、カメラが場所を選ぶ種類では実際のピントと違う
            spot = focus
        elif spot:
            spot = (*spot, 0)
        if spot:
            shared.spots[number] = (*spot[:4], photo_turn(data), spot[4])
        name = photo_name(handle)
        if name:
            shared.names[number] = name
        shared.add_photo(data, number)
        print(f"写真を受け取りました（番号 {handle:08X}、{len(data) / 1024:.0f}KB、"
              f"{time.monotonic() - began:.1f}秒）", flush=True)
    except Refused as err:
        shared.set(notice=f"撮れましたが、写真を取り出せません（{err}）", failed="撮れましたが、写真を取り出せませんでした")
        explain_refusal(camera, handle)
    finally:
        shared.set(message="")


class Burst:
    """連写を全部は受け取らず、最初・真ん中・最後だけを選ぶ（電池と待ち時間のため）。"""

    def __init__(self):
        self.waiting, self.todo = [], []    # 選ぶ前の写真と、受け取ると決めた写真
        self.last_at = None
        self.names = {}                     # 届いた写真の名前と、届いた時刻

    def is_twin(self, handle: int, at: float) -> bool:
        """RAW+JPEGで、同じ写真のもう1つのファイルなら True。先に届いた方（ふつうはJPEG）だけを出す。"""
        name = photo_name(handle)
        self.names = {old: when for old, when in self.names.items() if at - when < TWIN_SECONDS}
        if name in self.names:
            return True
        if name:
            self.names[name] = at
        return False

    def is_first(self, photo: tuple, at: float) -> bool:
        """連写の1枚目（1枚だけの撮影も）なら、待たずに見せるために True。"""
        if self.last_at is not None and at - self.last_at < QUIET_SECONDS:
            self.waiting.append(photo)
            self.last_at = at
            return False
        self.close()
        self.last_at = at
        return True

    def close(self):
        """ここまでを1回の連写として区切る。"""
        if self.waiting:
            count = len(self.waiting) + 1
            if count > 2:
                self.todo.append(self.waiting[count // 2 - 1])
            self.todo.append(self.waiting[-1])
            if count > 3:
                print(f"連写{count}枚のうち、3枚だけ受け取ります（全部カードにあります）", flush=True)
        self.waiting, self.last_at = [], None

    def take(self):
        """次に受け取る写真を1枚だけ返す。なければ None。"""
        if self.last_at is not None and time.monotonic() - self.last_at >= QUIET_SECONDS:
            self.close()
        # 続けて撮っている間は後回しにする（受け取りを待つと、次の撮影が遅れる）
        return self.todo.pop(0) if self.todo and (not shared.left or shared.roomy()) else None

    def busy(self) -> bool:
        return self.last_at is not None or bool(self.todo)


def read_battery(camera: RemoteCamera):
    code, data = camera.call(GET_PROP, PROP_BATTERY)
    value = int.from_bytes(data[:4], "little")
    return value if code == OK and 1 <= value <= 100 else None


class BatteryClock:
    """残量の減り方から、あと何分もつかを見積もる。数字が減った瞬間だけを使う（数字が粗くてもずれにくい）。"""

    GAP = 150           # 残量を読めない間がこれより空いたら、測り直す（秒）

    def __init__(self):
        self.drops, self.low, self.seen_at = [], None, 0.0      # drops: 減った (時刻, 残量)

    def add(self, now: float, value):
        """残量を1回分覚えて、残りの分を返す。まだ分からなければ None。"""
        if value is None:
            return None
        if self.low is None or now - self.seen_at > self.GAP or value > self.low + 2:       # 電池を替えた、充電した
            self.drops, self.low = [], value
        self.seen_at = now
        if value < self.low:
            self.drops.append((now, value))
            self.low = value
        return self._left(now)

    def _left(self, now: float):
        if len(self.drops) < 2:
            return None
        end, last = self.drops[-1]
        for began, first in reversed(self.drops[:-1]):      # 使い方が変わったら追いつけるように、最近の分だけで見る
            if first - last >= 5 and end - began >= 240:
                break
        if first - last < 3 or end - began < 120:
            return None
        rate = (first - last) / (end - began)
        step = min(a[1] - b[1] for a, b in zip(self.drops, self.drops[1:]))
        rate = min(rate, (first - last + step) / (now - began))     # しばらく減っていなければ、遅くなったとみなす
        return max(1, round((last / rate - (now - end)) / 60))


battery_clock = BatteryClock()


def tell_battery(value):
    if value is None:
        return
    limit = next((limit for limit in BATTERY_LOW if value <= limit), 100)
    if limit < shared.battery_told:
        shared.set(notice=f"カメラの電池が残り{value}%です")
    if limit < shared.battery_told or value > shared.battery_told + 2:      # 電池を替えたら、また知らせる
        shared.battery_told = limit


def read_card(camera: RemoteCamera):
    """カードの残り枚数。分からなければ None。2枚入っていれば、先にいっぱいになる方。"""
    code, data = camera.call(GET_STORAGES)
    count = min(struct.unpack_from("<I", data)[0], (len(data) - 4) // 4) if code == OK and len(data) >= 4 else 0
    lefts = []
    for storage in struct.unpack_from(f"<{count}I", data, 4) if count else ():
        code, info = camera.call(STORAGE_INFO, storage)
        if code == BUSY:
            return shared.card
        if code == OK and len(info) >= 26:      # カードのない差し込み口は、断られる
            lefts.append(struct.unpack_from("<I", info, 22)[0])
    lefts = [left for left in lefts if left != 0xFFFFFFFF]
    # 1枚目がいっぱいになったら2枚目へ、という設定なら、0枚のカードがあっても撮れる
    return min([left for left in lefts if left] or lefts, default=None)


def tell_card(left):
    if left is None:
        return
    limit = next((limit for limit in CARD_LOW if left <= limit), None)
    told = shared.card_told
    if limit is not None and (told is None or limit < told):
        shared.set(notice=f"カードの残りが{left}枚です" if left else "カードがいっぱいです")
        shared.card_told = limit
    elif told is not None and left > told + 10:     # カードを替えたら、また知らせる
        shared.card_told = limit


def read_setting(camera: RemoteCamera, name: str):
    """設定の今の値と、選べる値を読み直す。"""
    if name == "mode":
        code, data = camera.call(GET_PROP, PROP_MODE)
        if code == OK and data:
            shared.set(mode=MODES.get(int.from_bytes(data, "little"), ""))
        return
    code, data = camera.call(GET_DESC, SETTINGS[name])
    if code == BUSY:
        return
    size = VALUE_SIZES.get(struct.unpack_from("<H", data, 2)[0]) if len(data) >= 5 else None
    settings = {key: value for key, value in shared.settings.items() if key != name}
    if code == OK and size and len(data) >= 5 + 2 * size:
        def value(at):
            return int.from_bytes(data[at:at + size], "little")

        at, found = 5 + 2 * size, []
        if len(data) >= at + 3 and data[at] == 2:       # 2は、選べる値を並べた形
            count = min(struct.unpack_from("<H", data, at + 1)[0], (len(data) - at - 3) // size)
            found = [value(at + 3 + size * i) for i in range(count)]
        # 終わり近くの大きな数は、バルブなどの特別な印。撮影が終わらなくなるので選ばせない
        found = [v for v in dict.fromkeys(found) if 0 < v < (1 << 8 * size) - 16]
        settings[name] = {"now": value(5 + size), "list": found, "size": size,
                          "ok": bool(data[4] and found and shared.mode not in FIXED[name])}
    shared.set(settings=settings)


def write_settings(camera: RemoteCamera):
    """ブラウザから頼まれた設定を、カメラに書き込む。"""
    with shared.changed:
        wishes, shared.wishes = shared.wishes, {}
    for name, value in wishes.items():
        if name not in shared.settings:     # 頼まれた後に読めなくなった
            continue
        data = value.to_bytes(shared.settings[name]["size"], "little")
        for _ in range(20):         # 書き込み中などは、少し待って頼み直す
            code = camera.set_prop(SETTINGS[name], data)
            if code != BUSY:
                break
            time.sleep(0.05)
        if code != OK:
            shared.set(notice=f"カメラの設定を変えられませんでした（{code_text(code)}）")
        read_setting(camera, name)


def write_zoom(camera: RemoteCamera):
    """頼まれた拡大をカメラに伝える。"""
    with shared.changed:
        zoom, shared.zoom_wish = shared.zoom_wish, None
    size = LIVE_LARGE if zoom else LIVE_NORMAL
    writes = [(PROP_ZOOM, zoom.to_bytes(2, "little"))]
    if size != shared.live_size:        # 同じ大きさでも伝え直すと、一瞬だけ全体の映像に戻る
        writes.insert(0, (PROP_LIVE_SIZE, bytes([size])))
        shared.live_size = size
    for prop, data in writes:
        for _ in range(20):
            code = camera.set_prop(prop, data)
            if code != BUSY:
                break
            time.sleep(0.05)
    if code == OK:
        shared.set(zoomed=zoom)
    else:
        shared.set(notice=f"拡大を変えられませんでした（{code_text(code)}）")
    if shared.shoot_at is not None:     # すぐ撮るときに、処理中で断られないように
        wait_ready(camera, 2)


def lock_focus(on: bool, green: bool = False):
    shared.locked, shared.green, shared.lock_at = on, on and green, None


def move_frame(camera: RemoteCamera, x: int, y: int, focus: bool) -> bool:
    """ピント枠を動かす。ピントを合わせ始めたら True。"""
    shared.green, shared.lock_at = False, None      # 見る場所を動かすだけなら、固定は続ける
    if focus:
        shared.locked = False
    code, _ = camera.call(MOVE_FRAME, x, y)
    if code in (OK, BUSY):
        code = wait_ready(camera, 2)
    if code != OK:
        shared.set(notice=f"ピント枠を動かせませんでした（{code_text(code)}）")
        return False
    if focus:
        code, _ = camera.call(AF_DRIVE)
        if code not in (OK, *WORKING):
            tell_focus(code)
            return False
    return focus


def move_lens(camera: RemoteCamera) -> bool:
    """頼まれた分だけピントを動かす。動き始めたら True。"""
    with shared.changed:
        by, shared.nudge = shared.nudge, 0
    if not by:
        return False
    code, _ = camera.call(MOVE_LENS, NEARER if by < 0 else FARTHER, min(abs(by), LENS_MOST))
    if code in (OK, *WORKING):
        return True
    tell_lens(code)
    return False


def tell_lens(code: int):
    if code == OK:
        lock_focus(True)        # 手で合わせたピントを、撮るときに動かさない
    else:
        shared.set(notice={LENS_END: "ピントはこれ以上動かせません", STEP_SMALL: "動かす量が小さすぎます。« » を使ってください"}.get(
            code, f"ピントを動かせませんでした（{code_text(code)}）"))


def find_spot(view: str):
    """映像に付く情報から、ピント枠の場所を覚える。拡大中は枠が読めないので、見えている範囲の中心で代える。"""
    words = [int(v) for v in view.split(",") if v]
    if len(words) >= 10 and words[0] and words[1]:
        place = words[8:10] if words[6] else words[4:6]
        shared.spot = (*place, words[0], words[1])


def watch_frame(view: str):
    """固定した後にカメラ側で枠を動かしたら、合わせ直すつもりとみなして固定を解く。"""
    words = [int(v) for v in view.split(",") if v]
    if not shared.locked or len(words) < 10 or not words[6]:       # 拡大中は枠の場所が読めない
        return
    now = words[8], words[9]
    if shared.lock_at is None:
        shared.lock_at = now
    elif max(abs(a - b) for a, b in zip(now, shared.lock_at)) > FRAME_SLIP:
        lock_focus(False)


def tell_focus(code: int):
    if code == OK:
        lock_focus(True, green=True)
    else:
        shared.set(notice="ピントが合いませんでした" if code == OUT_OF_FOCUS else
                   f"枠だけ動かしました。自動ではピントを合わせられません（{code_text(code)}）")


def read_view(head: bytes) -> str:
    if len(head) <= FOCUSED_AT:
        return ""
    words = [int.from_bytes(head[at:at + 2], "big") for at in range(VIEW_AT, VIEW_AT + 20, 2)]
    return ",".join(map(str, [*words, int(head[FOCUSED_AT] == 2 or shared.green), int(shared.locked)]))


def read_angle(head: bytes, place: int = ANGLE_AT):
    raw = int.from_bytes(head[place:place + 4], "big", signed=True) if len(head) >= place + 4 else -1
    angle = raw / 65536
    if not 0 <= angle <= 360:       # 真上や真下に向けると、角度の代わりに -1 が届く
        return None
    return angle - 360 if angle > 180 else angle


def work(camera: RemoteCamera):
    """つながっている間、注文・写真・映像を順番にさばく。"""
    live, retry_at, asked_at, frame_at = False, 0.0, 0.0, 0.0
    burst, battery_at, card_at = Burst(), 0.0, 0.0
    moving, then_zoom = None, None      # ピントを動かしている途中なら、終わったときに呼ぶもの（映像は止めずに待つ）
    shared.live_size, shared.nudge = None, 0
    shared.resting, shared.spot, shared.shot_spots = False, None, {}
    shared.touch()
    lock_focus(False)
    order, setting_at = ["mode", *SETTINGS], 0.0
    for name in order:
        read_setting(camera, name)
    try:
        while not stop.is_set():
            began = time.monotonic()
            if camera.closed:
                raise ConnectionError("カメラが接続を切った")
            if live and shared.zoom_wish is not None:
                write_zoom(camera)
            if not shared.resting and shared.take_order():      # 休んでいたら、映像を始めてから撮る
                if moving:
                    moving(wait_ready(camera, 2))
                    moving = then_zoom = None
                burst.close()
                shoot(camera)
            if moving:
                code, _ = camera.call(DEVICE_READY)
                if code not in WORKING:
                    moving(code)
                    moving = None
            elif live and shared.aim:
                (*place, then_zoom), shared.aim = shared.aim, None
                moving = tell_focus if move_frame(camera, *place) else None
            elif live and shared.nudge:
                moving = tell_lens if move_lens(camera) else None
            if then_zoom is not None and not moving:
                shared.zoom_wish, then_zoom = then_zoom, None
            if shared.wishes:
                write_settings(camera)
            elif began >= setting_at and began - shared.watched_at < IDLE_SECONDS:
                setting_at = began + SETTING_SECONDS
                read_setting(camera, order[0])
                order.append(order.pop(0))
            if began >= battery_at:
                battery_at = began + BATTERY_SECONDS
                battery = read_battery(camera)
                shared.set(battery=battery, battery_left=battery_clock.add(time.time(), battery))
                tell_battery(battery)
            if began >= card_at and not (shared.left and not shared.roomy() or burst.busy()):      # 続けて撮っている間は、撮影を遅らせない
                card_at = began + BATTERY_SECONDS
                shared.set(card=read_card(camera))
                tell_card(shared.card)
            if began - asked_at > 0.3:
                asked_at = began
                camera.poll_events()
            while not camera.added.empty():
                handle, number, at = camera.added.get()
                if burst.is_twin(handle, at):
                    print(f"同じ写真のもう1つのファイルは受け取りません（番号 {handle:08X}。カードにはあります）", flush=True)
                    continue
                if not (shared.left and shared.gap >= REST_GAP):
                    shared.touch()
                shared.failed = ""
                card_at = 0.0
                if shared.spot:
                    shared.shot_spots[number] = shared.spot
                test_log.count("photos")
                if burst.is_first((handle, number), at):
                    shared.set(receiving=True)
                    fetch_photo(camera, handle, number)
            photo = burst.take()            # 1枚ごとに、撮る注文が来ていないか見に戻る
            if photo:
                fetch_photo(camera, *photo)
            if shared.receiving and not burst.busy():
                shared.set(receiving=False)

            ordered = shared.shoot_at is not None or shared.left > 0 or shared.shooting
            # 間隔の長い撮影は、触ったことにしない。だれも触らなければ、撮る合間だけ映像を止める
            slow_series = 0 < shared.left < shared.total and shared.gap >= REST_GAP
            if (ordered or shared.receiving or moving) and not slow_series:
                shared.touch()
            watched = began - shared.watched_at < IDLE_SECONDS
            due = ordered and not (slow_series and shared.roomy())
            wanted = watched and (due or not shared.rest_after or began - shared.touched_at < shared.rest_after)
            if shared.photos_only:
                wanted = due
            if wanted and not live and began >= retry_at:
                if shared.photos_only:      # 見ていない間にダイヤルで変えた露光の長さを、撮る前に知っておく
                    for name in order:
                        read_setting(camera, name)
                code, _ = camera.call(START_LIVE)
                if code in (OK, BUSY):
                    code = wait_ready(camera, 5)
                live = code == OK
                shared.live_size = None
                if live and shared.zoomed:      # 見ていない間に止めた後は、全体から始める
                    shared.zoom_wish = 0
                retry_at = began + 2
                shared.set(message="" if live else
                           f"映像を始められません（{code_text(code)}）")
            elif live and not wanted:
                camera.call(END_LIVE)
                live, shared.spot = False, None     # 止めている間に枠を動かしても分からない
            shared.resting = not wanted and (watched or shared.photos_only)
            if live and (began - shared.fast_at < 1 or began - frame_at >= SLOW_SECONDS):
                frame_at = began
                code, data = camera.call(LIVE_IMAGE)
                start = data.find(b"\xff\xd8\xff")
                if code == OK and start >= 0:
                    if start > HELD_AT:         # 知らない値なら、直前の向きのまま
                        shared.held = data[HELD_AT]
                        shared.turn = HELD.get(shared.held, shared.turn)
                    shared.angle = read_angle(data[:start])
                    shared.tilt = read_angle(data[:start], TILT_AT)
                    third = read_angle(data[:start], THIRD_AT)
                    shared.third = "" if third is None else f"{third:.1f}"
                    shared.view = read_view(data[:start])
                    watch_frame(shared.view)
                    find_spot(shared.view)
                    if data[start:] != shared.frame:
                        shared.set(frame=data[start:], frame_id=shared.frame_id + 1)
                elif code != BUSY:      # 再生画面を開いたときなど、映像が止まった
                    live = False
            stop.wait(max(0.001 if live else 0.05,
                          (FRAME_SECONDS if live else 0) - (time.monotonic() - began)))
    finally:
        try:
            if live and shared.zoomed:
                shared.zoom_wish = 0
                write_zoom(camera)
            if live:
                camera.call(END_LIVE)
            camera.call(CLOSE_SESSION)
        except (OSError, struct.error):
            pass


REPLY_SECONDS = (3, 6, 10)      # つなぐ時に返事を待つ秒数。返事の遅いカメラでもつながるように、失敗するたびに延ばす


def camera_loop(ip, guid: bytes):
    """切れてもつなぎ直し続ける。"""
    searching, failed = time.monotonic(), 0
    while not stop.is_set():
        camera = None
        pause = 2
        shared.set(connected=False, message="カメラを探しています"
                   if time.monotonic() - searching < 15 else
                   "カメラが見つかりません。カメラで「PCと接続」を始めてください")
        try:
            began = time.monotonic()
            sock = try_connect([ip] if ip else candidates())
            if sock is None:
                # 返事を待った時はすぐ探し直す。Wi-Fiが無くてすぐ終わる時だけ、空回りしないように休む
                stop.wait(max(0, began + 0.3 - time.monotonic()))
                continue
            usual = sock.gettimeout()
            sock.settimeout(REPLY_SECONDS[min(failed, len(REPLY_SECONDS) - 1)])
            failed, pause = failed + 1, 0.5
            camera = RemoteCamera(sock, guid)
            code, _ = camera.call(OPEN_SESSION, 1)
            if code not in (OK, 0x201E):
                raise ConnectionError(code_text(code))
            sock.settimeout(usual)
            failed, pause = 0, 2
            shared.set(connected=True, message="カメラとつながりました")
            work(camera)
        except InitRefused as err:
            shared.set(message=f"カメラに断られました（{err}）。"
                               "camera_check.py --pair でペア設定をやり直してください")
            pause = 5
        except (OSError, struct.error) as err:
            shared.set(message=f"カメラとの接続が切れました（{err}）")
        finally:
            if shared.shoot_at is not None or shared.left:
                shared.set(notice="カメラとの接続が切れたため、撮影をやめました")
            shared.set(connected=False, shoot_at=None, left=0, receiving=False,
                       battery=None, card=None, mode="", settings={}, wishes={})
            if camera:
                camera.close()
                searching = time.monotonic()
        stop.wait(pause)


# ===== ブラウザ係 =====
PAGE = """<!DOCTYPE html>
<html lang="ja"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,maximum-scale=1,user-scalable=no,viewport-fit=cover">
<meta name="apple-mobile-web-app-capable" content="yes">
<title>カメラリモコン</title>
<style>
  * { box-sizing:border-box; -webkit-tap-highlight-color:transparent; touch-action:manipulation; }
  html,body { margin:0; height:100%; background:#000; color:#fff; overflow:hidden;
    font:16px/1.5 system-ui,-apple-system,"Hiragino Sans",sans-serif;
    -webkit-user-select:none; user-select:none; touch-action:manipulation; }
  #live,#photo { position:fixed; inset:0; width:100%; height:100%; object-fit:contain; background:#000; }
  #ghost { position:fixed; inset:0; width:100%; height:100%; object-fit:contain; z-index:1;
    opacity:.45; pointer-events:none; image-orientation:none; }   /* 映像は縦位置でも回らないので、写真も回さない */
  #live, #ghost { transform:var(--turn,none); }
  #live { touch-action:none; -webkit-touch-callout:none; }
  /* 縦のまま。画面全体を横長の箱にして、時計回りに回す。小さい画面（dialog）は箱の外に出るので、別に回す */
  .spin #ui { position:fixed; left:0; top:0; width:100dvh; height:100dvw; transform-origin:0 0; transform:translateX(100dvw) rotate(90deg); }
  .spin.flip #ui { transform:translateY(100dvh) rotate(-90deg); }
  body:not(.spin) #flipBtn, .knows #flipBtn { display:none; }     /* knows: 端末の傾きを読めている */
  .mirror #live, .mirror #ghost { transform:scaleX(-1) var(--turn,scale(1)); }
  #level { position:fixed; inset:0; width:100%; height:100%; z-index:1; pointer-events:none; stroke-linecap:round; }
  #level path { fill:none; stroke:var(--ink); stroke-width:3; }
  #level .shade { stroke:rgba(0,0,0,.5); stroke-width:6; }
  #level text { fill:var(--ink); stroke:rgba(0,0,0,.6); stroke-width:4; paint-order:stroke; font-size:20px; font-weight:700;
    text-anchor:middle; dominant-baseline:central; font-variant-numeric:tabular-nums; }
  #level #pitch path { stroke-width:2; }
  #level #pitch .shade { stroke-width:5; }
  #level #pitch circle { fill:var(--ink); stroke:rgba(0,0,0,.6); stroke-width:2; }
  #level #pitch text { font-size:16px; text-anchor:end; }
  .zoomed #level { display:none; }
  #photo { z-index:2; touch-action:none; -webkit-touch-callout:none; -webkit-user-drag:none; }
  #shutter { position:fixed; inset:0; width:100%; height:100%; z-index:2; pointer-events:none; }
  [hidden] { display:none !important; }
  #status { position:fixed; z-index:4; left:50%; top:calc(16px + env(safe-area-inset-top));
    transform:translateX(-50%); width:max-content; max-width:90%; padding:8px 18px; border-radius:20px;
    background:rgba(0,0,0,.7); border:1px solid rgba(255,255,255,.25); text-align:center; }
  /* カメラとの接続が切れたとき（off）。止まった古い映像を、今の映像と見間違えないように暗くする。ask: つなぎ直しの案内を出している */
  .off #live { opacity:.18; }
  .off #level, .off #ghost, .off #rest, .off.only #live, body:not(.ask) #again, .showing:not(.only) #again, .comparing #again { display:none; }
  .ask:not(.showing) #tools, .ask:not(.showing) #top, .ask:not(.showing) .quiet, .ask.only .quiet { display:none; }
  #again { position:fixed; z-index:5; left:0; right:0; margin:0 auto; width:min(420px,calc(100% - 40px)); top:calc(50% - 40px); transform:translateY(-50%);
    max-height:calc(100% - 24px); overflow:auto; touch-action:pan-y; padding:20px 20px 8px; border-radius:22px; background:#1c1f24; }
  #again h2 { margin:0; font-size:20px; }
  #again p, #again li span { display:block; margin:0; color:#b9c0c9; font-size:14px; }
  #again ol { margin:16px 0 0; padding:0; list-style:none; counter-reset:step; }
  #again li { position:relative; padding:0 0 16px 38px; counter-increment:step; }
  #again li::before { content:counter(step); position:absolute; left:0; top:0; width:26px; height:26px; border-radius:50%;
    background:#3a4049; text-align:center; font-size:15px; font-weight:700; line-height:26px; }
  #again button { display:block; width:100%; min-height:48px; border:0; border-radius:14px; }
  #hotspot { margin-top:8px; background:#ffe11a; color:#201c00; font-weight:700; }
  #againHint { margin-top:8px !important; }
  #againEnd { background:none; color:#b9c0c9; }
  #askNow { position:fixed; z-index:5; left:50%; top:62%; transform:translateX(-50%); min-height:52px; padding:0 22px; border:0; border-radius:26px;
    background:#ffe11a; color:#201c00; font-weight:700; white-space:nowrap; }
  .seek:not(.showing) #tools, .seek #photosBtn { visibility:hidden; }      /* つながるまで使えないボタン。文字とも重なる */
  .showing:not(.only) #askNow, .comparing #askNow { display:none; }
  #again i { font-style:normal; white-space:nowrap; }
  button { padding:0; color:inherit; font:inherit; cursor:pointer; }
  button:focus-visible { outline:3px solid #6cf; outline-offset:3px; }
  #shoot { position:fixed; z-index:3; width:84px; height:84px; border-radius:50%;
    border:5px solid #fff; background:none; right:calc(24px + env(safe-area-inset-right));
    top:50%; margin-top:-42px; filter:drop-shadow(0 1px 4px rgba(0,0,0,.8)); }
  #shoot::before { content:""; position:absolute; inset:5px; border-radius:50%; background:#fff; }
  #shoot:active::before { background:#bbb; }
  #shoot:disabled { opacity:.35; }
  #shoot.counting::before { inset:22px; border-radius:6px; background:#ff4b3e; }
  #timer { position:fixed; z-index:3; width:60px; height:60px; border-radius:50%; border:0;
    background:rgba(0,0,0,.55); font-size:13px; line-height:1.2; font-weight:600;
    right:calc(36px + env(safe-area-inset-right)); top:50%; margin-top:-118px; }
  #timer svg { display:block; margin:0 auto 1px; }
  #timer.on { background:#ffe11a; color:#201c00; }
  #timer:disabled { opacity:.35; }
  #tools { position:fixed; z-index:3; left:calc(24px + env(safe-area-inset-left)); top:50%;
    transform:translateY(-50%); display:flex; flex-direction:column; gap:12px; }
  #tools button { width:60px; height:60px; border-radius:50%; border:0; background:rgba(0,0,0,.55);
    font-size:12px; line-height:1.2; font-weight:600; }
  #tools svg { display:block; margin:0 auto 2px; }
  #spotBtn:disabled { opacity:.4; }
  #tools button.on { background:#ffe11a; color:#201c00; }
  /* 写真を見ている間は、映像のための道具をしまう。重ねるボタンだけは、写真に触ると出る */
  .showing:not(.browsing) #ghostBtn { visibility:hidden; }      /* 場所は空けておき、★の位置を動かさない */
  .showing #tools #mirrorBtn, .showing #tools #turnBtn, .showing #tools #flipBtn, body:not(.showing) #likeBtn, body:not(.showing) #compareBtn,
  .comparing #shoot, .comparing #timer, .comparing #tools, .comparing #pager, .comparing #last,
  .showing #zoomBtn, body:not(.showing) #spotBtn, .watch #zoomBtn, .zoomed #ghost,
  .showing #levelBtn, .only #levelBtn, .watch #levelBtn, .showing #guideBtn, .only #guideBtn,
  .watch #shoot, .watch #timer, .watch #ghostBtn,
  body:not(.showing) #blowBtn, .watch #blowBtn, body:not(.showing) #facts, .comparing #facts, .watch #facts, .watch .pane p { display:none; }
  #battery { position:fixed; z-index:3; left:calc(12px + env(safe-area-inset-left)); top:calc(16px + env(safe-area-inset-top));
    height:32px; padding:0 10px; border-radius:16px; background:rgba(0,0,0,.6); font-size:13px; font-weight:600;
    display:flex; align-items:center; gap:5px; font-variant-numeric:tabular-nums; }
  #probe { position:fixed; left:0; right:0; bottom:0; z-index:9; margin:0; padding:4px 8px; background:#ffe11a; color:#000;
    font:700 13px/1.35 ui-monospace,Menlo,monospace; white-space:pre-wrap; pointer-events:none; }
  #battery.low { background:#c3201c; }
  #cardText { margin-left:3px; }
  #cardText.low { margin-right:-5px; padding:2px 7px; border-radius:11px; background:#c3201c; }
  .showing:not(.only) #battery, .comparing #battery, .watch #battery { display:none; }     /* 「写真だけ」は写真が出たままなので、残量も出しておく */
  #top { position:fixed; z-index:3; left:calc(12px + env(safe-area-inset-left)); right:12px; top:calc(56px + env(safe-area-inset-top));
    display:flex; flex-wrap:wrap; gap:8px; pointer-events:none; }       /* 隙間からも、映像を押せるように */
  #top button { height:44px; padding:0 14px; border:0; border-radius:22px; background:rgba(0,0,0,.6); font-size:13px; font-weight:600; white-space:nowrap; pointer-events:auto; }
  #picked { position:fixed; z-index:3; left:50%; transform:translateX(-50%); bottom:calc(92px + env(safe-area-inset-bottom)); max-width:calc(100% - 32px);
    padding:6px 14px; border-radius:18px; background:rgba(0,0,0,.6); color:#ffe11a; font-size:15px; font-weight:700; pointer-events:none;
    white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
  body:not(.showing) #picked, .comparing #picked, .watch #picked { display:none; }
  #restBtn.none { color:rgba(255,255,255,.6); }
  #top button.on { background:#ffe11a; color:#201c00; }      /* 黄色は「入」の印。自動停止には使わない */
  #testBtn.on::before { content:""; display:inline-block; width:9px; height:9px; margin-right:6px; border-radius:50%; background:#ff4b3e; }
  .only #restBtn, .only #zoomBtn, .showing:not(.only) #top, .comparing #top, .watch #top { display:none; }
  #test, #far, #stars, #save { width:min(360px,calc(100% - 32px)); max-height:calc(100% - 32px); overflow:auto; padding:16px;
    border:1px solid rgba(255,255,255,.25); border-radius:24px; background:#1c1c1e; color:#fff; }
  #test::backdrop, #far::backdrop, #stars::backdrop, #save::backdrop { background:rgba(0,0,0,.5); }
  #test h2, #far h2, #stars h2, #save h2 { margin:0 0 8px; font-size:16px; }
  #test p, #far p, #stars p, #save p { margin:0 0 8px; font-size:14px; }
  #test label, #test .ask p { display:block; margin:12px 0 6px; font-size:14px; font-weight:600; }
  #test select { width:100%; height:48px; padding:0 12px; border:0; border-radius:14px; background:#3a3a3c; color:#fff; font:inherit; }
  #test .ask div { display:grid; grid-template-columns:repeat(3,1fr); gap:8px; }
  #save #saveGrid { display:grid; grid-template-columns:repeat(3,1fr); gap:8px; max-height:44vh; overflow:auto; }
  #save #saveGrid button { position:relative; min-height:0; margin:0; padding:0; aspect-ratio:1; border-radius:10px; overflow:hidden; background:#000; }
  #saveGrid canvas { width:100%; height:100%; object-fit:cover; opacity:.45; }
  #saveGrid .on canvas { opacity:1; }
  #saveGrid .on { outline:3px solid #ffe11a; outline-offset:-3px; }
  #saveGrid span { position:absolute; left:4px; bottom:4px; padding:1px 6px; border-radius:8px; background:rgba(0,0,0,.7); font-size:11px; }
  #save #saveGo { background:#ffe11a; color:#201c00; }
  #save button:disabled { opacity:.4; }
  #test button, #far button, #stars button, #save button { width:100%; min-height:48px; margin-top:12px; border:0; border-radius:14px; background:#3a3a3c; font-weight:600; }
  #far svg { display:block; width:min(220px,100%); margin:12px auto; border-radius:12px; background:#fff; }
  #farText { font-size:12px; overflow-wrap:anywhere; -webkit-user-select:text; user-select:text; }
  #farKind { display:grid; grid-template-columns:1fr 1fr; gap:8px; }
  #far #farKind button { margin:0; padding:0 4px; font-size:13px; }
  #farSets label { display:block; margin:12px 0 4px; font-size:14px; font-weight:600; }
  #farSets input, #farNext input { width:100%; height:48px; padding:0 12px; border:0; border-radius:14px; background:#000; color:#fff; font:inherit; font-size:16px;
    -webkit-user-select:text; user-select:text; }
  #farSets p { margin:6px 0 0; font-size:13px; }
  #farNext { margin-top:16px; padding-top:12px; border-top:1px solid #3a3a3c; }
  #farNext label { display:flex; align-items:center; gap:10px; margin-top:8px; font-size:14px; font-weight:600; white-space:nowrap; }
  #farNext label[hidden] { display:none; }
  #farNext span { flex:none; width:3.6em; }
  #farNext input { flex:1; min-width:0; }
  #farOld { margin-top:16px; padding-top:4px; border-top:1px solid #3a3a3c; }
  #far #farSets button { font-size:14px; }
  #farWhen { margin-top:16px; }
  #farWhen div { display:grid; grid-template-columns:repeat(4,1fr); gap:8px; margin-top:6px; }
  #far #farWhen button { min-height:44px; margin:0; padding:0; }
  #farSets button.on { background:#ffe11a; color:#201c00; }
  #farWhy { padding:10px 12px; border-radius:12px; background:#ffe11a; color:#201c00; font-weight:600; }
  #farTabs { display:flex; gap:4px; margin:16px 0 12px; border-bottom:1px solid #3a3a3c; }
  #far #farTabs button { flex:1; margin:0; border-radius:0; background:none; color:#b9c0c9; }
  #far #farTabs button.on { color:#fff; box-shadow:inset 0 -3px #fff; }
  #far #farTurn { margin-top:4px; }
  #farOnly.on { background:#ffe11a !important; color:#201c00; }
  #farKind button.on { background:#ffe11a; color:#201c00; }
  #farHint { margin-top:10px !important; }
  #farBtn { word-break:keep-all; }       /* 「1画面」の途中で折らない */
  #farCount b { font-size:26px; font-variant-numeric:tabular-nums; }
  #farCount small { display:block; font-size:12px; opacity:.75; }
  #far #farGo { background:#ffe11a; color:#201c00; }
  #test .ask button { margin:0; font-size:13px; }
  #test button.on { background:#ffe11a; color:#201c00; }
  #test button:disabled, #far button:disabled { opacity:.4; }
  #stars #starsText { height:200px; font-size:16px; }
  #testText, #starsText { display:block; width:100%; height:400px; max-height:55vh; padding:10px; border:0; border-radius:12px; background:#000; color:#fff;
    font:13px/1.5 system-ui,-apple-system,"Hiragino Sans",sans-serif; resize:none; -webkit-user-select:text; user-select:text; }
  #settings { position:fixed; z-index:3; left:50%; transform:translateX(-50%); display:flex; align-items:center; white-space:nowrap;
    bottom:calc(24px + env(safe-area-inset-bottom)); border-radius:24px; background:rgba(0,0,0,.6); padding:0 6px; }
  #settings span { padding:0 4px 0 10px; font-size:14px; font-weight:700; opacity:.75; }
  #settings button { height:48px; padding:0 11px; border:0; background:none; font-size:16px; font-weight:600;
    font-variant-numeric:tabular-nums; }
  #settings button:disabled { opacity:.4; }
  .showing #settings, .watch #settings { display:none; }
  #focusBar { position:fixed; z-index:3; left:50%; transform:translateX(-50%); display:none; align-items:center; white-space:nowrap;
    bottom:calc(80px + env(safe-area-inset-bottom)); border-radius:24px; background:rgba(0,0,0,.6); padding:0 12px; }
  .zoomed #focusBar, .locked #focusBar { display:flex; }
  .showing #focusBar, .watch #focusBar, .only #focusBar, body:not(.zoomed) .lens, body:not(.locked) #unlockBtn { display:none !important; }
  #focusBar span { font-size:14px; font-weight:700; opacity:.75; }
  #focusBar button { min-width:44px; height:48px; border:0; background:none; font-size:24px; font-weight:600; }
  #focusBar #unlockBtn { font-size:15px; color:#3ddc5a; padding:0 10px; }
  /* 選んでいる間も映像の明るさが見えるよう、下に細く出す */
  #choose, #guide, #more { width:100%; max-width:100%; margin:auto 0 0; padding:12px 0 calc(16px + env(safe-area-inset-bottom)); border:0;
    border-radius:20px 20px 0 0; background:rgba(28,28,30,.94); color:#fff; }
  #choose::backdrop, #guide::backdrop, #more::backdrop { background:none; }
  #choose h2, #guide h2, #more h2 { margin:0 0 10px; font-size:14px; text-align:center; }
  #choose div { display:flex; gap:8px; overflow-x:auto; padding:0 calc(50% - 40px); -webkit-overflow-scrolling:touch; }
  #choose button, #guide button { flex:none; min-width:76px; height:52px; padding:0 12px; border:0; border-radius:14px; background:#3a3a3c;
    font-weight:600; font-variant-numeric:tabular-nums; }
  #choose button.on, #guide button.on { background:#ffe11a; color:#201c00; }
  #guide div { display:flex; gap:8px; justify-content:center; padding:0 12px; }
  #guide button { flex:0 1 84px; min-width:0; padding:0 4px; font-size:15px; }
  #guide button:first-child { margin-right:10px; }       /* 線の入・切と、1つだけ選ぶ枠を分ける */
  #more div { display:grid; grid-template-columns:repeat(auto-fit,minmax(104px,1fr)); gap:8px;
    padding:0 calc(12px + env(safe-area-inset-right)) 0 calc(12px + env(safe-area-inset-left)); }
  #more button { min-height:60px; padding:6px; border:0; border-radius:14px; background:#3a3a3c; font-size:14px; line-height:1.3; font-weight:600; }
  #more svg { display:block; margin:0 auto 2px; }
  #more button.on { background:#ffe11a; color:#201c00; }
  #more #testBtn.on { background:#3a3a3c; color:#fff; }     /* テスト中は、赤い丸で示す */
  /* 撮ったときの設定 */
  #facts { position:fixed; z-index:3; left:50%; transform:translateX(-50%); top:calc(62px + env(safe-area-inset-top)); }
  .only #facts { top:calc(108px + env(safe-area-inset-top)); }
  #facts, .pane p { margin:0; padding:5px 13px; border-radius:16px; background:rgba(0,0,0,.6); font-size:14px; font-weight:600;
    white-space:nowrap; font-variant-numeric:tabular-nums; pointer-events:none; }
  .pane p { position:absolute; left:calc(12px + env(safe-area-inset-left)); top:calc(16px + env(safe-area-inset-top)); }
  .pane p b { color:#ffe11a; }
  #blow { position:fixed; inset:0; width:100%; height:100%; object-fit:contain; z-index:2; pointer-events:none; }
  /* 瞳チェック */
  #eyes { position:fixed; z-index:3; left:50%; transform:translateX(-50%); top:calc(102px + env(safe-area-inset-top)); display:flex; flex-direction:column; align-items:center; gap:6px; }
  .only #eyes { top:calc(148px + env(safe-area-inset-top)); }
  #eyes div { display:flex; gap:8px; }
  #eyes button { width:112px; height:112px; padding:0; border:2px solid rgba(255,255,255,.7); border-radius:14px; overflow:hidden; background:#000; }
  @media (max-height:740px) { #eyes button { width:92px; height:92px; } }       /* 低い画面で、左のボタンとぶつからないように */
  #eyes canvas { display:block; width:100%; height:100%; }
  #eyes p { margin:0; padding:4px 12px; border-radius:14px; background:rgba(0,0,0,.7); font-size:14px; font-weight:600; white-space:nowrap; pointer-events:none; }
  #eyes p.warn { background:#ffe11a; color:#201c00; }
  body:not(.showing) #eyes, .comparing #eyes, .watch #eyes { display:none; }
  #count { position:fixed; inset:0; z-index:3; display:flex; align-items:center; justify-content:center;
    pointer-events:none; font-size:45vmin; font-weight:700; line-height:1;
    font-variant-numeric:tabular-nums; text-shadow:0 2px 24px rgba(0,0,0,.8); }
  #count.long { font-size:20vmin; align-items:flex-start;     /* 長い間は、映像の真ん中をふさがない */
    padding-top:calc(72px + env(safe-area-inset-top)); }
  /* 残り10秒から。体と顔をふさがないよう、数字は下に出す */
  #count.near { align-items:flex-end; font-size:30vmin; padding-bottom:calc(84px + env(safe-area-inset-bottom)); }
  #count.near.late { font-size:38vmin; }
  #count.red { color:#ff6a5e; }
  #rest { position:fixed; inset:0; width:100%; height:100%; z-index:2; border:0; padding:0 100px; line-height:1.6; background:rgba(0,0,0,.7); font-size:18px; font-weight:700; }
  .showing #rest { display:none; }
  .only #rest { background:#000; white-space:pre-line; }      /* 止まった古い映像を見せない */
  #edge { position:fixed; inset:0; width:100%; height:100%; z-index:2; pointer-events:none; }
  #delays { width:min(340px,calc(100% - 32px)); max-height:calc(100% - 32px); overflow:auto; padding:16px;
    border:1px solid rgba(255,255,255,.25); border-radius:24px; background:#1c1c1e; color:#fff; }
  #delays::backdrop { background:rgba(0,0,0,.5); }
  #delays h2 { margin:16px 0 8px; font-size:14px; }
  #delays h2:first-child { margin-top:0; }
  #delays div { display:grid; grid-template-columns:repeat(4,1fr); gap:8px; }
  #delays button { min-height:52px; border:0; border-radius:14px; background:#3a3a3c; font-weight:600; }
  #delays #soundPick, #delays #lookPick { grid-template-columns:repeat(2,1fr); }
  #delays small { display:block; margin-top:2px; font-size:11px; font-weight:400; opacity:.75; }
  #delays #shotPick, #delays #gapPick { grid-template-columns:repeat(3,1fr); }
  #delays button:disabled { opacity:.4; }
  #gapNote { min-height:3em; margin:8px 0 0; font-size:12px; opacity:.75; }
  #delays #delaysEnd { width:100%; margin-top:16px; }
  #delays button.on { background:#ffe11a; color:#201c00; }
  #pager { position:fixed; z-index:3; left:50%; transform:translateX(-50%); display:flex; align-items:center;
    bottom:calc(24px + env(safe-area-inset-bottom)); border-radius:28px; background:rgba(0,0,0,.6); }
  #pager button { width:56px; height:56px; border:0; background:none; font-size:28px; line-height:1; }
  #pager button:disabled { opacity:.3; }
  #tools #likeBtn.on, #pager #onlyBtn.on, .pane .like.on { background:#ffe11a; color:#201c00; }
  #pager #onlyBtn { width:72px; margin-left:4px; border-radius:28px; font-size:15px; font-weight:600; }
  #last.liked::after { content:"★"; position:absolute; right:3px; bottom:3px; width:24px; height:24px;
    border-radius:50%; background:#ffe11a; color:#201c00; font-size:14px; line-height:24px; text-align:center; }
  #compare { position:fixed; inset:0; z-index:3; display:flex; gap:4px; background:#000; }
  .pane { position:relative; flex:1 1 0; min-width:0; min-height:0; overflow:hidden; }
  .pane img { position:absolute; inset:0; width:100%; height:100%; object-fit:contain; touch-action:none;
    -webkit-touch-callout:none; -webkit-user-drag:none; }
  .pane div { position:absolute; left:50%; transform:translateX(-50%); display:flex; align-items:center;
    bottom:calc(16px + env(safe-area-inset-bottom)); border-radius:28px; background:rgba(0,0,0,.6); }
  .pane button { width:56px; height:56px; border:0; border-radius:50%; background:none; font-size:28px; line-height:1; }
  .pane button:disabled { opacity:.3; }
  .pane div span { min-width:64px; text-align:center; font-variant-numeric:tabular-nums; }
  #compareEnd { position:absolute; right:calc(16px + env(safe-area-inset-right)); top:calc(16px + env(safe-area-inset-top));
    height:48px; padding:0 20px; border:0; border-radius:24px; background:rgba(0,0,0,.6); font-weight:600; }
  #place { min-width:64px; text-align:center; font-variant-numeric:tabular-nums; }
  #last { position:fixed; z-index:3; width:72px; height:72px; border-radius:12px; overflow:hidden;
    border:2px solid #fff; background:#222; left:calc(24px + env(safe-area-inset-left));
    bottom:calc(24px + env(safe-area-inset-bottom)); }
  #last img { width:100%; height:100%; object-fit:cover; display:block; }
</style><style id="tallCss" media="(orientation:portrait)">
    .showing #tools { top:calc(50% - 40px); gap:8px; }     /* 低い画面でも、下の写真を替えるボタンとぶつからないように */
    #shoot { right:auto; left:50%; margin-left:-42px; top:auto; margin-top:0;
      bottom:calc(24px + env(safe-area-inset-bottom)); }
    #timer { right:auto; left:50%; margin-left:62px; top:auto; margin-top:0;
      bottom:calc(36px + env(safe-area-inset-bottom)); }
    #pager, #settings { bottom:calc(128px + env(safe-area-inset-bottom)); }
    #picked { bottom:calc(196px + env(safe-area-inset-bottom)); }
    #focusBar { bottom:calc(180px + env(safe-area-inset-bottom)); }
    body:not(.watch) #count.near { padding-bottom:calc(188px + env(safe-area-inset-bottom)); }
    #compare { flex-direction:column; }
</style><style id="flatCss" media="(orientation:landscape) and (max-height:500px)">   /* スマホの横向き */
    #tools { flex-direction:row; gap:4px; top:auto; transform:none; left:calc(112px + env(safe-area-inset-left));
      bottom:calc(30px + env(safe-area-inset-bottom)); }
    #blowBtn { position:fixed; left:calc(30px + env(safe-area-inset-left)); bottom:calc(112px + env(safe-area-inset-bottom)); }     /* 下の列は、写真を替えるボタンとぶつかる */
    #eyes, .only #eyes { left:auto; transform:none; right:calc(124px + env(safe-area-inset-right)); top:calc(96px + env(safe-area-inset-top)); }
    #eyes button { width:96px; height:96px; }
    #pager, #settings, #focusBar { left:auto; transform:none; right:calc(24px + env(safe-area-inset-right)); }
    #focusBar { bottom:calc(94px + env(safe-area-inset-bottom)); }
    #picked { left:auto; transform:none; right:calc(24px + env(safe-area-inset-right)); bottom:calc(98px + env(safe-area-inset-bottom)); max-width:50%; }
    #again { top:50%; left:calc(20px + env(safe-area-inset-left)); right:auto; margin:0; width:calc(100% - 150px - env(safe-area-inset-left) - env(safe-area-inset-right)); }
    #again ol { display:grid; grid-template-columns:1fr 1fr 1fr; gap:16px; }
    #again li { padding:32px 0 0; }
    #again #hotspot { font-size:15px; white-space:nowrap; }
    #again #againEnd { position:absolute; right:8px; top:12px; width:80px; }
    #again { padding-bottom:20px; }
    .ask:not(.showing) #last { display:none; }      /* 案内に隠れて半端に見えるので、閉じるまで出さない */
</style><style>
  .spin #delays, .spin #test, .spin #far, .spin #stars { width:min(640px,calc(100dvh - 32px)); max-width:none; max-height:calc(100dvw - 32px); margin:auto 0; right:auto;
    left:calc(50dvw - min(320px,50dvh - 16px)); transform:rotate(90deg); }
  .spin #choose, .spin #guide, .spin #more { width:100dvh; max-width:none; margin:0; inset:0 auto auto 0; transform-origin:0 0; transform:rotate(90deg) translateY(-100%); }
  .spin.flip #delays, .spin.flip #test, .spin.flip #far, .spin.flip #stars { transform:rotate(-90deg); }
  .spin.flip #choose, .spin.flip #guide, .spin.flip #more { transform:translate(100dvw,100dvh) rotate(-90deg) translateY(-100%); }
</style></head><body><div id="ui">
<canvas id="live" role="img" aria-label="カメラの映像" hidden></canvas>
<img id="ghost" alt="" hidden>
<svg id="level" aria-hidden="true" hidden><g id="levelAt"><path class="shade"/><path/><g><path class="shade"/><path/></g><text></text><g id="pitch"><path class="shade"/><path/><circle r="7"/><text x="11"></text></g></g></svg>
<img id="photo" alt="撮った写真" hidden>
<canvas id="blow" aria-hidden="true" hidden></canvas>
<svg id="shutter" aria-hidden="true" hidden></svg>
<button id="rest" hidden></button>
<canvas id="edge" aria-hidden="true" hidden></canvas>
<div id="battery" hidden><svg width="20" height="12" viewBox="0 0 20 12" fill="none" stroke="currentColor" stroke-width="1.5" aria-hidden="true"><rect x="1" y="1" width="15.5" height="10" rx="2.5"/><path d="M18.7 4.5v3" stroke-linecap="round"/><rect id="batteryBar" x="3" y="3" width="11.5" height="6" rx="1" fill="currentColor" stroke="none"/></svg><span id="batteryText"></span><span id="cardText"></span></div>
<div id="status" role="status">つないでいます</div>
<section id="again" aria-labelledby="againTitle"><h2 id="againTitle">カメラとつながっていません</h2><p>次の順につなぎ直すと、自動で映像に戻ります</p>
<ol><li><b>iPhoneの画面を切り替える</b><button id="hotspot">テザリング画面を開く</button><p id="againHint" hidden>画面が替わらない時は、「テザリング」という名前のショートカットを作ります。作り方は、写真中継の「つなぎ方」にあります</p></li>
<li><b>カメラで<i>「PCと接続」</i>を始める</b><span>MENU → ネットワークメニュー <i>→ PCと接続</i></span></li>
<li><b>つながったら、<i>a-Shellに戻る</i></b><span>テザリング画面は、つながるまで開いておきます</span></li></ol>
<button id="againEnd">閉じる</button></section>
<button id="askNow" hidden>つなぎ方をすぐ見る</button>
<button id="last" aria-label="最後に撮った写真を見る" hidden><img id="thumb" alt=""></button>
<div id="tools">
<button id="likeBtn" aria-pressed="false"><svg width="22" height="22" viewBox="0 0 22 22" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round" aria-hidden="true"><path d="M11 2l2.7 5.9 6.3.7-4.7 4.3 1.3 6.3L11 16l-5.6 3.2 1.3-6.3L2 8.6l6.3-.7z"/></svg>好き</button>
<button id="compareBtn"><svg width="22" height="22" viewBox="0 0 22 22" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round" aria-hidden="true"><rect x="2" y="4" width="8" height="14" rx="1.5"/><rect x="12" y="4" width="8" height="14" rx="1.5"/></svg>比べる</button>
<button id="spotBtn"><svg width="22" height="22" viewBox="0 0 22 22" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><path d="M3 7V3h4M15 3h4v4M19 15v4h-4M7 19H3v-4"/><circle cx="11" cy="11" r="2.5"/></svg>ピント</button>
<button id="blowBtn" aria-pressed="false"><svg width="22" height="22" viewBox="0 0 22 22" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="8"/><path d="M5.5 13.5l8-8M7.5 17l9.5-9.5M12.5 17.5l5-5" stroke-width="1.6"/></svg>白とび</button>
<button id="levelBtn" aria-pressed="false"><svg width="22" height="22" viewBox="0 0 22 22" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="9"/><path d="M5.5 11h3M13.5 11h3"/><circle cx="11" cy="11" r="1" fill="currentColor"/></svg>水平</button>
<button id="guideBtn" aria-pressed="false"><svg width="22" height="22" viewBox="0 0 22 22" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round" aria-hidden="true"><rect x="2" y="3" width="18" height="16" rx="2"/><path d="M8 3v16M14 3v16M2 8.3h18M2 13.7h18" stroke-width="1.3"/></svg>構図</button>
<button id="zoomBtn"><svg width="22" height="22" viewBox="0 0 22 22" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="9.5" cy="9.5" r="6.5"/><path d="M14.5 14.5L20 20M9.5 6.8v5.4M6.8 9.5h5.4"/></svg><span id="zoomText">拡大</span></button>
<button id="ghostBtn" aria-pressed="false" hidden><svg width="22" height="22" viewBox="0 0 22 22" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round" aria-hidden="true"><rect x="2" y="2" width="13" height="11" rx="2"/><rect x="7" y="8" width="13" height="11" rx="2" fill="currentColor" fill-opacity=".45"/></svg>重ねる</button>
</div>
<div id="pager" hidden><button id="older" aria-label="前の写真">‹</button><span id="place"></span><button id="newer" aria-label="次の写真">›</button><button id="onlyBtn" aria-pressed="false" aria-label="好きな写真だけ見る">★だけ</button></div>
<div id="picked" hidden></div>
<div id="facts" hidden></div>
<div id="eyes" hidden><div></div><p role="status" hidden></p></div>
<div id="compare" hidden>
<div class="pane"><img alt="比べる写真1"><p hidden></p><div><button class="like" aria-label="好き" aria-pressed="false">☆</button><button aria-label="前の写真">‹</button><span></span><button aria-label="次の写真">›</button></div></div>
<div class="pane"><img alt="比べる写真2"><p hidden></p><div><button class="like" aria-label="好き" aria-pressed="false">☆</button><button aria-label="前の写真">‹</button><span></span><button aria-label="次の写真">›</button></div></div>
<button id="compareEnd">戻る</button>
</div>
<div id="settings" hidden><span id="mode"></span><button data-name="shutter"></button><button data-name="aperture"></button><button data-name="iso"></button></div>
<div id="focusBar"><span class="lens">手前</span><button class="lens" data-by="-300" aria-label="ピントを手前へ大きく動かす">«</button><button class="lens" data-by="-40" aria-label="ピントを手前へ少し動かす">‹</button><button id="unlockBtn">固定を解除</button><button class="lens" data-by="40" aria-label="ピントを奥へ少し動かす">›</button><button class="lens" data-by="300" aria-label="ピントを奥へ大きく動かす">»</button><span class="lens">奥</span></div>
<dialog id="choose" aria-labelledby="chooseTitle"><h2 id="chooseTitle"></h2><div></div></dialog>
<dialog id="guide" aria-labelledby="guideTitle"><h2 id="guideTitle">構図の線と枠</h2><div id="guidePick"></div></dialog>
<div id="count" role="timer" hidden></div>
<button id="timer" disabled><svg width="20" height="20" viewBox="0 0 20 20" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="10" cy="11.5" r="6.5"/><path d="M10 11.5V8M8 2h4"/></svg><span id="timerText">切</span></button>
<dialog id="delays" aria-labelledby="delaysTitle"><h2 id="delaysTitle">セルフタイマー</h2><div id="delayPick"></div>
<h2>続けて撮る回数</h2><div id="shotPick"></div>
<h2>続けて撮る間隔</h2><div id="gapPick"></div><p id="gapNote"></p>
<h2>残り10秒からの動き</h2><div id="lookPick"></div>
<h2>撮る合図の音</h2><div id="soundPick"></div>
<button id="delaysEnd">閉じる</button></dialog>
<div id="top"><button id="moreBtn" aria-haspopup="dialog" hidden></button><button id="photosBtn" aria-pressed="false" hidden>写真だけ</button><button id="starsBtn" hidden></button><button id="farTop" class="on" hidden></button></div>
<dialog id="more" aria-labelledby="moreTitle"><h2 id="moreTitle">その他</h2><div>
<button id="farBtn" aria-pressed="false" hidden></button>
<button id="restBtn" hidden></button>
<button id="testBtn" hidden></button>
<button id="eyeBtn" aria-pressed="false"><svg width="22" height="22" viewBox="0 0 22 22" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round" aria-hidden="true"><path d="M1.5 11S5 5 11 5s9.5 6 9.5 6-3.5 6-9.5 6-9.5-6-9.5-6z"/><circle cx="11" cy="11" r="2.5"/></svg>瞳チェック</button>
<button id="mirrorBtn" aria-pressed="false"><svg width="22" height="22" viewBox="0 0 22 22" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round" aria-hidden="true"><path d="M11 2v18" stroke-dasharray="3 2.5"/><path d="M7.5 6v10H2z"/><path d="M14.5 6v10H20z" fill="currentColor"/></svg>反転</button>
<button id="turnBtn"><svg width="22" height="22" viewBox="0 0 22 22" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round" aria-hidden="true"><rect x="2" y="5" width="18" height="12" rx="2"/><path d="M5 14l4-4 3 3 2-2 3 3"/></svg><span id="turnText"></span></button>
<button id="flipBtn"><svg width="22" height="22" viewBox="0 0 22 22" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M7 18V4M3 8l4-4 4 4M15 4v14M11 14l4 4 4-4"/></svg>上下</button>
</div></dialog>
<dialog id="stars" aria-labelledby="starsTitle"><h2 id="starsTitle">★を付けた写真</h2><p id="starsNote" role="status"></p>
<textarea id="starsText" readonly aria-label="★を付けた写真のファイル番号"></textarea>
<button id="starsSave">写真を保存・共有</button><button id="starsCopy">番号をコピー</button><button id="starsClear">一覧を消す</button><button id="starsEnd">閉じる</button></dialog>
<dialog id="save" aria-labelledby="saveTitle"><h2 id="saveTitle">★の写真を保存・共有</h2><p id="saveNote" role="status"></p>
<div id="saveGrid"></div><button id="saveAll"></button><button id="saveGo"></button><button id="saveEnd">閉じる</button></dialog>
<dialog id="far" aria-labelledby="farTitle"><h2 id="farTitle">遠くへ送る</h2><p id="farNote" role="status"></p>
<p id="farWhy" role="alert" hidden></p>
<p id="farCount" hidden><b></b> 画面がつながっています<small></small></p>
<div id="farOn"><button id="farTurn">次の組へ</button>
<div id="farTabs"><button id="farTabShow">見せる</button><button id="farTabSet">組</button><button id="farTabStop">終わり</button></div>
<div id="farPartShow"><div id="farKind"><button id="farLight">軽い画面（★だけ）</button><button id="farBest">軽い画面（ベストも）</button><button id="farGive">モニター用</button><button id="farMine">自分の確認用</button></div><p id="farHint"></p><svg viewBox="0 0 45 45" role="img" aria-label="見る画面のQRコード" shape-rendering="crispEdges"><path id="farCode" fill="#000"/></svg><p id="farText"></p>
<button id="farCopy">アドレスをコピー</button><button id="farOnly" aria-pressed="false">モニター用を使わない</button></div>
<div id="farPartSet"><div id="farSets" hidden><label for="farTitle1">今の組の名前（見る人の画面にも出ます）</label><input id="farTitle1" type="text" maxlength="20" autocomplete="off" enterkeyhint="done"><p id="farPicks1"></p>
<div id="farWhen" hidden><p>締め切りまでの時間</p><div></div></div>
<div id="farOld"><label for="farTitle0">前の組の名前</label><input id="farTitle0" type="text" maxlength="20" autocomplete="off" enterkeyhint="done"><p id="farPicks0"></p>
<button id="farSoonOld" aria-pressed="false">前の組はもうすぐ締め切ると知らせる</button><p>「軽い画面（ベストも）」に出ます。★だけの画面では、前の組を選べないので出ません。</p></div>
<button id="farSoonAll" aria-pressed="false">全部もうすぐ締め切ると知らせる</button><p>「軽い画面」の両方に出ます。モニター用と確認用には出ません。</p></div></div>
<div id="farPartStop"><p>今日の撮影が全部終わったら押します。見ている人の画面からも写真が消えます。</p><button id="farStop">終える（ネットの写真を消す）</button></div></div>
<div id="farOff"><div id="farNext" hidden><p>これからの組の名前。その組になると自動で付き、見る人の画面にも出ます。</p></div><button id="farGo">送り始める</button><button id="farNew">人に渡すアドレスを新しくする</button><button id="farNewAll">確認用のアドレスも新しくする</button></div>
<button id="farEnd">閉じる</button></dialog>
<dialog id="test" aria-labelledby="testTitle"><h2 id="testTitle"></h2>
<div id="testForm"><p id="testNote"></p><label for="testIphone">今のiPhoneの電池残量</label><select id="testIphone"></select>
<div id="testAsks"></div><button id="testGo"></button></div>
<div id="testDone"><textarea id="testText" readonly aria-label="テスト結果"></textarea><button id="testCopy">結果をコピー</button><button id="testNew">結果を消して、新しく始める</button></div>
<button id="testEnd">閉じる</button></dialog>
<button id="shoot" aria-label="シャッターを切る" disabled></button>
</div>
<pre id="probe" hidden></pre>
<script>
const $ = id => document.getElementById(id);
const live = $('live'), photo = $('photo'), statusBox = $('status'), shootBtn = $('shoot');
// 「縦のまま」で画面全体（#ui）を回している間は、大きさと指の場所を、回した中での値に読み替える
let spin = false, flip = false;     // spin: 時計回りに回している。flip: さらに上下を逆にしている
const viewW = () => spin ? innerHeight : innerWidth, viewH = () => spin ? innerWidth : innerHeight;
const atX = e => !spin ? e.clientX : flip ? innerHeight - e.clientY : e.clientY;
const atY = e => !spin ? e.clientY : flip ? e.clientX : innerWidth - e.clientX;
function boxOf(element) {
  const r = element.getBoundingClientRect();
  if (!spin) return r;
  return { x: flip ? innerHeight - r.bottom : r.y, y: flip ? r.x : innerWidth - r.right, width: r.height, height: r.width };
}
const wait = ms => new Promise(r => setTimeout(r, ms));
document.body.classList.toggle('watch', location.pathname === '/watch');    // 見る専用の画面
if (location.pathname === '/watch') $('tools').prepend($('mirrorBtn'), $('turnBtn'), $('flipBtn'));     // 見る人の画面はボタンが少ないので、しまわずに出す
const PHOTO_SECONDS = 4;            // 撮った写真を自動で見せる長さ
let state = null, frameId = 0, photoId = null, noticeId = null;
let farWhy = '';
let notice = '', noticeUntil = 0, hideTimer = 0, sending = false;
let look = 'iris';                  // この端末で選んだ、残り10秒からの動き
try { if (localStorage.getItem('remoteLook') === 'edge') look = 'edge'; } catch {}
let shots = 1, gap = 2, delay = 0, countEnd = 0;        // countEnd: 撮る時刻（この画面の時計）。数えていなければ0

function draw() {
  const lost = !state;
  const why = !lost && state.far && location.pathname !== '/watch' && state.far.why || '';
  if (!lost && why !== farWhy) {         // 送れない理由は、変わった時に1回だけ知らせる
    farWhy = why;
    if (why) { notice = why; noticeUntil = Date.now() + 8000; setTimeout(draw, 8100); }
  }
  let text = lost ? 'iPhoneとの接続が切れています' : state.message;
  if (!lost && Date.now() < noticeUntil) text = notice;
  if (!lost && state.shooting) text = '撮影中';
  if (!lost && between()) {
    const next = Math.ceil((countEnd - performance.now()) / 1000);
    if (linked() || state.shooting || !countEnd || next <= 0) text = '撮影中（あと' + state.left + '回）';
    else if (Date.now() >= noticeUntil) text = 'あと' + state.left + '回・' + (next < 60 ? next + '秒' : clock(next)) + '後';
  }
  if (!lost && state.exposure != null) {
    const left = Math.ceil(state.exposure);
    text = (left ? '露光中 あと' + (left < 60 ? left + '秒' : clock(left)) : 'カメラが処理中です')
      + (state.left ? '（残り' + state.left + '回）' : '');
  }
  statusBox.textContent = text;
  statusBox.hidden = !text;
  statusBox.classList.toggle('quiet', !lost && text === state.message);       // つなぎ直しの案内と同じ中身なので、重ねて出さない
  drawAgain(lost);
  const battery = lost ? null : state.battery;
  $('battery').hidden = !battery;
  if (battery) {
    const m = state.batteryLeft, left = !m || text ? '' : ' 約' + (m >= 90 ? Math.round(m / 30) / 2 + '時間' : (m >= 20 ? Math.round(m / 5) * 5 : m) + '分');       // お知らせが出ている間は、重なるので出さない
    $('batteryText').textContent = battery + '%' + left;
    const card = state.card, few = card != null && card <= 200;
    $('cardText').textContent = card == null || text ? '' : card + '枚';
    $('cardText').classList.toggle('low', few && !text);
    $('battery').setAttribute('aria-label', 'カメラの電池 ' + battery + '%' + (left && '、あと' + left) + (card == null ? '' : '、カードの残り ' + card + '枚'));
    $('battery').classList.toggle('low', battery <= 20);
    $('batteryBar').setAttribute('width', 11.5 * battery / 100);
  }
  $('rest').hidden = lost || !state.resting;
  if (photosOnly()) $('rest').textContent = '写真だけの表示中\\n撮ると大きく出ます' + (location.pathname === '/watch' ? '' : '\\n\\n押すと映像に戻す');
  else if ($('rest').hidden || onlyShown) $('rest').textContent = '電池の節約中　押すと映像を再開';
  onlyShown = photosOnly();
  document.body.classList.toggle('only', onlyShown);
  press('photosBtn', onlyShown);
  $('testBtn').hidden = $('restBtn').hidden = $('photosBtn').hidden = $('moreBtn').hidden = lost;
  const farGoing = !lost && !!state.far && (state.far.on || state.far.ending);
  $('farTop').hidden = !farGoing;           // 送っている間は「その他」から外に出し、1回で開けるようにする
  $('farBtn').hidden = lost || !state.far || farGoing;
  $('starsBtn').hidden = lost || !state.stars;
  if (!lost) $('starsBtn').textContent = '★一覧 ' + state.stars;
  if (!lost && state.far) {
    press('farBtn', state.far.on);
    $('farBtn').textContent = state.far.ending ? '遠くの写真を消去中' : state.far.bad ? '遠くへ送れません' + (state.far.waiting ? '（' + state.far.waiting + '枚）' : '')
      : why ? '写真が大きすぎます'
      : state.far.on ? '遠くへ送信中' + (state.far.viewers == null ? '' : '　' + state.far.viewers + '画面' + (state.far.own ? '＋確認用' : '')) : '遠くへ送る';
    $('farTop').textContent = $('farBtn').textContent;
  }
  if (!lost) {
    $('restBtn').textContent = '自動停止 ' + (state.restAfter ? delayText(state.restAfter) : 'なし');
    $('restBtn').classList.toggle('none', !state.restAfter);
  }
  if (!lost) {
    $('testBtn').textContent = state.test === null ? 'テスト開始' : state.test < 0 ? 'テスト結果' : 'テスト中 ' + state.test + '分';
    $('testBtn').classList.toggle('on', state.test !== null && state.test >= 0);
  }
  drawMore();
  shootBtn.disabled = lost || !state.connected || (state.shooting && !state.left) || sending;
  const counting = ordered();
  shootBtn.classList.toggle('counting', counting);
  shootBtn.setAttribute('aria-label', counting ? '撮影をやめる' : 'シャッターを切る');
  $('timer').disabled = shootBtn.disabled || counting;
  $('timer').classList.toggle('on', delay > 0 || shots > 1);
  $('timer').setAttribute('aria-label', 'セルフタイマー ' + delayText(delay) + '、' + shots + '回' + (shots > 1 ? '、' + gapText(gap) : ''));
  $('timerText').textContent = shots === 1 ? delayText(delay) : (delay ? delayText(delay) : '') + '×' + shots;
  drawCount();
  drawPager();
  drawSettings();
}
// 切れてすぐは自動でつながることがあるので、少し待つ。開いた時からつながっていなければ、探しても見つからなかった時に出す
let offAt = 0, wasOn = false, againClosed = false, askNow = false;     // askNow: 待たずに案内を出すよう頼まれた
const onPhone = ['127.0.0.1', 'localhost'].includes(location.hostname);       // 設定の画面を開けるのは、リモコンを動かしているiPhoneだけ
function drawAgain(lost) {
  if (!lost && state.connected) {
    wasOn = true;
    offAt = 0;
    againClosed = askNow = false;
    $('againHint').hidden = true;
  } else if (!lost && !offAt) {
    offAt = Date.now();
    setTimeout(draw, 3100);
  }
  const off = !lost && !state.connected && !state.message.includes('断られました')
    && (askNow || state.message.includes('見つかりません') || (wasOn && Date.now() - offAt > 3000));
  document.body.classList.toggle('off', off);
  document.body.classList.toggle('seek', !lost && !state.connected && (!wasOn || off));
  const mine = onPhone && location.pathname !== '/watch', ask = off && mine && !againClosed;
  document.body.classList.toggle('ask', ask);
  $('askNow').hidden = lost || !mine || ask || state.connected || !/探しています|見つかりません/.test(state.message);
}
$('againEnd').onclick = () => { againClosed = true; askNow = false; draw(); };
$('askNow').onclick = () => { askNow = true; againClosed = false; draw(); };
$('hotspot').onclick = () => {
  fetch('/api/hotspot', { method: 'POST', headers: { 'X-Remote': '1' }, signal: AbortSignal.timeout(4000) }).catch(() => {});
  let left = false;
  const leave = () => { if (document.hidden) left = true; };
  document.addEventListener('visibilitychange', leave);
  setTimeout(() => {
    document.removeEventListener('visibilitychange', leave);
    if (!left && !document.hidden) $('againHint').hidden = false;
  }, 3000);
};
let onlyShown = false;
const photosOnly = () => !!state && state.photosOnly;                         // 映像を出さず、写真だけを見せている
const ordered = () => countEnd > 0 || (!!state && state.left > 0);          // 撮る予定が残っている
const between = () => !!state && state.left > 0 && state.left < state.total;  // 続けて撮る、1回目と最後の間
const linked = () => between() && state.gap < 5;      // 間を置かずに撮っている。5秒からは、1回ごとに数え直す
const clock = s => Math.floor(s / 60) + ':' + String(s % 60).padStart(2, '0');
const gapText = s => s < 5 ? '約' + s + '秒' : delayText(s) + 'ごと';
const delayText = s => !s ? '切' : s < 60 ? s + '秒' : s / 60 + '分';
// 「その他」。しまったボタンのうち、動いていることを忘れると困るものは、閉じていても文字で出す
function drawMore() {
  const testing = state && state.test !== null && state.test >= 0;
  $('moreBtn').textContent = [testing && $('testBtn').textContent, document.body.classList.contains('mirror') && '反転中']
    .filter(Boolean).join('・') || 'その他';
  $('moreBtn').prepend('⋯ ');
}
$('moreBtn').onclick = () => $('more').showModal();
$('more').onclick = e => {      // 映像の方を押したら閉じる。別の画面が開くボタンでも、先に閉じておく
  if (e.target === $('more') ? e.offsetY < 0 : e.target.closest('#farBtn, #testBtn')) $('more').close();
};
function drawCount() {
  const left = stage === 'count' ? Math.ceil((stageEnd - performance.now()) / 1000) : Math.ceil((countEnd - performance.now()) / 1000);
  $('count').hidden = !countEnd || left <= 0 || linked() || stage === 'shut'
    || (between() && left > (photoOpen ? 3 : Math.min(10, state.gap - 2)));      // 撮る合間は、映像や写真をなるべくふさがない（残りは上の文字に出る）
  $('count').classList.toggle('near', left <= 10);
  $('count').classList.toggle('late', left <= 3);
  $('count').classList.toggle('red', left <= 3 && !!state && state.look === 'edge');
  $('count').classList.toggle('long', left > 10);
  if (left > 0) $('count').textContent = left < 60 ? left : clock(left);
}
setInterval(() => { if (countEnd || stage) stepStage(); if (countEnd) { drawCount(); cue(); } }, 100);
function say(text) { notice = text; noticeUntil = Date.now() + 4000; draw(); }

// ===== 絞り（形は photo_receiver.py の表示画面と同じ） =====
// 8枚の羽の真ん中に八角形の穴が開く。d は真ん中から穴の辺までの長さ、R は羽の外側の半径
const ease = k => k < .5 ? 2 * k * k : 1 - 2 * (1 - k) * (1 - k);
const shutter = $('shutter');
let irisTurn = 0;                   // 閉じるにつれて回る角度。カウントダウンで閉じたときだけ使う
function drawIris(open) {           // open: 0で閉じきり、1で全開
  const w = viewW(), h = viewH(), R = Math.hypot(w, h) * .56, d = R * open;
  if (!shutter.firstChild) shutter.innerHTML = '<g><path fill="#071a30" fill-rule="evenodd"/>'
    + [...Array(8)].map((_, i) => `<path transform="rotate(${i * 45})" stroke="#fff" stroke-width="2"/>`).join('') + '</g>';
  shutter.firstChild.setAttribute('transform', `translate(${w / 2} ${h / 2}) rotate(${irisTurn * (1 - open)})`);
  const [blades, ...seams] = shutter.firstChild.children;
  const half = d * Math.tan(Math.PI / 8), v = d / Math.cos(Math.PI / 8);
  const hole = [...Array(8)].map((_, i) => {
    const a = (i + .5) * Math.PI / 4;
    return (v * Math.cos(a)).toFixed(2) + ' ' + (v * Math.sin(a)).toFixed(2);
  }).join('L');
  blades.setAttribute('d', `M${R} 0A${R} ${R} 0 1 1 ${-R} 0A${R} ${R} 0 1 1 ${R} 0ZM${hole}Z`);
  const end = Math.sqrt(Math.max(0, R * R - d * d));
  seams.forEach(x => x.setAttribute('d', end > half ? `M${half.toFixed(2)} ${(-d).toFixed(2)}H${end.toFixed(2)}` : ''));
}
// 絞りを動かす。画面の更新が止まる端末でも先へ進むよう、終わりは時計で決める
async function moveIris(from, to, ms, turn) {
  const began = performance.now();
  shutter.toggleAttribute('hidden', false);
  (function tick() {
    const k = Math.min(1, (performance.now() - began) / ms);
    if (turn !== turnId || k >= 1) return;
    drawIris(from + (to - from) * ease(k));
    requestAnimationFrame(tick);
  })();
  await wait(ms);
  if (turn === turnId) drawIris(to);
}

// ===== 写真を見せる・しまう =====
let turnId = 0, photoOpen = false, motion = null;   // turnId: 新しい動きが始まったら、前の動きをやめる

// 左下の小さな写真と、全画面との間を行き来する動き
function flyPhoto(opening) {
  const box = boxOf($('last')), w = viewW(), h = viewH();
  const size = Math.min(w / photo.naturalWidth, h / photo.naturalHeight);
  const scale = box.width / (Math.min(photo.naturalWidth, photo.naturalHeight) * size);
  const small = { transform: `translate(${box.x + box.width / 2 - w / 2}px,${box.y + box.height / 2 - h / 2}px) scale(${scale})`,
    opacity: .3, background: 'transparent' };
  const full = { transform: photo.style.transform || 'none', opacity: 1, background: 'transparent' };
  motion = photo.animate(opening ? [small, full] : [full, small],
    { duration: 350, easing: 'cubic-bezier(.3,0,.2,1)', fill: 'forwards' });
}
let held = false;                   // 「写真だけ」で、見せる時間が過ぎた写真を出したままにしている
function reset() {                  // 途中の動きを片づけ、新しい番号を返す
  held = false;
  clearTimeout(hideTimer);
  if (motion) { motion.cancel(); motion = null; }
  shutter.toggleAttribute('hidden', true);
  irisTurn = 0;
  return ++turnId;
}

// ===== 残り10秒からの動き（絞りが閉じる・光のふちが減る） =====
// stage: '' なし、'count' 数えている、'shut' 撮った直後、'back' 写真が来ないので映像へ戻る
const OPEN = [0, .15, .25, .36, .49, .55, .6, .64, .68, .72, .76];    // 残り秒数ごとの、絞りの開き
const STAGE_SECONDS = 10;
// 撮影と受け取りの間は閉じて待ち、終わってもこの秒数だけ写真が来なければ開く。長い露光と、待ちすぎのときも開く
const SHUT_SECONDS = 1.5, SHUT_LIMIT = 8;
let stage = '', stageEnd = 0, stageAt = 0, stageFrom = 0, stageOpen = 1, stageLook = '', busyAt = 0, stageFrame = 0, revealing = -1;
const calm = matchMedia('(prefers-reduced-motion: reduce)');        // 端末の「動きを減らす」設定。調査用の表示にだけ使う
const unit = k => Math.max(0, Math.min(1, k));

function drawEdge(left) {           // left: 残り秒数。0以下は、撮った瞬間の光
  const box = $('edge'), size = Math.min(2, devicePixelRatio || 1);
  const w = Math.round(viewW() * size), h = Math.round(viewH() * size), m = Math.min(w, h), x = box.getContext('2d');
  if (box.width !== w || box.height !== h) { box.width = w; box.height = h; }
  box.hidden = false;
  x.clearRect(0, 0, w, h);
  if (left <= 0) {
    x.fillStyle = `rgba(255,255,255,${1 - unit((-left - .15) / .6)})`;
    x.fillRect(0, 0, w, h);
    return;
  }
  const n = Math.ceil(left), late = n <= 3, line = m * (late ? .075 : .05), g = line / 2, r = m * .07, W = w - line, H = h - line;
  if (late) {      // 1秒ごとに、ふちから内側へ光る
    const deep = m * .3, power = .75 * (1 - (n - left)) ** 2;
    for (const [x0, y0, x1, y1] of [[0, 0, deep, 0], [w, 0, w - deep, 0], [0, 0, 0, deep], [0, h, 0, h - deep]]) {
      const light = x.createLinearGradient(x0, y0, x1, y1);
      light.addColorStop(0, `rgba(255,59,46,${power})`);
      light.addColorStop(1, 'rgba(255,59,46,0)');
      x.fillStyle = light;
      x.fillRect(0, 0, w, h);
    }
  }
  x.beginPath();                    // 上の真ん中から時計回り
  x.moveTo(w / 2, g);
  x.arcTo(g + W, g, g + W, g + H, r); x.arcTo(g + W, g + H, g, g + H, r); x.arcTo(g, g + H, g, g, r); x.arcTo(g, g, g + W, g, r);
  x.closePath();
  const long = 2 * (W + H) - 8 * r + 2 * Math.PI * r, rest = long * Math.min(1, left / stageFrom);
  x.lineWidth = line;
  x.strokeStyle = 'rgba(0,0,0,.45)';
  x.stroke();
  x.strokeStyle = late ? '#ff3b2e' : '#ffe11a';
  x.setLineDash([rest, long]);
  x.lineDashOffset = rest - long;
  x.stroke();
  x.setLineDash([]);
}
function setStage(name) {
  stage = name;
  stageAt = busyAt = performance.now();
  if (name) return;
  $('edge').hidden = true;
  if (!photoOpen && revealing !== turnId) { shutter.toggleAttribute('hidden', true); irisTurn = 0; }
}
// 画面の更新が止まる端末でも閉じたままにならないよう、0.1秒ごとの時計からも呼ぶ
function stepStage() {
  const now = performance.now();
  if (countEnd && !linked() && stage !== 'count' && !(between() && stage === 'shut')) {
    const left = (countEnd - now) / 1000;
    if (between() && left > state.gap - 2) return;      // 撮った直後は、写真が届くのを待つ
    if (left > .5 && left <= STAGE_SECONDS) {
      stageEnd = countEnd;
      stageFrom = Math.max(1, Math.round(left));
      stageOpen = 1;
      setStage('count');
      cancelAnimationFrame(stageFrame);
      stageFrame = requestAnimationFrame(playStage);
    }
  }
  if (!stage) return;
  // 残り時間は問い合わせのたびに少しずれる。小さいずれでは動かさない（数字や羽が行き来するため）
  if (stage === 'count' && countEnd && Math.abs(countEnd - stageEnd) > 300) stageEnd = countEnd;
  const left = (stageEnd - now) / 1000, passed = (now - stageAt) / 1000;
  if (state && stage === 'count') stageLook = state.look;
  const iris = stageLook === 'iris';
  if (stage === 'count') {
    if (left > STAGE_SECONDS + .5) return setStage('');             // 別の注文に替わった
    if (!countEnd && left > .6) return setStage(iris ? 'back' : '');    // 途中でやめた
    if (left <= 0 || !countEnd) { setStage('shut'); return stepStage(); }
    if (!iris) {
      if (photoOpen) $('edge').hidden = true; else drawEdge(left);
      return;
    }
    const n = Math.ceil(left), before = n >= stageFrom ? 1 : OPEN[Math.min(10, n + 1)];
    stageOpen = before + (OPEN[Math.min(10, n)] - before) * ease(unit((n - left) / .24));
  } else if (stage === 'shut') {
    if (countEnd - now > 600 && !between()) return setStage(iris ? 'back' : '');     // もう次の注文が来た
    if (!iris) return passed > .75 || photoOpen ? setStage('') : drawEdge(-passed);
    if (state && state.exposure == null && (state.shooting || state.receiving)) busyAt = now;
    if ((now - busyAt) / 1000 > SHUT_SECONDS || passed > SHUT_LIMIT) return setStage('back');
    stageOpen = OPEN[1] * (1 - ease(unit(passed / .13)));
  } else {
    if (!iris || passed > .3) return setStage('');
    stageOpen += (1 - stageOpen) * unit(passed / .3);
  }
  $('edge').hidden = true;
  if (photoOpen || revealing === turnId) return;    // 写真を見せている間は、そちらの絞りに任せる
  irisTurn = 34;
  shutter.toggleAttribute('hidden', false);
  drawIris(stageOpen);
}
function playStage() {
  if (!stage) return;
  stepStage();
  drawCount();                      // 数字も、羽や光と同じコマで替える
  stageFrame = requestAnimationFrame(playStage);
}

// 撮った写真が届いたとき：映像の上で絞りを閉じ、裏で写真に替えてから開く
async function revealPhoto(id, src) {
  const closed = stage === 'shut' && stageLook === 'iris' && !photoOpen;    // カウントダウンで、もう閉じている
  const turn = revealing = reset();
  if (closed) {
    setStage('');
    irisTurn = 34;
    drawIris(0);
    shutter.toggleAttribute('hidden', false);
  }
  endCompare();
  onlyLiked = false;
  touched = false;
  moveId++;
  drawPager();
  if (!closed) await moveIris(1, 0, 180, turn);
  if (turn !== turnId) return;
  resetZoom();
  photo.src = src;
  shownId = id;
  photo.hidden = false;
  photoOpen = true;
  drawPager();
  // 大きい写真は描く準備に時間がかかるので、整ってから開く（長くても0.8秒で開く）
  await Promise.race([photo.decode().catch(() => {}), wait(800)]);
  if (turn !== turnId) return;
  $('last').hidden = false;
  await moveIris(0, 1, 500, turn);
  if (turn !== turnId) return;
  shutter.toggleAttribute('hidden', true);
  if (!touched) hideLater();
}
// 撮影や受け取りが続いている間はしまわない（次の写真で、絞りの動きを繰り返さないため）
// 続けて撮る間隔が長ければ、次に撮る前に立ち位置を直せるよう、合間は映像に戻す
function hideLater(ms = PHOTO_SECONDS * 1000) {
  clearTimeout(hideTimer);
  hideTimer = setTimeout(() => {
    if (state && (state.shooting || state.receiving || (between() && (photosOnly() || countEnd - performance.now() < 3000)))) hideLater(1000);
    else if (photosOnly()) held = true;
    else hidePhoto();
  }, ms);
}
// 続けて届いたとき：絞りの動きを繰り返さず、写真だけを替える（電池のため）
function swapPhoto(id, src) {
  moveId++;
  resetZoom();
  photo.src = src;
  shownId = id;
  drawPager();
  if (!shutter.hasAttribute('hidden')) return;      // 1枚目の絞りが動いている間は、しまう時刻もそちらで決まる
  hideLater();
}
async function openPhoto(browse = true) {       // 小さな写真を押したとき
  const turn = reset();
  moveId++;
  resetZoom();
  if (shownId !== thumbId) {        // 前の写真を見ていたら、最新の写真に戻す
    photo.src = $('thumb').src;
    shownId = thumbId;
    await Promise.race([photo.decode().catch(() => {}), wait(800)]);
    if (turn !== turnId) return;
  }
  photo.hidden = false;
  photoOpen = true;
  touched = browse;
  drawPager();
  flyPhoto(true);
  await wait(350);
  if (turn === turnId) { reset(); drawPager(); }
}
async function hidePhoto() {        // 小さな写真へ縮んで戻る
  const turn = reset();
  onlyLiked = false;
  if (!photoOpen) { photo.hidden = true; return; }
  photoOpen = false;
  moveId++;
  drawPager();
  flyPhoto(false);
  resetZoom();                      // 動きが優先されるので、見た目は拡大したまま縮んでいく
  await wait(350);
  if (turn !== turnId) return;
  photo.hidden = true;
  reset();
}

// ===== 前の写真・次の写真 =====
let shownId = 0, thumbId = 0, moveId = 0;   // 全画面の写真、左下の写真、読み込みの番号
let touched = false;                // 写真に触ったら、自動ではしまわない

function drawPager() {
  if (!liked().length) onlyLiked = false;
  const ids = idsFor(shownId), i = ids.indexOf(shownId);
  document.body.classList.toggle('showing', photoOpen);
  document.body.classList.toggle('browsing', photoOpen && touched);
  $('ghostBtn').hidden = !thumbId;
  $('pager').hidden = !photoOpen || !touched || !state || state.photos.length < 2;
  $('place').textContent = (i < 0 ? '–' : i + 1) + ' / ' + ids.length;
  $('older').disabled = i < 0 || i >= ids.length - 1;
  $('newer').disabled = i === 0;
  press('likeBtn', liked().includes(shownId));
  $('likeBtn').disabled = !state;
  const who = farLiked(shownId);
  $('picked').hidden = !who.length;
  $('picked').textContent = '★ ' + (who.length > 3 ? who.slice(0, 2).join('・') + ' ほか' + (who.length - 2) + '人' : who.join('・'));
  $('spotBtn').disabled = !state || !state.spots[shownId];
  $('compareBtn').hidden = !state || state.photos.length < 2;
  $('onlyBtn').hidden = !liked().length;
  press('onlyBtn', onlyLiked);
  $('last').classList.toggle('liked', liked().includes(thumbId));
  drawBlow();
  drawFacts();
  drawEyes();
  drawCompare();
}
// ===== 撮ったときの設定（写真に書き込まれた値） =====
const fine = x => +x.toFixed(x < 10 ? 1 : 0);
function factsOf(id) {              // [日付, シャッタースピード, 絞り, ISO感度]。分からないものは空
  const [time, stop, iso] = state && state.facts[id] || [], day = new Date(id);
  return [day.toDateString() === new Date().toDateString() ? '' : day.getMonth() + 1 + '/' + day.getDate(),
    !time ? '' : time < 1 ? '1/' + fine(1 / time) : fine(time) + '秒', stop ? 'F' + +stop.toFixed(1) : '', iso ? 'ISO ' + iso : ''];
}
function drawFacts() {
  const text = [...(shownId ? factsOf(shownId) : []), $('blow').hidden ? '' : blowShare].filter(Boolean).join('　');
  $('facts').hidden = !text;
  if ($('facts').textContent !== text) $('facts').textContent = text;
}

// ===== 白とび =====
// 赤・緑・青が全部ほぼ最大の所は、明るさを下げても模様が戻らない。写真を小さく写し取って調べ、しま模様を重ねる
const BLOWN = 250, BLOW_SIZE = 1200, STRIPE = 12;       // これ以上を白とびとみなす値（最大255）、調べる長辺と、しまの太さ（画素）
const blow = $('blow');
let blowOn = false, blowFor = '', blowShare = '';       // blowFor: もう調べた写真
try { blowOn = localStorage.getItem('remoteBlow') === '1'; } catch {}
function findBlown() {
  const k = Math.min(1, BLOW_SIZE / Math.max(photo.naturalWidth, photo.naturalHeight));
  const w = blow.width = Math.max(1, Math.round(photo.naturalWidth * k)), h = blow.height = Math.max(1, Math.round(photo.naturalHeight * k));
  const x = blow.getContext('2d', { willReadFrequently: true });
  x.drawImage(photo, 0, 0, w, h);
  const image = x.getImageData(0, 0, w, h), data = image.data;
  let count = 0;
  for (let i = 0, at = 0; i < data.length; i += 4, at++) {
    const blown = data[i] >= BLOWN && data[i + 1] >= BLOWN && data[i + 2] >= BLOWN;
    if (blown) count++;
    data[i] = 225; data[i + 1] = data[i + 2] = 0;
    data[i + 3] = blown && Math.floor((at % w + Math.floor(at / w)) / STRIPE) % 2 ? 255 : 0;
  }
  x.putImageData(image, 0, 0);
  const share = count * 100 / (w * h);
  blowShare = !count ? '白とびなし' : share < .1 ? '白とび わずか' : '白とび ' + fine(share) + '%';
}
function drawBlow() {               // 写真が動いている間と、読み込み中は出さない
  const show = blowOn && photoOpen && !motion && !comparing() && photo.complete && photo.naturalWidth > 0;
  if (show && blowFor !== photo.src) { findBlown(); blowFor = photo.src; }
  blow.hidden = !show;
}
if (location.pathname === '/watch') blowOn = false;
press('blowBtn', blowOn);
photo.addEventListener('load', () => { drawBlow(); drawFacts(); drawEyes(); });
$('blowBtn').onclick = () => {
  touchPhoto();
  blowOn = !blowOn;
  try { localStorage.setItem('remoteBlow', blowOn ? '1' : '0'); } catch {}
  press('blowBtn', blowOn);
  drawPager();
};

// ===== 瞳チェック =====
// 開いた写真から目を探して拡大する。見つからなければ、ピント枠の所を拡大する。写真はこの端末の外へ送らない
// 目の開きの境目は実機で撮った8枚（eye_check.py、2027-01-01）、ぼけの境目は見本の写真と、合っているのに甘いと出た実機の画面（2027-01-02）から決めた
const EYE_BASE = 2048;              // ぼけの幅は、写真の長い辺をこの画素数にそろえて比べる
const EYE_SOFT = 1.5, EYE_SOFT_WIDE = .042, EYE_SMALL = 18, EYE_LOOK = 30;      // これより広ければ甘い（画素）。大きな目では目の幅に対する割合。小さすぎる目は判定しない。EYE_LOOK: 目の幅をこの画素数にそろえて測る
const EYE_OPEN = .155, EYE_BLINK = .3;      // 目の縦横の比と、部品が出す「まばたき」の値。見えている目がそろって閉じ側なら、閉じている
const EYE_TURN = 36, EYE_SIDE = .5;        // 顔がこの角度（部品の読み）より横を向くか、片方の目の幅がもう片方のこの割合より狭ければ、奥の目は隠れている。正面の顔を立体的に回した画像で決めた
const eyeFound = new Map();         // 写真の番号 → { eyes, soft, closed }
const eyeWork = document.createElement('canvas');
let eyeOn = false, eyeKit = null, eyeBusy = false, eyeDrawn = '';
try { eyeOn = location.pathname !== '/watch' && localStorage.getItem('remoteEyes') === '1'; } catch {}

async function loadEyes() {
  const { FaceDetector, FaceLandmarker } = await import('/parts/vision_bundle.mjs');
  const files = { wasmLoaderPath: '/parts/vision_wasm_internal.js', wasmBinaryPath: '/parts/vision_wasm_internal.wasm' };
  const base = name => ({ baseOptions: { modelAssetPath: '/parts/' + name, delegate: 'CPU' }, runningMode: 'IMAGE' });     // GPUは準備に13秒かかり、速さは同じだった
  const face = await FaceDetector.createFromOptions(files, { ...base('face.tflite'), minDetectionConfidence: .4 });
  const eyes = await FaceLandmarker.createFromOptions(files, { ...base('eyes.task'), numFaces: 1, outputFaceBlendshapes: true, outputFacialTransformationMatrixes: true, minFaceDetectionConfidence: .3, minFacePresenceConfidence: .5 });
  return { face, eyes };
}
function readyEyes() {
  return eyeKit ||= loadEyes().catch(() => {
    eyeOn = false;
    eyeKit = null;
    press('eyeBtn', false);
    drawEyes();
    say('瞳チェックの部品がありません。eye_check.py を1回動かして、取り込んでください');
    return null;
  });
}
function cutEyes(x, y, w, h, size) {        // 写真の一部を、長い辺が size の画布に写す
  const k = Math.min(1, size / Math.max(w, h));
  eyeWork.width = Math.max(1, Math.round(w * k));
  eyeWork.height = Math.max(1, Math.round(h * k));
  eyeWork.getContext('2d').drawImage(photo, x, y, w, h, 0, 0, eyeWork.width, eyeWork.height);
  return w / eyeWork.width;
}
function eyeTiles(W, H, part) {     // part: 長い辺に対する、1ますの大きさ。1なら全体
  if (part === 1) return [[0, 0, W, H]];
  const size = Math.min(Math.round(Math.max(W, H) * part), W, H), at = long => {
    const count = Math.ceil((long - size) / (size * .75)) + 1;
    return Array.from({ length: count }, (_, i) => count === 1 ? 0 : Math.round((long - size) * i / (count - 1)));
  };
  return at(H).flatMap(y => at(W).map(x => [x, y, size, size]));
}
// 目のまわりのぼけの大きさ（画素）。弱く・強くならした2枚で、急な輪郭がどれだけ緩むかから出す。もともとぼけた輪郭ほど、緩み方が小さい
function eyeSmooth(from, n, s) {
  const reach = Math.ceil(s * 4), rate = Array.from({ length: reach * 2 + 1 }, (_, i) => Math.exp(-((i - reach) ** 2) / (2 * s * s))), sum = rate.reduce((a, b) => a + b);
  const edge = i => i < 0 ? -i : i >= n ? 2 * n - 2 - i : i;
  const pass = (list, step, line) => {
    const to = new Float32Array(n * n);
    for (let v = 0; v < n; v++) for (let u = 0; u < n; u++) {
      let all = 0;
      for (let i = -reach; i <= reach; i++) all += rate[i + reach] * list[v * line + edge(u + i) * step];
      to[v * line + u * step] = all / sum;
    }
    return to;
  };
  return pass(pass(from, 1, n), n, 1);
}
function eyeBlur({ x, y, wide }) {
  const long = Math.max(photo.naturalWidth, photo.naturalHeight), side = wide * 1.4, n = Math.round(EYE_LOOK * 1.4);
  const k = Math.max(1, Math.min(24, Math.round(side / n)));        // 画布の縮小は端末で質が違うので、k×k画素の平均で縮める。ざらつきも消える
  eyeWork.width = eyeWork.height = n * k;
  const pen = eyeWork.getContext('2d');
  pen.imageSmoothingQuality = 'high';
  pen.drawImage(photo, x - side / 2, y - side / 2, side, side, 0, 0, n * k, n * k);
  const data = pen.getImageData(0, 0, n * k, n * k).data, gray = new Float32Array(n * n), steep = [];
  for (let i = 0; i < data.length / 4; i++)
    gray[Math.floor(i / (n * k * k)) * n + Math.floor(i % (n * k) / k)] += (.3 * data[i * 4] + .59 * data[i * 4 + 1] + .11 * data[i * 4 + 2]) / (k * k);
  const weak = eyeSmooth(gray, n, 1), strong = eyeSmooth(gray, n, 2), slope = (list, i) => Math.hypot(list[i + 1] - list[i - 1], list[i + n] - list[i - n]);
  for (let v = 3; v < n - 3; v++) for (let u = 3; u < n - 3; u++) steep.push([slope(weak, v * n + u), slope(strong, v * n + u)]);
  steep.sort((a, b) => b[0] - a[0]);
  const rates = steep.slice(0, Math.ceil(steep.length * .03)).map(([a, b]) => a / Math.max(b, .001)).sort((a, b) => a - b), rate = rates[rates.length >> 1];
  return Math.min(20, rate > 1.001 ? Math.sqrt(Math.max(0, (4 - rate * rate) / (rate * rate - 1))) : 20) * side / n * EYE_BASE / long;
}
const eyeFar = (a, b) => Math.hypot(a.x - b.x, a.y - b.y);
function readFace(kit, one) {       // 顔のまわりを切り出し、両目の場所・開き・ぼけを読む。目が分からなければ null
  const W = photo.naturalWidth, H = photo.naturalHeight, side = Math.min(one.size * 2, W, H);
  const x = Math.max(0, Math.min(W - side, one.x - side / 2)), y = Math.max(0, Math.min(H - side, one.y - side / 2));
  const k = cutEyes(x, y, side, side, 640), got = kit.eyes.detect(eyeWork), points = got.faceLandmarks[0];
  if (!points) return null;
  const at = i => ({ x: x + points[i].x * eyeWork.width * k, y: y + points[i].y * eyeWork.height * k });
  const blink = Object.fromEntries((got.faceBlendshapes[0] ? got.faceBlendshapes[0].categories : []).map(c => [c.categoryName, c.score]));
  const both = [['Right', 33, 133, 159, 145, 468], ['Left', 362, 263, 386, 374, 473]].map(([name, a, b, up, down, middle]) => {
    const wide = eyeFar(at(a), at(b));
    return { ...at(middle), wide, shut: eyeFar(at(up), at(down)) / wide < EYE_OPEN && blink['eyeBlink' + name] > EYE_BLINK };
  });
  const pose = got.facialTransformationMatrixes[0], turn = pose ? Math.atan2(pose.data[2], pose.data[10]) * 180 / Math.PI : 0;      // 正なら、本人の右目が奥
  const [far, near] = turn > 0 ? both : [both[1], both[0]];
  const eyes = Math.abs(turn) > EYE_TURN || far.wide < near.wide * EYE_SIDE ? [near] : both.sort((a, b) => a.x - b.x);      // 部品は、隠れた目の場所も必ず返す
  const wide = Math.max(...eyes.map(eye => eye.wide)) * EYE_BASE / Math.max(W, H), blur = Math.min(...eyes.map(eyeBlur));     // 片目に合っていれば、合っているとみなす
  const limit = Math.max(EYE_SOFT, wide * EYE_SOFT_WIDE);
  return { ...one, eyes, blur, limit, soft: wide >= EYE_SMALL && blur > limit, closed: eyes.every(eye => eye.shut) };
}
// 複数の人がいたら、ピント枠のある人、枠が分からなければ目が一番はっきりした人を選ぶ
async function findEyes(kit, id, spot) {
  const W = photo.naturalWidth, H = photo.naturalHeight, long = Math.max(W, H), looks = [1, .45, .25].map(part => eyeTiles(W, H, part)), seen = [], read = [];
  if (spot) looks.unshift(...[.45, .25].map(part => {        // まず、ピント枠のまわりを見る
    const size = Math.min(Math.round(long * part), W, H);
    return [[Math.max(0, Math.min(W - size, spot.x - size / 2)), Math.max(0, Math.min(H - size, spot.y - size / 2)), size, size]];
  }));
  const gone = async () => { await wait(0); return shownId !== id || !photoOpen || !photo.complete; };      // 1回ごとに、映像や操作へ番を譲る
  for (const tiles of looks) {
    const faces = [];
    for (const [x, y, w, h] of tiles) {
      if (await gone()) return null;
      const k = cutEyes(x, y, w, h, 512);
      for (const { boundingBox: b, categories } of kit.face.detect(eyeWork).detections)
        faces.push({ x: x + (b.originX + b.width / 2) * k, y: y + (b.originY + b.height / 2) * k, size: Math.max(b.width, b.height) * k, score: categories[0].score });
    }
    const order = one => spot ? eyeFar(one, spot) : -one.size * one.score;
    let count = 0;
    for (const one of faces.sort((a, b) => order(a) - order(b))) {
      if (count === 4) break;
      if (seen.some(other => eyeFar(one, other) < other.size * .6)) continue;
      if (await gone()) return null;
      count++;
      const face = readFace(kit, one);
      if (!face) continue;
      seen.push(one);
      if (spot && eyeFar(one, spot) < one.size) return face;
      read.push(face);
    }
    if (!spot && read.some(face => !face.soft)) break;
  }
  return read.sort((a, b) => a.blur - b.blur)[0] || { eyes: [] };
}
async function runEyes() {
  const id = shownId;
  eyeBusy = true;
  try {
    const kit = await readyEyes();
    while (kit && shownId === id && !shutter.hasAttribute('hidden')) await wait(50);        // 絞りの動きが終わってから
    const spot = state && state.spots[id], found = kit && shownId === id && photoOpen && await findEyes(kit, id, spot && spotAt(spot));
    if (found) eyeFound.set(id, found);
    if (eyeFound.size > 60) eyeFound.delete(eyeFound.keys().next().value);
  } catch { eyeFound.set(id, { eyes: [] }); }
  eyeBusy = false;
  drawEyes();
}
function drawEyes() {
  const show = eyeOn && photoOpen && !motion && !comparing() && photo.complete && photo.naturalWidth > 0, box = $('eyes');
  if (!show) { box.hidden = true; eyeDrawn = ''; return; }
  const found = eyeFound.get(shownId), spot = state && state.spots[shownId], eyes = found ? found.eyes : [];
  if (!found && !eyeBusy) runEyes();
  box.hidden = !found && !spot;
  const look = [photo.src, !!found, eyes.length, !!spot].join();
  if (look === eyeDrawn) return;
  eyeDrawn = look;
  const parts = eyes.length ? eyes.map((eye, i) => ({ ...eye, side: eye.wide * 2, name: eyes.length === 1 ? '見えている目' : i ? '右側の目' : '左側の目' }))
    : spot ? [{ ...spotAt(spot), side: Math.max(photo.naturalWidth, photo.naturalHeight) / 12, name: 'ピント枠の所' }] : [];
  box.querySelector('div').replaceChildren(...parts.map(part => {
    const button = document.createElement('button'), view = document.createElement('canvas');
    view.width = view.height = 320;
    view.getContext('2d').drawImage(photo, part.x - part.side / 2, part.y - part.side / 2, part.side, part.side, 0, 0, 320, 320);
    button.setAttribute('aria-label', part.name + 'を大きく見る');
    button.onclick = () => { touchPhoto(); if (zoom > 1) resetZoom(); else zoomSpot(part); };
    button.append(view);
    return button;
  }));
  const marks = [found && found.closed && '目を閉じているかも', found && found.soft && 'ピントが甘いかも'].filter(Boolean), note = box.querySelector('p');
  note.textContent = marks.join('・') || (eyes.length ? '' : found ? '目は見つかりません' : 'ピント枠の所');
  note.classList.toggle('warn', marks.length > 0);
  note.hidden = !note.textContent;
}
$('eyeBtn').onclick = () => {
  eyeOn = !eyeOn;
  try { localStorage.setItem('remoteEyes', eyeOn ? '1' : '0'); } catch {}
  press('eyeBtn', eyeOn);
  if (eyeOn) readyEyes();
  drawEyes();
};

function touchPhoto() {
  clearTimeout(hideTimer);
  if (!touched) { touched = true; drawPager(); }
}
function movePhoto(step) {          // 1で前（古い方）、-1で次（新しい方）
  if (!photoOpen || !state || comparing()) return;
  touchPhoto();
  const ids = idsFor(shownId), at = ids.indexOf(shownId);
  const id = ids[(at < 0 ? ids.length : at) + step];    // 覚えている枚数からあふれた写真は、一番古い写真の前とみなす
  if (id) showPhoto(id);
}
function showPhoto(id) {            // 全画面の写真を取り替える
  const mine = ++moveId, image = new Image();
  image.onload = () => {
    if (mine !== moveId) return;
    resetZoom();
    photo.src = image.src;
    shownId = id;
    drawPager();
  };
  image.onerror = () => { if (mine === moveId) say('写真を読み込めませんでした'); };
  image.src = '/photo?id=' + id;
}
$('older').onclick = () => movePhoto(1);
$('newer').onclick = () => movePhoto(-1);
addEventListener('keydown', e => {
  if (e.key === 'ArrowLeft') movePhoto(1);
  if (e.key === 'ArrowRight') movePhoto(-1);
});

// ===== 好きな写真 =====
let onlyLiked = false, knownFar = null, knownLiked = null;   // knownLiked: 前の確認のときの★
const ownLikes = new Set();         // この画面で付けた★は、自分には知らせない
const liked = () => state ? state.liked : [];
const farLiked = id => state && state.farLiked[id] || [];        // 「遠くへ送る」の画面で★を付けた人の名前
// 見て回る写真の番号。★だけのときも、今見ている写真は外さない（★を外した瞬間に消えないように）
const idsFor = id => !state ? [] : state.photos.filter(x => !onlyLiked || x === id || state.liked.includes(x));

function markLike(id, on) {
  if (on) ownLikes.add(id); else ownLikes.delete(id);
  if (state) state.liked = state.liked.filter(x => x !== id).concat(on ? id : []);
  drawPager();
}
async function toggleLike(id) {
  if (!state || !id) return;
  const on = !liked().includes(id);
  markLike(id, on);
  try {
    const res = await fetch('/api/like?id=' + id + '&on=' + (on ? 1 : 0),
      { method: 'POST', headers: { 'X-Remote': '1' }, signal: AbortSignal.timeout(4000) });
    if (!res.ok) throw 0;
  } catch { markLike(id, !on); say('★を変えられませんでした'); }
}
function noticeLikes() {            // 撮る人の画面に、ほかの画面で★が付いたことを知らせる
  const fresh = knownLiked && state.liked.some(id => !knownLiked.includes(id) && !ownLikes.has(id));
  knownLiked = state.liked;
  if (fresh && !document.body.classList.contains('watch')) say('★ 好きな写真に選ばれました');
  const far = Object.entries(state.farLiked).flatMap(([id, who]) => who.map(name => id + ' ' + name));
  const more = knownFar && far.find(x => !knownFar.includes(x));
  knownFar = far;
  if (more && !document.body.classList.contains('watch')) say('★ ' + more.slice(more.indexOf(' ') + 1) + ' が選びました');
}
$('likeBtn').onclick = () => { touchPhoto(); toggleLike(shownId); };
$('onlyBtn').onclick = () => {
  onlyLiked = !onlyLiked;
  const newest = state && state.photos.find(id => state.liked.includes(id));
  if (onlyLiked && newest && !liked().includes(shownId)) showPhoto(newest);
  drawPager();
};

// ===== ★を付けた写真の、ファイル番号の一覧 =====
let sureClear = false;
async function askStars(act) {
  try {
    const res = await fetch('/api/stars' + (act ? '?act=' + act : ''), { method: act ? 'POST' : 'GET', cache: 'no-store',
      headers: { 'X-Remote': '1' }, signal: AbortSignal.timeout(4000) });
    if (!res.ok) throw 0;
    $('starsText').value = await res.text();
    $('starsCopy').disabled = $('starsClear').disabled = !$('starsText').value;
    $('starsSave').hidden = !saveIds().length;
    $('starsNote').textContent = act ? '消しました' : '数字は、カードの中のファイル名の番号です。リモコンを止めても残ります。手元で★を付けた写真も、新しい100枚まで見返せます。';
  } catch { $('starsNote').textContent = act ? '消せませんでした' : 'iPhoneに届きませんでした'; }
}
function resetStars() {
  sureClear = false;
  $('starsCopy').textContent = '番号をコピー';
  $('starsClear').textContent = '一覧を消す';
}
$('starsBtn').onclick = () => {
  resetStars();
  $('starsText').value = $('starsNote').textContent = '';
  $('starsCopy').disabled = $('starsClear').disabled = true;
  $('starsSave').hidden = !saveIds().length;
  $('stars').showModal();
  askStars();
};
$('starsCopy').onclick = async () => {
  const box = $('starsText');
  box.focus();
  box.setSelectionRange(0, box.value.length);
  let ok = document.execCommand('copy');      // httpの住所では、新しい方式のコピーが使えない
  if (!ok) try { await navigator.clipboard.writeText(box.value); ok = true; } catch {}
  resetStars();
  $('starsCopy').textContent = ok ? 'コピーしました' : 'コピーできません。画面を撮ってください';
};
$('starsClear').onclick = async () => {
  if (!sureClear) {
    sureClear = true;
    $('starsClear').textContent = 'もう一度押すと、全員の★を外して消します';
    return;
  }
  await askStars('clear');
  resetStars();
};
$('starsEnd').onclick = () => $('stars').close();
$('stars').onclick = e => { if (e.target === $('stars')) $('stars').close(); };   // 外側を押したら閉じる

// ===== ★の写真を、iPhoneの「写真」などへ渡す =====
// 共有の画面は、押した直後にしか開けない。中身は、選んだ時に読んでおく
const SAVE_ONCE = 30;               // 一度に渡す枚数。多すぎると、iPhoneのメモリが足りなくなる
const saveFiles = new Map();        // 写真の番号 → 渡すファイル
let savePicked = new Set(), saved = [], saveTurn = 0;
try { saved = JSON.parse(localStorage.getItem('remoteSaved')) || []; } catch {}
const saveIds = () => state ? state.photos.filter(id => liked().includes(id)) : [];
const canShare = files => !!navigator.canShare && navigator.canShare({ files });
function nextSave() {               // まだ渡していない写真。なければ、新しい方から
  const ids = saveIds(), fresh = ids.filter(id => !saved.includes(id));
  return (fresh.length ? fresh : ids).slice(0, SAVE_ONCE);
}
function drawSave() {
  const ready = [...savePicked].every(id => saveFiles.has(id));
  $('saveGrid').querySelectorAll('button').forEach(box => {
    const on = savePicked.has(+box.dataset.id);
    box.classList.toggle('on', on);
    box.setAttribute('aria-pressed', on);
    box.querySelector('span').hidden = !saved.includes(+box.dataset.id);
  });
  const next = nextSave();
  $('saveAll').textContent = savePicked.size ? '選ぶのをやめる' : (next.some(id => saved.includes(id)) ? '新しい' : 'まだの') + next.length + '枚を選ぶ';
  $('saveGo').disabled = !savePicked.size || !ready;
  $('saveGo').textContent = !savePicked.size ? '写真を選んでください' : ready ? '選んだ' + savePicked.size + '枚を保存・共有' : '写真を用意しています';
}
async function readySave() {
  const turn = ++saveTurn;
  for (const id of [...savePicked]) {
    if (saveFiles.has(id)) continue;
    try {
      const res = await fetch('/photo?id=' + id, { signal: AbortSignal.timeout(15000) });
      if (!res.ok) throw 0;
      saveFiles.set(id, new File([await res.blob()], (state.names[id] || id) + '.jpg', { type: 'image/jpeg', lastModified: id }));
    } catch {
      if (turn !== saveTurn) return;
      savePicked.delete(id);
      $('saveNote').textContent = '読めない写真があったので、選ぶのを外しました。';
    }
    if (turn !== saveTurn) return;
  }
  drawSave();
}
function pickSave(ids) {
  savePicked = new Set(ids);
  for (const id of saveFiles.keys()) if (!savePicked.has(id)) saveFiles.delete(id);      // 使わない写真を抱えない
  drawSave();
  readySave();
}
function markSaved(ids) {
  saved = [...new Set([...saved, ...ids])].slice(-200);
  try { localStorage.setItem('remoteSaved', JSON.stringify(saved)); } catch {}
  drawSave();
}
async function drawThumbs() {        // 原寸のまま並べると重いので、1枚ずつ小さくする
  for (const box of [...$('saveGrid').querySelectorAll('button')]) {
    try {
      const res = await fetch('/photo?id=' + box.dataset.id, { signal: AbortSignal.timeout(15000) });
      if (!box.isConnected) return;
      const small = await createImageBitmap(await res.blob(), { resizeWidth: 240, resizeQuality: 'medium' }), canvas = box.querySelector('canvas');
      canvas.width = small.width;
      canvas.height = small.height;
      canvas.getContext('2d').drawImage(small, 0, 0);
      small.close();
    } catch {}
    if (!box.isConnected) return;       // 閉じた
  }
}
$('starsSave').onclick = () => {
  const ids = saveIds();
  $('stars').close();
  $('saveNote').textContent = '写真を押して選びます。渡し終えた写真には「済」が付きます。';
  $('saveGrid').replaceChildren(...ids.map(id => {
    const box = document.createElement('button');
    box.dataset.id = id;
    box.setAttribute('aria-label', (state.names[id] || '') + ' の写真');
    box.append(document.createElement('canvas'), Object.assign(document.createElement('span'), { textContent: '済' }));
    box.onclick = () => {
      if (savePicked.has(id)) return pickSave([...savePicked].filter(x => x !== id));
      if (savePicked.size >= SAVE_ONCE) return $('saveNote').textContent = '一度に渡せるのは' + SAVE_ONCE + '枚までです。渡し終えてから、次の写真を選んでください。';
      pickSave([...savePicked, id]);
    };
    return box;
  }));
  $('save').showModal();
  pickSave(ids.every(id => saved.includes(id)) ? [] : nextSave());
  drawThumbs();
};
$('saveAll').onclick = () => pickSave(savePicked.size ? [] : nextSave());
$('saveGo').onclick = () => {
  const ids = [...savePicked].sort((a, b) => a - b), files = ids.map(id => saveFiles.get(id));
  const here = ['127.0.0.1', 'localhost'].includes(location.hostname);
  if (canShare(files)) {
    // 終わったという返事が来ないことがあるので、待たずに次へ進めるようにしておく
    navigator.share({ files }).then(() => markSaved(ids), err => {
      if (err.name !== 'AbortError') $('saveNote').textContent = '共有の画面を開けませんでした（' + err.name + '）。' + (here ? SAVE_BY_FILES : '');
    });
  } else if (here) $('saveNote').textContent = 'この画面からは渡せません。' + SAVE_BY_FILES;       // a-Shellの中では、ダウンロードもできない
  else {                                    // パソコンなど、別の機器で開いている時
    files.forEach((file, i) => setTimeout(() => {
      const link = Object.assign(document.createElement('a'), { href: URL.createObjectURL(file), download: file.name });
      link.click();
      setTimeout(() => URL.revokeObjectURL(link.href), 60000);
    }, i * 300));
    markSaved(ids);
    $('saveNote').textContent = 'この機器の「ダウンロード」に保存します。';
  }
};
const SAVE_BY_FILES = '「ファイル」アプリでa-Shellのフォルダーの中の remote_photos を開くと、同じ写真を保存できます。';
$('saveEnd').onclick = () => $('save').close();
$('save').onclick = e => { if (e.target === $('save')) $('save').close(); };
$('save').onclose = () => { saveTurn++; saveFiles.clear(); savePicked.clear(); $('saveGrid').replaceChildren(); };

// ===== 2枚を並べて比べる =====
const panes = [...document.querySelectorAll('.pane')].map(box => {
  const [like, older, newer] = box.querySelectorAll('button');
  return { box, img: box.querySelector('img'), facts: box.querySelector('p'), place: box.querySelector('span'), like, older, newer, id: 0 };
});
const comparing = () => !$('compare').hidden;
const otherPane = pane => panes[pane === panes[0] ? 1 : 0];
function nextFor(pane, step) {      // 反対側に出ている写真は飛ばす
  const ids = idsFor(pane.id), at = ids.indexOf(pane.id);
  let to = (at < 0 ? ids.length : at) + step;
  if (ids[to] === otherPane(pane).id) to += step;
  return ids[to];
}
function setPane(pane, id) {
  if (!id) return;
  pane.id = id;
  pane.img.src = '/photo?id=' + id;
  drawCompare();
}
function drawCompare() {
  if (!comparing()) return;
  for (const pane of panes) {
    const ids = idsFor(pane.id), at = ids.indexOf(pane.id), on = liked().includes(pane.id);
    pane.place.textContent = (at < 0 ? '–' : at + 1) + ' / ' + ids.length;
    pane.older.disabled = !nextFor(pane, 1);
    pane.newer.disabled = !nextFor(pane, -1);
    pane.like.textContent = on ? '★' : '☆';
    pane.like.classList.toggle('on', on);
    pane.like.setAttribute('aria-pressed', on);
    pane.like.disabled = !state;
    const mine = factsOf(pane.id), other = factsOf(otherPane(pane).id);     // 違う値だけ、黄色にする
    const parts = mine.flatMap((text, i) => !text ? [] : [Object.assign(document.createElement(text === other[i] ? 'span' : 'b'), { textContent: text })]);
    const now = parts.map(x => x.outerHTML).join('　');
    pane.facts.hidden = !now;
    if (pane.facts.innerHTML !== now) pane.facts.innerHTML = now;
  }
}
function endCompare() {
  $('compare').hidden = true;
  document.body.classList.remove('comparing');
  touches.clear();
  touchStart = touchPinch = touchTap = null;
}
$('compareBtn').onclick = () => {
  touchPhoto();
  clearTimeout(tapTimer);
  if (idsFor(shownId).length < 2) onlyLiked = false;
  const ids = idsFor(shownId), at = Math.max(0, ids.indexOf(shownId));
  const older = Math.min(at + 1, ids.length - 1);     // 今の写真と、その1つ前。左（上）が古い方
  $('compare').hidden = false;
  document.body.classList.add('comparing');
  both = { z: 1, x: 0, y: 0 };
  moveBoth();
  panes[0].id = ids[older];
  panes[1].id = ids[older - 1];
  panes.forEach(pane => setPane(pane, pane.id));
};
$('compareEnd').onclick = endCompare;
addEventListener('keydown', e => { if (e.key === 'Escape') endCompare(); });

// 拡大と移動は2枚同時（同じ場所の違いを見るため）
let both = { z: 1, x: 0, y: 0 }, touchStart = null, touchPinch = null, touchTap = null;
const touches = new Map();
function moveBoth() {
  const mx = panes[0].box.clientWidth * (both.z - 1) / 2, my = panes[0].box.clientHeight * (both.z - 1) / 2;
  both.x = Math.max(-mx, Math.min(mx, both.x));
  both.y = Math.max(-my, Math.min(my, both.y));
  for (const { img } of panes)
    img.style.transform = both.z === 1 ? '' : `translate(${both.x}px,${both.y}px) scale(${both.z})`;
}
function zoomBoth(pane, x, y, to) {
  const box = boxOf(pane.box);
  const px = x - box.x - box.width / 2, py = y - box.y - box.height / 2;
  both.x = px - (px - both.x) * to / both.z;
  both.y = py - (py - both.y) * to / both.z;
  both.z = to;
  moveBoth();
}
const touchPair = () => {
  const [a, b] = [...touches.values()];
  return { d: Math.hypot(a.x - b.x, a.y - b.y) || 1, x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 };
};
for (const pane of panes) {
  pane.like.onclick = () => toggleLike(pane.id);
  pane.older.onclick = () => setPane(pane, nextFor(pane, 1));
  pane.newer.onclick = () => setPane(pane, nextFor(pane, -1));
  pane.img.onerror = () => { if (comparing()) say('写真を読み込めませんでした'); };
  pane.img.addEventListener('dragstart', e => e.preventDefault());
  pane.img.addEventListener('pointerdown', e => {
    if (e.button > 0) return;
    pane.img.setPointerCapture(e.pointerId);
    touches.set(e.pointerId, { x: atX(e), y: atY(e) });
    touchStart = touches.size === 1 ? { x: atX(e), y: atY(e), t: e.timeStamp } : null;
    touchPinch = touches.size === 2 ? touchPair() : null;
    if (touches.size > 1) touchTap = null;
  });
  pane.img.addEventListener('pointermove', e => {
    const f = touches.get(e.pointerId);
    if (!f) return;
    const dx = atX(e) - f.x, dy = atY(e) - f.y;
    f.x = atX(e); f.y = atY(e);
    if (touchPinch) {
      const now = touchPair();
      both.x += now.x - touchPinch.x; both.y += now.y - touchPinch.y;
      zoomBoth(pane, now.x, now.y, Math.max(1, Math.min(12, both.z * now.d / touchPinch.d)));
      touchPinch = now;
    } else if (touches.size === 1 && both.z > 1) { both.x += dx; both.y += dy; moveBoth(); }
  });
  pane.img.addEventListener('pointerup', e => {
    if (!touches.delete(e.pointerId)) return;
    touchPinch = touches.size === 2 ? touchPair() : null;
    if (touches.size || !touchStart) return;
    const dx = atX(e) - touchStart.x, dy = atY(e) - touchStart.y;
    if (Math.hypot(dx, dy) >= 12) {
      touchTap = null;
      if (both.z === 1 && Math.abs(dx) > 50 && Math.abs(dx) > Math.abs(dy) * 1.5)
        setPane(pane, nextFor(pane, dx > 0 ? 1 : -1));
    } else if (touchTap && touchTap.pane === pane && e.timeStamp - touchTap.t < 350
        && Math.hypot(atX(e) - touchTap.x, atY(e) - touchTap.y) < 40) {
      touchTap = null;
      zoomBoth(pane, atX(e), atY(e), both.z > 1 ? 1 : 3);
    } else touchTap = { pane, x: atX(e), y: atY(e), t: e.timeStamp };
  });
  for (const name of ['pointercancel', 'lostpointercapture'])
    pane.img.addEventListener(name, e => { if (touches.delete(e.pointerId)) touchPinch = touchStart = null; });
}
addEventListener('resize', moveBoth);

// ===== 拡大（2回たたく・2本指。動きは photo_receiver.py の表示画面と同じ） =====
let zoom = 1, tx = 0, ty = 0;
const fitScale = () => Math.min(viewW() / photo.naturalWidth, viewH() / photo.naturalHeight) || 1;
function applyZoom() {
  const s = fitScale() * zoom;
  const mx = Math.max(0, (photo.naturalWidth * s - viewW()) / 2);
  const my = Math.max(0, (photo.naturalHeight * s - viewH()) / 2);
  tx = Math.max(-mx, Math.min(mx, tx));
  ty = Math.max(-my, Math.min(my, ty));
  photo.style.transform = $('blow').style.transform = zoom === 1 ? '' : `translate(${tx}px,${ty}px) scale(${zoom})`;
}
function resetZoom() { zoom = 1; tx = ty = 0; applyZoom(); }
// 写真の1画素が画面の1画素になる倍率（小さい写真でも3倍にはする）
const fullZoom = () => Math.max(3, Math.min(10, 1 / (fitScale() * (devicePixelRatio || 1))));
function zoomAt(x, y, to) {         // 指した場所が動かないように拡大する
  const px = x - viewW() / 2, py = y - viewH() / 2;
  tx = px - (px - tx) * to / zoom;
  ty = py - (py - ty) * to / zoom;
  zoom = to;
  applyZoom();
}
// 撮ったときにピント枠があった場所を拡大する。もう一度押すと戻す
function spotAt([x, y, W, H, turn]) {     // ピント枠の場所を、写真の中の場所（画素）に直す
  const w = photo.naturalWidth, h = photo.naturalHeight;
  // 写真は、センサーの真ん中を縦横比どおりに切り取ったもの。1画素あたりの大きさをそろえ、中心からの向きを写真に合わせて回す
  const k = 1 / Math.min(W / (turn > 4 ? h : w), H / (turn > 4 ? w : h)), dx = (x - W / 2) * k, dy = (y - H / 2) * k;
  const [px, py] = turn === 6 ? [-dy, dx] : turn === 8 ? [dy, -dx] : turn === 3 ? [-dx, -dy] : [dx, dy];
  return { x: w / 2 + px, y: h / 2 + py };
}
function zoomSpot({ x, y }) {       // 写真の中の場所を、画面の真ん中に拡大する
  zoom = fullZoom();
  tx = -(x - photo.naturalWidth / 2) * fitScale() * zoom;
  ty = -(y - photo.naturalHeight / 2) * fitScale() * zoom;
  applyZoom();
}
$('spotBtn').onclick = () => {
  const spot = state && state.spots[shownId];
  if (!photoOpen || !spot) return;
  touchPhoto();
  if (zoom > 1) resetZoom(); else zoomSpot(spotAt(spot));
};
const fingers = new Map();
let start = null, pinch = null, lastTap = null, tapTimer = 0;
const pinchState = () => {
  const [a, b] = [...fingers.values()];
  return { d: Math.hypot(a.x - b.x, a.y - b.y) || 1, x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 };
};
photo.addEventListener('pointerdown', e => {
  if (!photoOpen || e.button > 0) return;
  touchPhoto();
  clearTimeout(tapTimer);
  photo.setPointerCapture(e.pointerId);
  fingers.set(e.pointerId, { x: atX(e), y: atY(e) });
  if (fingers.size === 1) start = { x: atX(e), y: atY(e), t: e.timeStamp };
  else { start = lastTap = null; if (fingers.size === 2) pinch = pinchState(); }
});
photo.addEventListener('pointermove', e => {
  const f = fingers.get(e.pointerId);
  if (!f) return;
  const dx = atX(e) - f.x, dy = atY(e) - f.y;
  f.x = atX(e); f.y = atY(e);
  if (fingers.size === 2 && pinch) {
    const now = pinchState();
    tx += now.x - pinch.x; ty += now.y - pinch.y;
    zoomAt(now.x, now.y, Math.max(1, Math.min(12, zoom * now.d / pinch.d)));
    pinch = now;
  } else if (fingers.size === 1 && zoom > 1) { tx += dx; ty += dy; applyZoom(); }
});
photo.addEventListener('pointerup', e => {
  if (!fingers.delete(e.pointerId)) return;
  pinch = fingers.size === 2 ? pinchState() : null;
  if (fingers.size) return;
  if (zoom < 1.05) resetZoom();
  if (!start || !photoOpen) return;
  const dx = atX(e) - start.x, dy = atY(e) - start.y;
  if (Math.hypot(dx, dy) < 12) {
    if (e.timeStamp - start.t > 400) { lastTap = null; return; }
    if (lastTap && e.timeStamp - lastTap.t < 350
        && Math.hypot(atX(e) - lastTap.x, atY(e) - lastTap.y) < 40) {
      lastTap = null;
      if (zoom > 1) resetZoom(); else zoomAt(atX(e), atY(e), fullZoom());
    } else {
      lastTap = { x: atX(e), y: atY(e), t: e.timeStamp };
      // 1回だけなら写真をしまう。2回目が来ないと分かるまで待つ
      if (zoom === 1) { const turn = turnId; tapTimer = setTimeout(() => { if (turn === turnId) hidePhoto(); }, 360); }
    }
  } else {
    lastTap = null;
    // 右へなぞると前の写真、左へなぞると次の写真
    if (zoom === 1 && Math.abs(dx) > 50 && Math.abs(dx) > Math.abs(dy) * 1.5) movePhoto(dx > 0 ? 1 : -1);
  }
});
for (const name of ['pointercancel', 'lostpointercapture'])    // 触っている間に写真がしまわれたとき
  photo.addEventListener(name, e => { if (fingers.delete(e.pointerId)) pinch = start = null; });
photo.addEventListener('dragstart', e => e.preventDefault());
addEventListener('resize', applyZoom);
// 画面全体の拡大は止める（‹ › を続けて押すと、ボタンごと大きくなるため）
addEventListener('gesturestart', e => e.preventDefault());
addEventListener('dblclick', e => e.preventDefault());

// ===== 撮られる人のための表示（反転） =====
function press(id, on) { $(id).classList.toggle('on', on); $(id).setAttribute('aria-pressed', on); }
$('mirrorBtn').onclick = () => press('mirrorBtn', document.body.classList.toggle('mirror'));

// ===== カメラを縦に構えたときの回転 =====
// カメラから届く映像は、縦に構えても横長のまま。向きは1コマごとに届くので、それに合わせて回す
// 横のまま: 回さない。縦のまま: 端末を横に持って見る用に、画面全体を回したままにし、その中で映像を回す
// 固定: カメラを傾けても回さず、いつも画面いっぱいに出す
const HOLDS = { auto: '自動回転', wide: '横のまま', tall: '縦のまま', fill: '固定' };
const tallMedia = $('tallCss').media, flatMedia = $('flatCss').media;
let turnSize = 1;       // 回した映像を画面に収めるための縮み
let cameraTurn = 0, cameraAngle = null, turned = 0, hold = 'auto';     // turned: 今、映像を時計回りに回している角度
let fillTo = -90;       // 固定で、縦画面に出す映像を回す角度。シャッターボタンが上の縦構えなら-90、下なら90
try { if (HOLDS[localStorage.getItem('remoteHold')]) hold = localStorage.getItem('remoteHold'); flip = localStorage.getItem('remoteFlip') === '1'; } catch {}
document.body.classList.toggle('flip', flip);
const LEVEL_LEAN = 3;     // 横からこの角度までは、枠を回さない（手持ちの揺れで、映像ごと揺れないように）
const LEAN_PLAY = 1;      // 傾けて構えている間も、これより小さい揺れでは枠を回さない（度）
const TURN_EASE = 80;     // 枠が目標の角度へ近づく速さ（ミリ秒。小さいほど速い）
let calmAngle = null, turnedAt = 0;     // calmAngle: 細かい揺れを除いた、カメラの傾き
const TURN_STEP = 20;     // 1コマで回す角度の上限。カメラの傾きが届かなくなった時などに、映像が飛ばないように
function drawTurn(atOnce) {
  const whole = hold === 'tall' && innerHeight > innerWidth;
  if (whole !== spin) changeSpin(whole);
  const goal = goalTurn();
  const now = performance.now(), near = Math.abs(goal - turned) < .05 ? 1 : 1 - Math.exp((turnedAt - now) / TURN_EASE);
  turnedAt = now;
  turned = atOnce || live.hidden || hold === 'fill' ? goal : turned + Math.max(-TURN_STEP, Math.min(TURN_STEP, (goal - turned) * near));
  // 回した四角が画面に収まる大きさにする
  const fit = Math.min(viewW() / live.width, viewH() / live.height), w = live.width * fit, h = live.height * fit;
  const c = Math.abs(Math.cos(turned * Math.PI / 180)), n = Math.abs(Math.sin(turned * Math.PI / 180));
  const size = turnSize = Math.min(viewW() / (w * c + h * n), viewH() / (w * n + h * c));
  document.body.style.setProperty('--turn', turned ? `rotate(${turned.toFixed(2)}deg) scale(${size.toFixed(4)})` : 'scale(1)');
}
// 映像の中の景色は、カメラを傾けた向きと逆に傾いて写る。枠をカメラの2倍回すと、差し引きで景色もカメラと同じ向きに同じだけ傾く
// 横に近い間は回さず、15度で2倍に追いつく。35度から先はゆるめて、55度で縦いっぱいにする
const lead = lean => lean <= 35 ? Math.max(0, Math.min(2 * lean, 2.5 * (lean - LEVEL_LEAN))) : lean < 55 ? 2 * lean - (lean - 35) ** 2 / 20 : 90;
let pose = 0;           // カメラの構え方。横なら0、縦なら90か-90（映像を縦に見せるために、時計回りに回す角度）
let leanTo = 0;         // 傾けた側。左なら-1、右なら1（映像を回す向き）
function goalTurn() {
  const lean = Math.abs(cameraAngle);
  let goal;
  if (cameraAngle === null) {
    calmAngle = null;
    goal = pose = cameraTurn > 180 ? cameraTurn - 360 : cameraTurn;     // 真上や真下に向けている間は、カメラの判断に合わせる
  } else {
    if (!leanTo || lean < 150) leanTo = cameraAngle > 0 ? -1 : 1;       // 逆さに近いときは、縦の上下を替えない
    if (lean > 50) pose = leanTo * 90;
    else if (lean < 40) pose = 0;
    const off = calmAngle === null ? 0 : (cameraAngle - calmAngle + 540) % 360 - 180;
    calmAngle = calmAngle === null ? cameraAngle : calmAngle + Math.sign(off) * Math.max(0, Math.abs(off) - LEAN_PLAY);
    goal = leanTo * lead(Math.abs((calmAngle + 540) % 360 - 180));
  }
  // 固定の上下は、反対側へ30度を超えて傾けたら替える。横に構えている間は、前の上下のまま
  if (cameraAngle === null ? pose : lean > 30) fillTo = cameraAngle === null ? pose : leanTo * 90;
  if (hold === 'fill') return innerHeight > innerWidth ? fillTo : 0;
  return hold === 'wide' ? 0 : goal;
}
// ===== 水平器 =====
// 線は景色の水平に合わせて傾き、両端の短い印は映像の枠に合わせる。一直線になれば水平
// 前後の傾きは、映像の右端の目盛りに出す（5度ごと、上下20度まで）。左右に大きく傾けている間は出さない。レンズを上に向けると玉が上がる
let levelOn = false, levelOff = 0, levelOk = false;     // levelOff: 水平からのずれ（度）。手の揺れで数字がちらつかないよう、ならした値
let cameraTilt = null, pitchOff = 0, pitchOk = false;
const PITCH_HALF = 84, PITCH_MOST = 20;                 // 目盛りの半分の長さ（画素）と、そこまでの角度
const steady = (old, now) => Math.abs(now - old) > 5 ? now : old + (now - old) * .3;
const isLevel = (off, was) => Math.abs(off) < (was ? 1.2 : 1);      // 境目で色がちらつかないように、戻るほうを少し広くする
const inkOf = ok => ok ? '#3ddc5a' : '#fff';
try { levelOn = localStorage.getItem('remoteLevel') === '1'; } catch {}
function drawLevel() {
  const level = $('level');
  level.toggleAttribute('hidden', !levelOn || cameraAngle === null || live.hidden || location.pathname === '/watch');
  if (level.hasAttribute('hidden')) return;
  const side = -pose / 90, off = (cameraAngle - side * 90 + 540) % 360 - 180;     // side: 横に構えていれば0、縦なら1か-1
  levelOff = steady(levelOff, off);
  levelOk = isLevel(levelOff, levelOk);
  const mirror = document.body.classList.contains('mirror') ? -1 : 1;
  const base = mirror * (turned + side * 90);
  const upright = Math.abs(Math.sin((base + mirror * levelOff) * Math.PI / 180)) > .7;    // 横のままで縦に構えると、線も縦になる
  const fit = Math.min(viewW() / live.width, viewH() / live.height) * turnSize;
  // 目盛りは映像の右端に置く。シャッターのボタンが右にある並べ方では、その手前まで
  // 映像を回していると、右端は画面の上や下に来る。その時は、上や下のボタンの手前まで
  const button = boxOf($('shoot'));
  let end = button.x > viewW() / 2 ? button.x - viewW() / 2 - 8 : Infinity;
  const rise = -Math.sin(base * Math.PI / 180);
  if (Math.abs(rise) > .7) {
    const boxes = (rise > 0 ? ['testBtn', 'restBtn', 'photosBtn', 'farTop', 'starsBtn', 'battery', 'guideBtn'] : ['settings', 'shoot', 'tools']).map(id => boxOf($(id)))
      .filter(b => b.height && b.x + b.width > viewW() / 2 - PITCH_HALF + 20 && b.x < viewW() / 2 + PITCH_HALF + 24);       // 横にずれているボタンは避けなくてよい
    end = Math.min(...boxes.map(b => rise > 0 ? viewH() / 2 - b.y - b.height : b.y - viewH() / 2)) - 8;
  }
  const scale = Math.round(Math.min((pose ? live.height : live.width) * fit / 2, end) - 17);
  const long = Math.round(Math.min((pose ? live.height : live.width) * fit * .38, scale - 40)), gap = Math.min(46, Math.round(long * .4));
  const [markShade, mark, tilt, text, pitch] = $('levelAt').children;
  $('levelAt').setAttribute('transform', `translate(${viewW() / 2} ${viewH() / 2})`);
  for (const x of [markShade, mark]) {
    x.setAttribute('d', `M${-long - 26} 0h18M${long + 8} 0h18`);
    x.setAttribute('transform', `rotate(${base.toFixed(2)})`);
  }
  for (const x of tilt.children) x.setAttribute('d', `M${-long} 0H${-gap}M${gap} 0H${long}`);
  tilt.setAttribute('transform', `rotate(${(base + mirror * levelOff).toFixed(2)})`);
  text.setAttribute(upright ? 'y' : 'x', 0);
  text.setAttribute(upright ? 'x' : 'y', 62);
  text.textContent = Math.abs(levelOff).toFixed(1) + '°';
  level.style.setProperty('--ink', inkOf(levelOk));
  // 縦に構えると、カメラは前後の傾きを別の値で送る。シャッターボタンが下のときは180が水平で、上向きにすると減る
  const third = parseFloat(cameraThird), upDown = cameraTilt !== null ? cameraTilt : Number.isNaN(third) ? null : Math.abs(third) <= 90 ? third : (180 - third + 540) % 360 - 180;
  pitch.toggleAttribute('hidden', upDown === null || Math.abs(levelOff) > 15);
  if (pitch.hasAttribute('hidden')) return;
  pitchOff = steady(pitchOff, upDown);
  pitchOk = isLevel(pitchOff, pitchOk);
  let marks = '';
  for (let d = -PITCH_MOST; d <= PITCH_MOST; d += 5) marks += `M${d ? d % 10 ? 4 : 0 : -8} ${d * PITCH_HALF / PITCH_MOST}H10`;
  const [marksShade, marksLine, ball, number] = pitch.children;
  for (const x of [marksShade, marksLine]) x.setAttribute('d', marks);
  pitch.setAttribute('transform', `rotate(${base.toFixed(2)}) translate(${scale} 0)`);
  ball.setAttribute('cy', (-Math.max(-1, Math.min(1, pitchOff / PITCH_MOST)) * PITCH_HALF).toFixed(1));
  number.setAttribute('y', rise < -.7 ? -PITCH_HALF - 14 : PITCH_HALF + 20);     // 映像の右端が下に来る時は、左のボタンに重ならない側
  const degrees = Math.abs(pitchOff).toFixed(1);
  number.textContent = (degrees === '0.0' ? '' : pitchOff > 0 ? '上 ' : '下 ') + degrees + '°';
  pitch.style.setProperty('--ink', inkOf(pitchOk));
}
$('levelBtn').onclick = () => {
  levelOn = !levelOn;
  try { localStorage.setItem('remoteLevel', levelOn ? '1' : '0'); } catch {}
  press('levelBtn', levelOn);
  drawLevel();
};
press('levelBtn', levelOn);
// ===== 構図の線と枠 =====
// 映像のcanvasに描き足すので、反転や回転にはそのまま付いていく。枠は、カメラを縦に構えたら、景色の縦に合わせて置き直す
const GUIDES = { '9:16': 9 / 16, '4:5': 4 / 5, '1:1': 1 };      // 横÷縦
let guideThirds = false, guideRatio = '';
try {
  guideThirds = localStorage.getItem('remoteThirds') === '1';
  if (GUIDES[localStorage.getItem('remoteRatio')]) guideRatio = localStorage.getItem('remoteRatio');
} catch {}
function drawGuide() {
  if ((!guideThirds && !guideRatio) || (view && view.w < view.W)) return;       // 拡大中は、枠の場所が映像と合わない
  const x = live.getContext('2d'), W = live.width, H = live.height;
  let w = W, h = H;
  if (guideRatio) {
    const ratio = pose ? 1 / GUIDES[guideRatio] : GUIDES[guideRatio];
    w = Math.min(W, H * ratio);
    h = w / ratio;
    x.beginPath();
    x.rect(0, 0, W, H);
    x.rect((W - w) / 2, (H - h) / 2, w, h);
    x.fillStyle = 'rgba(0,0,0,.6)';
    x.fill('evenodd');
  }
  const left = (W - w) / 2, top = (H - h) / 2;
  x.beginPath();
  if (guideRatio) x.rect(left, top, w, h);
  if (guideThirds) for (const k of [1 / 3, 2 / 3]) {
    x.moveTo(left + w * k, top); x.lineTo(left + w * k, top + h);
    x.moveTo(left, top + h * k); x.lineTo(left + w, top + h * k);
  }
  for (const [color, line] of [['rgba(0,0,0,.4)', 3], ['rgba(255,255,255,.85)', 1.2]]) {
    x.strokeStyle = color;
    x.lineWidth = line * W / 640;
    x.stroke();
  }
}
const drawGuideBtn = () => press('guideBtn', guideThirds || !!guideRatio);
drawGuideBtn();
$('guideBtn').onclick = () => { drawChoices(); $('guide').showModal(); };
$('guide').onclick = e => { if (e.target === $('guide') && e.offsetY < 0) $('guide').close(); };      // 映像の方を押したら閉じる
// ===== ピント枠と、カメラ側の拡大 =====
let view = null, frameSize = [0, 0];        // view: 見えている範囲と枠（センサーの画素で数える）
function readView(text) {
  const v = (text || '').split(',').map(Number);
  if (v.length !== 12 || !v[0] || !v[2]) { view = null; return; }
  if (v[6]) frameSize = [v[6], v[7]];       // 拡大中は枠の値が0になる。見えている範囲の中心が枠の位置
  view = { W: v[0], H: v[1], w: v[2], h: v[3], x: v[4], y: v[5], fx: v[6] ? v[8] : v[4], fy: v[6] ? v[9] : v[5],
    frame: v[6] > 0 || v[2] < v[0], ok: v[10] === 1 };
  const big = view.w < view.W;
  document.body.classList.toggle('zoomed', big);
  document.body.classList.toggle('locked', v[11] === 1);
  $('zoomBtn').classList.toggle('on', big);
  $('zoomText').textContent = big ? Math.round(view.W / view.w) + '倍' : '拡大';
}
function drawFrame() {
  if (!view || !view.frame || !frameSize[0] || location.pathname === '/watch') return;
  const x = live.getContext('2d'), k = live.width / view.w;
  let w = frameSize[0] * k, h = frameSize[1] * k;
  if (w > live.width || h > live.height) {      // 枠が画面より大きい倍率では、合ったときだけ、ふちに出す
    if (!view.ok) return;
    w = live.width * .97;
    h = live.height * .96;
  }
  const box = [(view.fx - view.x) * k + (live.width - w) / 2, (view.fy - view.y) * k + (live.height - h) / 2, w, h];
  for (const [color, line] of [['rgba(0,0,0,.5)', 4], [view.ok ? '#3ddc5a' : '#fff', 2]]) {
    x.strokeStyle = color;
    x.lineWidth = line * live.width / 640;
    x.strokeRect(...box);
  }
}
// 画面で動いた分を、反転・回転・拡大をほどいて、センサーの画素に直す
function toSensor(dx, dy) {
  if (document.body.classList.contains('mirror')) dx = -dx;
  const a = -turned * Math.PI / 180, k = view.w / (live.width * Math.min(viewW() / live.width, viewH() / live.height) * turnSize);
  return [(dx * Math.cos(a) - dy * Math.sin(a)) * k, (dx * Math.sin(a) + dy * Math.cos(a)) * k];
}
// 触っている間は映像を止めないように、触ったことを知らせる
let wokeAt = -Infinity;
function wake() {
  const resting = state && state.resting && !photosOnly();
  if (!resting && performance.now() - wokeAt < 10000) return;
  wokeAt = performance.now();
  if (resting) $('rest').textContent = '映像を再開しています';
  fetch('/api/wake', { method: 'POST', headers: { 'X-Remote': '1' }, signal: AbortSignal.timeout(4000) }).catch(() => {});
}
document.addEventListener('pointerdown', wake, true);
document.addEventListener('visibilitychange', () => { if (!document.hidden) wake(); });
wake();
async function ask(path, busy) {
  try {
    const res = await fetch(path, { method: 'POST', headers: { 'X-Remote': '1' }, signal: AbortSignal.timeout(4000) });
    if (!res.ok) say(busy);
  } catch { say('iPhoneに届きませんでした'); }
}
const inside = (value, size, all) => Math.round(Math.max(size / 2, Math.min(all - size / 2, value)));
const sendAim = (mx, my, more) => ask(`/api/focus?x=${inside(view.x + mx, frameSize[0], view.W)}&y=${inside(view.y + my, frameSize[1], view.H)}${more}`,
  '撮影の間は、ピントを動かせません');
function aimAt(at, more) {          // 押した場所へ
  if (!view || photoOpen) return;
  const [mx, my] = toSensor(at.x - viewW() / 2, at.y - viewH() / 2);
  if (Math.abs(mx) <= view.w / 2 && Math.abs(my) <= view.h / 2) sendAim(mx, my, '&af=1' + more);      // 映像の外は押しても動かさない
}
let aimStart = null, holdTimer = 0;
const dropAim = () => { aimStart = null; clearTimeout(holdTimer); };
live.addEventListener('pointerdown', e => {
  dropAim();
  if (!e.isPrimary || e.button > 0 || location.pathname === '/watch') return;       // 2本指では動かさない
  const at = aimStart = { x: atX(e), y: atY(e) };
  live.setPointerCapture(e.pointerId);
  holdTimer = setTimeout(() => { dropAim(); aimAt(at, '&zoom=1024'); }, 500);     // 長く押したら、合わせてから6倍に
});
live.addEventListener('pointermove', e => {
  if (aimStart && Math.hypot(atX(e) - aimStart.x, atY(e) - aimStart.y) >= 12) clearTimeout(holdTimer);
});
live.addEventListener('pointercancel', dropAim);
live.addEventListener('pointerup', e => {
  const from = aimStart;
  dropAim();
  if (!from || !view || photoOpen) return;
  const dx = atX(e) - from.x, dy = atY(e) - from.y;
  if (Math.hypot(dx, dy) < 12) aimAt(from, '');
  else if (view.w < view.W) sendAim(...toSensor(-dx, -dy), '');
});
live.addEventListener('contextmenu', e => e.preventDefault());
for (const button of document.querySelectorAll('#focusBar [data-by]'))
  button.onclick = () => ask('/api/nudge?by=' + button.dataset.by, '撮影の間は、ピントを動かせません');
$('restBtn').onclick = () => state && ask('/api/rest?after=' + ({ 60: 30, 30: 0 }[state.restAfter] ?? 60), '変えられませんでした');
// 「写真だけ」の入・切。どの画面で変えても、全部の画面が追いかける
let onlyWas = false;
async function followOnly() {
  if (photosOnly() !== onlyWas) {
    onlyWas = photosOnly();
    if (!onlyWas) { if (photoOpen && !touched) hidePhoto(); }
    else if (thumbId && !photoOpen && !ordered()) {
      await openPhoto(false);
      if (photoOpen && !touched) held = true;
    }
  } else if (held && !touched && ordered()) hidePhoto();       // タイマーの間は、立ち位置を直せるように映像を見せる
}
function setOnly(on) {
  if (!on) hidePhoto();
  ask('/api/only?on=' + (on ? 1 : 0), '変えられませんでした');
}
$('photosBtn').onclick = () => state && setOnly(!photosOnly());
$('rest').onclick = () => { if (photosOnly() && location.pathname !== '/watch') setOnly(false); };
$('unlockBtn').onclick = () => ask('/api/unlock', '解除できませんでした');
$('zoomBtn').onclick = () => {
  if (!view) return;
  const next = view.w >= view.W ? 2048 : view.w > 1024 ? 1024 : view.w > 256 ? 256 : 0;
  ask('/api/zoom?to=' + next, '撮影の間は、拡大できません');
};
// ===== 向きの調査用の表示（電池残量を押すと出る） =====
let cameraHeld = '', cameraThird = '';
$('battery').onclick = () => { $('probe').hidden = !$('probe').hidden; askMotion(true); drawProbe(); };
// 端末の傾き。「縦のまま」の上下を、持ち方に合わせて自動で替える。読めない端末では「上下」のボタンを使う
// iPhoneでは、押した時にだけ許可を聞ける。許可が済んでいれば、開いた時にそのまま読める
let motionState = 'まだ', motionCount = 0, motionText = '', motionDrawn = 0;
async function askMotion(touched) {
  if (motionState !== 'まだ') return;
  if (!window.DeviceMotionEvent || !DeviceMotionEvent.requestPermission || !isSecureContext) { motionState = 'この画面では使えない'; return; }
  motionState = '確認中';
  try { motionState = await DeviceMotionEvent.requestPermission(); }
  catch (e) { motionState = touched ? '断られた ' + e.name + ' ' + e.message : 'まだ'; }
  if (motionState === 'granted') addEventListener('devicemotion', readMotion);
  drawProbe();
}
function readMotion(e) {
  const g = e.accelerationIncludingGravity;
  if (!g || g.x === null) return;
  motionCount++;
  motionText = `  左右 ${g.x.toFixed(1)}  上下 ${g.y.toFixed(1)}  奥 ${g.z.toFixed(1)}`;
  document.body.classList.add('knows');
  // 上側を左に倒すと左右が-9.8、右に倒すと+9.8になる。縦に持つ間と平らに置く間は、前の向きのまま
  if (spin && Math.abs(g.x) > 5 && Math.abs(g.x) > Math.abs(g.y) && g.x > 0 !== flip) setFlip(g.x > 0);
  if (performance.now() - motionDrawn < 200) return;
  motionDrawn = performance.now();
  drawProbe();
}
document.addEventListener('click', () => { if (hold === 'tall') askMotion(true); });
function drawProbe() {
  if ($('probe').hidden) return;
  const server = state ? state.version : '?', page = '__VERSION__';
  $('probe').textContent = `版 ${page}${server === page ? '' : ' ≠ 本体 ' + server}  ${HOLDS[hold]}${spin ? '（全体を回転' + (flip ? '・上下' : '') + '）' : ''}`
    + `  画面 ${innerWidth}x${innerHeight}  動きを減らす ${calm.matches ? 'オン' : 'オフ'}\nカメラの値 ${cameraHeld}  傾き ${cameraAngle === null ? 'なし' : cameraAngle + '度'}  前後 ${cameraTilt === null ? 'なし' : cameraTilt + '度'}  3つ目 ${cameraThird || 'なし'}`
    + `  枠 ${Math.round(turned)}度（目標 ${Math.round(goalTurn())}度）${saving() ? '  映像を節約中' : ''}`
    + `\nこの端末の傾き  許可 ${motionState}  安全な接続 ${isSecureContext ? 'はい' : 'いいえ'}  届いた数 ${motionCount}${motionText}  画面の角度 ${screen.orientation ? screen.orientation.angle : window.orientation}`
    + probeFocus();
}
function probeFocus() {         // 開いている写真の、ピントの場所と目のぼけ
  const spot = photoOpen && state && state.spots[shownId], found = photoOpen && eyeFound.get(shownId);
  if (!photoOpen) return '';
  return `\nこの写真のピント  ${!spot ? '場所の記録なし' : (spot[5] ? '写真の記録（種類 ' + spot[5] + '）' : '映像の枠') + ' ' + spot.slice(0, 4).join(',')}`
    + `  目のぼけ ${found && found.eyes.length ? found.blur.toFixed(1) + '（境目 ' + found.limit.toFixed(1) + '）' : 'なし'}`;
}
function changeSpin(whole) {
  spin = whole;
  document.body.classList.toggle('spin', spin);
  $('tallCss').media = spin ? 'not all' : tallMedia;          // 並べ方も、横向きの画面のものを使う
  $('flatCss').media = spin ? '(max-width:500px)' : flatMedia;
  resetZoom();
  both = { z: 1, x: 0, y: 0 };
  moveBoth();
}
function drawHold() { $('turnText').textContent = HOLDS[hold]; $('turnBtn').classList.toggle('on', hold !== 'auto'); }
$('turnBtn').onclick = () => {
  const names = Object.keys(HOLDS);
  hold = names[(names.indexOf(hold) + 1) % names.length];
  try { localStorage.setItem('remoteHold', hold); } catch {}
  drawHold();
  drawTurn(true);
  drawLevel();
};
function setFlip(on) {
  flip = on;
  try { localStorage.setItem('remoteFlip', flip ? '1' : '0'); } catch {}
  document.body.classList.toggle('flip', flip);
}
$('flipBtn').onclick = () => setFlip(!flip);
addEventListener('resize', () => { drawTurn(true); drawLevel(); });
drawHold();
drawTurn();
if (hold === 'tall') askMotion(false);

// ===== 前の写真を映像に重ねる =====
// 重ねた写真は、次を撮っても替えない（同じ1枚に合わせ続けるため）
$('ghostBtn').onclick = () => {
  const ghost = $('ghost'), pick = photoOpen;     // 写真を見ているときは、その写真を選ぶ
  if (pick || ghost.hidden) {
    ghost.src = pick ? photo.src : $('thumb').src;
    ghost.hidden = false;
  } else ghost.hidden = true;
  press('ghostBtn', !ghost.hidden);
  if (pick) hidePhoto();
};

function loadPhoto(id, first) {
  const image = new Image();
  image.onload = () => {
    if (id !== photoId) return;
    $('thumb').src = image.src;
    thumbId = id;
    if (first && !photosOnly()) { photo.src = image.src; shownId = id; $('last').hidden = false; drawPager(); }   // 開いた直後は、前の写真を勝手に広げない
    else if (photoOpen && !touched && !held) swapPhoto(id, image.src);
    else revealPhoto(id, image.src);
  };
  image.onerror = () => { if (id === photoId) photoId = -1; };   // 次の確認でもう一度読む
  image.src = '/photo?id=' + id;
}

// 「遠くへ送る」の軽い画面のために、写真を縮めてiPhoneへ返す。Pythonだけでは縮められないので、この画面がする
const SHRINK_SIZE = 1080, SHRINK_QUALITY = .65;
let shrinking = false;
async function shrink(id) {
  if (shrinking) return;
  shrinking = true;
  let small = null;
  try {
    const url = URL.createObjectURL(await (await fetch('/photo?id=' + id, { signal: AbortSignal.timeout(10000) })).blob());
    try {
      const image = new Image(), box = document.createElement('canvas');
      image.src = url;
      await image.decode();         // 縦の写真は、向きを直した幅と高さになる
      const k = Math.min(1, SHRINK_SIZE / Math.max(image.naturalWidth, image.naturalHeight));
      box.width = Math.round(image.naturalWidth * k);
      box.height = Math.round(image.naturalHeight * k);
      const x = box.getContext('2d');
      x.imageSmoothingQuality = 'high';
      x.drawImage(image, 0, 0, box.width, box.height);
      small = await new Promise(done => box.toBlob(done, 'image/jpeg', SHRINK_QUALITY));
      box.width = box.height = 0;       // すぐにメモリを空ける
    } finally { URL.revokeObjectURL(url); }
  } catch { /* 縮められなかったことを、空で知らせる */ }
  try {
    await fetch('/api/small?id=' + id, { method: 'POST', body: small || '', headers: { 'X-Remote': '1' }, signal: AbortSignal.timeout(10000) });
  } catch { /* 次の確認で、もう一度頼まれる */ }
  shrinking = false;
}

async function watchState() {
  for (;;) {
    try {
      const next = await (await fetch('/api/state' + (onPhone && location.pathname !== '/watch' ? '?shrink=1' : ''),
        { cache: 'no-store', signal: AbortSignal.timeout(4000) })).json();
      const first = photoId === null;
      state = next;
      countEnd = next.countdown === null ? 0 : performance.now() + next.countdown * 1000;
      idle = ordered() || next.shooting ? 0 : idle + 1;
      if (idle > 1 && armed) { if (performance.now() < shotAt - 200) stopSound(); armed = false; }       // ほかの画面でやめた、接続が切れた、撮り終えた
      const newest = next.photos[0] || 0;
      if (newest !== photoId) {
        photoId = newest;
        if (photoId) loadPhoto(photoId, first);
      }
      if (noticeId !== null && next.noticeId !== noticeId) say(next.notice);
      noticeId = next.noticeId;
      noticeLikes();
      followOnly();
      if (next.shrink && next.shrink.length) shrink(next.shrink[0]);
    } catch { state = null; }
    draw();
    await wait(400);
  }
}

// 長いタイマーの待ち時間は、映像を減らして電池を節約する。残り30秒からは、立ち位置を直せるようなめらかに戻す
const saving = () => countEnd - performance.now() > 30000;
async function watchLive() {
  for (;;) {
    if (photoOpen || document.hidden) { await wait(100); continue; }
    try {
      const slow = saving();
      if (slow) await wait(150);
      const res = await fetch('/api/frame?after=' + frameId + (slow ? '&slow=1' : ''),
        { cache: 'no-store', signal: AbortSignal.timeout(4000) });
      if (res.status !== 200) continue;     // 新しい映像がまだない（サーバー側で待っている）
      frameId = +res.headers.get('X-Frame');
      // 画像を直接差し替えると、iPhoneでは次の絵が整うまでの一瞬が黒くなる。整ってから上に描く
      const url = URL.createObjectURL(await res.blob()), image = new Image();
      try {
        image.src = url;
        await image.decode();
        if (live.width !== image.naturalWidth || live.height !== image.naturalHeight) {
          live.width = image.naturalWidth;
          live.height = image.naturalHeight;
        }
        cameraTurn = +res.headers.get('X-Turn');
        cameraAngle = res.headers.get('X-Angle') ? +res.headers.get('X-Angle') : null;
        cameraHeld = res.headers.get('X-Held');
        cameraTilt = res.headers.get('X-Tilt') ? +res.headers.get('X-Tilt') : null;
        cameraThird = res.headers.get('X-Third');
        drawTurn();
        drawProbe();
        live.getContext('2d').drawImage(image, 0, 0);
        readView(res.headers.get('X-View'));
        drawGuide();
        drawFrame();
        live.hidden = false;
        drawLevel();
      } catch {}                            // 壊れた1コマは飛ばし、前の絵を残す
      URL.revokeObjectURL(url);
    } catch { await wait(500); }
  }
}

// ===== 撮る合図の音（押した端末だけで鳴らす） =====
// 音は [撮る何秒前, 高さ, 長さ, 消える速さ, 倍音の倍率, 倍音の大きさ, 倍音の消える速さ]。消える速さ0は、最後まで同じ大きさ
// start は鳴り始める残り秒数。everySecond があれば、それより前も1秒ごとにその音を鳴らす
const count = [], bomb = [];
for (let r = 10; r > 3; r--) count.push([r, r % 2 ? 1900 : 2600, .05, 70, 1.7, .6, 40]);    // 残り10〜4秒は、時計の「チッ、タッ」
for (let r = 3; r > 0; r--) count.push([r, 440, .35, 0, 2, .15, 0]);     // 残り3〜1秒は、時報の「ポッ」
// 間隔をだんだん詰める
for (let r = 10; r > .1; r -= Math.max(.07, r * .1)) bomb.push([r, 1400, .07, 12, 3, .3, 0]);
const SOUNDS = {
  off: { name: 'なし', start: 0, notes: [], next: [] },
  beep: { name: 'ピッピッピー', start: 3, notes: [3, 2, 1].map(r => [r, 1000, .12, 0, 2, 0, 0]).concat([[0, 2000, .7, 0, 2, 0, 0]]),
    next: [[0, 1000, .12, 0, 2, 0, 0]] },
  melody: { name: 'ドミソド', start: 3, notes: [[3, 1047, .8, 6, 4, .35, 18], [2, 1319, .8, 6, 4, .35, 18], [1, 1568, .8, 6, 4, .35, 18], [0, 2093, 1.5, 3, 4, .35, 18]],
    next: [[0, 1047, .8, 6, 4, .35, 18]] },
  count: { name: '10秒カウント', start: 10, notes: count.concat([[0, 880, 1.4, 2, 2, .15, 0]]), next: [[0, 2600, .05, 70, 1.7, .6, 40]] },
  bomb: { name: '時限爆弾', start: 10, notes: bomb.concat([[0, 1400, 1.1, 4.5, 3, .3, 6]]), next: [[0, 1400, .07, 12, 3, .3, 0]],
    everySecond: [1400, .07, 12, 3, .3, 0] },
};
let sound = 'beep', audio = null, playing = null;
let armed = false, cued = '', idle = 0, shotAt = 0;     // armed: この端末で押した撮影の途中。cued: もう鳴らした合図
try { if (SOUNDS[localStorage.getItem('remoteSound')]) sound = localStorage.getItem('remoteSound'); } catch {}

function wakeSound() {              // 音は、押した瞬間に用意しないと鳴らせない
  if (sound === 'off') return;
  try {
    if (navigator.audioSession) navigator.audioSession.type = 'playback';   // iPhoneの消音モードでも鳴らす
    audio = audio || new AudioContext();
    audio.resume().catch(() => {});
  } catch {}
}
function stopSound() {
  armed = false;
  if (playing) { playing.disconnect(); playing = null; }
}
function playNotes(notes, left) {   // left: 撮るまでの秒数
  if (!audio) return;
  if (playing) playing.disconnect();
  playing = audio.createGain();
  playing.gain.value = .6;
  playing.connect(audio.destination);
  shotAt = performance.now() + left * 1000;
  for (const [before, pitch, length, fade, ratio, extra, extraFade] of notes) {
    if (before > left + .15) continue;              // もう過ぎた音
    const rate = audio.sampleRate, wave = audio.createBuffer(1, Math.ceil(rate * length), rate);
    const data = wave.getChannelData(0), turn = 2 * Math.PI * pitch;
    for (let i = 0; i < data.length; i++) {
      const t = i / rate;
      data[i] = (Math.sin(turn * t) + extra * Math.sin(turn * ratio * t) * Math.exp(-extraFade * t)) / (1 + extra)
        * Math.exp(-fade * t) * Math.max(0, Math.min(1, t / .004, (length - t) / .02));    // 出だしと終わりの雑音を防ぐ
    }
    const tone = audio.createBufferSource();
    tone.buffer = wave;
    tone.connect(playing);
    tone.start(audio.currentTime + Math.max(0, left - before));
  }
}
function cue() {                    // 撮る時刻が近づいたら、1回だけ合図を鳴らす
  if (!armed || !countEnd) return;
  const left = (countEnd - performance.now()) / 1000, { start, notes, next, everySecond } = SOUNDS[sound];
  let key = between() ? 'next' + state.left : 'first', play = linked() ? next : notes;
  if (!linked() && left > start + .7) {
    if (!everySecond || between()) return;
    const second = Math.ceil(left - .7);            // 前の音が鳴り終わってから、次の1秒の分を用意する
    key = 'second' + second;
    play = [[second, ...everySecond]];
  }
  if (left < -.15 || cued === key) return;
  cued = key;
  playNotes(play, left);
}

// ===== カメラの設定（シャッタースピード・絞り・ISO感度） =====
const SETTINGS = {
  shutter: { name: 'シャッタースピード', text: v => {      // 上の16ビットが分子、下が分母
    if (v >= 0xFFFFFFF0) return v === 0xFFFFFFFF ? 'バルブ' : 'タイム';
    const above = v >>> 16, below = v & 0xFFFF;
    return above < below ? '1/' + +(below / above).toFixed(1) : +(above / below).toFixed(1) + '秒';
  } },
  aperture: { name: '絞り', text: v => 'F' + +(v / 100).toFixed(1) },
  iso: { name: 'ISO感度', text: v => 'ISO ' + v },
};
let choosing = '';                  // 選んでいる最中の設定
const wished = {};                  // 頼んだばかりの値。カメラの返事が届くまで、こちらを見せる
function settingNow(name) {
  const { now } = state.settings[name], wish = wished[name];
  if (wish && (wish.value === now || performance.now() > wish.until)) delete wished[name];
  return wished[name] ? wish.value : now;
}
function drawSettings() {
  const all = state ? state.settings : {};
  $('settings').hidden = !Object.keys(all).length;
  $('mode').textContent = state ? state.mode : '';
  $('mode').hidden = !$('mode').textContent;
  for (const button of $('settings').querySelectorAll('button')) {
    const name = button.dataset.name;
    button.hidden = !all[name];
    if (!all[name]) continue;
    button.textContent = SETTINGS[name].text(settingNow(name));
    button.setAttribute('aria-label', SETTINGS[name].name + ' ' + button.textContent);
    button.disabled = !all[name].ok || state.exposure != null;
  }
  if (!choosing) return;
  if (!all[choosing] || !all[choosing].ok) { $('choose').close(); return; }     // 切れた、モードが変わった
  // シャッタースピードは、カメラのダイヤルと同じく左ほど長くする（カメラから届くのは短い順）
  const values = all[choosing].list, list = choosing === 'shutter' ? [...values].reverse() : values;
  const box = $('choose').querySelector('div'), now = settingNow(choosing);
  const first = box.dataset.list !== choosing + list;
  if (first) {
    box.dataset.list = choosing + list;
    box.replaceChildren(...list.map(value => {
      const button = document.createElement('button');
      button.textContent = SETTINGS[choosing].text(value);
      button.value = value;
      button.onclick = () => setValue(choosing, value);
      return button;
    }));
  }
  for (const button of box.children) {
    const on = +button.value === now;
    if (on && (first || !button.classList.contains('on')))      // 今の値を真ん中に出す
      box.scrollTo({ left: button.offsetLeft - (box.clientWidth - button.offsetWidth) / 2, behavior: first ? 'auto' : 'smooth' });
    button.classList.toggle('on', on);
    button.setAttribute('aria-pressed', on);
  }
}
async function setValue(name, value) {
  wished[name] = { value, until: performance.now() + 3000 };
  drawSettings();
  try {
    const res = await fetch('/api/set?name=' + name + '&value=' + value,
      { method: 'POST', headers: { 'X-Remote': '1' }, signal: AbortSignal.timeout(4000) });
    if (!res.ok) throw 0;
  } catch { delete wished[name]; say('設定を変えられませんでした'); }
}
for (const button of $('settings').querySelectorAll('button')) button.onclick = () => {
  choosing = button.dataset.name;
  $('chooseTitle').textContent = SETTINGS[choosing].name;
  $('choose').querySelector('div').dataset.list = '';
  $('choose').showModal();
  drawSettings();
};
$('choose').onclick = e => { if (e.target === $('choose') && e.offsetY < 0) $('choose').close(); };   // 映像の方を押したら閉じる
$('choose').onclose = () => { choosing = ''; };

// ===== 撮り方を選ぶ画面 =====
function choices(box, list, now, pick) {        // list: [値, 文字, 小さい説明]
  for (const [value, text, note] of list) {
    const button = document.createElement('button');
    button.append(text);
    if (note) button.append(Object.assign(document.createElement('small'), { textContent: note }));
    button.onclick = () => { pick(value); drawChoices(); draw(); };
    button.isOn = () => now() === value;
    $(box).append(button);
  }
}
function drawChoices() {
  for (const button of document.querySelectorAll('#delays > div button, #guide button')) {
    button.classList.toggle('on', button.isOn());
    button.setAttribute('aria-pressed', button.isOn());
  }
  for (const button of $('gapPick').children) button.disabled = shots === 1;
  const all = delay + (shots - 1) * gap;
  $('gapNote').textContent = shots === 1 ? '3回以上のときに選べます' : gap < 5 ? '撮り終えて約2秒後に、次を撮ります'
    : '全部で約' + (all < 60 ? all + '秒' : Math.floor(all / 60) + '分' + (all % 60 ? all % 60 + '秒' : '')) + '。露光が間隔より長いときは、撮り終えて2秒後に撮ります';
}
// サーバーは2秒から300秒まで、1秒きざみで受け付ける
choices('delayPick', [0, 2, 3, 5, 10, 15, 20, 30, 60, 120, 180, 300].map(s => [s, delayText(s)]), () => delay, s => { delay = s; });
choices('shotPick', [1, 3, 5, 10, 20, 30].map(n => [n, n + '回']), () => shots, n => { shots = n; });
choices('gapPick', [2, 5, 10, 15, 30, 60].map(s => [s, gapText(s)]), () => gap, s => { gap = s; });
choices('guidePick', [[true, '三分割']], () => guideThirds, () => {
  guideThirds = !guideThirds;
  try { localStorage.setItem('remoteThirds', guideThirds ? '1' : '0'); } catch {}
  drawGuideBtn();
});
choices('guidePick', [['', '枠なし'], ...Object.keys(GUIDES).map(name => [name, name])], () => guideRatio, name => {
  guideRatio = name;
  try { localStorage.setItem('remoteRatio', name); } catch {}
  drawGuideBtn();
});
choices('lookPick', [['iris', '絞り', '羽が閉じていく'], ['edge', '光のふち', '光の帯が減っていく']], () => look, id => {
  look = id;
  try { localStorage.setItem('remoteLook', id); } catch {}
});
choices('soundPick', Object.entries(SOUNDS).map(([id, x]) => [id, x.name,
  x.everySecond ? '最初から（残り' + x.start + '秒で加速）' : x.start ? '残り' + x.start + '秒から' : '鳴らさない']), () => sound, id => {
  sound = id;
  try { localStorage.setItem('remoteSound', id); } catch {}
  stopSound();
  wakeSound();
  playNotes(SOUNDS[id].notes, SOUNDS[id].start);     // 選んだら、その場で聞かせる
});
press('eyeBtn', eyeOn);
if (eyeOn) readyEyes();
$('timer').onclick = () => { drawChoices(); $('delays').showModal(); };
$('delaysEnd').onclick = () => $('delays').close();
$('delays').onclick = e => { if (e.target === $('delays')) $('delays').close(); };   // 外側を押したら閉じる
$('delays').onclose = () => { if (!armed) stopSound(); };

// ===== テスト記録（電池や途切れは、iPhoneの中のサーバーが自動で残す） =====
const ASKS = __ASKS__;
let answers = {}, testing = false;      // testing: 画面を開いたとき、テスト中だったか
$('testIphone').append(new Option('選ぶ', ''), ...Array.from({ length: 100 }, (_, i) => new Option(100 - i + '%', 100 - i)));
for (const [key, [name, choices]] of Object.entries(ASKS)) {
  const box = document.createElement('div'), row = document.createElement('div');
  box.className = 'ask';
  box.append(Object.assign(document.createElement('p'), { textContent: name }), row);
  row.append(...choices.map((text, i) => {
    const button = Object.assign(document.createElement('button'), { textContent: text });
    button.onclick = () => { answers[key] = i; drawAnswers(); };
    return button;
  }));
  $('testAsks').append(box);
}
function drawAnswers() {
  Object.keys(ASKS).forEach((key, n) => [...$('testAsks').children[n].querySelectorAll('button')].forEach((button, i) => {
    button.classList.toggle('on', answers[key] === i);
    button.setAttribute('aria-pressed', answers[key] === i);
  }));
}
function showTestForm(running) {
  testing = running;
  answers = {};
  drawAnswers();
  $('testTitle').textContent = running ? 'テストを終える' : 'テストを始める';
  $('testNote').textContent = running ? '電池残量を選び、下の3つに答えてください。' : 'このあとは普段どおりに撮るだけです。電池や接続の途切れは自動で記録します。';
  $('testIphone').value = '';
  $('testAsks').hidden = !running;
  $('testGo').textContent = running ? 'テスト終了' : 'テスト開始';
  $('testGo').disabled = true;
  $('testForm').hidden = false;
  $('testDone').hidden = true;
}
async function showTestResult() {
  const res = await fetch('/api/test', { cache: 'no-store', signal: AbortSignal.timeout(4000) });
  if (!res.ok) throw 0;
  $('testText').value = await res.text();
  $('testTitle').textContent = 'テスト結果';
  $('testCopy').textContent = '結果をコピー';
  $('testForm').hidden = true;
  $('testDone').hidden = false;
}
$('testBtn').onclick = async () => {
  try {
    if (state.test !== null && state.test < 0) await showTestResult(); else showTestForm(state.test !== null);
    $('test').showModal();
  } catch { say('iPhoneに届きませんでした'); }
};
$('testIphone').onchange = () => { $('testGo').disabled = !$('testIphone').value; };
$('testGo').onclick = async () => {
  $('testGo').disabled = true;
  const query = new URLSearchParams({ act: testing ? 'end' : 'start', iphone: $('testIphone').value, ...answers });
  try {
    const res = await fetch('/api/test?' + query, { method: 'POST', headers: { 'X-Remote': '1' }, signal: AbortSignal.timeout(4000) });
    if (!res.ok) throw 0;
    if (testing) await showTestResult(); else $('test').close();
  } catch { $('testNote').textContent = 'うまくいきませんでした。一度閉じて、もう一度開いてください。'; $('testGo').disabled = false; }
};
$('testCopy').onclick = async () => {
  const box = $('testText');
  box.focus();
  box.setSelectionRange(0, box.value.length);
  let ok = document.execCommand('copy');      // httpの住所では、新しい方式のコピーが使えない
  if (!ok) try { await navigator.clipboard.writeText(box.value); ok = true; } catch {}
  $('testCopy').textContent = ok ? 'コピーしました' : 'コピーできません。画面を撮ってください';
};
$('testNew').onclick = () => showTestForm(false);
$('testEnd').onclick = () => $('test').close();
// ===== 遠くへ送る =====
let farTimer = 0, farInfo = null, farKind = 'Light';       // farKind: どの画面のQRコードを出しているか（Light・Best・Give・Mine）
function drawFar(info) {
  farInfo = info;
  const on = info.on, busy = info.ending;
  $('farOn').hidden = !on;
  $('farOff').hidden = on;
  $('farGo').disabled = $('farNew').disabled = $('farNewAll').disabled = busy;
  $('farNote').textContent = info.note || '撮った写真をネットの置き場へ送り、離れた場所の画面に出します。アドレスを知っている人は、だれでも見られます。写真は「終える」を2回押すか、24時間たつと消えます。';
  $('farWhy').textContent = info.why || '';
  $('farWhy').hidden = !info.why;
  const count = $('farCount');
  count.hidden = !on || info.bad || info.viewers == null;
  count.querySelector('b').textContent = info.viewers;
  count.querySelector('small').textContent = info.limit + '画面まで' + (info.big && !info.only ? '。うちモニター用 ' + info.big : '') + (info.own ? '。ほかに、確認用の画面がつながっています' : '');
  const kind = farKind === 'Mine' && info.ownCode ? 'Mine' : farKind === 'Best' && info.bestCode ? 'Best' : info.lightCode && (farKind !== 'Give' || info.only) ? 'Light' : 'Give';
  $('farKind').hidden = $('farHint').hidden = !info.ownCode;        // 前の版の far_send.py には、確認用がない
  $('farLight').hidden = $('farOnly').hidden = !info.lightCode;     // 前の版の far_send.py には、軽い画面がない
  $('farBest').hidden = !info.bestCode;
  $('farGive').hidden = !!info.only;
  for (const name of ['Light', 'Best', 'Give', 'Mine']) press('far' + name, name === kind);
  press('farOnly', !!info.only);
  $('farHint').textContent = { Mine: '次の撮影も自動で写真が出る、自分用の1画面です。人には渡さないでください。',
    Light: '見る人に読み取ってもらいます。気に入った写真に★を付けるだけの、簡単な画面です。通信量は少なめです。',
    Best: '見る人に読み取ってもらいます。★のほかに、写真の一覧からベスト10枚を選べます。通信量は少なめです。',
    Give: '大きなモニターに映す時用です。写真を元の大きさで出すので、通信量が多くなります。' }[kind];
  $('farCode').setAttribute('d', { Mine: info.ownCode, Light: info.lightCode, Best: info.bestCode, Give: info.code }[kind]);
  $('farText').textContent = { Mine: info.ownAddress, Light: info.lightAddress, Best: info.bestAddress, Give: info.address }[kind];
  $('farTurn').hidden = !info.set;          // 前の版の far_send.py には、組がない
  if (on && info.set && !info.bad) $('farNote').textContent = info.set + '組目' + (info.title ? '「' + info.title + '」' : '') + '　' + info.note;
  drawNext(info);
  $('farSets').hidden = info.title == null;         // 前の版の far_send.py には、組の名前がない
  $('farNewAll').hidden = $('farTabSet').hidden = info.title == null;
  if (info.title == null) return;
  $('farOld').hidden = info.set < 2;
  for (const [back, title, picks] of [[1, info.title, info.picks], [0, info.oldTitle, info.oldPicks]]) {
    const box = $('farTitle' + back);
    if (document.activeElement !== box) { box.value = title; box.dataset.set = info.set - 1 + back; box.dataset.was = title; }
    box.placeholder = info.set - 1 + back + '組目';
    $('farPicks' + back).textContent = picksText(picks);
  }
  press('farSoonOld', info.closing === 'old');
  press('farSoonAll', info.closing === 'all');
  const timed = info.closeLeft !== undefined;       // 前の版の far_send.py には、締め切りの時刻がない
  $('farWhen').hidden = !timed;
  for (const button of closeButtons) {
    const on = button.dataset.min === String(closeMin);
    button.classList.toggle('on', on);
    button.setAttribute('aria-pressed', on);
  }
  const soon = (what, name) => info.closing !== what ? name + (timed ? 'を' + closeMin + '分後に締め切る' : 'はもうすぐ締め切ると知らせる')
    : !timed ? '締め切りを知らせています' : info.closeLeft ? name + 'の締め切りまで ' + clock(info.closeLeft) + '（押すとやめる）' : name + 'は締め切りました（押すと、また選べる）';
  $('farSoonOld').textContent = soon('old', '前の組');
  $('farSoonAll').textContent = soon('all', '全部');
}
// これからの組の名前。始める前は「送り始める」の上、送っている間は「組」の中に出す
const nextBoxes = Array.from({ length: 10 }, (_, i) => {
  const row = document.createElement('label'), number = document.createElement('span'), box = document.createElement('input');
  number.textContent = i + 1 + '組目';
  Object.assign(box, { type: 'text', maxLength: 20, autocomplete: 'off', enterKeyHint: 'done' });
  Object.assign(box.dataset, { set: i + 1, was: '' });
  row.append(number, box);
  $('farNext').append(row);
  return box;
});
function drawNext(info) {
  $('farNext').hidden = !info.coming;         // 前の版の far_send.py には、先の登録がない
  if (!info.coming) return;
  const now = info.on ? info.set : 0;
  if (info.on && $('farNext').parentNode !== $('farPartSet')) $('farPartSet').append($('farNext'));
  if (!info.on && $('farNext').nextElementSibling !== $('farGo')) $('farGo').before($('farNext'));
  const last = Math.max(now + (info.on ? 1 : 3), info.coming.findLastIndex(name => name) + 2);        // 登録した組の、次の1つまで出す
  nextBoxes.forEach((box, i) => {
    box.parentNode.hidden = i < now || i >= last;
    if (document.activeElement !== box) box.value = box.dataset.was = info.coming[i];
  });
  if (now >= nextBoxes.length) $('farNext').hidden = true;
}
// 入力したままのボタン操作でも、名前を残してから進む
async function keepNames() {
  if (document.activeElement.blur) document.activeElement.blur();
  await Promise.all([$('farTitle1'), $('farTitle0'), ...nextBoxes].map(box => box.saving));
}
let closeMin = 5;
const closeButtons = [1, 3, 5, 10].map(min => {
  const button = document.createElement('button');
  button.textContent = min + '分';
  button.dataset.min = min;
  button.onclick = () => { closeMin = min; if (farInfo) drawFar(farInfo); };
  $('farWhen').lastElementChild.append(button);
  return button;
});
// 送っている間の中身は、3つに分けて1つだけ出す
function showFarPart(part) {
  for (const name of ['Show', 'Set', 'Stop']) {
    $('farPart' + name).hidden = name !== part;
    press('farTab' + name, name === part);
  }
}
for (const name of ['Show', 'Set', 'Stop']) $('farTab' + name).onclick = () => showFarPart(name);
function picksText(picks) {
  if (!picks || !picks.best && !picks.star) return '選んだ人はまだいません';
  const min = picks.ago == null ? null : Math.floor(picks.ago / 60);
  return ['ベストを選んだ人 ' + picks.best + '人', '★だけの人 ' + picks.star + '人'].join('、')
    + (min == null ? '' : '。最後に選んだのは' + (min < 1 ? '1分以内' : min < 60 ? min + '分前' : '1時間以上前'));
}
for (const box of [$('farTitle1'), $('farTitle0'), ...nextBoxes]) {
  const act = nextBoxes.includes(box) ? 'book' : 'name', keep = () => {
    if (box.value.trim() === box.dataset.was) return;
    box.dataset.was = box.value.trim();
    return box.saving = askFar(act + '&set=' + box.dataset.set + '&name=' + encodeURIComponent(box.value));
  };
  box.onblur = box.keep = keep;
  box.onkeydown = e => { e.stopPropagation(); if (e.key === 'Enter' && !e.isComposing && e.keyCode !== 229) { e.preventDefault(); box.blur(); } };     // 漢字の変換を決めるEnterは除く
}
$('farSoonOld').onclick = () => askFar('soon&what=old&min=' + closeMin);
$('farSoonAll').onclick = () => askFar('soon&what=all&min=' + closeMin);
let turnTimer = 0;
function resetTurn() {
  clearTimeout(turnTimer);
  $('farTurn').textContent = '次の組へ';
  $('farTurn').dataset.sure = '';
}
let stopTimer = 0;
function resetStop() {
  clearTimeout(stopTimer);
  $('farStop').textContent = '終える（ネットの写真を消す）';
  $('farStop').dataset.sure = '';
}
async function askFar(act) {
  clearTimeout(farTimer);
  try {
    const res = await fetch('/api/far' + (act ? '?act=' + act : ''), { method: act ? 'POST' : 'GET', cache: 'no-store',
      headers: { 'X-Remote': '1' }, signal: AbortSignal.timeout(4000) });
    if (!res.ok) throw 0;
    drawFar(await res.json());
  } catch { $('farNote').textContent = 'iPhoneに届きませんでした'; }
  clearTimeout(farTimer);
  if ($('far').open) farTimer = setTimeout(askFar, 1000);       // 開いている間は、送れたかを追いかける
}
for (const kind of ['Light', 'Best', 'Give', 'Mine']) $('far' + kind).onclick = () => {
  farKind = kind;
  $('farCopy').textContent = 'アドレスをコピー';
  if (farInfo) drawFar(farInfo);
};
$('farBtn').onclick = () => {
  farKind = 'Light';        // 間違えて確認用を渡さないように、いつも人に渡す用から始める
  $('farCopy').textContent = 'アドレスをコピー';
  $('farNew').textContent = '人に渡すアドレスを新しくする';
  $('farNewAll').textContent = '確認用のアドレスも新しくする';
  resetTurn();
  resetStop();
  showFarPart('Show');
  $('farOn').hidden = $('farOff').hidden = $('farCount').hidden = true;
  $('farNote').textContent = '';
  $('far').showModal();
  askFar();
};
$('farTop').onclick = () => $('farBtn').onclick();
$('farGo').onclick = async () => { await keepNames(); await askFar('start'); };
$('farStop').onclick = () => {              // 消した写真は送り直せないので、2回押してもらう
  if ($('farStop').dataset.sure) {
    resetStop();
    return askFar('end');
  }
  $('farStop').dataset.sure = 1;
  $('farStop').textContent = 'もう一度押すと、写真を全部消します';
  stopTimer = setTimeout(resetStop, 6000);
};
$('farOnly').onclick = () => askFar('only');
$('farTurn').onclick = async () => {        // 前の前の組は消えるので、2回押してもらう
  if (!$('farTurn').dataset.sure) {
    $('farTurn').dataset.sure = 1;
    const next = farInfo && farInfo.coming && farInfo.set < nextBoxes.length ? nextBoxes[farInfo.set].value.trim() : '', to = 'もう一度押すと' + (next ? '「' + next + '」' : '次の組') + 'へ';
    $('farTurn').textContent = farInfo && farInfo.set > 1 ? to + '（' + (farInfo.oldTitle ? '「' + farInfo.oldTitle + '」' : farInfo.set - 1 + '組目') + 'の写真は消えます）' : to;
    clearTimeout(turnTimer);
    turnTimer = setTimeout(resetTurn, 6000);
    return;
  }
  resetTurn();
  await keepNames();      // 名前の欄に入力したままなら、先に今の組の名前として残す
  await askFar('turn');
};
$('farNew').onclick = async () => {
  await askFar('new');
  $('farNew').textContent = '新しくしました' + (farInfo && farInfo.title == null ? '（確認用も開き直します）' : '（確認用はそのまま使えます）');
};
$('farNewAll').onclick = async () => {
  await askFar('all');
  $('farNewAll').textContent = '新しくしました（確認用も開き直します）';
};
$('farCopy').onclick = async () => {
  let ok = false;
  try { await navigator.clipboard.writeText($('farText').textContent); ok = true; } catch {
    getSelection().selectAllChildren($('farText'));     // httpの住所では、新しい方式のコピーが使えない
    ok = document.execCommand('copy');
  }
  $('farCopy').textContent = ok ? 'コピーしました' : 'コピーできません。QRコードを使ってください';
};
$('farEnd').onclick = () => $('far').close();
$('far').onclick = e => { if (e.target === $('far')) $('far').close(); };
$('far').onclose = () => {
  if (farInfo && farInfo.title != null) for (const back of [1, 0]) $('farTitle' + back).keep();        // 入力したまま閉じても、名前を残す
  if (farInfo && farInfo.coming) for (const box of nextBoxes) box.keep();
  clearTimeout(farTimer);
};

$('test').onclick = e => { if (e.target === $('test')) $('test').close(); };   // 外側を押したら閉じる

shootBtn.onclick = async () => {
  hidePhoto();
  const cancel = ordered();
  stopSound();
  if (!cancel) wakeSound();
  sending = true; draw();
  try {
    const res = await fetch(cancel ? '/api/cancel' : '/api/shoot?delay=' + delay + '&count=' + shots + '&gap=' + gap + '&look=' + look, { method: 'POST', headers: { 'X-Remote': '1' },
      signal: AbortSignal.timeout(4000) });
    if (cancel) { countEnd = 0; if (state) state.left = 0; say(res.ok ? '撮影をやめました' : '間に合いませんでした'); }
    else if (!res.ok) say('今は撮れません');
    else {
      armed = true; cued = ''; idle = 0;
      if (state) state.look = look;
      if (delay) { countEnd = performance.now() + delay * 1000; cue(); }
      else if (state) state.shooting = true;
    }
  } catch { say('iPhoneに届きませんでした'); }
  sending = false; draw();
};
$('last').onclick = () => photoOpen ? hidePhoto() : openPhoto();
watchState();
watchLive();
</script></body></html>
""".replace("__ASKS__", json.dumps(TestLog.ANSWERS, ensure_ascii=False)).replace("__VERSION__", VERSION)


class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"       # 1コマごとにつなぎ直さないため
    disable_nagle_algorithm = True      # 小さな返事をためずにすぐ送る
    timeout = 30

    def log_message(self, *args):
        pass

    def _send(self, body: bytes, kind: str, status: int = 200, headers=(),
              cache: str = "no-store"):
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", cache)
        for name, value in headers:
            self.send_header(name, value)
        if stop.is_set():       # 止めた後に、古い接続を残さない
            self.send_header("Connection", "close")
        self.end_headers()
        self.wfile.write(body)

    def _from_local(self) -> bool:
        """携帯回線の側から開かれたら断る。"""
        if self.connection.getsockname()[0].startswith(("127.", "172.20.10.", "192.168.")):
            return True
        self.close_connection = True
        self._send(b"", "text/plain", 403)
        return False

    def do_GET(self):
        if not self._from_local():
            return
        url = urlsplit(self.path)
        if url.path in ("/", "/view", "/watch"):
            self._send(PAGE.encode(), "text/html; charset=utf-8")
        elif url.path == "/api/state":
            with shared.changed:
                names = dict(shared.names)
                state = {"connected": shared.connected, "message": shared.message,
                         "shooting": shared.shooting,
                         "exposure": None if shared.exposure is None else
                         max(0, sum(shared.exposure) - time.monotonic()),     # 露光の残り秒数
                         "photos": sorted({number for number, _ in shared.photos} | shelf.numbers, reverse=True),
                         "facts": dict(shared.facts),
                         "battery": shared.battery, "batteryLeft": shared.battery_left, "spots": shared.spots,
                         "mode": shared.mode, "settings": shared.settings,
                         "receiving": shared.receiving, "left": shared.left, "total": shared.total, "gap": shared.gap,
                         "look": shared.look, "version": VERSION,
                         "liked": sorted(shared.liked),
                         "resting": shared.resting, "photosOnly": shared.photos_only, "restAfter": shared.rest_after,
                         "countdown": None if shared.shoot_at is None else
                         max(0, shared.shoot_at - time.monotonic()),
                         "notice": shared.notice, "noticeId": shared.notice_id}
            state["card"], state["stars"] = shared.card, stars.count()
            state["farLiked"] = stars.pickers(names)
            state["names"] = {number: f"{names[number][0]}-{names[number][1]:04d}" for number in state["liked"] if names.get(number)}
            state["test"] = test_log.minutes()
            state["far"] = far and far.brief()
            if far and url.query == "shrink=1" and self.client_address[0] == "127.0.0.1":
                state["shrink"] = far.to_shrink()
            self._send(json.dumps(state).encode(), "application/json")
        elif url.path == "/api/frame":
            query = parse_qs(url.query)
            shared.watched_at = time.monotonic()
            if "slow" not in query:
                shared.fast_at = shared.watched_at
            after = query.get("after", [""])[0]
            with shared.changed:
                fresh = shared.changed.wait_for(
                    lambda: shared.frame and str(shared.frame_id) != after, 1)
                frame, number, turn, angle = shared.frame, shared.frame_id, shared.turn, shared.angle
            if fresh:
                self._send(frame, "image/jpeg", headers=[("X-Frame", str(number)), ("X-Turn", str(turn)), ("X-Held", str(shared.held)),
                                                         ("X-View", shared.view), ("X-Third", shared.third),
                                                         ("X-Tilt", "" if shared.tilt is None else f"{shared.tilt:.1f}"),
                                                         ("X-Angle", "" if angle is None else f"{angle:.1f}")])
            else:
                self.send_response(204)
                self.end_headers()
        elif url.path == "/photo":
            wanted = parse_qs(url.query).get("id", [""])[0]
            data = (next((d for n, d in shared.photos if str(n) == wanted), b"")
                    or (shelf.read(int(wanted)) if re.fullmatch(r"[0-9]{1,16}", wanted) else b""))
            # 番号ごとに中身は変わらないので、見返すときに読み直させない
            self._send(data, "image/jpeg" if data else "text/plain", 200 if data else 404,
                       cache="private, max-age=86400" if data else "no-store")
        elif url.path.startswith("/parts/") and url.path[7:] in EYE_PARTS:
            file = SHELF_DIR.with_name("eye_parts") / url.path[7:]
            self._send(*((file.read_bytes(), EYE_PARTS[file.name]) if file.exists() else (b"", "text/plain", 404)))
        elif url.path == "/api/test":
            self._send(test_log.report().encode(), "text/plain; charset=utf-8")
        elif url.path == "/api/stars":
            self._send(stars.text().encode(), "text/plain; charset=utf-8")
        elif url.path == "/api/far" and far:
            self._send(json.dumps(far.info()).encode(), "application/json")
        elif url.path in ("/stop", "/stop-old"):
            # photo_receiver.py と同じ約束。止められるのは動いている機器自身だけで、
            # /stop-old は、起動したばかりなら止めない
            if self.client_address[0] != "127.0.0.1":
                self._send(b"not allowed", "text/plain", 403)
            elif (url.path == "/stop-old"
                    and time.time() - started_at < JUST_STARTED_SECONDS):
                self._send(b"just started", "text/plain")
            else:
                stop.set()
                self._send(b"stopped", "text/plain")
                threading.Thread(target=self.server.shutdown, daemon=True).start()
        else:
            self._send(b"", "text/plain", 404)

    def do_POST(self):
        if not self._from_local():
            return
        # この見出しは、よそのページからは付けられない（勝手に撮られないため）
        url = urlsplit(self.path)
        query = parse_qs(url.query)
        if url.path == "/api/small":        # 画面を触った数には入れない（自動停止が効かなくなるため）
            number, size = query.get("id", [""])[0], int(self.headers.get("Content-Length") or 0)
            good = (far and self.headers.get("X-Remote") == "1" and self.client_address[0] == "127.0.0.1"
                    and number.isdigit() and 0 <= size <= MAX_SMALL)
            if good:
                far.shrunk(int(number), self.rfile.read(size))
            else:
                self.close_connection = True
            self._send(b"", "text/plain", 200 if good else 403)
            return
        delay = query.get("delay", ["0"])[0]
        count = query.get("count", ["1"])[0]
        gap = query.get("gap", [str(BURST_GAP)])[0]
        look = query.get("look", [LOOKS[0]])[0]
        if (url.path not in ("/api/shoot", "/api/cancel", "/api/like", "/api/set", "/api/test",
                             "/api/focus", "/api/zoom", "/api/nudge", "/api/unlock", "/api/wake", "/api/rest", "/api/only", "/api/hotspot", "/api/far", "/api/stars") or self.headers.get("X-Remote") != "1"
                or delay not in map(str, TIMER_SECONDS)
                or count not in map(str, SHOT_COUNTS) or gap not in map(str, GAPS) or look not in LOOKS):
            self.close_connection = True
            self._send(b"", "text/plain", 403)
            return
        shared.touch()
        if url.path == "/api/hotspot":
            # a-Shellからは設定の画面を直接開けないので、ショートカットに開いてもらう。動いている機器自身からだけ
            here = self.client_address[0] == "127.0.0.1"
            if here:
                threading.Thread(target=os.system, args=[f"openurl '{HOTSPOT_LINK}'"], daemon=True).start()
            self._send(b"", "text/plain", 200 if here else 403)
            return
        if url.path == "/api/far":
            given = {key: query.get(key, [""])[0] for key in ("act", "set", "name", "what", "min")}
            if far and given["act"] == "name" and given["set"].isdigit() and hasattr(far, "title"):
                done = far.title(int(given["set"]), given["name"])
                if done:
                    stars.title(far.began, int(given["set"]), far.titles[int(given["set"])])
                self._send(json.dumps(far.info()).encode(), "application/json", 200 if done else 409)
                return
            if far and given["act"] == "book" and given["set"].isdigit() and hasattr(far, "book"):
                done = far.book(int(given["set"]), given["name"])
                self._send(json.dumps(far.info()).encode(), "application/json", 200 if done else 409)
                return
            act = {"start": far.start, "end": far.finish, "new": far.renew, "turn": far.turn, "only": far.light_only,
                   **({"soon": lambda: far.close_soon(given["what"], *([int(given["min"])] if given["min"].isdigit() and hasattr(far, "close_at") else [])), "all": lambda: far.renew(True)} if hasattr(far, "title") else {})}.get(query.get("act", [""])[0]) if far else None
            if act:
                if act() and given["act"] in ("start", "turn") and getattr(far, "coming", {}).get(far.set) and far.titles.get(far.set):
                    stars.title(far.began, far.set, far.titles[far.set])       # 先に登録した名前は、★一覧にも付ける
            self._send(json.dumps(far.info()).encode() if act else b"", "application/json", 200 if act else 409)
            return
        if url.path == "/api/stars":        # 一覧だけ消えて写真に★が残ると食い違うので、両方なくす
            with shared.changed:
                done = query.get("act") == ["clear"] and stars.clear()
                if done:
                    shared.set(liked=set())
                    if far and far.on:      # 置き場に残っていると、次に★が付いた時に、全部戻ってきてしまう
                        far.drop_stars = True
                        far.wake.set()
            if done:
                shelf.clear()
            self._send(stars.text().encode(), "text/plain; charset=utf-8", 200 if done else 409)
            return
        if url.path == "/api/rest":
            after = query.get("after", [""])[0]
            if after not in map(str, REST_SECONDS):
                self._send(b"", "text/plain", 409)
                return
            shared.rest_after = int(after)
        if url.path == "/api/only":
            shared.photos_only = query.get("on") == ["1"]
            if shared.photos_only:      # 解除するボタンも隠れるので、固定したままにしない
                lock_focus(False)
        if url.path in ("/api/wake", "/api/rest", "/api/only"):
            self._send(b"", "text/plain")
            return
        if url.path == "/api/test":
            iphone = query.get("iphone", [""])[0]
            ready = iphone in map(str, range(1, 101))
            if ready and query.get("act") == ["start"]:
                ready = test_log.start(int(iphone))
            elif ready:
                ready = test_log.finish(int(iphone), {key: int(query[key][0]) for key in TestLog.ANSWERS
                                                      if query.get(key, [""])[0] in ("0", "1", "2")})
            self._send(b"", "text/plain", 200 if ready else 409)
            return
        with shared.changed:
            if url.path == "/api/set":
                name, value = (query.get(key, [""])[0] for key in ("name", "value"))
                setting = shared.settings.get(name, {"ok": False})
                ready = setting["ok"] and value in map(str, setting["list"])
                if ready:
                    shared.wishes[name] = int(value)
            elif url.path == "/api/unlock":
                ready = True
                lock_focus(False)
            elif url.path in ("/api/focus", "/api/zoom", "/api/nudge"):       # 撮る前後は、撮影を遅らせないように断る
                ready = (shared.connected and not shared.shooting
                         and shared.shoot_at is None and not shared.left)
                values = [query.get(key, [""])[0] for key in {"/api/focus": ("x", "y"), "/api/zoom": ("to",),
                                                              "/api/nudge": ("by",)}[url.path]]
                near = url.path == "/api/nudge" and values[0].startswith("-")
                if near:
                    values[0] = values[0][1:]
                ready = ready and all(v.isascii() and v.isdigit() and int(v) < 65536 for v in values)
                if ready and url.path == "/api/focus":
                    shared.aim = (int(values[0]), int(values[1]), query.get("af") == ["1"],
                                  1024 if query.get("zoom") == ["1024"] else None)
                elif ready and url.path == "/api/nudge":
                    shared.nudge += -int(values[0]) if near else int(values[0])
                elif ready:
                    ready = int(values[0]) in ZOOMS
                    if ready:
                        shared.zoom_wish = int(values[0])
            elif url.path == "/api/cancel":
                ready = shared.shoot_at is not None or shared.left > 0
                shared.shoot_at, shared.left = None, 0
            elif url.path == "/api/like":
                wanted = query.get("id", [""])[0]
                found = {number for number in {number for number, _ in shared.photos} | shelf.numbers if str(number) == wanted}
                ready = bool(found)
                on = query.get("on") == ["1"]
                shared.liked = shared.liked | found if on else shared.liked - found
                for number in found:
                    if number in shared.names:
                        if not stars.mark(number, shared.names[number], on):
                            shared.set(notice="★一覧に保存できませんでした")
                    elif on:
                        shared.set(notice="この写真はファイル番号が分からないため、★一覧には入りません")
            else:
                ready = (shared.connected and not shared.shooting
                         and shared.shoot_at is None and not shared.left)
                if ready:
                    shared.shoot_at = time.monotonic() + int(delay)
                    shared.left = shared.total = int(count)
                    shared.gap = int(gap)
                    shared.look, shared.failed = look, ""
                    shared.aim, shared.nudge = None, 0
                    if shared.zoomed or shared.zoom_wish:       # 構図を確かめて撮れるように、全体に戻す
                        shared.zoom_wish = 0
        if ready and url.path == "/api/like":
            shelf.follow(int(query["id"][0]))
        if ready and url.path == "/api/shoot" and delay != "0":
            test_log.count("timers")
        self._send(b"", "text/plain", 200 if ready else 409)


class RemoteServer(ViewerServer):
    daemon_threads = True
    block_on_close = False

    def handle_error(self, request, client_address):
        pass        # 画面が閉じられただけのエラーは出さない


def serve(port: int):
    """a-Shellが裏に回って待ち受けが壊れたら、作り直して続ける。"""
    current = {}

    def check():
        failures = 0
        while not stop.wait(3):
            try:
                socket.create_connection(("127.0.0.1", port), timeout=3).close()
                failures = 0
            except OSError:
                failures += 1
                if failures >= 2 and "server" in current:
                    failures = 0
                    current["server"].shutdown()

    current["server"] = RemoteServer(("0.0.0.0", port), Handler)
    threading.Thread(target=check, daemon=True).start()
    try:
        while True:
            try:
                current["server"].serve_forever()
            except (ListenerBroken, OSError, ValueError):
                pass
            current["server"].server_close()
            while True:
                if stop.is_set():
                    return
                try:
                    current["server"] = RemoteServer(("0.0.0.0", port), Handler)
                    break
                except OSError:
                    time.sleep(1)
    finally:
        current["server"].server_close()


def main():
    parser = argparse.ArgumentParser(description="カメラをブラウザから操作する")
    parser.add_argument("--ip", help="カメラの住所（分かっているとき）")
    parser.add_argument("--port", type=int, default=HTTP_PORT)
    parser.add_argument("--no-open", action="store_true", help="このiPhoneでは画面を開かない")
    parser.add_argument("--resume", type=float, help="「撮影に戻る」を押した時刻（1970年からの秒数）")
    args = parser.parse_args()
    if args.resume is not None and abs(time.time() - args.resume) > RESUME_SECONDS:
        print("リモコンは動いていたので、もう一度は起動しません")
        return
    state = load_state()
    if not state["paired"]:
        print("先に camera_check.py でペア設定を済ませてください")
        return
    print("別の機器のブラウザで開く住所:")
    print(f"  http://172.20.10.1:{args.port}/view")
    print("人に見せる機器で開く住所（シャッターなし）:")
    print(f"  http://172.20.10.1:{args.port}/watch")
    print("止めるときは Ctrl+C", flush=True)
    worker = threading.Thread(target=camera_loop, daemon=True,
                              args=(args.ip, bytes.fromhex(state["guid"])))
    worker.start()
    test_log.load()
    stars.load()
    shelf.load()
    threading.Thread(target=test_log.run, daemon=True).start()
    if far:
        threading.Thread(target=far.run, daemon=True).start()
    if not args.no_open:        # 待ち受けが始まってから、a-Shellの中のブラウザで開く
        opener = threading.Timer(
            3 if args.resume is None else 1, os.system, [f"internalbrowser http://127.0.0.1:{args.port}/view"])
        opener.daemon = True
        opener.start()
    try:
        serve(args.port)
    except KeyboardInterrupt:
        print()
    finally:
        stop.set()
        test_log.close()
        worker.join(5)      # ライブビューを止めてから離れる
    print("止めました")


if __name__ == "__main__":
    main()
