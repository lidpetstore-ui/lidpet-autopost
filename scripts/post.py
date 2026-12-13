"""
Lidpet autopost v2 (Dec 2026): COMMUNITY FIRST.

Kol nhar post wa7ed:
  - community/<id>/  : posts dyal community (carousel tsawer jahzin + post.json type "community").
                       Kaytposṭaw f Instagram (carousel) + Facebook (photos). TikTok: kaywslou l Telegram
                       (tsawer + caption) bach tposti photo-carousel b trending sound.
  - posts/<n>/       : posts dyal produit. Kaytposṭaw GHIR ila post.json fih "approved": true
                       (caption jdida, soft, bla "Shop now"), w GHIR ila l 4 posts li 9bel kanu community (80/20).
Ma kayn ta recycle: ila l queue khawya, ma kaytposta walo w kaywslek message f Telegram.
History f .history.json (date, id, type).

Kol plateforme katkhdem GHIR ila les secrets dyalha kaynin (chouf README.md).
Status dyal kol plateforme kayttsejjel f posts/<n>/status.json: ila wa7da fshlat,
run jay kay3awed ghir hiya, machi les autres.

DRY_RUN=1 -> kaybyyen chno ghadi ydir bla ma yposti walo.
"""
import base64
import json
import os
import shutil
import sys
import time
from pathlib import Path
from urllib.parse import quote

import requests

ROOT = Path(__file__).resolve().parent.parent
POSTS, READY, DONE = ROOT / "posts", ROOT / "ready", ROOT / "done"

env = os.environ.get
DRY = env("DRY_RUN", "0") == "1"
REPO = env("GITHUB_REPOSITORY", "")
BRANCH = env("BRANCH", "main")
RECYCLE = env("RECYCLE", "0") == "1"   # v2: ma kan3awdoch nfs l posts
START_DATE = env("START_DATE", "")       # YYYY-MM-DD: 9bel had nhar ma kaytposta walo (Metricool khddam)
COMMUNITY, COMMUNITY_DONE = ROOT / "community", ROOT / "community_done"
HISTORY = ROOT / ".history.json"
PRODUCT_EVERY = int(env("PRODUCT_EVERY", "0"))   # 0 = community only; 5 = 1 produit l kol 5 posts
MAX_PER_DAY = int(env("MAX_PER_DAY", "2"))       # 2 posts f nhar (slots f slot_for)
SKIP_SLOTS = ROOT / ".skip_slots.json"           # ["2026-12-02:pm", ...] slots fin kayn post f Metricool

GRAPH = "https://graph.facebook.com/v21.0"
FB_TOKEN, FB_PAGE_ID, IG_USER_ID = env("PAGE_ACCESS_TOKEN", ""), env("FB_PAGE_ID", ""), env("IG_USER_ID", "")

PIN_API = "https://api.pinterest.com/v5"
PIN_APP_ID, PIN_APP_SECRET = env("PINTEREST_APP_ID", ""), env("PINTEREST_APP_SECRET", "")
PIN_REFRESH, PIN_TOKEN = env("PINTEREST_REFRESH_TOKEN", ""), env("PINTEREST_ACCESS_TOKEN", "")
PIN_BOARD = env("PINTEREST_BOARD_ID", "")
# Pinterest Trial access kay9ad pins mkhbbyin (sandbox). Khlliha "0" 7ta tjik Standard access.
PIN_LIVE = env("PINTEREST_LIVE", "0") == "1"

TT_API = "https://open.tiktokapis.com/v2"
TT_KEY, TT_SECRET, TT_REFRESH = env("TIKTOK_CLIENT_KEY", ""), env("TIKTOK_CLIENT_SECRET", ""), env("TIKTOK_REFRESH_TOKEN", "")
# inbox = katwsel l TikTok k draft (nta tclicki Post f l'app). direct = katposti bou7dha (khass app mvalidiya).
TT_MODE = env("TIKTOK_MODE", "inbox")

# Telegram: l'vidéo + captions kaywslou lik f téléphone, w nta katposti l'Reel b trending sound.
# Mli Telegram mconnecti, Reels dyal Instagram w vidéos dyal Facebook ma kaytposṭawch automatiquement.
TG_TOKEN, TG_CHAT = env("TELEGRAM_BOT_TOKEN", ""), env("TELEGRAM_CHAT_ID", "")
# AUTO_REELS=1 (default): Reels + vidéos dyal Facebook kaytposṭaw bou7dhom (b music men assets/music/),
# w Telegram kayb9a ysift l'vidéo ghir l TikTok. AUTO_REELS=0 -> nta katposti l'Reels men Telegram.
AUTO_REELS = (env("AUTO_REELS") or "1") == "1"


