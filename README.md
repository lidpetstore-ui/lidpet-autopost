# Lidpet Auto Post v2 (Dec 2026): community first

**Strategy:** njam3o community dyal dog & cat lovers, machi nbi3o f kol post.
- **2 posts f nhar**: wa7ed f sba7 (08:00-16:00) w wa7ed f l3chiya/lil (17:00-05:00) New York, 3la 7sab imta GitHub kaydour l workflow (`MAX_PER_DAY=2`).
- **Formats:** lists, polls, this-or-that, humor, **quizzes** (jawab f slide lekher), **games** (pick a box, elf/superhero name, find the heart).
- **Bla produits (mn 9 Dec 2026):** `PRODUCT_EVERY=0`, ghir community. Ila bghiti 80/20 men jdid, dir variable `PRODUCT_EVERY=5`.
- **Metricool:** ghir Pinterest (pins l Etsy). Instagram w Facebook ghir men had l automation.
- **Queue ma katkhwach:** kol run kay9ad posts jdad men `content/bank.json` (`scripts/community_render.py --ensure 3`). Kol post kaytposta merra wa7da (RECYCLE=0). Mlli ybda l bank y9errab ysali, kaywslek message f Telegram.
- **Telegram:** kol post kaywslek f Telegram (tsawer + caption TikTok) bach tposti f TikTok.
- **`.skip_slots.json`:** slots fin kayn post f Metricool (masalan `2026-12-02:pm`), GitHub ma kayposti fihom.
- **Posts dyal produit l9dam (posts/1..21)** b "Shop now" **ma b9awch kaytposṭaw**. Ghir post li fih `"approved": true` f post.json (caption jdida soft) y9der ytposta.
- **Katbda 1 Dec 2026.**

## Content bank: `content/bank.json`
Kol item 3ndo `id`, `format` (list, single, poll, quiz, gift_pick, name_game, odd_one_out), l content dyalo, `caption`, `tiktok_caption`, w `priority` (ikhtiyari). Zid items jdad hna; l automation kat9ad tsawer bou7dha.

## Community posts: `community/<id>/`
- Tsawer jahzin (01.jpg, 02.jpg… 1080x1350) + `post.json`:
```json
{"type": "community", "title": "...", "priority": 50, "caption": "Instagram caption (hook + so2al + 3-5 hashtags)",
 "tiktok_caption": "...", "not_before": "2026-12-27"}
```
- `priority` kbir = ytposta 9bel. `not_before` (ikhtiyari) = ma ytposṭach 9bel dak nhar.
- Kaytposta f **Instagram (carousel) + Facebook (photos)**. **TikTok:** tsawer + caption kaywslou f Telegram, posti b photo mode + trending sound (TikTok API ma katkhllich nposṭiw photo-carousel automatiquement men GitHub).
- Mn ba3d ma ytposta: kaymchi l `community_done/` w kayttsejjel f `.history.json`.
- Tsawer kayttsaybo b `marketing/community/make_carousels.py` (f l workspace dyal Lidpet).

## Rules
- Ma n3awdouch nfs l post ola nfs l caption.
- Ma nkhtar3ouch clients, reviews ola 9isas.
- Captions: hook f awal str, so2al ola "tag a friend" f lekher, bla "Shop now".

---

# (v1) Lidpet Auto Post: l'documentation l9dima

2 dial l'merrat f nhar (14:00 w 00:00 UTC) katakhod l'post jay men `posts/`, kat9ad les creatives, w katposti:

| Plateforme | Chno katposti |
|---|---|
| Instagram | Carousel (ga3 les tsawer) + Reel (vidéo) |
| Facebook | Post b les tsawer + vidéo |
| Pinterest | Pin (2:3) b lien l'produit |
| TikTok | Vidéo (k **draft** f TikTok: nta tclicki Post men l'app) |

## Kifach tzid post jdid
1. Dir dossier jdid f `posts/` (masalan `posts/11/`) w 7et fih les tsawer.
2. Copier `post.json` men chi post a5or w beddel: smiya, prix, lien, text dyal vidéo, captions.
3. Push l GitHub. L'automation kat9ad `ready/11/` bou7dha w katposti fih f nobto.

## post.json
- `product`, `short_name`, `price`, `url` – dyal l'produit f store
- `headline` – 2 dial ster l Pinterest
- `mockups` – tsawer dyal les couleurs (l Pinterest w vidéo)
- `video.scenes` – kol scene: `image`, `top` (text fo9), `bottom` (text lta7t), `highlight` (kelmat b gold), `seconds`
- `caption` – Instagram + Facebook
- `tiktok_caption`, `pin_title`, `pin_description`
- `skip_images` – tsawer ma khasshomch ytposṭaw (masalan ila fihom brand a5or)

## Secrets (GitHub > Settings > Secrets and variables > Actions)
Kol plateforme katkhdem ghir ila zedti les secrets dyalha:

| Plateforme | Secrets |
|---|---|
| Instagram + Facebook | `PAGE_ACCESS_TOKEN`, `FB_PAGE_ID`, `IG_USER_ID` (nefs li f automation l9dima) |
| Pinterest | `PINTEREST_APP_ID`, `PINTEREST_APP_SECRET`, `PINTEREST_REFRESH_TOKEN`, `PINTEREST_BOARD_ID` |
| TikTok | `TIKTOK_CLIENT_KEY`, `TIKTOK_CLIENT_SECRET`, `TIKTOK_REFRESH_TOKEN` |

## Tjriba
Actions > Lidpet Auto Post > Run workflow > dry_run = 1 (walo ma kaytposta).

## Mla7adat
- Repo khasso ykoun **Public** (Instagram/Facebook/Pinterest kayjbdo les tsawer men raw.githubusercontent.com).
- TikTok: bla app mvalidiya men TikTok, l'vidéo katwsel k draft (inbox). Mli TikTok yvalidi l'app, beddel `TIKTOK_MODE` l `direct`.
- Ila plateforme fshlat, run jay kay3awed ghir hiya (status f `posts/<n>/status.json`).
- Mli kaykmlo ga3 les posts, kayrj3o men `done/` w kaybdaw men l'awal.
- Fonts: Poppins (OFL, `assets/fonts/OFL.txt`).