def nat(name):
    return (int(name) if name.isdigit() else 10**6, name)


def raw_url(path: Path) -> str:
    rel = path.relative_to(ROOT).as_posix()
    return f"https://raw.githubusercontent.com/{REPO}/{BRANCH}/{quote(rel)}"


def check(r, what):
    try:
        data = r.json()
    except Exception:
        data = {"raw": r.text[:500]}
    # Meta: {"error": {"code": 190, ...}} on failure. TikTok: {"error": {"code": "ok"}} on success.
    err = data.get("error") if isinstance(data, dict) else None
    bad_err = isinstance(err, dict) and err.get("code") not in (None, "ok")
    if r.status_code >= 400 or bad_err or (isinstance(err, str) and err):
        raise RuntimeError(f"{what}: HTTP {r.status_code} {json.dumps(data)[:500]}")
    return data


# ---------------- Instagram + Facebook (Meta Graph API) ----------------

def graph(method, path, **params):
    params["access_token"] = FB_TOKEN
    r = requests.request(method, f"{GRAPH}/{path}", data=params if method == "POST" else None,
                         params=params if method == "GET" else None, timeout=120)
    return check(r, path)


def ig_wait(cid, tries=90, delay=5):
    for _ in range(tries):
        code = graph("GET", cid, fields="status_code").get("status_code")
        if code == "FINISHED":
            return
        if code == "ERROR":
            raise RuntimeError(f"Instagram container {cid} ERROR")
        time.sleep(delay)
    raise RuntimeError(f"Instagram container {cid} timeout")


def instagram_carousel(images, caption):
    if len(images) == 1:   # carousel khasso 2+ tsawer: post b tswira wa7da = image post 3adi
        c = graph("POST", f"{IG_USER_ID}/media", image_url=raw_url(images[0]), caption=caption)["id"]
        ig_wait(c)
        return graph("POST", f"{IG_USER_ID}/media_publish", creation_id=c)
    kids = [graph("POST", f"{IG_USER_ID}/media", image_url=raw_url(i), is_carousel_item="true")["id"] for i in images[:10]]
    for k in kids:
        ig_wait(k)
    c = graph("POST", f"{IG_USER_ID}/media", media_type="CAROUSEL", children=",".join(kids), caption=caption)["id"]
    ig_wait(c)
    for attempt in range(5):
        try:
            return graph("POST", f"{IG_USER_ID}/media_publish", creation_id=c)
        except RuntimeError as e:
            if "9007" not in str(e) or attempt == 4:   # 9007 = media not ready yet: tsenna w 3awed
                raise
            time.sleep(20)


def instagram_reel(video, caption):
    c = graph("POST", f"{IG_USER_ID}/media", media_type="REELS", video_url=raw_url(video),
              caption=caption, share_to_feed="true")["id"]
    ig_wait(c, tries=150)
    return graph("POST", f"{IG_USER_ID}/media_publish", creation_id=c)


def facebook_photos(images, caption):
    ids = [graph("POST", f"{FB_PAGE_ID}/photos", url=raw_url(i), published="false")["id"] for i in images]
    params = {"message": caption}
    for n, pid in enumerate(ids):
        params[f"attached_media[{n}]"] = json.dumps({"media_fbid": pid})
    return graph("POST", f"{FB_PAGE_ID}/feed", **params)


def facebook_video(video, caption):
    return graph("POST", f"{FB_PAGE_ID}/videos", file_url=raw_url(video), description=caption)


# ---------------- Pinterest (API v5) ----------------

def pinterest_token():
    if PIN_REFRESH and PIN_APP_ID and PIN_APP_SECRET:
        auth = base64.b64encode(f"{PIN_APP_ID}:{PIN_APP_SECRET}".encode()).decode()
        r = requests.post(f"{PIN_API}/oauth/token", headers={"Authorization": f"Basic {auth}"},
                          data={"grant_type": "refresh_token", "refresh_token": PIN_REFRESH}, timeout=60)
        return check(r, "pinterest token")["access_token"]
    return PIN_TOKEN


def pinterest_board_id(token, name):
    """Board 3la 7sab smiya f post.json ("board"), ola PINTEREST_BOARD_ID ila ma tl9atch."""
    if name:
        r = requests.get(f"{PIN_API}/boards", headers={"Authorization": f"Bearer {token}"},
                         params={"page_size": 100}, timeout=60)
        for b in check(r, "pinterest boards").get("items", []):
            if b["name"].strip().lower() == name.strip().lower():
                return b["id"]
        print(f"  [warn] board '{name}' ma tl9atch, kanst3ml PINTEREST_BOARD_ID")
    return PIN_BOARD


def pinterest_pin(image, cfg):
    token = pinterest_token()
    body = {"board_id": pinterest_board_id(token, cfg.get("board")), "title": cfg["pin_title"][:100], "description": cfg["pin_description"][:500],
            "link": cfg["url"], "alt_text": cfg["pin_title"][:500],
            "media_source": {"source_type": "image_url", "url": raw_url(image)}}
    r = requests.post(f"{PIN_API}/pins", headers={"Authorization": f"Bearer {token}"}, json=body, timeout=120)
    return check(r, "pinterest pin").get("id")


# ---------------- TikTok (Content Posting API) ----------------

def tiktok_token():
    r = requests.post(f"{TT_API}/oauth/token/", headers={"Content-Type": "application/x-www-form-urlencoded"},
                      data={"client_key": TT_KEY, "client_secret": TT_SECRET, "grant_type": "refresh_token",
                            "refresh_token": TT_REFRESH}, timeout=60)
    data = check(r, "tiktok token")
    if data.get("refresh_token") and data["refresh_token"] != TT_REFRESH:
        print("  [warn] TikTok 3ṭa refresh_token jdid: beddel TIKTOK_REFRESH_TOKEN f GitHub Secrets.")
    return data["access_token"]


def tiktok_video(video, caption):
    token = tiktok_token()
    size = video.stat().st_size
    if TT_MODE == "direct":
        url = f"{TT_API}/post/publish/video/init/"
        body = {"post_info": {"title": caption[:2200], "privacy_level": "PUBLIC_TO_EVERYONE",
                              "disable_comment": False, "disable_duet": False, "disable_stitch": False},
                "source_info": {"source": "FILE_UPLOAD", "video_size": size, "chunk_size": size, "total_chunk_count": 1}}
    else:
        url = f"{TT_API}/post/publish/inbox/video/init/"
        body = {"source_info": {"source": "FILE_UPLOAD", "video_size": size, "chunk_size": size, "total_chunk_count": 1}}
    r = requests.post(url, headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json; charset=UTF-8"},
                      json=body, timeout=60)
    data = check(r, "tiktok init")["data"]
    up = requests.put(data["upload_url"], data=video.read_bytes(), timeout=600,
                      headers={"Content-Type": "video/mp4", "Content-Range": f"bytes 0-{size - 1}/{size}"})
    if up.status_code >= 300:
        raise RuntimeError(f"tiktok upload: HTTP {up.status_code} {up.text[:300]}")
    return data.get("publish_id")


# ---------------- Telegram ----------------

def tg(method, **kw):
    r = requests.post(f"https://api.telegram.org/bot{TG_TOKEN}/{method}", timeout=300, **kw)
    data = r.json() if r.headers.get("content-type", "").startswith("application/json") else {}
    if not data.get("ok"):
        raise RuntimeError(f"telegram {method}: HTTP {r.status_code} {str(data)[:300]}")
    return data["result"]


def facebook_caption(cfg):
    """Facebook kaykhlli liens: caption bla hashtags bzaf + lien direct l'produit."""
    if cfg.get("facebook_caption"):
        return cfg["facebook_caption"]
    if cfg.get("type") == "community":
        return "\n".join(ln for ln in cfg["caption"].splitlines() if not ln.strip().startswith("#")).strip()
    lines = [ln for ln in cfg["caption"].splitlines() if not ln.strip().startswith("#")]
    text = "\n".join(lines).replace("Shop now: link in bio · lidpet.store", f"Shop now 👉 {cfg['url']}").strip()
    return text if cfg["url"] in text else f"{text}\n\nShop now 👉 {cfg['url']}"


def telegram_send(video, cfg, folder_name):
    where = "TikTok (Instagram w Facebook tposṭaw automatiquement)" if AUTO_REELS else "Instagram, Facebook w TikTok"
    title = f"🎬 Lidpet post {folder_name}: {cfg['product']} ({cfg['price']})\nZid trending sound w posti f {where} 👇"
    with open(video, "rb") as f:
        tg("sendVideo", data={"chat_id": TG_CHAT, "caption": title[:1024], "supports_streaming": "true"},
           files={"video": (f"lidpet_{folder_name}.mp4", f, "video/mp4")})
    for label, text in (("📸 INSTAGRAM", cfg["caption"]),
                        ("👍 FACEBOOK", facebook_caption(cfg)),
                        ("🎵 TIKTOK", cfg.get("tiktok_caption", cfg["caption"]))):
        tg("sendMessage", data={"chat_id": TG_CHAT, "text": f"{label}\n\n{text}"[:4096]})
    return "sent"


# ---------------- Main ----------------

def enabled():
    telegram = bool(TG_TOKEN and TG_CHAT)
    manual_video = telegram and not AUTO_REELS  # l'vidéos kaymchiw ghir l Telegram, nta katposṭihom
    return {
        "instagram_carousel": bool(FB_TOKEN and IG_USER_ID),
        "instagram_reel": bool(FB_TOKEN and IG_USER_ID) and not manual_video,
        "facebook_photos": bool(FB_TOKEN and FB_PAGE_ID),
        "facebook_video": bool(FB_TOKEN and FB_PAGE_ID) and not manual_video,
        "telegram_video": telegram,
        "pinterest_pin": PIN_LIVE and bool(PIN_BOARD and (PIN_TOKEN or (PIN_REFRESH and PIN_APP_ID and PIN_APP_SECRET))),
        "tiktok_video": bool(TT_KEY and TT_SECRET and TT_REFRESH),
    }


def check_connections(on):
    """Test mode: kay9ra ghir (read-only) bach ytchiki les accès, bla ma yposti walo."""
    if on["facebook_photos"]:
        try:
            p = graph("GET", FB_PAGE_ID, fields="name,category,link,instagram_business_account")
            linked = (p.get("instagram_business_account") or {}).get("id")
            print(f"  [conn] Facebook page OK: {p.get('name')} | category: {p.get('category')} | {p.get('link')}"
                  f" | Instagram linked to this page: {'YES' if linked and linked == IG_USER_ID else 'NO'}")
        except Exception as e:
            if "nonexisting field (category)" in str(e):
                print("  [conn] Facebook FAIL: FB_PAGE_ID howa ID dyal PROFIL personnel, machi PAGE. "
                      "Jib l'ID dyal page Lidpet men me/accounts.", file=sys.stderr)
            else:
                print(f"  [conn] Facebook FAIL: {e}", file=sys.stderr)
    if on["instagram_carousel"]:
        try:
            u = graph("GET", IG_USER_ID, fields="username")
            print(f"  [conn] Instagram OK: @{u.get('username')}")
        except Exception as e:
            print(f"  [conn] Instagram FAIL: {e}", file=sys.stderr)
    if PIN_BOARD and PIN_REFRESH:
        try:
            r = requests.get(f"{PIN_API}/user_account", headers={"Authorization": f"Bearer {pinterest_token()}"}, timeout=60)
            state = "LIVE" if PIN_LIVE else "OFF (PINTEREST_LIVE=0, tsenna Standard access)"
            print(f"  [conn] Pinterest OK: @{check(r, 'pinterest user').get('username')} | {state}")
        except Exception as e:
            print(f"  [conn] Pinterest FAIL: {e}", file=sys.stderr)
    if on["tiktok_video"]:
        try:
            tiktok_token()
            print("  [conn] TikTok token OK")
        except Exception as e:
            print(f"  [conn] TikTok FAIL: {e}", file=sys.stderr)
    if on["telegram_video"]:
        try:
            me = tg("getMe")
            chat = tg("getChat", data={"chat_id": TG_CHAT})
            print(f"  [conn] Telegram OK: bot @{me.get('username')} -> {chat.get('first_name') or chat.get('title')}")
        except Exception as e:
            print(f"  [conn] Telegram FAIL: {e}", file=sys.stderr)


LAST_KIND = POSTS / ".last_kind"


def kind_of(p):
    return json.loads((p / "post.json").read_text(encoding="utf-8")).get("kind", "apparel")


def load_history():
    return json.loads(HISTORY.read_text(encoding="utf-8")) if HISTORY.exists() else []


def save_history(h):
    HISTORY.write_text(json.dumps(h[-200:], indent=1), encoding="utf-8")


def product_allowed(history):
    """80/20: produit ghir ila l (PRODUCT_EVERY-1) posts li 9bel kamlin community."""
    if PRODUCT_EVERY <= 0:   # 0 = bla posts dyal produit (Dec 2026: community only)
        return False
    need = PRODUCT_EVERY - 1
    last = [h["type"] for h in history[-need:]]
    return len(last) >= need and all(t == "community" for t in last)


def next_community():
    if not COMMUNITY.exists():
        return None

    def order(p):
        prio = json.loads((p / "post.json").read_text(encoding="utf-8")).get("priority", 0)
        return (-prio, nat(p.name))
    today = time.strftime("%Y-%m-%d", time.gmtime())

    def ready(p):
        if not ((p / "post.json").exists() and slides_of(p)):
            return False
        # "not_before": "YYYY-MM-DD" -> post mrtbet b nhar (masalan New Year), ma kaytposṭach 9bel
        return json.loads((p / "post.json").read_text(encoding="utf-8")).get("not_before", "") <= today
    folders = [p for p in COMMUNITY.iterdir() if p.is_dir() and ready(p)]
    return sorted(folders, key=order)[0] if folders else None


def next_product():
    """Ghir posts dyal produit li fihom "approved": true (caption v2) w video jahz."""
    def ok(p):
        if not ((p / "post.json").exists() and (READY / p.name / "video.mp4").exists()):
            return False
        return bool(json.loads((p / "post.json").read_text(encoding="utf-8")).get("approved"))

    def order(p):
        prio = json.loads((p / "post.json").read_text(encoding="utf-8")).get("priority", 0)
        return (-prio, nat(p.name))
    folders = sorted([p for p in POSTS.iterdir() if p.is_dir() and ok(p)], key=order)
    return folders[0] if folders else None


def slides_of(folder):
    return sorted([f for f in folder.iterdir() if f.suffix.lower() in (".jpg", ".jpeg", ".png")], key=lambda f: nat(f.stem))[:10]


def telegram_slides(folder, cfg):
    """TikTok photo-carousel: tsawer + caption f Telegram, nta katposti b trending sound."""
    media = [{"type": "photo", "media": raw_url(f)} for f in slides_of(folder)]
    media[0]["caption"] = f"🐾 Lidpet community post: {cfg.get('title', folder.name)}\nPosti f TikTok (photo mode + trending sound) 👇"[:1024]
    tg("sendMediaGroup", data={"chat_id": TG_CHAT, "media": json.dumps(media)})
    tg("sendMessage", data={"chat_id": TG_CHAT, "text": f"🎵 TIKTOK\n\n{cfg.get('tiktok_caption', cfg['caption'])}"[:4096]})
    return "sent"


def notify(text):
    print(text)
    if TG_TOKEN and TG_CHAT and not DRY:
        try:
            tg("sendMessage", data={"chat_id": TG_CHAT, "text": text[:4096]})
        except Exception as e:
            print(f"  [warn] telegram: {e}", file=sys.stderr)


def run_steps(folder, cfg, steps, on):
    status_file = folder / "status.json"
    st = json.loads(status_file.read_text()) if status_file.exists() else {}
    ok = True
    for name, fn in steps.items():
        if not on.get(name):
            print(f"  [off ] {name}")
            continue
        if st.get(name):
            print(f"  [skip] {name} deja tposta")
            continue
        print(f"  [run ] {name}")
        if DRY:
            continue
        try:
            res = fn()
            st[name] = True
            status_file.write_text(json.dumps(st, indent=2))
            print(f"  [ok  ] {name}: {res}")
        except Exception as e:
            ok = False
            print(f"  [FAIL] {name}: {e}", file=sys.stderr)
    return ok, status_file


def ny_now():
    """Wa9t New York (EST, UTC-5; f summer DST UTC-4: farq sa3a ma kaybddelch l slot)."""
    return time.gmtime(time.time() - 5 * 3600)


def slot_for(ts):
    """(date, slot) f wa9t New York. am = 08:00-15:59, pm = 17:00-04:59 (mor nss lil kat7seb 3la nhar li fat).
    Wase3 b l3ani: GitHub kayt3ettel f cron 7ta 9 sway3 (10-13 Dec 2026: l runs wslo 1h, 3h, 7h, 9h New York,
    w 7ta wa7ed ma tposta b l wa9t l 9dim 11-16 / 18-24)."""
    ny = time.gmtime(ts - 5 * 3600)
    if ny.tm_hour < 5:
        return time.strftime("%Y-%m-%d", time.gmtime(ts - 29 * 3600)), "pm"
    slot = "am" if 8 <= ny.tm_hour < 16 else ("pm" if ny.tm_hour >= 17 else None)
    return time.strftime("%Y-%m-%d", ny), slot


def main():
    now = ny_now()
    today, slot = slot_for(time.time())
    if slot is None and not DRY:
        print(f"Barra l wa9t dyal posts (New York {now.tm_hour}h). Walo.")
        return
    slot = slot or "am"
    if START_DATE and today < START_DATE and not DRY:
        print(f"Mazal: l automation katbda {START_DATE}.")
        return
    skip = json.loads(SKIP_SLOTS.read_text(encoding="utf-8")) if SKIP_SLOTS.exists() else []
    if f"{today}:{slot}" in skip and not DRY:
        print(f"Slot {today}:{slot} f .skip_slots.json (kayn post f Metricool). Walo.")
        return
    history = load_history()
    today_posts = [h for h in history if h.get("date") == today]
    if not DRY and (len(today_posts) >= MAX_PER_DAY or any(h.get("slot") == slot for h in today_posts)):
        print(f"Slot {today}:{slot} deja tposta (ola {MAX_PER_DAY} posts lyoum).")
        return

    folder, kind = None, None
    if product_allowed(history):
        folder = next_product()
        kind = "product" if folder else None
    if not folder:
        folder = next_community()
        kind = "community" if folder else None
    if not folder:
        notify("⚠️ Lidpet autopost: queue khawya w content/bank.json tsala. Khass nzido posts jdad f bank.")
        return

    cfg = json.loads((folder / "post.json").read_text(encoding="utf-8"))
    on = enabled()
    print(f"Post {kind} {folder.name}: {cfg.get('title') or cfg.get('product')}")

    if kind == "community":
        slides = slides_of(folder)
        steps = {
            "instagram_carousel": lambda: instagram_carousel(slides, cfg["caption"]),
            "facebook_photos": lambda: facebook_photos(slides, facebook_caption(cfg)),
            "telegram_video": lambda: telegram_slides(folder, cfg),
        }
    else:
        out = READY / folder.name
        carousel = sorted((out / "carousel").glob("*.jpg"))
        video, pin = out / "video.mp4", out / "pin.jpg"
        steps = {
            "instagram_carousel": lambda: instagram_carousel(carousel, cfg["caption"]),
            "instagram_reel": lambda: instagram_reel(video, cfg["caption"]),
            "facebook_photos": lambda: facebook_photos(carousel, facebook_caption(cfg)),
            "facebook_video": lambda: facebook_video(video, facebook_caption(cfg)),
            "pinterest_pin": lambda: pinterest_pin(pin, cfg),
            "tiktok_video": lambda: tiktok_video(video, cfg.get("tiktok_caption", cfg["caption"])),
            "telegram_video": lambda: telegram_send(video, cfg, folder.name),
        }

    if not any(on.values()) and not DRY:
        print("7ta plateforme ma mconnectiya mazal (zid les secrets f GitHub). Walo ma tposta.")
        return
    ok, status_file = run_steps(folder, cfg, steps, on)
    if DRY:
        check_connections(on)
        print(f"DRY RUN: walo ma tposta. (product_allowed={product_allowed(history)})")
        return
    if ok:
        status_file.unlink(missing_ok=True)
        dest = (COMMUNITY_DONE if kind == "community" else DONE)
        dest.mkdir(exist_ok=True)
        shutil.move(str(folder), str(dest / folder.name))
        history.append({"date": today, "slot": slot, "id": folder.name, "type": kind})
        save_history(history)
        if kind == "product":
            LAST_KIND.write_text(cfg.get("kind", "apparel"), encoding="utf-8")
        left = len([p for p in COMMUNITY.iterdir() if p.is_dir()]) if COMMUNITY.exists() else 0
        print(f"Kml: {kind} {folder.name} -> {dest.name}/ | community b9aw f queue: {left}")
        try:
            bank = json.loads((ROOT / "content" / "bank.json").read_text(encoding="utf-8"))
            used = {h["id"] for h in history} | {p.name for p in COMMUNITY.iterdir()} | {p.name for p in COMMUNITY_DONE.iterdir()}
            unused = len([b for b in bank if b["id"] not in used])
        except Exception:
            unused = -1
        if left + max(unused, 0) <= 10:
            notify(f"🐾 Lidpet autopost: b9aw {left} posts f queue + {unused} f bank (~{(left + max(unused, 0)) // 2} iyam). Khass nzido.")
    else:
        print("Chi plateforme fshlat: ghadi n3awdo ghir hiya f run jay.")
        sys.exit(1)


if __name__ == "__main__":
    main()
