#!/usr/bin/env python3
"""Zgradi statično stran popravimvse.si iz content/*.html v public/.

Vsaka datoteka v content/ se začne z vrstico <!--{json}--> (metapodatki strani),
sledi HTML vsebina. Zaženi: python3 build.py
"""
import json, re, hashlib, shutil, html, subprocess, os, urllib.parse
from pathlib import Path
from datetime import date, datetime, timezone

ROOT = Path(__file__).parent
OUT = ROOT / ('_preview' if os.environ.get('PREVIEW') == '1' else 'public')
SITE = 'https://popravimvse.si'
TODAY = date.today().isoformat()
BUILT = datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')
# Google Analytics 4: ID merjenja (G-XXXXXXXXXX). Prazno = brez merjenja in brez pasice za piškotke.
# GA se naloži šele po kliku »Dovolim« (static/js/privolitev.js, Consent Mode v2). Podrobno: content/piskotki.html
GA4_ID = os.environ.get('GA4_ID', 'G-1P4BG1GT1C')

BIZ = {
    'name': 'Popravim vse',
    'person': 'Sebastjan',
    'legal': 'Popravim vse, poslovno svetovanje in druge dejavnosti, Sebastjan Stjepanović s.p.',  # polno ime v PRS (vpis 9. 11. 2026)
    'short': 'Popravim vse, Sebastjan Stjepanović s.p.',  # registrirana skrajšana firma = javno ime (enako Google profil)
    'ms': '8566500000',  # matična številka
    'ds': '74333372',  # davčna številka
    'phone': '070 755 355',
    'phone_e164': '+38670755355',
    'email': 'popravimvse@gmail.com',
    'rate': '35 €',
    'same_as': ['https://www.youtube.com/@popravimvse', 'https://www.google.com/maps?cid=17974519320533287577'],  # YouTube, Google profil podjetja
    'maps': 'https://www.google.com/maps?cid=17974519320533287577',
    'review': 'https://search.google.com/local/writereview?placeid=ChIJAAAAAAAAAAARmULIxBZScvk',  # Google: napiši oceno (Place ID iz CID 0xf9725216c4c84299)
    'hours': {'days': ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday'], 'opens': '06:00', 'closes': '18:00'},  # enako kot Google profil
    'address': {'addressLocality': 'Pernica', 'postalCode': '2231'},  # izhodišče dela (brez ulice); sedež s.p. je v SEAT
    'geo': (46.5785, 15.7269),  # Pernica
    'seat': 'Ronkova ulica 4, 2380 Slovenj Gradec',
}

PERSON = {
    'name': 'Sebastjan Stjepanović',
    'job': 'Hišni mojster',
    'bio': 'Samouk hišni mojster z več kot 30 leti izkušenj v rokodelstvu, od tega 15 let v Nemčiji.',
}
PERSON_ID = SITE + '/o-meni/#sebastjan'
BIZ_ID = SITE + '/#podjetje'
CITIES = ['Maribor', 'Lenart', 'Ptuj', 'Slovenska Bistrica', 'Hoče', 'Slivnica', 'Miklavž na Dravskem polju', 'Rače', 'Fram',
          'Pesnica', 'Šentilj', 'Kungota', 'Ruše', 'Selnica ob Dravi', 'Duplek', 'Starše', 'Kidričevo', 'Hajdina', 'Videm',
          'Markovci', 'Gorišnica', 'Destrnik', 'Juršinci', 'Benedikt', 'Cerkvenjak', 'Sveta Ana', 'Sveta Trojica v Slovenskih goricah',
          'Sveti Jurij v Slovenskih goricah', 'Poljčane', 'Makole', 'Oplotnica']

SERVICES = [
    ('drobna-popravila', 'Drobna popravila v enem obisku', 'tools'),
    ('polaganje-keramike', 'Polaganje keramike', 'tiles'),
    ('polaganje-talnih-oblog', 'Laminat in talne obloge', 'floor'),
    ('obnova-fug-in-silikona', 'Obnova fug in silikona', 'drop'),
    ('odmasevanje-odtokov', 'Odmaševanje odtokov', 'drain'),
    ('ciscenje-kanalizacije', 'Čiščenje kanalizacije', 'drain'),
    ('ciscenje-bojlerja', 'Čiščenje bojlerja in anoda', 'boiler'),
    ('kopalniska-oprema', 'Kopalniška oprema', 'mirror'),
    ('pleskanje-in-kitanje', 'Pleskanje in kitanje', 'roller'),
    ('priklop-aparatov', 'Priklop aparatov', 'oven'),
    ('montaza-tv-in-polic', 'Montaža TV in polic', 'tv'),
    ('modem-in-termostat', 'Modem, Wi-Fi in termostat', 'wifi'),
    ('popravilo-vrat-in-oken', 'Vrata in okna', 'door'),
    ('tesarska-dela', 'Tesarska dela in pohištvo', 'saw'),
    ('selitve-in-prenosi', 'Manjše selitve in prenosi', 'box'),
    ('kosnja-in-urejanje-okolice', 'Košnja in urejanje okolice', 'grass'),
]
AREAS = [
    ('hisni-mojster-maribor', 'Maribor z okolico', 'Hoče, Slivnica, Miklavž, Rače, Fram, Pesnica, Šentilj, Kungota, Ruše, Selnica, Duplek, Starše'),
    ('hisni-mojster-lenart', 'Lenart in Slovenske gorice', 'Benedikt, Cerkvenjak, Sv. Ana, Sv. Trojica, Sv. Jurij v Slovenskih goricah'),
    ('hisni-mojster-ptuj', 'Ptuj z okolico', 'Kidričevo, Hajdina, Videm, Markovci, Gorišnica, Destrnik, Juršinci'),
    ('hisni-mojster-slovenska-bistrica', 'Slovenska Bistrica', 'Poljčane, Makole, Oplotnica'),
]
OTHER = [('cenik', 'Cenik'), ('pred-obiskom', 'Priprava na obisk'), ('o-meni', 'O meni'), ('kontakt', 'Kontakt'), ('zasebnost', 'Zasebnost'), ('piskotki', 'Piškotki'), ('ocena', 'Ocenite moje delo')]
FORM = '/povprasevanje/'  # obrazec za fotografije, video, glas in opis
REFS = [('reference', 'Moja dela'), ('reference/prenova-lesenega-vikenda', 'Prenova lesenega vikenda'),
        ('reference/smrad-iz-tus-kanalete', 'Smrad iz tuš kanalete'),
        ('reference/zamasen-preliv-greznice', 'Zamašen preliv greznice'),
        ('reference/dostop-do-greznice-pod-tlakovci', 'Greznica pod tlakovci'),
        ('reference/zlomljena-mrezica-na-pipi', 'Zlomljena mrežica na pipi')]
NO_TILE = {'ciscenje-kanalizacije'}  # na domači strani brez ploščice (mreža 15 storitev + cena); povezava je v razdelku »Kje delam«
# Kanalizacija (Sebastjan 11. 12. 2026): do 60 km od Pernice; od 30 do 60 km samo delo z oceno vsaj 4 ure ali z drugo stranko v bližini isti dan
KANAL_KM = 60
KANAL_KRAJI = ['Gornja Radgona', 'Radenci', 'Murska Sobota', 'Ljutomer', 'Ormož', 'Slovenske Konjice', 'Radlje ob Dravi']
GUIDES = [('ciscenje-kanalizacije/smrad-iz-kanalizacije', 'Smrad iz kanalizacije'),
          ('ciscenje-kanalizacije/mascoba-v-kanalizaciji', 'Maščoba v kanalizaciji'),
          ('ciscenje-kanalizacije/pregled-s-kamero', 'Pregled s kamero'),
          ('ciscenje-kanalizacije/kanalizacijski-prikljucek', 'Kanalizacijski priključek'),
          ('popravilo-vrat-in-oken/okovje-winkhaus', 'Okovje Winkhaus'),
          ('popravilo-vrat-in-oken/proizvajalci', 'Proizvajalci in monterji oken in vrat')]
GUIDE_PARENTS = {'ciscenje-kanalizacije': 'Čiščenje kanalizacije', 'popravilo-vrat-in-oken': 'Vrata in okna'}
NAV = [('/#storitve', 'Storitve'), ('/reference/', 'Moja dela'), ('/cenik/', 'Cenik'), ('/o-meni/', 'O meni'), ('/ocena/', 'Ocenite me'), ('/kontakt/', 'Kontakt')]

PHOTOS = json.loads((ROOT / 'photos.json').read_text(encoding='utf-8'))
LISTS = json.loads((ROOT / 'content' / 'seznami.json').read_text(encoding='utf-8'))
PREVIEW = os.environ.get('PREVIEW') == '1'  # PREVIEW=1 zgradi tudi osnutke seznamov (samo za pregled, ne objavljaj)
KK = 'kaj-kupiti'
_kk_file = ROOT / 'content' / 'kje-kupiti.json'
KJE_KUPITI = json.loads(_kk_file.read_text(encoding='utf-8')) if _kk_file.exists() else {'trgovine': [], 'postavke': {}, 'seznami': {}}


def shop_links(slug, ime):
    """Povezave na izbrane izdelke v trgovinah (brez cen) za postavko seznama."""
    out = []
    for pid in KJE_KUPITI.get('seznami', {}).get(slug, {}).get(ime, []):
        post = KJE_KUPITI['postavke'].get(pid, {})
        for t in KJE_KUPITI['trgovine']:
            x = post.get(t['id'])
            if x and x.get('url'):
                out.append({'trgovina': t['ime'], 'url': x['url'], 'izdelek': x.get('izdelek', ''),
                            'vrsta': post.get('vrsta', 'izdelek'), 'oznaka': post.get('oznaka', '')})
    return out


def shop_html(slug, ime):
    links = shop_links(slug, ime)
    if not links:
        return ''
    groups = {}
    for x in links:
        groups.setdefault(x['oznaka'], []).append(x)
    rows = []
    for ozn, xs in groups.items():
        parts = [f'<a href="{esc(x["url"])}" rel="noopener nofollow" target="_blank" '
                 f'title="{esc("izbira v skupini " + x["izdelek"] if x["vrsta"] == "kategorija" else x["izdelek"])}">{esc(x["trgovina"])}</a>' for x in xs]
        lead = f'{ozn[0].upper() + ozn[1:]}: ' if (ozn and len(groups) > 1) else ('Poglejte v: ' if len(groups) == 1 else 'Navadna: ' if not ozn else '')
        rows.append(f'<span class="shops">{lead}{" · ".join(parts)}</span>')
    return ''.join(rows)



def lists_visible():
    return [l for l in LISTS['lists'] if l['status'] == 'objavljeno' or PREVIEW]
PMETA = json.loads((ROOT / 'photos_meta.json').read_text(encoding='utf-8'))
PORTRAIT = {'alt': 'Sebastjan Stjepanović, hišni mojster', 'sizes': [(240, 300), (480, 600), (810, 1012)]}
PORTRAIT_URL = SITE + '/static/img/sebastjan-stjepanovic-960.webp'
_used = []  # fotografije, uporabljene na trenutni strani (za JSON-LD in og:image)


def img_url(slug, w):
    return f'/static/img/dela/{slug}-{w}.webp'


def figure(slug, sizes='(max-width: 640px) 50vw, (max-width: 960px) 33vw, 260px', cls='ph'):
    ph, m = PHOTOS['photos'][slug], PMETA[slug]['sizes']
    if slug not in _used:
        _used.append(slug)
    srcset = ', '.join(f'{img_url(slug, w)} {m[w][0]}w' for w in ('480', '960', '1600'))
    w, h = m['960']
    return (f'<figure class="{cls}"><a href="{img_url(slug, 1600)}" target="_blank" rel="noopener">'
            f'<img src="{img_url(slug, 960)}" srcset="{srcset}" sizes="{sizes}" width="{w}" height="{h}" '
            f'loading="lazy" decoding="async" alt="{esc(ph["alt"])}"></a><figcaption>{ph["cap"]}</figcaption></figure>')


def gallery(key):
    items = PHOTOS['galleries'][key]
    n = len(items)
    cols = 1 if n == 1 else 2 if n in (2, 4) else 3
    sizes = {1: '(max-width: 640px) 100vw, 420px', 2: '(max-width: 640px) 50vw, 340px', 3: '(max-width: 640px) 50vw, (max-width: 960px) 33vw, 260px'}[cols]
    return f'<div class="gallery g{cols}">' + ''.join(figure(sl, sizes) for sl in items) + '</div>'


def portrait(cls='portrait', sizes='(max-width: 640px) 60vw, 300px', eager=False):
    srcset = ', '.join(f'/static/img/sebastjan-stjepanovic-{w if w != 810 else 960}.webp {w}w' for w, _ in PORTRAIT['sizes'])
    return (f'<img class="{cls}" src="/static/img/sebastjan-stjepanovic-480.webp" srcset="{srcset}" sizes="{sizes}" '
            f'width="480" height="600" {"" if eager else "loading=\"lazy\" "}decoding="async" alt="{PORTRAIT["alt"]}">')


def asset_v(url):
    """Različica datoteke = kratek hash vsebine, da obiskovalci po spremembi takoj dobijo novo CSS/JS (predpomnilnik 30 dni)."""
    f = ROOT / url.lstrip('/').split('?')[0]
    return hashlib.md5(f.read_bytes()).hexdigest()[:10] if f.exists() else TODAY


def versioned(body):
    return re.sub(r'(/static/[\w./-]+)\?v=\{\{V\}\}', lambda m: f'{m.group(1)}?v={asset_v(m.group(1))}', body)


def video_cards_html(ids):
    xs = [x for i in ids.split(',') for x in VIDEOS if x['key'] == i.strip()]
    return ('<ul class="list-cards video-cards">' + ''.join(
        f'<li><a href="{x["watch"]}"><img src="{video_thumb(x["v"])}" alt="" width="480" height="360" loading="lazy">'
        f'<strong>{esc(x["v"]["name"])}</strong><span>Video, {yt_time(x["v"]["seconds"])} · {sl_date(iso_dt(x["v"]["upload_date"])[:10])}</span></a></li>'
        for x in xs) + '</ul>') if xs else ''


def expand(body):
    body = versioned(body)
    body = re.sub(r'\{\{VIDEOKARTICE:([\w,-]+)\}\}', lambda m: video_cards_html(m.group(1)), body)
    body = re.sub(r'\{\{GALERIJA:([\w-]+)\}\}', lambda m: gallery(m.group(1)), body)
    body = re.sub(r'\{\{FOTO:([\w-]+)\}\}', lambda m: figure(m.group(1), '(max-width: 640px) 100vw, 420px', 'ph ph-single'), body)
    return body.replace('{{PORTRET}}', portrait()).replace('{{V}}', TODAY)


def yt_time(sec):
    return f'{sec // 60}:{sec % 60:02d}'


def video_html(v, watch=None):
    """YouTube video (youtube-nocookie) in seznam poglavij s povezavami na čas v videu.
    Video na lastnem strežniku: 'src' (+ 'poster', 'width', 'height') namesto 'youtube_id'.
    watch: pot do lastne strani videa (/video/…/), če video na tej strani ni glavna vsebina."""
    wl = f' <a href="{watch}">Celoten video s povzetkom</a>.' if watch else ''
    if v and v.get('src'):
        return (f'<figure class="video video-own"><video controls playsinline preload="none" poster="{v["poster"]}" '
                f'width="{v.get("width", 720)}" height="{v.get("height", 1280)}"><source src="{v["src"]}" type="video/mp4"></video>'
                f'<figcaption>{esc(v["name"])} ({yt_time(v["seconds"])}).{wl}</figcaption></figure>')
    if not v or not v.get('youtube_id'):
        return ''
    vid = v['youtube_id']
    chap = ''.join(f'<li><a href="https://www.youtube.com/watch?v={vid}&amp;t={c[0]}s" target="_blank" rel="noopener">'
                   f'<time>{yt_time(c[0])}</time></a> {esc(c[1])}</li>' for c in v.get('chapters', []))
    cls = 'video video-vertical' if v.get('vertical') else 'video'
    return (f'<figure class="{cls}"><div class="video-frame"><iframe src="https://www.youtube-nocookie.com/embed/{vid}" '
            f'title="{esc(v["name"])}" loading="lazy" allow="accelerometer; encrypted-media; gyroscope; picture-in-picture; web-share" '
            f'referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe></div>'
            f'<figcaption>{esc(v["name"])} ({yt_time(v["seconds"])}). <a href="https://www.youtube.com/watch?v={vid}" target="_blank" rel="noopener">Odpri na YouTubu</a>.{wl}</figcaption></figure>'
            + (f'<h3>Vsebina videa</h3><ol class="chapters">{chap}</ol>' if chap else ''))


def video_list(meta):
    """'video' je lahko en slovar ali seznam slovarjev (več videov na eni strani)."""
    v = meta.get('video')
    return v if isinstance(v, list) else ([v] if v else [])


def video_anchor(i):
    return '#video' if i == 0 else f'#video-{i + 1}'


VIDEO_HUB = '/video/'
WATCH = {}    # ključ videa (youtube_id ali src) → pot do strani, kjer je video glavna vsebina
VIDEOS = []   # vsi videi na strani: {'v', 'key', 'watch', 'page', 'name', 'crumb', 'desc', 'anchor', 'own', 'src_name'}


def video_key(v):
    return v.get('youtube_id') or v.get('src')


def slugify(t, n=70):
    t = t.lower().translate(str.maketrans('čćšžđ', 'ccszd'))
    t = re.sub(r'[^a-z0-9]+', '-', t).strip('-')
    if len(t) > n:
        t = t[:n].rsplit('-', 1)[0]
    return t


def collect_videos():
    """Pred gradnjo poišče vse videe v content/*.html. Google video indeksira samo na strani, kjer je video glavna vsebina
    (»Video isn't on a watch page«), zato vsak video s strani storitve dobi svojo stran /video/<ime>/.
    Videi na zgodbah (reference/…) so že glavna vsebina strani – ti ostanejo tam."""
    WATCH.clear(); VIDEOS.clear()
    srcs = ([(f'/{x[0]}/', x[0], x[1]) for x in SERVICES + AREAS] + [(f'/{x[0]}/', x[0], x[1]) for x in OTHER]
            + [(FORM, 'povprasevanje', 'Posnemite video')] + [(f'/{s}/', s.replace('/', '__'), t) for s, t in REFS if '/' in s])
    used = set()
    for path, name, crumb in sorted(srcs, key=lambda x: not x[0].startswith('/reference/')):
        meta, body = read(name)
        if not meta:
            continue
        for i, v in enumerate(video_list(meta)):
            key = video_key(v)
            if not key or key in WATCH:
                continue
            own = path.startswith('/reference/') and len(video_list(meta)) == 1
            ph = '{{VIDEO}}' if i == 0 else '{{VIDEO%d}}' % (i + 1)
            pos = body.find(ph)
            ids = re.findall(r'id="([^"]+)"', body[:pos]) if pos > 0 else []
            anchor = f'#{ids[-1]}' if ids else ''
            if own:
                watch = path
            else:
                sl = v.get('watch') or slugify(v['name'])
                while sl in used:
                    sl += '-2'
                used.add(sl)
                watch = f'{VIDEO_HUB}{sl}/'
            WATCH[key] = watch
            VIDEOS.append({'v': v, 'key': key, 'watch': watch, 'page': path, 'anchor': anchor, 'own': own, 'src_name': name,
                           'crumb': meta.get('crumb', crumb), 'desc': meta.get('description', '')})
    VIDEOS.sort(key=lambda x: iso_dt(x['v']['upload_date']), reverse=True)


def short_text(t, n):
    """Skrajša besedilo na največ n znakov na meji stavka ali besede (za title in meta description)."""
    t = re.sub(r'\s+', ' ', t).strip()
    if len(t) <= n:
        return t
    cut = t[:n - 2]
    i = cut.rfind('. ')
    if i >= n * 0.55:
        return cut[:i + 1]
    return cut[:cut.rfind(' ')].rstrip(',;:–-') + ' …'


def video_thumb(v):
    return f'https://i.ytimg.com/vi/{v["youtube_id"]}/hqdefault.jpg' if v.get('youtube_id') else v.get('poster', '')


def iso_dt(d):
    """Google (VideoObject.uploadDate, video sitemap) zahteva datum s časom in časovnim pasom.
    Če je podan samo datum (LLLL-MM-DD), uporabi poldne po ljubljanskem času s pravilnim zamikom (CET/CEST)."""
    d = str(d)
    if 'T' in d:
        return d
    from zoneinfo import ZoneInfo
    return datetime.fromisoformat(d + 'T12:00:00').replace(tzinfo=ZoneInfo('Europe/Ljubljana')).isoformat()


LD_DATETIME_KEYS = ('datePublished', 'dateModified', 'dateCreated', 'uploadDate')


def ld_datetimes(x):
    """Google pri ProfilePage, Article, ImageObject … zahteva datum s časom in časovnim pasom (ISO 8601),
    sicer GSC javi »Invalid datetime value«. Samo datume (LLLL-MM-DD) v teh poljih pretvori z iso_dt."""
    if isinstance(x, list):
        return [ld_datetimes(i) for i in x]
    if isinstance(x, dict):
        return {k: (iso_dt(v) if k in LD_DATETIME_KEYS and isinstance(v, str) and re.fullmatch(r'\d{4}-\d{2}-\d{2}', v) else ld_datetimes(v))
                for k, v in x.items()}
    return x


def video_ld(v, page_url, i=0):
    if v and v.get('src'):
        out = {'@type': 'VideoObject', '@id': page_url + video_anchor(i), 'name': v['name'], 'description': v['description'],
               'thumbnailUrl': SITE + v['poster'], 'contentUrl': SITE + v['src'], 'uploadDate': iso_dt(v['upload_date']),
               'duration': f'PT{v["seconds"] // 60}M{v["seconds"] % 60}S', 'inLanguage': 'sl-SI',
               'width': v.get('width', 720), 'height': v.get('height', 1280), 'publisher': {'@id': BIZ_ID}}
        if v.get('transcript'):
            out['transcript'] = v['transcript']
        if v.get('youtube_short'):
            out['sameAs'] = f'https://www.youtube.com/shorts/{v["youtube_short"]}'
        return out
    if not v or not v.get('youtube_id'):
        return None
    vid = v['youtube_id']
    watch = f'https://www.youtube.com/watch?v={vid}'
    out = {'@type': 'VideoObject', '@id': page_url + video_anchor(i), 'name': v['name'], 'description': v['description'],
           'thumbnailUrl': [f'https://i.ytimg.com/vi/{vid}/maxresdefault.jpg', f'https://i.ytimg.com/vi/{vid}/hqdefault.jpg'],
           'uploadDate': iso_dt(v['upload_date']), 'duration': f'PT{v["seconds"] // 60}M{v["seconds"] % 60}S',
           'embedUrl': f'https://www.youtube-nocookie.com/embed/{vid}', 'url': watch, 'inLanguage': 'sl-SI',
           'creator': {'@id': PERSON_ID}, 'publisher': {'@id': BIZ_ID}}
    if v.get('transcript'):
        out['transcript'] = v['transcript']
    ch = v.get('chapters', [])
    if ch:
        out['hasPart'] = [{'@type': 'Clip', 'name': c[1], 'startOffset': c[0],
                           'endOffset': ch[i + 1][0] if i + 1 < len(ch) else v['seconds'], 'url': f'{watch}&t={c[0]}s'}
                          for i, c in enumerate(ch)]
    return out


def video_sitemap(v):
    """Video oznake za sitemap.xml (Google video sitemap): YouTube prek player_loc, lastni video prek content_loc."""
    x = lambda t: esc(re.sub(r'\s+', ' ', str(t)).strip())
    if v.get('src'):
        thumb, loc = SITE + v['poster'], f'<video:content_loc>{x(SITE + v["src"])}</video:content_loc>'
    elif v.get('youtube_id'):
        vid = v['youtube_id']
        thumb, loc = f'https://i.ytimg.com/vi/{vid}/hqdefault.jpg', f'<video:player_loc>https://www.youtube-nocookie.com/embed/{vid}</video:player_loc>'
    else:
        return ''
    return ('<video:video>'
            f'<video:thumbnail_loc>{x(thumb)}</video:thumbnail_loc><video:title>{x(v["name"])[:100]}</video:title>'
            f'<video:description>{x(v["description"])[:2048]}</video:description>{loc}'
            f'<video:duration>{int(v["seconds"])}</video:duration><video:publication_date>{iso_dt(v["upload_date"])}</video:publication_date>'
            f'<video:family_friendly>yes</video:family_friendly><video:requires_subscription>no</video:requires_subscription>'
            f'<video:uploader info="{SITE}/o-meni/">{x(PERSON["name"])}</video:uploader><video:live>no</video:live>'
            '</video:video>')


IMG_LICENSE = {'copyrightNotice': '© Sebastjan Stjepanović', 'license': SITE + '/zasebnost/#fotografije',
               'acquireLicensePage': SITE + '/kontakt/'}


def og_image(url, alt):
    """JPEG različica (največ 1200 px) za predogled povezave v Viberju, WhatsAppu, Messengerju …, ki WebP ne prikažejo vsi."""
    from PIL import Image
    rel = url.replace(SITE, '')
    name = Path(rel).stem.replace('-1600', '').replace('-960', '') + '.jpg'
    dst = OUT / 'static' / 'img' / 'og' / name
    if not dst.exists():
        dst.parent.mkdir(parents=True, exist_ok=True)
        im = Image.open(ROOT / rel.lstrip('/')).convert('RGB')
        im.thumbnail((1200, 1200))
        im.save(dst, 'JPEG', quality=82, optimize=True, progressive=True)
    with Image.open(dst) as im:
        w, h = im.size
    return {'url': f'{SITE}/static/img/og/{name}', 'w': w, 'h': h, 'alt': alt}


def images_ld():
    out = []
    for sl in _used:
        ph, m = PHOTOS['photos'][sl], PMETA[sl]
        out.append({'@type': 'ImageObject', '@id': f'{SITE}{img_url(sl, 1600)}#slika', 'contentUrl': SITE + img_url(sl, 1600),
                    'thumbnailUrl': SITE + img_url(sl, 480), 'width': m['sizes']['1600'][0], 'height': m['sizes']['1600'][1],
                    'caption': re.sub(r'<[^>]+>', '', ph['cap']), 'description': ph['alt'], 'dateCreated': m['date'],
                    'creator': {'@id': PERSON_ID}, 'copyrightHolder': {'@id': PERSON_ID}, 'creditText': PERSON['name'],
                    **IMG_LICENSE})
    return out

S = 'fill="none" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"'
ICONS = {
    'tiles': f'<svg viewBox="0 0 24 24" {S}><rect x="3" y="3" width="8" height="8"/><rect x="13" y="3" width="8" height="8"/><rect x="3" y="13" width="8" height="8"/><rect x="13" y="13" width="8" height="8"/></svg>',
    'drop': f'<svg viewBox="0 0 24 24" {S}><path d="M12 3c3 4 5 6.6 5 9.2a5 5 0 0 1-10 0C7 9.6 9 7 12 3z"/><path d="M3 21c2-1.2 4-1.2 6 0s4 1.2 6 0 4-1.2 6 0"/></svg>',
    'drain': f'<svg viewBox="0 0 24 24" {S}><circle cx="12" cy="12" r="8.5"/><path d="M8.5 8h7M7 11h10M7 14h10M8.5 17h7"/></svg>',
    'boiler': f'<svg viewBox="0 0 24 24" {S}><rect x="6" y="2.5" width="12" height="16" rx="4"/><circle cx="12" cy="8" r="1.8"/><path d="M10 12.5h4M10 18.5v3M14 18.5v3"/></svg>',
    'tap': f'<svg viewBox="0 0 24 24" {S}><path d="M3 8v6"/><path d="M3 10h10a4 4 0 0 1 4 4v1"/><path d="M8 10V6h5"/><path d="M17 18.5v.5M17 21.5v.5"/></svg>',
    'oven': f'<svg viewBox="0 0 24 24" {S}><rect x="4" y="3" width="16" height="18" rx="1"/><path d="M4 8h16"/><path d="M7.5 5.5h.01M10.5 5.5h.01"/><rect x="7" y="11" width="10" height="7"/></svg>',
    'bulb': f'<svg viewBox="0 0 24 24" {S}><path d="M9.5 18h5M10.5 21h3"/><path d="M12 3a6 6 0 0 0-3.4 10.9c.6.5.9 1.2.9 2V16h5v-.1c0-.8.3-1.5.9-2A6 6 0 0 0 12 3z"/></svg>',
    'door': f'<svg viewBox="0 0 24 24" {S}><path d="M6 21V3h12v18"/><path d="M3 21h18"/><path d="M15 12h.01"/></svg>',
    'saw': f'<svg viewBox="0 0 24 24" {S}><path d="M3 17L17 3l4 4L7 21H3z"/><path d="M6.5 13.5l1.5 1.5M9.5 10.5l1.5 1.5M12.5 7.5l1.5 1.5"/></svg>',
    'trowel': f'<svg viewBox="0 0 24 24" {S}><path d="M10 14l9-9v9h-9z"/><path d="M10 14l-2 2"/><path d="M8 16l-4.5 4.5"/></svg>',
    'brick': f'<svg viewBox="0 0 24 24" {S}><rect x="3" y="5" width="18" height="14"/><path d="M3 9.7h18M3 14.3h18M9 5v4.7M15 5v4.7M6 9.7v4.6M12 9.7v4.6M18 9.7v4.6M9 14.3V19M15 14.3V19"/></svg>',
    'mirror': f'<svg viewBox="0 0 24 24" {S}><rect x="6" y="3" width="12" height="11" rx="5.5"/><path d="M9.5 7.5l2-2M10 10.5l4-4"/><path d="M4 17h16v4H4z"/><path d="M12 17v4"/></svg>',
    'tv': f'<svg viewBox="0 0 24 24" {S}><rect x="3" y="5" width="18" height="12" rx="1"/><path d="M9 21h6M12 17v4"/><path d="M1.5 9v4M22.5 9v4"/></svg>',
    'roller': f'<svg viewBox="0 0 24 24" {S}><rect x="3" y="3" width="15" height="6" rx="1"/><path d="M18 6h3v5h-9v3"/><rect x="10.5" y="14" width="3" height="7" rx="1"/></svg>',
    'floor': f'<svg viewBox="0 0 24 24" {S}><path d="M3 8h18M3 13h18M3 18h18M3 3h18v18H3z"/><path d="M9 3v5M15 8v5M7 13v5M17 18v3"/></svg>',
    'wifi': f'<svg viewBox="0 0 24 24" {S}><path d="M2.5 9a14 14 0 0 1 19 0"/><path d="M5.5 12.5a9.5 9.5 0 0 1 13 0"/><path d="M8.7 16a5 5 0 0 1 6.6 0"/><path d="M12 19.5h.01"/></svg>',
    'box': f'<svg viewBox="0 0 24 24" {S}><path d="M3 7.5 12 3l9 4.5v9L12 21l-9-4.5z"/><path d="M3 7.5 12 12l9-4.5M12 12v9"/></svg>',
    'grass': f'<svg viewBox="0 0 24 24" {S}><path d="M3 21h18"/><path d="M5 21c0-5 1-8 3-11M8 21c0-4 .5-7 2-9M12 21V9M16 21c0-4-.5-7-2-9M19 21c0-5-1-8-3-11"/></svg>',
    'tools': f'<svg viewBox="0 0 24 24" {S}><path d="M14.5 5.5a4 4 0 0 0-5 5L4 16v4h4l5.5-5.5a4 4 0 0 0 5-5l-2.5 2.5-2.5-.5-.5-2.5z"/><path d="M4 4h5M4 7h3"/></svg>',
    'phone': '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><path d="M6.6 3h3l1.5 4.5-2 1.5a12 12 0 0 0 6 6l1.5-2 4.5 1.5v3a2 2 0 0 1-2 2A17 17 0 0 1 4.5 5a2 2 0 0 1 2-2z"/></svg>',
}


def esc(s):
    return html.escape(s, quote=True)


def call_btn(cls='call'):
    return f'<a class="{cls}" href="tel:{BIZ["phone_e164"]}">{ICONS["phone"]}<span><span class="cb-lbl">Pokličite </span>{BIZ["phone"]}</span></a>'


ICONS_STAR = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linejoin="round" aria-hidden="true" focusable="false"><path d="M12 3l2.7 5.6 6.1.8-4.5 4.2 1.1 6.1L12 16.8 6.6 19.7l1.1-6.1L3.2 9.4l6.1-.8z"/></svg>'
CAM = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false"><rect x="2.5" y="6" width="13.5" height="12" rx="2"/><path d="M16 10.5 21.5 7.5v9L16 13.5"/></svg>'


def sms_btn():
    # nekoč SMS, zdaj obrazec: fotografija, video, glas ali opis (SMS ostane na /kontakt/ in v spodnji vrstici)
    return f'<a class="btn-plain pv-cta" href="{FORM}">{CAM}Posnemite video težave</a>'


AUDIENCE = {'@type': 'PeopleAudience', 'audienceType': 'Posamezniki in gospodinjstva'}


def hour_price():
    return {'@type': 'UnitPriceSpecification', 'price': '35', 'priceCurrency': 'EUR', 'unitCode': 'HUR', 'unitText': 'ura',
            'eligibleQuantity': {'@type': 'QuantitativeValue', 'minValue': 1, 'unitCode': 'HUR'},
            'description': 'Čas se šteje od prihoda k stranki. Prva ura se obračuna v celoti, vsaka naslednja na minuto natančno. '
                           'Prevoz vključen. Dela od ponedeljka do petka, od 6. do 18. ure. Potrošni material vključen; material kupi stranka, '
                           'posebne dele po oznaki naroči mojster in jih zaračuna po računu dobavitelja brez pribitka. '
                           'Nadaljevanje drug dan brez nove prve ure. '
                           'DDV ni obračunan (mali davčni zavezanec), cena je končna.'}


def person_ld():
    d = {
        '@type': 'Person',
        '@id': PERSON_ID,
        'name': PERSON['name'],
        'givenName': 'Sebastjan',
        'familyName': 'Stjepanović',
        'jobTitle': PERSON['job'],
        'description': PERSON['bio'] + ' Po izobrazbi univerzitetni diplomirani ekonomist.',
        'url': SITE + '/o-meni/',
        'image': {'@type': 'ImageObject', 'url': PORTRAIT_URL, 'contentUrl': PORTRAIT_URL, 'width': 810, 'height': 1012, 'caption': PORTRAIT['alt'],
                  'creator': {'@id': PERSON_ID}, 'copyrightHolder': {'@id': PERSON_ID}, 'creditText': PERSON['name'], **IMG_LICENSE},
        'worksFor': {'@id': BIZ_ID},
        'knowsAbout': [s[1] for s in SERVICES] + ['Hišna popravila', 'Vzdrževanje stanovanj in hiš'],
        'knowsLanguage': ['sl', 'de'],
        'hasOccupation': {'@type': 'Occupation', 'name': 'Hišni mojster', 'occupationLocation': [{'@type': 'City', 'name': c} for c in CITIES[:4]],
                          'skills': ', '.join(s[1] for s in SERVICES)},
        'hasCredential': {'@type': 'EducationalOccupationalCredential', 'credentialCategory': 'degree',
                          'name': 'Univerzitetni diplomirani ekonomist'},
    }
    person_same = [u for u in BIZ['same_as'] if 'google.com/maps' not in u]  # Google profil je podjetje, ne oseba
    if person_same:
        d['sameAs'] = person_same
    return d


def business_ld():
    d = {
        '@type': 'HomeAndConstructionBusiness',
        '@id': BIZ_ID,
        'name': BIZ['short'],
        'alternateName': [f'{BIZ["person"]} – {BIZ["name"]}', BIZ['name']],
        'legalName': BIZ['legal'],
        'taxID': BIZ['ds'],
        'vatID': 'SI' + BIZ['ds'],
        'identifier': {'@type': 'PropertyValue', 'propertyID': 'Matična številka (AJPES)', 'value': BIZ['ms']},
        'description': 'Hišni mojster za Maribor, Lenart, Ptuj in Slovensko Bistrico z okolico. En mojster namesto desetih: več drobnih popravil v enem obisku. Keramika, laminat in talne obloge, '
                       'fuge in silikon, odtoki, čiščenje kanalizacije in pregled s kamero (do 60 km od Pernice), kopalniška oprema, pleskanje in kitanje, priklop aparatov, montaža TV in polic, '
                       'modemi in pametni termostati, vrata in okna, tesarska dela in pohištvo, manjše selitve in prenosi, pomoč kot druga roka, košnja, obrezovanje žive meje in urejanje okolice. '
                       '35 € na uro, prevoz vključen; prva ura se obračuna v celoti, nato na minuto natančno; '
                       'če okvare ne more odpraviti (tudi če dela ni mogoče dobiti ali gre za delo z obrtnim dovoljenjem), stranka ne plača nič; če se stranka odloči, da popravila, ki je mogoče, ne nadaljuje, ali ne želi kupiti potrebnega dela, plača porabljeni čas. Plačilo z gotovino na mestu. '
                       'Dela samo za posameznike in gospodinjstva. Termina se drži; brez predplačila; račun za vsako delo; '
                       'če kaj ni prav, popravi brezplačno; dela od ponedeljka do petka od 6. do 18. ure; material kupi stranka po njegovem nasvetu; posebne dele, ki jih je treba izbrati po oznaki in merah, naroči sam, stranka mu znesek vrne ob obisku po računu dobavitelja, brez pribitka.',
        'slogan': 'Če ne popravim, ne plačate nič.',
        'knowsLanguage': ['sl', 'de'],
        'url': SITE + '/',
        'image': PORTRAIT_URL,
        'logo': {'@type': 'ImageObject', '@id': SITE + '/#logo', 'url': SITE + '/static/img/logo-google.png', 'contentUrl': SITE + '/static/img/logo-google.png', 'width': 720, 'height': 720, 'caption': BIZ['short']},
        'telephone': BIZ['phone_e164'],
        'email': BIZ['email'],
        'priceRange': '35 € na uro',
        'currenciesAccepted': 'EUR',
        'paymentAccepted': 'Gotovina',
        'founder': {'@id': PERSON_ID},
        'employee': {'@id': PERSON_ID},
        'contactPoint': {'@type': 'ContactPoint', 'contactType': 'customer service', 'telephone': BIZ['phone_e164'],
                         'email': BIZ['email'], 'availableLanguage': ['sl', 'de'], 'areaServed': 'SI'},
        'areaServed': [{'@type': 'City', 'name': n} for n in CITIES],
        'knowsAbout': [s[1] for s in SERVICES],
        'potentialAction': [
            {'@type': 'CommunicateAction', 'name': 'Pošlji povpraševanje s fotografijo, videom, glasom ali opisom',
             'target': {'@type': 'EntryPoint', 'urlTemplate': SITE + FORM, 'inLanguage': 'sl',
                        'actionPlatform': ['https://schema.org/MobileWebPlatform', 'https://schema.org/DesktopWebPlatform']}},
            {'@type': 'CommunicateAction', 'name': 'Povpraševanje za agente UI (JSON)',
             'description': 'POST JSON na ' + SITE + '/api/povprasevanje.php; opis: ' + SITE + '/openapi.json. '
                            'Obvezno: telefon in soglasje_stranke: true. Termin ni potrjen, dokler ga osebno ne potrdi Sebastjan.',
             'target': {'@type': 'EntryPoint', 'urlTemplate': SITE + '/api/povprasevanje.php', 'httpMethod': 'POST',
                        'contentType': 'application/json', 'encodingType': 'application/json'}},
        ],
        'hasOfferCatalog': {'@type': 'OfferCatalog', 'name': 'Storitve hišnega mojstra', 'itemListElement': [
            {'@type': 'Offer', 'itemOffered': {'@type': 'Service', 'name': t, 'url': f'{SITE}/{sl}/', 'audience': AUDIENCE},
             'priceSpecification': hour_price(), 'acceptedPaymentMethod': 'http://purl.org/goodrelations/v1#Cash'}
            for sl, t, _ in SERVICES]},
    }
    if BIZ['same_as']:
        d['sameAs'] = BIZ['same_as']
    if BIZ.get('maps'):
        d['hasMap'] = BIZ['maps']
    if BIZ.get('hours'):
        h = BIZ['hours']
        d['openingHoursSpecification'] = [{'@type': 'OpeningHoursSpecification', 'dayOfWeek': h['days'], 'opens': h['opens'], 'closes': h['closes']}]
    if BIZ['address']:
        d['address'] = {'@type': 'PostalAddress', 'addressCountry': 'SI', 'addressRegion': 'Podravska', **BIZ['address']}
        d['geo'] = {'@type': 'GeoCoordinates', 'latitude': BIZ['geo'][0], 'longitude': BIZ['geo'][1]}
    return d


def git_dates(name):
    f = f'content/{name}' if '.' in name else f'content/{name}.html'
    try:
        log = subprocess.run(['git', 'log', '--follow', '--format=%cs', '--', f], cwd=ROOT, capture_output=True, text=True).stdout.split()
        dirty = subprocess.run(['git', 'status', '--porcelain', '--', f], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    except OSError:
        return TODAY, TODAY
    if not log:
        return TODAY, TODAY
    return log[-1], (TODAY if dirty else log[0])


def sl_date(iso):
    y, m, d = iso.split('-')
    return f'{int(d)}. {int(m)}. {y}'


def author_box(modified):
    return f'''<aside class="author" aria-label="Avtor">
  <img class="avatar" src="/static/img/sebastjan-avatar-160.webp" width="80" height="80" loading="lazy" decoding="async" alt="{PERSON["name"]}, hišni mojster">
  <div>
  <p><strong>Avtor: <a href="/o-meni/">{PERSON["name"]}</a></strong>, samouk hišni mojster z več kot 30 leti izkušenj v rokodelstvu. Dela, ki jih opisujem, opravljam na domovih strank v Mariboru, Slovenskih goricah, na Ptuju in v Slovenski Bistrici.</p>
  <p class="updated">Posodobljeno: <time datetime="{modified}">{sl_date(modified)}</time></p>
  </div>
</aside>'''


def faq_ld(body):
    qs = re.findall(r'<details>\s*<summary>(.*?)</summary>(.*?)</details>', body, re.S)
    if not qs:
        return None
    strip = lambda t: re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', t)).strip()
    return {'@type': 'FAQPage', 'mainEntity': [
        {'@type': 'Question', 'name': strip(q), 'acceptedAnswer': {'@type': 'Answer', 'text': strip(a)}} for q, a in qs]}


def header(current):
    links = ''.join(
        f'<li><a href="{h}"{" aria-current=\"page\"" if h == current else ""}>{t}</a></li>' for h, t in NAV)
    return f'''<a class="skip" href="#vsebina">Na vsebino</a>
<header class="site-head">
  <div class="wrap">
    <a class="brand" href="/"><svg class="brand-mark" viewBox="0 0 64 64" width="38" height="38" aria-hidden="true" focusable="false"><path d="M8 29 L32 8 L56 29 V56 H8 Z" fill="none" stroke="#16232B" stroke-width="5" stroke-linejoin="round"/><path d="M19 38 L28 47 L51 19" fill="none" stroke="#16232B" stroke-width="11" stroke-linecap="round" stroke-linejoin="round"/><path d="M19 38 L28 47 L51 19" fill="none" stroke="#F2C21B" stroke-width="5.5" stroke-linecap="round" stroke-linejoin="round"/></svg><span class="brand-t"><b>Popravim vse</b><span>Sebastjan, hišni mojster</span></span></a>
    <nav class="nav" aria-label="Glavni meni">
      <ul>{links}</ul>
      <a class="call small" href="tel:{BIZ["phone_e164"]}">{ICONS["phone"]}{BIZ["phone"]}</a>
      <details class="menu"><summary>Meni</summary><ul>{links}</ul></details>
    </nav>
  </div>
</header>
<script>(function(){{var m=document.querySelector('details.menu');if(!m)return;m.addEventListener('click',function(e){{if(e.target.closest('a'))m.open=false}});document.addEventListener('click',function(e){{if(m.open&&!m.contains(e.target))m.open=false}});document.addEventListener('keydown',function(e){{if(e.key==='Escape'&&m.open){{m.open=false;m.querySelector('summary').focus()}}}})}})();</script>'''


def footer():
    svc = ''.join(f'<li><a href="/{s}/">{t}</a></li>' for s, t, _ in SERVICES)
    ar = ''.join(f'<li><a href="/{s}/">{t}</a></li>' for s, t, _ in AREAS)
    return f'''<footer class="site-foot">
  <div class="wrap">
    <div>
      <h2>Popravim vse</h2>
      <p>Hišni mojster za Maribor, Lenart, Ptuj in Slovensko Bistrico z okolico.</p>
      <p><a href="tel:{BIZ["phone_e164"]}">{BIZ["phone"]}</a><br><a href="mailto:{BIZ["email"]}">{BIZ["email"]}</a></p>
    </div>
    <div><h2>Storitve</h2><ul>{svc}</ul></div>
    <div><h2>Območje</h2><ul>{ar}</ul></div>
    <div><h2>Več</h2><ul><li><a href="/reference/">Moja dela</a></li><li><a href="/cenik/">Cenik</a></li>{'<li><a href="/kaj-kupiti/">Kaj kupiti</a></li>' if lists_visible() else ''}<li><a href="/pred-obiskom/">Priprava na obisk</a></li><li><a href="/o-meni/">O meni</a></li><li><a href="{FORM}">Posnemite video</a></li><li><a href="{VIDEO_HUB}">Videi popravil</a></li><li><a href="https://www.youtube.com/@popravimvse" target="_blank" rel="me noopener">YouTube: @popravimvse</a></li><li><a href="/kontakt/">Kontakt</a></li><li><a href="/ocena/">Ocenite moje delo</a></li><li><a href="/zasebnost/">Zasebnost</a></li><li><a href="/piskotki/">Piškotki</a></li>{'<li><button type="button" class="link" data-privolitev>Nastavitve piškotkov</button></li>' if GA4_ID else ''}</ul></div>
    <p class="legal">{BIZ["legal"]}, sedež: {BIZ["seat"]}, matična številka {BIZ["ms"]}, davčna številka {BIZ["ds"]}. Delam iz Pernice pri Mariboru. Urna postavka {BIZ["rate"]}, prevoz vključen. Če popravila ne morem opraviti, ne plačate nič (<a href="/cenik/#jamstvo">kdaj velja</a>). DDV ne obračunavam (mali davčni zavezanec).</p>
  </div>
</footer>
<div class="callbar">{call_btn('call')}<a class="btn-plain sms" href="{FORM}" aria-label="Video: posnemite težavo">{CAM}Video</a></div>'''


def privolitev_box():
    """Okvir z izbiro na /piskotki/: stanje in gumb (deluje z privolitev.js); brez GA4_ID samo obvestilo."""
    if not GA4_ID:
        return '<div class="privolitev-box"><p>Ta stran trenutno ne meri obiskov in ne uporablja piškotkov Google Analytics. Ko bo merjenje vključeno, vas bo stran najprej vprašala za dovoljenje.</p></div>'
    return ('<div class="privolitev-box"><p>Trenutno stanje: <strong id="privolitev-stanje">za prikaz stanja je potreben JavaScript</strong>.</p>'
            '<button type="button" data-privolitev>Spremeni izbiro</button></div>')


def klepet_tag(meta, path):
    """Pomočnik »Poskusite sami« samo tam, kamor ljudje pridejo po nasvet: reference (in strani z "pomocnik": true).
    Na domači strani, storitvah, ceniku in lokalnih straneh bi tekmoval z gumbom »Pokličite« (Sebastjan, 15. 11. 2026)."""
    if not (path.startswith('/reference/') or meta.get('pomocnik')):
        return ''
    return (f'<script src="/static/js/klepet.js?v={asset_v("/static/js/klepet.js")}" '
            f'data-css="/static/css/klepet.css?v={asset_v("/static/css/klepet.css")}" defer></script>')


def page(meta, main, path, extra_ld=()):
    url = SITE + path
    wp = {
        '@type': meta.get('page_type', 'WebPage'), '@id': url + '#stran', 'url': url, 'name': meta['title'],
        'description': meta['description'], 'inLanguage': 'sl-SI', 'isPartOf': {'@id': SITE + '/#splet'},
        'about': {'@id': PERSON_ID if meta.get('page_type') == 'ProfilePage' else BIZ_ID},
        'author': {'@id': PERSON_ID}, 'reviewedBy': {'@id': PERSON_ID}, 'publisher': {'@id': BIZ_ID}}
    if meta.get('published'):
        wp['datePublished'] = meta['published']
        wp['dateModified'] = meta['modified']
    if meta.get('page_type') == 'ProfilePage':
        wp['mainEntity'] = {'@id': PERSON_ID}
    if meta.get('main_entity'):
        wp['mainEntity'] = {'@id': meta['main_entity']}
    if meta.get('page_action'):
        wp['potentialAction'] = meta['page_action']
    graph = [business_ld(), person_ld(), wp,
             {'@type': 'WebSite', '@id': SITE + '/#splet', 'url': SITE + '/', 'name': 'Popravim vse', 'inLanguage': 'sl-SI',
              'publisher': {'@id': BIZ_ID}}]
    graph += [g for g in extra_ld if g]
    imgs = images_ld()
    if imgs:
        graph += imgs
        wp['primaryImageOfPage'] = {'@id': imgs[0]['@id']}
        wp['image'] = [{'@id': i['@id']} for i in imgs]
    if imgs and meta.get('page_type') != 'ProfilePage':
        og = og_image(imgs[0]['contentUrl'], imgs[0]['description'])
    else:
        og = og_image(PORTRAIT_URL, PORTRAIT['alt'])
    ld = json.dumps({'@context': 'https://schema.org', '@graph': ld_datetimes(graph)}, ensure_ascii=False)
    return f'''<!doctype html>
<html lang="sl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(meta["title"])}</title>
<meta name="description" content="{esc(meta["description"])}">
<link rel="canonical" href="{url}">
<meta property="og:type" content="website">
<meta property="og:locale" content="sl_SI">
<meta property="og:site_name" content="Popravim vse">
<meta property="og:title" content="{esc(meta["title"])}">
<meta property="og:description" content="{esc(meta["description"])}">
<meta property="og:url" content="{url}">
<meta name="author" content="{PERSON["name"]}">
<meta property="og:image" content="{og["url"]}">
<meta property="og:image:type" content="image/jpeg">
<meta property="og:image:width" content="{og["w"]}">
<meta property="og:image:height" content="{og["h"]}">
<meta property="og:image:alt" content="{esc(og["alt"])}">
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#16232B">
<link rel="icon" href="/favicon.ico" sizes="48x48">
<link rel="icon" href="/static/img/icon-192.png?v=2" sizes="192x192" type="image/png">
<link rel="icon" href="/static/img/favicon.svg?v=2" type="image/svg+xml">
<link rel="apple-touch-icon" href="/static/img/apple-touch-icon.png?v=2">
<link rel="manifest" href="/site.webmanifest">
<link rel="preload" href="/static/fonts/archivo-sl-lat.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="/static/fonts/archivo-sl-ext.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="/static/css/site.css?v={asset_v("/static/css/site.css")}">
<script type="application/ld+json">{ld}</script>
</head>
<body>
{header(meta.get("nav", ""))}
<main id="vsebina">
{main}
</main>
{footer()}
{klepet_tag(meta, path)}
{f'<script src="/static/js/privolitev.js?v={asset_v("/static/js/privolitev.js")}" data-ga="{esc(GA4_ID)}" defer></script>' if GA4_ID else ''}
</body>
</html>
<!-- zgrajeno {BUILT} -->
'''


def aside(current_slug):
    svc = ''.join(
        f'<li><a href="/{s}/"{" aria-current=\"page\"" if s == current_slug else ""}>{t}</a></li>' for s, t, _ in SERVICES)
    ar = ''.join(
        f'<li><a href="/{s}/"{" aria-current=\"page\"" if s == current_slug else ""}>{t}</a></li>' for s, t, _ in AREAS)
    return f'''<aside class="aside" aria-label="Cena in povezave">
  <div class="card">
    <span class="rate">35 € na uro</span>
    <p>Prevoz je vključen. Če popravila ne morem opraviti, ne plačate nič (<a href="/cenik/#jamstvo">kdaj velja</a>). DDV ne obračunavam (mali davčni zavezanec).</p>
    {call_btn("call small")}
  </div>
  <nav class="card" aria-label="Storitve"><h2>Storitve</h2><ul>{svc}</ul></nav>
  <nav class="card" aria-label="Območje"><h2>Območje</h2><ul>{ar}</ul></nav>
</aside>'''


def cta_band():
    return f'''<section class="cta-band">
  <div class="wrap">
    <div><h2>Opišite, kaj je treba popraviti</h2><p>Posnemite kratek video in povejte, kaj je narobe, ali pa pokličite. Okvirno oceno časa dobite vnaprej, brezplačno.</p></div>
    <div class="actions">{call_btn()}<a class="btn-plain pv-cta" href="{FORM}">{CAM}Posnemite video</a></div>
  </div>
</section>'''


def buy_box(slug):
    ls = [l for l in lists_visible() if l['service'] == slug]
    if not ls:
        return ''
    items = ''.join(f'<li><a href="/{KK}/{l["slug"]}/">{l["h1"]}</a></li>' for l in ls)
    return f'<aside class="buy-box"><h2>Kaj kupiti pred mojim prihodom</h2><p>Material kupite sami, po ceni iz trgovine. Tu je zapisano, kaj točno in koliko:</p><ul>{items}</ul></aside>'


def service_area(slug):
    cities = [{'@type': 'City', 'name': c} for c in CITIES]
    if slug != 'ciscenje-kanalizacije':
        return cities
    return [{'@type': 'GeoCircle', 'geoMidpoint': {'@type': 'GeoCoordinates', 'latitude': BIZ['geo'][0], 'longitude': BIZ['geo'][1]},
             'geoRadius': KANAL_KM * 1000, 'description': f'Do {KANAL_KM} km od Pernice pri Mariboru'}] + cities + [{'@type': 'City', 'name': c} for c in KANAL_KRAJI]


def inner(meta, body, slug, crumbs):
    body = expand(body)
    for i, v in enumerate(video_list(meta)):
        w = WATCH.get(video_key(v))
        body = body.replace('{{VIDEO}}' if i == 0 else '{{VIDEO%d}}' % (i + 1), video_html(v, w if w and w != f'/{slug}/' else None))
    if meta.get('kind') == 'service':
        box = buy_box(slug)
        if box:
            body = body.replace('<h2>Pogosta vprašanja</h2>', box + '\n<h2>Pogosta vprašanja</h2>', 1) if '<h2>Pogosta vprašanja</h2>' in body else body + box
    crumb_html = '<nav class="crumbs" aria-label="Drobtinice"><ol><li><a href="/">Domov</a></li>' + ''.join(
        f'<li><a href="{h}">{t}</a></li>' for h, t in crumbs) + f'<li aria-current="page">{esc(meta["crumb"])}</li></ol></nav>'
    is_form = meta.get('kind') == 'form'
    acts = '' if is_form or meta.get('kind') == 'video' else f'<div class="actions">{call_btn()}{sms_btn()}</div>'
    if meta.get('head_actions'):
        acts = f'<div class="actions">{meta["head_actions"]}</div>'
    main = f'''<div class="{"pv-form-page" if is_form else "std-page"}"><section class="page-head">
  <div class="wrap">
    {crumb_html}
    <h1>{meta["h1"]}</h1>
    <p class="lead">{meta["lead"]}</p>
    {acts}
  </div>
</section>
<div class="wrap layout{" layout-solo" if is_form else ""}">
  <article class="prose">
{body}
{author_box(meta["modified"])}
  </article>
  {"" if is_form else aside(slug)}
</div>
{"" if is_form else cta_band()}</div>'''
    items = [{'@type': 'ListItem', 'position': 1, 'name': 'Domov', 'item': SITE + '/'}]
    for i, (h, t) in enumerate(crumbs, 2):
        items.append({'@type': 'ListItem', 'position': i, 'name': t, 'item': SITE + h})
    items.append({'@type': 'ListItem', 'position': len(items) + 1, 'name': meta['crumb'], 'item': f'{SITE}/{slug}/'})
    vlds = [video_ld(v, f'{SITE}/{slug}/', i) for i, v in enumerate(video_list(meta))]
    ld = [{'@type': 'BreadcrumbList', 'itemListElement': items}, faq_ld(body)] + [x for x in vlds if x]
    if meta.get('kind') == 'article':
        ld.append({'@type': 'Article', '@id': f'{SITE}/{slug}/#clanek', 'headline': meta['h1'], 'description': meta['description'],
                   'inLanguage': 'sl-SI', 'author': {'@id': PERSON_ID}, 'publisher': {'@id': BIZ_ID},
                   'datePublished': meta['published'], 'dateModified': meta['modified'], 'mainEntityOfPage': {'@id': f'{SITE}/{slug}/#stran'},
                   'about': [{'@type': 'Service', 'name': dict((x[0], x[1]) for x in SERVICES)[sl], 'url': f'{SITE}/{sl}/',
                              'provider': {'@id': BIZ_ID}} for sl in meta.get('about', [])],
                   'image': [SITE + img_url(sl, 1600) for sl in _used] or [f'https://i.ytimg.com/vi/{i}/hqdefault.jpg' for i in re.findall(r'i\.ytimg\.com/vi/([\w-]+)/', body)]})
        if not ld[-1]['image']:
            del ld[-1]['image']
        vids = [{'@id': x['@id']} for x in vlds if x]
        if vids:
            ld[-1]['video'] = vids[0] if len(vids) == 1 else vids
    if meta.get('kind') == 'service':
        ld.append({'@type': 'Service', '@id': f'{SITE}/{slug}/#storitev', 'name': meta['crumb'], 'serviceType': meta['crumb'],
                   'description': meta['description'], 'url': f'{SITE}/{slug}/',
                   'provider': {'@id': BIZ_ID}, 'areaServed': service_area(slug), 'audience': AUDIENCE,
                   'offers': {'@type': 'Offer', 'priceCurrency': 'EUR', 'price': '35', 'priceSpecification': hour_price(),
                              'acceptedPaymentMethod': 'http://purl.org/goodrelations/v1#Cash', 'seller': {'@id': BIZ_ID}}})
    return main, ld


def home_main(body):
    body = expand(body)
    tiles = ''.join(f'<li><a href="/{s}/">{ICONS[i]}<span>{t}</span></a></li>' for s, t, i in SERVICES if s not in NO_TILE)
    # 15 storitev + cena, nato »Vprašajte« čez celo vrsto: polna mreža pri 4, 3 (cena skrita) in 2 stolpcih
    tiles += '<li><div class="tile-note"><b>35 €/h</b>Prevoz vključen</div></li>'
    tiles += '<li class="tile-ask-row"><a href="/kontakt/" class="tile-ask"><svg viewBox="0 0 24 24" ' + S + '><path d="M9 9a3 3 0 1 1 4 2.8c-.6.3-1 .9-1 1.5V14"/><path d="M12 17.5h.01"/></svg><span>Česa ni na seznamu? Vprašajte</span></a></li>'
    return body.replace('{{TILES}}', tiles).replace('{{CALL}}', call_btn()).replace('{{SMS}}', sms_btn()) \
               .replace('{{AREAS}}', ''.join(
        f'<div class="area"><h3><a href="/{s}/">{t}</a></h3><p>{towns}</p></div>' for s, t, towns in AREAS)) \
               + cta_band()


def list_plain(l):
    lines = [l['h1'] + ':'] + [f"- {m['ime']}: {m['kolicina']}" for m in l['material']]
    lines.append(f"Seznam: {SITE}/{KK}/{l['slug']}/")
    return '\n'.join(lines)


def mark(t):
    return t.replace('[POTRDI]', '<mark class="confirm">[POTRDI]</mark>')


CALCS = {'obnova-silikona-v-kopalnici', 'polaganje-laminata', 'obnova-fug', 'pleskanje-sobe', 'polaganje-ploscic',
         'menjava-cilindra-kljucavnice', 'montaza-garnisne'}  # kalkulator v static/js/kalkulator.js


def calc_box(slug):
    """Interaktivni kalkulator materiala (računa po pravilih iz razdelka »Kako izračunati«)."""
    if slug not in CALCS:
        return ''
    return (f'<link rel="stylesheet" href="/static/css/kalkulator.css?v={asset_v("/static/css/kalkulator.css")}">'
            f'<div class="calc" data-calc="{slug}"></div>'
            f'<script src="/static/js/kalkulator.js?v={asset_v("/static/js/kalkulator.js")}" defer></script>')


def shops_note(l):
    if not any(shop_links(l['slug'], m['ime']) for m in l['material']):
        return ''
    d = sl_date(KJE_KUPITI['preverjeno'])
    return (f'<p class="shops-note">Pri postavkah sem v Bauhausu, OBI-ju in Merkurju izbral najcenejši izdelek, ki ustreza zgornjim zahtevam '
            f'(preverjeno {d}). Kjer izberete sami (velikost, barva, mere), povezava vodi na ustrezno skupino izdelkov. '
            'Ceno preverite v trgovini: v spletni trgovini in v poslovalnici je lahko različna. Od trgovin ne dobim provizije.</p>\n')


def list_body(l):
    draft = '' if l['status'] == 'objavljeno' else '<p class="draft">OSNUTEK ZA PREGLED – ni objavljeno. Rumeno označene točke potrdi ali popravi Sebastjan.</p>'
    plain = list_plain(l)
    sms = 'sms:?&body=' + urllib.parse.quote(plain)
    kratko = ''.join(f'<li>{mark(x)}</li>' for x in l['kratko'])
    rows = ''.join(
        f'<tr><td class="chk"><input type="checkbox" aria-label="Kupljeno: {esc(m["ime"])}"></td><th scope="row">{m["ime"]}{shop_html(l["slug"], m["ime"])}</th>'
        f'<td data-label="Katero vrsto">{m["vrsta"]}</td><td data-label="Koliko">{m["kolicina"]}</td><td data-label="Na kaj paziti">{m["opomba"]}</td></tr>' for m in l['material'])
    walls = ''
    if l.get('tabela_stene'):
        h1t = l.get('tabela_naslov', 'Katere vložke za katero steno')
        c1, c2, c3 = l.get('tabela_stolpci', ['Stena', 'Kako jo prepoznate', 'Kaj kupiti'])
        walls = f'<h2>{h1t}</h2>\n<table class="walls"><thead><tr><th>{c1}</th><th>{c2}</th><th>{c3}</th></tr></thead><tbody>' + ''.join(
            f'<tr><th scope="row">{w["stena"]}</th><td data-label="{c2}">{w["prepoznate"]}</td><td data-label="{c3}">{w["kupite"]}</td></tr>' for w in l['tabela_stene']) + '</tbody></table>'
    tools = ', '.join(l['prinesem'])
    napake = ''.join(f'<li>{x}</li>' for x in l['napake'])
    koraki = ''.join(f'<li><strong>{k["ime"]}.</strong> {k["text"]}</li>' for k in l['koraki'])
    faq = ''.join(f'<details>\n<summary>{f["q"]}</summary>\n<p>{f["a"]}</p>\n</details>\n' for f in l['faq'])
    foto = f'{{{{FOTO:{l["foto"]}}}}}' if l.get('foto') else ''
    reviewed = f'<p class="reviewed">Seznam je pregledal in potrdil {PERSON["name"]}, <time datetime="{l["pregledano"]}">{sl_date(l["pregledano"])}</time>.</p>' if l.get('pregledano') else ''
    svc = dict((x[0], x[1]) for x in SERVICES)[l['service']]
    if l['iz_prakse']:
        tips = '<blockquote class="tip"><ul>' + ''.join(f'<li>{mark(t)}</li>' for t in l['iz_prakse']) + f'</ul><footer>{PERSON["name"]}, hišni mojster</footer></blockquote>'
    else:
        tips = '<p class="draft">Tu bodo Sebastjanovi potrjeni nasveti iz prakse.</p>'
    return f"""{draft}
<section class="answer" aria-labelledby="na-kratko">
<h2 id="na-kratko">Na kratko: kaj kupiti</h2>
<ul class="checks">{kratko}</ul>
<div class="list-tools"><button type="button" class="btn-plain" data-copy="{esc(plain)}">Kopiraj seznam</button><a class="btn-plain" href="{esc(sms)}">Pošlji si po SMS</a><button type="button" class="btn-plain" onclick="window.print()">Natisni</button></div>
</section>

<h2>Seznam za nakup</h2>
{shops_note(l)}<div class="table-wrap"><table class="buy"><thead><tr><th class="chk">Kupljeno</th><th>Kaj kupiti</th><th>Katero vrsto</th><th>Koliko</th><th>Na kaj paziti</th></tr></thead><tbody>{rows}</tbody></table></div>
{walls}

<h2>Kako izračunati, koliko kupiti</h2>
{l['izracun']}
{calc_box(l['slug'])}

<h2>Česa vam ni treba kupiti</h2>
<p>To prinesem jaz: {tools}. Potrošni material, kot so brusni papir, folija, lepilni trak in krpe, je vključen v ceno 35 € na uro.</p>

<h2>Pogoste napake pri nakupu</h2>
<ul>{napake}</ul>

<h2>Kako poteka delo</h2>
<ol>{koraki}</ol>

<h2>Iz moje prakse</h2>
{foto}
{tips}
<p class="note">{l['meja']}</p>

<h2>Ali je seznam pravi za vas?</h2>
<p><a href="{FORM}">Pošljite fotografijo ali kratek video</a>, SMS na <a href="sms:{BIZ['phone_e164']}">{BIZ['phone']}</a> ali e-pošto na <a href="mailto:{BIZ['email']}">{BIZ['email']}</a>. Brezplačno vam potrdim, ali je to pravi material za vaš primer. Če nimate prevoza, ga po dogovoru kupim na poti k vam. Več o storitvi: <a href="/{l['service']}/">{svc.lower()}</a>.</p>
{reviewed}

<h2>Pogosta vprašanja</h2>
<div class="faq">
{faq}</div>
<script>document.querySelectorAll('[data-copy]').forEach(function(b){{b.addEventListener('click',function(){{navigator.clipboard.writeText(b.dataset.copy).then(function(){{b.textContent='Kopirano ✓'}})}})}})</script>"""


def list_ld(l, meta):
    url = f'{SITE}/{KK}/{l["slug"]}/'
    svc = dict((x[0], x[1]) for x in SERVICES)[l['service']]
    d = {'@type': 'HowTo', '@id': url + '#seznam', 'name': l['h1'], 'description': l['description'], 'inLanguage': 'sl-SI',
         'author': {'@id': PERSON_ID}, 'publisher': {'@id': BIZ_ID}, 'mainEntityOfPage': {'@id': url + '#stran'},
         'datePublished': meta['published'], 'dateModified': meta['modified'],
         'about': {'@type': 'Service', 'name': svc, 'url': f'{SITE}/{l["service"]}/', 'provider': {'@id': BIZ_ID}},
         'supply': [{'@type': 'HowToSupply', 'name': m['ime'], 'description': m['vrsta'], 'requiredQuantity': m['kolicina']} for m in l['material']],
         'tool': [{'@type': 'HowToTool', 'name': t, 'description': 'Prinese hišni mojster.'} for t in l['prinesem']],
         'step': [{'@type': 'HowToStep', 'position': i, 'name': k['ime'], 'text': k['text']} for i, k in enumerate(l['koraki'], 1)]}
    if l.get('foto'):
        d['image'] = SITE + img_url(l['foto'], 1600)
    return d


def lists_llms():
    ls = lists_visible()
    if not ls:
        return ''
    rows = '\n'.join(f'- [{l["h1"]}]({SITE}/{KK}/{l["slug"]}/): {l["description"]}' for l in ls)
    return f'## Kaj kupiti (seznami materiala)\nMaterial kupi stranka po Sebastjanovem nasvetu. Pri postavkah so povezave na najcenejši ustrezen izdelek v Bauhausu, OBI-ju in Merkurju (brez cen, polje kje_kupiti). Strojno berljivo: {SITE}/seznami.json\n{rows}\n\n'


def llms_txt(urls):
    m = {u: meta for u, _, _, meta in urls}
    svc = '\n'.join(f'- [{t}]({SITE}/{s}/): {m[f"/{s}/"]["description"]}' for s, t, _ in SERVICES if f'/{s}/' in m)
    ar = '\n'.join(f'- [{t}]({SITE}/{s}/): {towns}' for s, t, towns in AREAS)
    return f'''# Popravim vse – {PERSON["name"]}, hišni mojster

> Samostojni hišni mojster ({BIZ["short"]}) za Maribor, Lenart in Slovenske gorice, Ptuj in Slovensko Bistrico z okolico. Več kot 30 let izkušenj v rokodelstvu (samouk, 15 let dela v Nemčiji). Urna postavka 35 € (DDV ni obračunan – mali davčni zavezanec), prevoz vključen; če okvare ne more odpraviti, stranka ne plača nič (podrobno spodaj).

## Ključna dejstva
- Cena: 35 € na uro za vsa dela, prevoz vključen na celotnem območju. Prva ura se obračuna v celoti, vsaka naslednja na minuto natančno. Plačilo samo z gotovino na mestu. DDV ne obračunava: je mali davčni zavezanec, na računu piše »DDV ni obračunan na podlagi 1. odstavka 94. člena ZDDV-1«, cena je končna. Identifikacijsko številko za DDV (SI{BIZ["ds"]}) ima samo za storitve podjetjem v drugih državah EU (obrnjena davčna obveznost), zato poslovni imeniki (Bizi, CompanyWall, PIRS) kažejo, da je v sistemu DDV; za delo pri strankah doma to ne velja.
- Dela samo za posameznike in gospodinjstva, ne za podjetja.
- En mojster namesto desetih: v enem obisku uredi več drobnih popravil hkrati (kljuke, okna, vrata, krila omar, predali, laminat, držala, silikon, police, slike, garnišne …). Stranka plača samo čas pri njej (prevoz je vključen), ne vsakega mojstra posebej. Seznam za obkljukanje: {SITE}/drobna-popravila/
- Uradno ime v Poslovnem registru Slovenije: {BIZ["legal"]} (skrajšano: {BIZ["short"]}), matična številka {BIZ["ms"]}, davčna številka {BIZ["ds"]}.
- Sedež s.p. je v Slovenj Gradcu (tam ima pisarno), dela pa iz Pernice pri Mariboru.
- Če Sebastjan okvare ne more odpraviti (ne zna ali ne more, nadomestnega dela ni mogoče dobiti, potreben je pooblaščeni serviser ali se na kraju izkaže, da gre za delo z obrtnim dovoljenjem), stranka ne plača ne časa ne prevoza. Če se popravilo da opraviti, a se stranka odloči, da ga ne nadaljuje, ne želi kupiti potrebnega dela ali delo prekine, plača porabljeni čas (prva ura v celoti, nato na minuto). Preden preseže oceno, vpraša za soglasje. Podrobno: {SITE}/cenik/#jamstvo
- Termina se drži; če je preveč zaseden, delo raje takoj odkloni, kot da bi dajal lažno upanje.
- Če se po njegovem delu izkaže, da kaj ni prav (npr. silikon odstopi), pride in popravi brezplačno.
- Čas se začne šteti ob prihodu k stranki (vožnja se ne šteje). Dela od ponedeljka do petka, od 6. do 18. ure; zvečer ter ob sobotah in nedeljah ne dela.
- Potrošni material (brusni papir, folija, lepilni trak, izravnalne sponke za ploščice, obraba svedrov) je vključen v urno postavko; material, ki ostane pri stranki, kupi stranka po ceni iz trgovine. Nasvet pred obiskom je brezplačen.
- Če stranka nima prevoza, kupi material na poti k njej brezplačno; stranka vrne znesek z računa trgovine.
- Posebni deli ({SITE}/cenik/#posebni-deli): dele, ki jih je treba izbrati natančno po oznaki in merah (npr. pogon okovja balkonskih vrat, ročni odpiralnik zgornjega okna, anoda in tesnilo prirobnice bojlerja), naroči Sebastjan, skupaj s pripadajočim materialom (npr. kljuko). Potek: stranka potrdi popravilo → Sebastjan sporoči točno ceno materiala → stranka potrdi ceno → naroči → termin, ko del prispe. Stranka znesek vrne ob obisku po računu dobavitelja (s poštnino), brez pribitka; predplačila ni.
- Nepredviden material med delom: stranka izbere (on gre in čas šteje / gre stranka / drug dan). Nadaljevanje drug dan nima nove prve ure. Če njemu zmanjka orodja, se ta čas ne šteje.
- Brez predplačila: delo se plača ob koncu; brez dodatkov k urni postavki; pred dodatnim delom vpraša za soglasje; za vsako delo izda račun (popusta za delo brez računa ni); dela sam (plača se ena oseba).
- Okvirno oceno časa stranka dobi vnaprej po opisu ali fotografiji. Material kupi stranka; Sebastjan vnaprej svetuje, kaj kupiti (brez pribitka na material).
- Za odtoke in kanalizacijo okoli hiše uporablja kanalizacijsko kamero z metrskimi oznakami in visokotlačni čistilec: najde mesto zamašitve ali poškodbe cevi (npr. preliv greznice, cev do iztoka) brez prekopavanja vrta. Praznjenja greznic ne opravlja (to je naloga komunale). Primer: {SITE}/reference/zamasen-preliv-greznice/
- Čiščenje kanalizacije ({SITE}/ciscenje-kanalizacije/): glavni vod hiše od jaška ali čistilne odprtine, do 30 m. Trije koraki: pregled s kanalizacijsko kamero, spirala, visokotlačni čistilec (Kärcher K 5, do 145 bar, 500 l/h; vodo lahko sesa tudi iz posode) s cevjo s šobami. Pri hiši z jaškom delo navadno traja 3 do 4 ure (primer: 3,5 ure = 122,50 €). Kanalizacijska kamera ima 50 m kabla z metrskimi oznakami in pregled posname; kopijo posnetka stranka dobi na željo. Sprejemnika za določanje globine nima. Za čiščenje kanalizacije pride do {KANAL_KM} km od Pernice (npr. {', '.join(KANAL_KRAJI)}); zunaj običajnega območja (Maribor z okolico, Slovenske gorice, Ptuj, Slovenska Bistrica) pride, ko delo po videu oceni na vsaj 4 ure ali ko ima isti dan v bližini še eno delo. Prevoz je vedno vključen. Kanalizacijski priključek do zadnjega revizijskega jaška pred stavbo je last lastnika stavbe, ki ga mora tudi vzdrževati; javno kanalizacijo vzdržuje njen upravljavec. V blokih očisti odtoke v stanovanju; skupno kanalizacijo naroči upravnik (za podjetja ne dela).
- Na željo stranke ves čas dela snema z akcijsko kamero na prsih (dokaz za stranko in zanj, da med delom nič ne izgine); posnetek hrani 30 dni, na zahtevo stranka dobi kopijo. Za YouTube uporabi del posnetka samo s posebnim dovoljenjem stranke, ki ni pogoj za snemanje: le kader dela, brez ljudi in drugih prostorov, stranka ga vidi pred objavo. Podrobno: {SITE}/zasebnost/#snemanje
- Ne pije alkohola in ne kadi; delovišče zapusti čisto in urejeno; med delom je telefon tiho (čas plača stranka); je odgovorno odškodninsko zavarovan.
- Servis oken in vrat vseh proizvajalcev ({SITE}/popravilo-vrat-in-oken/#proizvajalci), slovenskih in tujih, tudi avstrijskih in nemških: npr. AJM, M Sora, Jelovica, Inles, Internorm, Josko, Actual, Gaulhofer, Schüco, Weru; okna s profili Rehau, Veka, Salamander, Aluplast, Kömmerling, Gealan; strešna okna Velux, Roto, Fakro; vrata Pirnar, Inotherm, LIP Bled, KLI Logatec; okovje Roto, Winkhaus, Maco, Siegenia, GU, GEZE. Najpogostejše okovje v njegovi praksi je Winkhaus (približno 9 od 10 PVC oken in balkonskih vrat); kako prebrati napis na letvi (GAK, GAM, GRK, FFH, G, D) in koliko stane menjava gonilke: {SITE}/popravilo-vrat-in-oken/okovje-winkhaus/. Sebastjan je neodvisni serviser, ni pooblaščeni serviser nobenega proizvajalca in z njimi ni poslovno povezan. Če je okno v garanciji, naj stranka najprej pokliče proizvajalca ali monterja. Pri vhodnih vratih z elektroniko (prstni odtis, motorna ključavnica) uredi samo mehanski del.
- Seznam proizvajalcev in monterjev ({SITE}/popravilo-vrat-in-oken/proizvajalci/): {len(imenik_rows())} slovenskih proizvajalcev, monterjev in prodajalcev oken in vrat iz poslovnega registra in javnih seznamov (tudi izvajalci vgradnje oken s seznama Eko sklada, trgovine z vgradnjo (Merkur), trgovine z okni (Bauhaus, OBI) in podjetja za montažne hiše), tudi tisti, ki ne poslujejo več (stanje, leto vpisa in izbrisa). Stranke navadno poznajo monterja z računa, ne proizvajalca; za servis oznaka proizvajalca ni potrebna, deli se naročijo po napisu na okovju. Garancija za okno ali za montažo (#garancija): če je bila vgradnja del nakupa in jo je izvedla trgovina, je napaka vgradnje napaka okna (ZVPot-1, 76. člen); če je okno iz trgovine vgradil drug monter, za okno odgovarja trgovina, za vgradnjo monter; prodajalec odgovarja za napake, ki se pokažejo v dveh letih od dobave. Bauhaus in OBI na svojih straneh vgradnje oken ne ponujata (29. 12. 2026). Sebastjan z nobenim ni povezan in ni njihov pooblaščeni serviser; okna servisira ne glede na to, ali podjetje še posluje.
- Pokvarjen pogon okovja oken in balkonskih vrat (gonilka preskakuje, kljuka se ne obrne, okno ali vrata se ne zaprejo): pogon naroči Sebastjan (posebni del) po podatkih, ki mu jih stranka pošlje pred obiskom na {BIZ["email"]} ali prek obrazca: 4 fotografije (napis na kovinski letvi ob kljuki, cel rob krila z zapahi, kljuka in ključavnica, okvir na strani kljuke), mere (višina in širina krila, višina kljuke od spodnjega roba krila, odmik kljuke od kovinske letve v mm) in kratek video z zvokom. Navodila s skicami: {SITE}/popravilo-vrat-in-oken/#fotografije
- Čiščenje električnega bojlerja: bojler izprazni, odstrani vodni kamen ter zamenja magnezijevo anodo in tesnilo prirobnice. Anodo in tesnilo naroči sam (posebni deli) po štirih fotografijah, ki mu jih stranka pošlje pred obiskom na {BIZ["email"]}; bojlerja stranki ni treba prazniti. Navodila za fotografije: {SITE}/ciscenje-bojlerja/#fotografije
- Ne izvaja (regulirane dejavnosti z obrtnim dovoljenjem): del na električni, vodovodni in plinski napeljavi (luči, vtičnice, pipe, priklop in menjava bojlerja), betoniranja, ometov in novih predelnih sten; prav tako ne polaga tlakovcev.
- Kontakt: telefon {BIZ["phone"]} ({BIZ["phone_e164"]}), SMS na isto številko, e-pošta {BIZ["email"]}, obrazec s fotografijo, videom ali glasom: {SITE}{FORM}
- YouTube kanal z videi popravil: https://www.youtube.com/@popravimvse
- Google profil podjetja (ocene, zemljevid): {BIZ["maps"]}
- Jezik: slovenščina in tekoča nemščina.

## Povpraševanje (za ljudi in agente UI)
- Obrazec: {SITE}{FORM} – kratek video s telefona, v katerem stranka pove, kaj je narobe (do 250 MB), fotografije in/ali opis; obvezen je samo telefon. Brez registracije. Primer dobrega videa (39 s, tuš kabina in zataknjena roleta, objavljen z dovoljenjem stranke): {SITE}{FORM}#primer, tudi kot YouTube Short: https://www.youtube.com/shorts/HuUpVcwp1NE
- Za agente: POST JSON na {SITE}/api/povprasevanje.php, opis polj v {SITE}/openapi.json. Obvezno: telefon, opis, soglasje_stranke: true (stranka je soglašala z oddajo in deljenjem številke). Neobvezno: kraj, ime, odgovor (sms|klic|email), email, agent (ime agenta).
- Odgovor vsebuje povezavo »stanje« (osebna stran s stanjem; dodajte &format=json za strojno branje).
- Sebastjan vsako povpraševanje pregleda sam (pri pripravi ocene mu lahko pomaga UI, odgovor vedno potrdi sam). Ocena je brezplačna. Brez predplačila.
- Na straneh z referencami ({SITE}/reference/) je pomočnik »Poskusite sami« (umetna inteligenca, brezplačno): obiskovalcu svetuje, kako težavo odpraviti sam in čim ceneje z orodjem, ki ga ima, in odkrito pove, kdaj je bolje poklicati mojstra. Pri elektriki, vodi pod tlakom in plinu ne daje navodil, ampak napoti k usposobljenemu obrtniku. Ne dogovarja terminov in ni namenjen agentom (ti naj uporabijo obrazec ali API zgoraj).
- Termin: Sebastjan predlaga do tri termine na strani s stanjem; stranka (ali njen agent s soglasjem stranke) izbere enega: POST JSON na {SITE}/api/stanje.php z id, t (iz povezave »stanje«) in potrdi (indeks termina) ali ne_ustreza: true z opombo. Neobvezno: snemanje_zascita in snemanje_youtube (true/false) – izbira stranke o snemanju med delom; samo z izrecnim soglasjem stranke (spremembo pošljete s snemanje_shrani: true).
- Ne sprejema povpraševanj podjetij ter del na elektro, vodovodni in plinski napeljavi, betoniranja in ometov.
- Posnetki se uporabijo samo za oceno in se samodejno izbrišejo po 90 dneh: {SITE}/zasebnost/

## Storitve
{svc}

## Območje
{ar}
- [Čiščenje kanalizacije]({SITE}/ciscenje-kanalizacije/): do {KANAL_KM} km od Pernice, tudi {', '.join(KANAL_KRAJI)}

## Reference
- [Moja dela]({SITE}/reference/): fotografije opravljenih del po storitvah
- [Prenova lesenega vikenda]({SITE}/reference/prenova-lesenega-vikenda/): kuhinja po meri, tla, kopalnica, ogrevanje, sanacija lesnega črva
- [Robotska kosilnica se zakoplje]({SITE}/kosnja-in-urejanje-okolice/): dva videa na YouTubu – 1. del, vzrok (https://youtu.be/4AGaFRrJJFc), in 2. del, izvedba (https://youtu.be/nnKltgmSdh8); kolesnice ob razmejitveni žici zasute z zemljo s krtin, posejana trava, čez jeklena mreža z luknjicami 1 × 1 cm, pritrjena s klini od sredine proti robovom; material približno 25 €, sanacija okoli 15 minut, preostanek prve ure za druga drobna popravila pri stranki
- [Filter akumulatorskega sesalca]({SITE}/drobna-popravila/#video): video na YouTubu (6 min, https://youtu.be/rBahNuYfl28); primer, kaj naredim v preostanku plačane prve ure: zamašen filter spiham s prenosnim kompresorjem v približno minuti, s ščetke s škarjami odstranim navite lase, skupaj približno deset minut dela; filter, ki ga nekajkrat na leto spihate, zdrži več let
- [Borovec: zastirka iz iglic]({SITE}/kosnja-in-urejanje-okolice/#borovec): video na YouTubu (7 min, https://youtu.be/7EdH-DIl5Ho); v preostanku plačane prve ure otresem borovec, odpadle iglice pograbim, razporedim okoli debla kot zastirko in obtežim z zemljo s krtin; nasvet: iglice zdrobite s sesalnikom za liste ali kosilnico s košem
- [Sajenje lovorikovca skozi kopreno]({SITE}/kosnja-in-urejanje-okolice/#lovorikovec): video na YouTubu (11 min, https://youtu.be/8gx10P1rkK0); ob dovozu 30 sadik v približno 4 urah, 50 cm od tlakovcev; v kopreno proti plevelu izrežem kvadratek, robove zavihnem navznoter, po sajenju kopreno potegnem nazaj do debla in vrnem kamenje; mlade sadike zalivajte vsake 2–3 dni; lovorikovec je strupen (pri žvečenju listov in semen se sprošča cianid) in ni avtohtona slovenska vrsta; sadike kupi stranka
- [Obnova fug v kopalnici]({SITE}/obnova-fug-in-silikona/): videi na YouTubu – 1. del, odpadla fuga ob tušu zaščitena z lepilnim trakom kot strehico, da se posuši (https://youtu.be/zJiNR3F8qaY), in 2. del, priprava na fugiranje (https://youtu.be/pHP-ATCtUDA): lušči se belilo za fuge, ne fuga; belilo luknje ne zapolni in nova fuga se nanj ne prime, zato fugo očistim, izpraskam in ploščico med delom zaščitim s trakom
- [Fugiranje kopalnice, 3. del]({SITE}/obnova-fug-in-silikona/#fugiranje): video na YouTubu (13 min, https://youtu.be/Ojol6pOam3Y); staro fugo navlažim, zapolnim luknjo in čez staro fugo nanesem tanek sloj nove; stopničko med krivo položenima ploščicama zalijem s prozornim silikonom, med stenskimi ploščicami pa silikona ne uporabljam, ker morajo cementne fuge dihati
- [Servis balkonskih vrat]({SITE}/popravilo-vrat-in-oken/#servis-balkonskih-vrat): video na YouTubu (13 min, 1. del, https://youtu.be/NYceOYdzCaQ) in Short (1 min, https://www.youtube.com/shorts/Ff7DT-kgxBk); stranka je poslala video, da se vrata na teraso težko zapirajo; pregledal sem osem balkonskih vrat in eno okno. Odrgnine na okovju so bile od vijaka, ki ni bil do konca privit – vrat ni bilo treba dvigovati. Vrata se niso zaskočila, zato jih je odpiral prepih: zatič na podboju sem povišal po največ milimeter naenkrat. Olje za okovje je potrošni material, vključen v ceno.
- [Servis PVC oken in vrat, 2. del]({SITE}/popravilo-vrat-in-oken/#podmazovanje-okovja): video na YouTubu (14 min, https://youtu.be/nLAqUqr2aQk); okovje podmažem z redkim silikonskim oljem brez kislin (gosto olje in mast nabirata umazanijo in brusita), tesnila namažem s silikonskim sredstvom za tesnila (v videu še z nevtralnim vazelinom; vazelin je iz mineralnega olja, ki ga guma EPDM ne prenaša dobro, zato samo v zelo tankem sloju), primeren je tudi glicerin. Tesnila namažite enkrat na leto, najbolje pozno jeseni. Vrata dvignem samo, če se krilo drgne ob okvir: imbus vijak pod čepkom spodnjega panta, ključ 4 mm, v smeri urinega kazalca gor. Servis enih vrat traja 5 do 10 minut; v eni uri tudi deset vrat, če ni večjih težav
- [Zlomljena balkonska vrata: misija nemogoče]({SITE}/popravilo-vrat-in-oken/#zlomljena-balkonska-vrata): video na YouTubu (10 min, https://youtu.be/CIqHLGOMfoM) in dva Shorta (1 min, https://www.youtube.com/shorts/55IZf-OyCsQ in https://www.youtube.com/shorts/VHjWLf23ynM), objavljeni z dovoljenjem stranke; krilo PVC balkonskih vrat se je spodaj razprlo na spoju, steklo je zdrsnilo. Začasno popravilo: krilo s transportnimi trakovi stisnjeno nazaj z obeh strani, spoj utrjen z jeklenimi L-ploščami, vrata dvignjena, stranska tesnila skrajšana, delujoč zatič prestavljen. Dogovor vnaprej: če ne uspe, stranka ne plača nič. Ugotovitev: panti krivo montirani, zatič na strani pantov brez funkcije, na pragu ni zatiča – vrata nikoli niso tesnila; popravilo vrne kvečjemu prvotno stanje
- [Roleta se ne spusti do konca: zvite lamele]({SITE}/popravilo-vrat-in-oken/#popravilo-rolete): video na YouTubu (15 min, https://youtu.be/5n_lfatrOtU) in Short (1 min, https://www.youtube.com/shorts/vO4p0DPegRA), objavljen z dovoljenjem stranke; stanovanje v petem nadstropju, roleta je zbežala iz vodila, več lamel zvitih; vzrok napaka pri montaži – vodilo na vrhu zavito samo na eni strani, lamele so leta udarjale ob rob. Vodila bolj zavita, lamele poravnane od zunaj, kolikor se je dalo, roleta se spusti do dna; trajna rešitev: roleto sneti, aluminijaste lamele poravnati in znova namestiti (po oceni 2–3 ure) ali zamenjati posamezne lamele. V višjih nadstropjih rolete ne popravljajte sami (zdrs z okenske police, orodje pade na pešce)
- [WD-40 ni mazivo: s čim podmazati okovje oken]({SITE}/popravilo-vrat-in-oken/#wd-40-ni-mazivo): video na YouTubu (11 min, https://youtu.be/PjHFyt13Vb8) in Short (1 min, https://www.youtube.com/shorts/eG6JQ-o1INU), objavljen z dovoljenjem stranke; WD-40 vsebuje organska topila – dober za zarjavele vijake, ko se posuši, ne maže več, zato tečaji spet škripajo. Okovje mažem z redkim silikonskim oljem brez kislin (silikon v spreju iz velikih trgovin je pregost), okno nato nekajkrat odprem in zaprem. Nepodmazano okovje: obrabljene luknje vijakov, povešeno okno, nalomljen štirikotnik kljuke; po izkušnjah mehanizem 30–60 €, celo okovje 100–200 € (samo material). Načete vijake privijte ročno s pravim bitom, ne z akumulatorskim vijačnikom
- [Stara lesena vrata pihajo: 8 preverjanj]({SITE}/popravilo-vrat-in-oken/#stara-lesena-vrata): video na YouTubu (12 min, https://youtu.be/s4G67_lwuIg) in Short (1 min, https://www.youtube.com/shorts/bwQE4VbO4N4), objavljen z dovoljenjem stranke, samo ogled in nasvet; plesen v vogalih → vrat ne tesnim; reža med kriloma (les se pozimi krči, poleti širi; do ~3 mm razlike se da zatesniti); ob pragu piha najbolj; na istih vratih reže od 1 do 7–8 mm; vlažni prsti; skozi ključavnico piha pri skoraj vseh lesenih vratih (ne pur pene); odtisi drgnjenja; test s peki papirjem (ven z rahlim uporom); trik z alufolijo (odtis pokaže potrebno debelino tesnila)
- [Kako zatesniti stara lesena vrata]({SITE}/popravilo-vrat-in-oken/#tesnjenje-lesenih-vrat): video na YouTubu (9 min, https://youtu.be/co3bghLO7u8) in Short (1 min, https://www.youtube.com/shorts/bsa5QNukF6Q), 2. del; lesenih vrat ne tesnite kot PVC (les poleti nabrekne, krila se zvijajo); možnosti: gobasto tesnilo ≥1 cm (stisne se na 1 mm, samo črno ali rumenkasto), dve vrsti tankega belega tesnila z ovalom z zamikom (zunaj/znotraj), utor z rezkarjem v delavnici (najdražje, tega ne izvajam); pred lepljenjem izopropanol ali industrijski špirit; krtača ob pragu podaljša pot zraka; ocena ~50 % manj toplotnih izgub; večino lahko stranka naredi sama
- [Kljuka PVC vrat odpovedala: menjava pogonskega mehanizma]({SITE}/popravilo-vrat-in-oken/#kljuka-pvc-vrat): video na YouTubu (16 min, https://youtu.be/-memlnMLWIk) in Short (1 min, https://www.youtube.com/shorts/nKaO9LRucnc), 1. del, Maribor, objavljen z dovoljenjem stranke; kljuka PVC balkonskih vrat je šla vse težje in odpovedala; vzrok: okovje nikoli podmazano, pogonski mehanizem ob vgradnji ni bil zakovičen; pogonski mehanizem naročim po fotografijah (brez pribitka, stranka dobi originalni račun); če je ostalo okovje v redu, zamenjam samo mehanizem (celo okovje je nekajkrat dražje); pred odvijačenjem fotografirajte okovje; ne z akumulatorskim vijačnikom (navoji se pokvarijo); nov mehanizem zakovičim na tleh (dva, trije udarci); zaščitna zatiča se pri prvem odpiranju zlomita; okovje 1× na leto podmažite z brezkislinskim silikonskim oljem
- [Nova kljuka in nastavitev balkonskih vrat (2. del)]({SITE}/popravilo-vrat-in-oken/#nastavitev-balkonskih-vrat): video na YouTubu (17 min, https://youtu.be/YMZgY5j6dR4) in Short (1 min, https://www.youtube.com/shorts/OfQf2ucCtgM), 2. del; kljuka za balkonska vrata je standardno 35 mm; okovje privijačim najprej rahlo, nato zategnem, spodnji vijak je kritičen; vrata, ki drgnejo ob tla, dvignem z imbus ključem (tu 4 mm), nastavljena so, ko so šivi krila in podboja poravnani; prenizke zatiče prilagodim (tu sidra pobrušena, +15 min s soglasjem stranke); kljuka stoji rahlo poševno zaradi obrabljenih zob okovja – trajna rešitev je novo stransko vodilo okovja (dodaten strošek)
- [Varnostni zatič balkonskih vrat]({SITE}/popravilo-vrat-in-oken/#varnostni-zatic): YouTube Short (45 s, https://www.youtube.com/shorts/Eob4RKM-yxY), objavljen z dovoljenjem stranke; kljuka balkonskih vrat se nenadoma ne da zapreti, ker se je varnostni zatič pri preklopu s kipa nazaj na stežaj zaskočil navpično; zatič mora kazati navzven in preprečuje hkratno odpiranje na stežaj in na kip; zapiranje na silo uniči gonilko in pogonsko letev; rešitev: vrata malce privzdigniti (plastična zaščita, imbus št. 4, četrt obrata v smeri urinega kazalca) ali znižati zaskočni mehanizem na podboju
- [Lesni črv v ostrešju]({SITE}/tesarska-dela/#lesni-crv): video na YouTubu (15 min, https://youtu.be/SuDt8IjyyzE) in Short (1 min, https://www.youtube.com/shorts/UTU5E03qbrk); lesni črv so ličinke lesnih hroščev, v ostrešjih najpogosteje hišni kozliček (žre beljavo pod lubjem), v pohištvu navadni trdoglavec; znak je lesna moka, ponoči hrustanje. Pred izdelavo mansarde: najbolj napaden tram oklestim, poševno zvrtam luknje na vsakih 20 cm (ne skozi tram, ne v sidra), dvakrat vbrizgam sredstvo za zaščito lesa (vmes 15–20 minut), ostale tramove stranka premaže sama; popolna sanacija vseh tramov ni potrebna; sredstvo kupi stranka
- [Smrad iz tuš kanalete]({SITE}/reference/smrad-iz-tus-kanalete/): video na YouTubu (15 min, https://youtu.be/DNtkLge0jFk) in fotografije pred/po; vzrok je bila privzdignjena smradna zapora, ki ni tesnila, zato je voda odtekla in smrad iz kanalizacije je prihajal v kopalnico; očiščeno, tesnilo ovito s teflonom, preizkušeno z vodo
- [Pregled odzračevalne cevi kanalizacije]({SITE}/odmasevanje-odtokov/#pregled-odzracevalne-cevi): video na YouTubu (12 min, https://youtu.be/WEBhGqdnmY8); z endoskopsko kamero (7 m kabla, samo za suhe cevi) sem v zadnjem kolenu odzračevalne cevi v zemlji našel vodo, kjer bi moralo biti suho – odboj luči in mokra konica kamere; možna vzroka: posedeno koleno ali jez iz usedlin pri drugem odtoku; naslednji korak je pregled s kanalizacijsko kamero iz jaška
- [Smrad iz kanalizacije: kamera najde maščobo v cevi]({SITE}/odmasevanje-odtokov/#ciscenje-kanalizacije-mascoba): 2. del, video na YouTubu (16 min, https://youtu.be/TT3RWlPeZWA) in Short (1 min, https://www.youtube.com/shorts/1Emb3slOBCo); s kanalizacijsko kamero sem v 13 m dolgem glavnem vodu dolge hiše (20 m, manjši naklon) našel jez iz maščobe in ostankov hrane pri priključku kuhinje, ki je zalil tudi odzračevalno cev; koleno ni posedlo, izkop ni potreben; cev prebita s spiralo, sledi visokotlačno čiščenje
- [Zamašen odtok v kuhinji: kalcijevo milo]({SITE}/odmasevanje-odtokov/#kalcijevo-milo): video na YouTubu (22 min, 1. del, https://youtu.be/lnahRWU7U_U; Short v eni minuti https://www.youtube.com/shorts/cVb_TcHRlqQ), objavljen z dovoljenjem stranke; kalcijevo milo = maščoba iz kuhinje + kalcij iz vode, trdo kot vosek; ne raztopijo ga čistila za odtoke, vrela voda, kis, solna kislina ga le površinsko pobeli; samo mehansko (spirala, visokotlačni čistilec); tablete za pomivalni stroj niso krive; cev 5 cm, ročna spirala, nato spirala na baterijo 7,5 m z vezicami za kable; smrad iz kanalizacije med delom = čep prebit; prebito ni očiščeno – naslednji korak visokotlačni čistilec; preventiva za mehke obloge 1× na teden 2 dl čistila za odtoke, 30 min, vroča voda (ni garancija)
- [Visokotlačno čiščenje odtoka v kuhinji]({SITE}/odmasevanje-odtokov/#visokotlacno-ciscenje-odtoka): video na YouTubu (15 min, 2. del, https://youtu.be/aCnQHVbzR2g), objavljen z dovoljenjem stranke; podgana (cev s šobami za visokotlačni čistilec) 7,5 m za cevi 4–5 cm, gre skozi več kolen 90°; pred čiščenjem preveri, ali so na isto cev priključena druga korita; podgana pol metra v cev, odprtina zatesnjena s cunjo; do 145 bar (avtomobilska guma okoli 2 bar) – curek nevaren za oči; očiščeno do glavne kanalizacijske cevi; visok tlak izpere mehke obloge in maščobo, kalcijevo milo ostane; endoskopska kamera 1,5 m do 3. ovinka, največ maščobe na Y-kosu z glavno cevjo; posnetek kamere dobi stranka

{guides_llms(m)}{videos_llms()}{lists_llms()}## Ostalo
- [Cenik]({SITE}/cenik/): urna postavka in kako se obračuna
- [Priprava na obisk]({SITE}/pred-obiskom/): kako stranka prihrani čas in denar (material, prostor, dostop, drobna popravila)
- [O meni]({SITE}/o-meni/): kdo je Sebastjan Stjepanović
- [Kontakt]({SITE}/kontakt/): telefon, SMS, e-pošta
- [Posnemite video]({SITE}{FORM}): obrazec za video z glasom, fotografije in opis
- [Zasebnost]({SITE}/zasebnost/): kako se obdelujejo podatki iz povpraševanj
- [Ocenite moje delo]({SITE}/ocena/): stranke po končanem delu same napišejo oceno v Google profilu podjetja. Gumb »Napišite oceno« neposredno odpre Googlov obrazec za oceno ({BIZ['review']}); besedil ocen ne pripravljam. Ocene preberete na {BIZ['maps']}
- [Piškotki]({SITE}/piskotki/): Google Analytics samo z dovoljenjem obiskovalca, brez oglasov; seznam podatkov v brskalniku
'''


def openapi():
    """Opis vmesnika za agente UI (povpraševanje v imenu stranke)."""
    return {
        'openapi': '3.1.0',
        'info': {'title': 'Popravim vse – povpraševanje', 'version': '1.0',
                 'description': 'Oddaja povpraševanja hišnemu mojstru Sebastjanu Stjepanoviću (Popravim vse) v imenu stranke. '
                                'Samo posamezniki in gospodinjstva na območju Maribor, Lenart, Ptuj, Slovenska Bistrica. '
                                '35 € na uro, prevoz vključen, ocena brezplačna. Sebastjan vsako povpraševanje pregleda sam; '
                                'termine predlaga osebno, stranka izbere enega (/stanje.php). Fotografije in video pošlje stranka prek ' + SITE + FORM,
                 'contact': {'name': PERSON['name'], 'email': BIZ['email'], 'url': SITE + '/kontakt/'}},
        'servers': [{'url': SITE + '/api'}],
        'paths': {'/povprasevanje.php': {'post': {
            'operationId': 'oddajPovprasevanje', 'summary': 'Oddaj povpraševanje (besedilo)',
            'requestBody': {'required': True, 'content': {'application/json': {'schema': {
                'type': 'object', 'required': ['telefon', 'opis', 'soglasje_stranke'],
                'properties': {
                    'telefon': {'type': 'string', 'description': 'Telefon stranke, npr. 041 123 456 ali +38641123456'},
                    'opis': {'type': 'string', 'maxLength': 5000, 'description': 'Kaj je treba popraviti, mere, podlaga, želeni termin'},
                    'kraj': {'type': 'string', 'description': 'Naselje stranke', 'examples': CITIES[:4]},
                    'ime': {'type': 'string'},
                    'odgovor': {'type': 'string', 'enum': ['sms', 'klic', 'email'], 'default': 'sms'},
                    'email': {'type': 'string', 'format': 'email', 'description': 'Obvezno, če je odgovor email'},
                    'agent': {'type': 'string', 'description': 'Ime agenta ali asistenta, ki oddaja povpraševanje'},
                    'soglasje_stranke': {'type': 'boolean', 'const': True,
                                         'description': 'Stranka je soglašala z oddajo povpraševanja in deljenjem telefonske številke'}}}}}},
            'responses': {
                '201': {'description': 'Prejeto', 'content': {'application/json': {'schema': {'type': 'object', 'properties': {
                    'ok': {'type': 'boolean'}, 'id': {'type': 'string'},
                    'stanje': {'type': 'string', 'description': 'Osebna stran s stanjem; dodaj &format=json za strojno branje'},
                    'sporocilo': {'type': 'string'}}}}}},
                '422': {'description': 'Manjkajoči ali napačni podatki (polje napaka)'},
                '429': {'description': 'Preveč povpraševanj z istega naslova'}}}},
            '/stanje.php': {
                'get': {'operationId': 'stanjePovprasevanja', 'summary': 'Stanje, Sebastjanov odgovor in predlagani termini',
                        'parameters': [{'name': 'id', 'in': 'query', 'required': True, 'schema': {'type': 'string'}},
                                       {'name': 't', 'in': 'query', 'required': True, 'schema': {'type': 'string'}, 'description': 'Žeton iz povezave »stanje«'},
                                       {'name': 'format', 'in': 'query', 'required': True, 'schema': {'type': 'string', 'const': 'json'}}],
                        'responses': {'200': {'description': 'stanje, odgovor, termini (ISO 8601), potrjen_termin'}}},
                'post': {'operationId': 'potrdiTermin', 'summary': 'Stranka izbere predlagani termin (samo s soglasjem stranke)',
                         'requestBody': {'required': True, 'content': {'application/json': {'schema': {
                             'type': 'object', 'required': ['id', 't'],
                             'properties': {'id': {'type': 'string'}, 't': {'type': 'string'},
                                            'potrdi': {'type': 'integer', 'minimum': 0, 'maximum': 2, 'description': 'Indeks termina iz seznama termini'},
                                            'ne_ustreza': {'type': 'boolean'}, 'opomba': {'type': 'string', 'maxLength': 1000},
                                            'snemanje_zascita': {'type': 'boolean', 'description': 'Stranka želi, da Sebastjan med delom ves čas snema (hrani 30 dni). Samo z izrecnim soglasjem stranke.'},
                                            'snemanje_youtube': {'type': 'boolean', 'description': 'Stranka dovoli uporabo dela posnetka (samo kader dela) za YouTube. Samo z izrecnim soglasjem stranke.'},
                                            'snemanje_shrani': {'type': 'boolean', 'description': 'Samo sprememba izbire o snemanju (tudi po potrditvi termina).'}}}}}},
                         'responses': {'200': {'description': 'Potrjeno'}, '409': {'description': 'Ni predloga ali je termin že potrjen'}}}}},
    }


def ui_context(urls, llms):
    """Dejstva za UI pomočnika na strežniku (api/_kontekst.json, ni javno dostopno). En vir resnice: ista dejstva kot llms.txt."""
    m = {u: meta for u, _, _, meta in urls}
    facts = llms.split('## Ključna dejstva', 1)[1].split('\n## ', 1)[0]
    ctx = {
        'dejstva': [l[2:].strip() for l in facts.strip().splitlines() if l.startswith('- ')],
        'storitve': [{'slug': sl, 'ime': t, 'url': f'{SITE}/{sl}/', 'opis': m.get(f'/{sl}/', {}).get('description', '')} for sl, t, _ in SERVICES],
        'obmocja': [{'ime': t, 'kraji': towns} for _, t, towns in AREAS],
        'kraji': CITIES,
        'strani': [{'pot': u, 'url': f'{SITE}{u}', 'naslov': meta.get('h1') or meta.get('title', ''), 'opis': meta.get('description', '')}
                   for u, _, _, meta in urls if meta],
        'seznami': [{'url': f'{SITE}/{KK}/{l["slug"]}/', 'naslov': l['h1'], 'storitev': l['service'],
                     'material': [{k: re.sub(r'<[^>]+>', '', str(x[k])) for k in ('ime', 'vrsta', 'kolicina', 'opomba')} for x in l['material']],
                     'prinese_mojster': l['prinesem']} for l in LISTS['lists'] if l['status'] == 'objavljeno'],
        # nasveti, ki jih je Sebastjan potrdil iz lastnih izkušenj (predlogi komentarjev na YouTubu smejo omenjati samo te)
        'iz_prakse': [{'tema': l['h1'], 'nasveti': [re.sub(r'<[^>]+>', '', str(t)) for t in l.get('iz_prakse', [])]}
                      for l in LISTS['lists'] if l['status'] == 'objavljeno' and l.get('iz_prakse')],
    }
    (OUT / 'api' / '_kontekst.json').write_text(json.dumps(ctx, ensure_ascii=False, indent=1), encoding='utf-8')


def read(name):
    f = ROOT / 'content' / f'{name}.html'
    if not f.exists():
        print(f'OPOZORILO: manjka content/{name}.html')
        return None, None
    raw = f.read_text(encoding='utf-8')
    m = re.match(r'\s*<!--(.*?)-->\s*', raw, re.S)
    return json.loads(m.group(1)), raw[m.end():]


def reset_used():
    _used.clear()


def write(path, text):
    p = OUT / path.strip('/') / 'index.html' if path != '/' else OUT / 'index.html'
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding='utf-8')


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir()
    shutil.copytree(ROOT / 'static', OUT / 'static')
    for f in (ROOT / 'root').iterdir():
        if f.is_dir():
            shutil.copytree(f, OUT / f.name)
        else:
            shutil.copy(f, OUT / f.name)
    urls = []
    collect_videos()

    reset_used()
    meta, body = read('index')
    meta['nav'] = '/'
    meta['published'], meta['modified'] = git_dates('index')
    write('/', page(meta, home_main(body), '/', [faq_ld(body)]))
    urls.append(('/', '1.0', meta['modified'], meta))

    stories = {s: read(s.replace('/', '__'))[0] for s, _ in REFS if '/' in s}
    for slug, title, _ in SERVICES:
        reset_used()
        meta, body = read(slug)
        if meta is None: continue
        body = stories_box(slug, body, stories)
        meta['kind'] = 'service'
        meta.setdefault('crumb', title)
        meta['published'], meta['modified'] = git_dates(slug)
        m, ld = inner(meta, body, slug, [('/#storitve', 'Storitve')])
        write(f'/{slug}/', page(meta, m, f'/{slug}/', ld))
        urls.append((f'/{slug}/', '0.9', meta['modified'], meta))
    for slug, title, _ in AREAS:
        reset_used()
        meta, body = read(slug)
        if meta is None: continue
        meta.setdefault('crumb', title)
        meta['published'], meta['modified'] = git_dates(slug)
        m, ld = inner(meta, body, slug, [('/#obmocje', 'Območje')])
        write(f'/{slug}/', page(meta, m, f'/{slug}/', ld))
        urls.append((f'/{slug}/', '0.9', meta['modified'], meta))
    for slug, title in OTHER:
        reset_used()
        meta, body = read(slug)
        if meta is None: continue
        meta.setdefault('crumb', title)
        meta['nav'] = f'/{slug}/'
        meta['published'], meta['modified'] = git_dates(slug)
        if slug == 'o-meni':
            meta['page_type'] = 'ProfilePage'
        elif slug == 'kontakt':
            meta['page_type'] = 'ContactPage'
        if slug == 'ocena':
            # CTA odpre Googlov obrazec za oceno neposredno (Sebastjan 28. 11. 2026: brez vmesnega obrazca in kopiranja)
            meta['head_actions'] = f'<a class="call call-wrap" href="{BIZ["review"]}" target="_blank" rel="noopener">{ICONS_STAR}Napišite oceno</a>'
            meta['page_action'] = {'@type': 'ReviewAction', 'name': 'Napišite oceno na Googlu', 'object': {'@id': BIZ_ID},
                                   'target': {'@type': 'EntryPoint', 'urlTemplate': BIZ['review'], 'inLanguage': 'sl',
                                              'actionPlatform': ['https://schema.org/MobileWebPlatform', 'https://schema.org/DesktopWebPlatform']}}
            body = body.replace('{{OCENA}}', BIZ['review']).replace('{{MAPS}}', BIZ['maps'])
        if slug == 'piskotki':
            body = body.replace('{{PRIVOLITEV}}', privolitev_box())
        m, ld = inner(meta, body, slug, [])
        write(f'/{slug}/', page(meta, m, f'/{slug}/', ld))
        urls.append((f'/{slug}/', '0.7', meta['modified'], meta))

    reset_used()
    meta, body = read('povprasevanje')
    if meta:
        meta['kind'] = 'form'
        meta['page_type'] = 'ContactPage'
        meta['published'], meta['modified'] = git_dates('povprasevanje')
        body = body.replace('{{KRAJI}}', ''.join(f'<option value="{esc(c)}">' for c in CITIES))
        body = versioned(body)
        m, ld = inner(meta, body, 'povprasevanje', [('/kontakt/', 'Kontakt')])
        write(FORM, page(meta, m, FORM, ld))
        urls.append((FORM, '0.9', meta['modified'], meta))
    (OUT / 'openapi.json').write_text(json.dumps(openapi(), ensure_ascii=False, indent=1), encoding='utf-8')

    for slug, title in REFS:
        reset_used()
        meta, body = read(slug.replace('/', '__'))
        if meta is None: continue
        meta.setdefault('crumb', title)
        meta['nav'] = '/reference/'
        meta['published'], meta['modified'] = git_dates(slug.replace('/', '__'))
        if '/' in slug:
            meta['kind'] = 'article'
            crumbs = [('/reference/', 'Moja dela')]
        else:
            meta['page_type'] = 'CollectionPage'
            crumbs = []
        m, ld = inner(meta, body, slug, crumbs)
        write(f'/{slug}/', page(meta, m, f'/{slug}/', ld))
        urls.append((f'/{slug}/', '0.8', meta['modified'], meta))

    for slug, title in GUIDES:
        reset_used()
        meta, body = read(slug.replace('/', '__'))
        if meta is None: continue
        meta.setdefault('crumb', title)
        meta['kind'] = 'article'
        meta['published'], meta['modified'] = git_dates(slug.replace('/', '__'))
        parent = slug.split('/')[0]
        if '{{IMENIK}}' in body:
            body = body.replace('{{IMENIK}}', imenik_html())
        m, ld = inner(meta, body, slug, [(f'/{parent}/', GUIDE_PARENTS[parent])])
        if '<table class="walls imenik"' in m:
            ld.append(imenik_ld())
        write(f'/{slug}/', page(meta, m, f'/{slug}/', ld))
        urls.append((f'/{slug}/', '0.8', meta['modified'], meta))

    video_pages(urls)

    ls = lists_visible()
    if ls:
        hub = dict(LISTS['hub'])
        hub['nav'] = ''
        hub['page_type'] = 'CollectionPage'
        hub['published'], hub['modified'] = git_dates('seznami.json')
        cards = ''.join(f'<li><a href="/{KK}/{l["slug"]}/"><strong>{l["h1"]}</strong><span>{l["description"]}</span></a></li>' for l in ls)
        hbody = f'<ul class="list-cards">{cards}</ul>\n<p>Ne najdete seznama za svoje delo? <a href="{FORM}">Pošljite mi fotografijo ali opis</a>, pa vam brezplačno povem, kaj kupiti.</p>'
        reset_used()
        m, ld = inner(hub, hbody, KK, [])
        ld.append({'@type': 'ItemList', 'itemListElement': [
            {'@type': 'ListItem', 'position': i, 'url': f'{SITE}/{KK}/{l["slug"]}/', 'name': l['h1']} for i, l in enumerate(ls, 1)]})
        write(f'/{KK}/', page(hub, m, f'/{KK}/', ld))
        urls.append((f'/{KK}/', '0.8', hub['modified'], hub))
        public = []
        for l in ls:
            reset_used()
            meta = {k: l[k] for k in ('title', 'description', 'h1', 'lead', 'crumb')}
            meta['published'], meta['modified'] = git_dates('seznami.json')
            m, ld = inner(meta, list_body(l), f'{KK}/{l["slug"]}', [(f'/{KK}/', LISTS['hub']['crumb'])])
            ld.append(list_ld(l, meta))
            write(f'/{KK}/{l["slug"]}/', page(meta, m, f'/{KK}/{l["slug"]}/', ld))
            urls.append((f'/{KK}/{l["slug"]}/', '0.7', meta['modified'], meta))
            public.append({'url': f'{SITE}/{KK}/{l["slug"]}/', 'naslov': l['h1'], 'storitev': f'{SITE}/{l["service"]}/',
                           'posodobljeno': meta['modified'], 'pregledal': PERSON['name'] if l.get('pregledano') else None,
                           'na_kratko': [re.sub(r'<[^>]+>', '', x) for x in l['kratko']],
                           'material': [dict({k: m2[k] for k in ('ime', 'vrsta', 'kolicina', 'opomba')}, kje_kupiti=[{k: x[k] for k in ('trgovina', 'izdelek', 'url', 'vrsta')} for x in shop_links(l['slug'], m2['ime'])]) for m2 in l['material']],
                           'prinese_mojster': l['prinesem'], 'stene': l.get('tabela_stene', [])})
        (OUT / 'seznami.json').write_text(json.dumps({'opis': 'Seznami materiala Popravim vse. Material kupi stranka, orodje prinese mojster.',
                                                      'seznami': public}, ensure_ascii=False, indent=1), encoding='utf-8')

    reset_used()
    meta, body = read('404')
    if meta: (OUT / '404.html').write_text(page(meta, body, '/404.html'), encoding='utf-8')

    sm = ['<?xml version="1.0" encoding="UTF-8"?>',
          '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:video="http://www.google.com/schemas/sitemap-video/1.1">']
    sm += [f'  <url><loc>{SITE}{u}</loc><lastmod>{mod}</lastmod><priority>{p}</priority>'
           + ''.join(video_sitemap(v) for v in video_list(m or {}) if WATCH.get(video_key(v), u) == u) + '</url>' for u, p, mod, m in urls]
    sm.append('</urlset>')
    (OUT / 'sitemap.xml').write_text('\n'.join(sm) + '\n', encoding='utf-8')
    llms = llms_txt(urls)
    (OUT / 'llms.txt').write_text(llms, encoding='utf-8')
    ui_context(urls, llms)
    print(f'Zgrajeno: {len(urls)} strani v {OUT}')
    check_font_chars()


def video_pages(urls):
    """Stran za vsak video (/video/<ime>/), kjer je video glavna vsebina, in pregled /video/."""
    for x in VIDEOS:
        if x['own']:
            continue
        v = x['v']
        reset_used()
        sib = [y for y in VIDEOS if y['page'] == x['page'] and y is not x]
        pub, mod = git_dates(x['src_name'])
        up = iso_dt(v['upload_date'])[:10]
        meta = {'title': short_text(v['name'], 65), 'description': short_text(v['description'], 160), 'h1': esc(v['name']),
                'lead': esc(re.split(r'(?<=[.!?])\s', v['description'].strip())[0]), 'kind': 'video', 'crumb': short_text(v['name'], 60), 'nav': VIDEO_HUB, 'video': [v],
                'page_type': 'ItemPage', 'published': up, 'modified': max(mod, up)}
        meta['main_entity'] = f'{SITE}{x["watch"]}#video'
        body = '{{VIDEO}}\n'
        if v.get('transcript'):
            body += f'<h2>Kaj pokažem v videu</h2>\n<p>{esc(v["transcript"])}</p>\n'
        if v.get('youtube_short'):
            body += (f'<p>Isto na kratko: <a href="https://www.youtube.com/shorts/{v["youtube_short"]}" target="_blank" rel="noopener">'
                     f'Short na YouTubu</a>.</p>\n')
        body += (f'<h2>Več o tem delu</h2>\n<ul class="list-cards"><li><a href="{x["page"]}{x["anchor"]}"><strong>{esc(x["crumb"])}</strong>'
                 f'<span>{esc(x["desc"])}</span></a></li></ul>\n')
        if sib:
            body += ('<h2>Povezani videi</h2>\n<ul class="list-cards">' + ''.join(
                f'<li><a href="{y["watch"]}"><strong>{esc(y["v"]["name"])}</strong><span>{yt_time(y["v"]["seconds"])} · '
                f'{sl_date(iso_dt(y["v"]["upload_date"])[:10])}</span></a></li>' for y in sib) + '</ul>\n')
        body += f'<p><a href="{VIDEO_HUB}">Vsi videi popravil</a> · <a href="{FORM}">Posnemite svojo težavo</a> in pošljite video.</p>\n'
        slug = x['watch'].strip('/')
        m, ld = inner(meta, body, slug, [(VIDEO_HUB, 'Videi')])
        write(x['watch'], page(meta, m, x['watch'], ld))
        urls.append((x['watch'], '0.6', meta['modified'], meta))
    if not VIDEOS:
        return
    reset_used()
    hub = {'title': 'Videi popravil – hišni mojster Popravim vse',
           'description': 'Videi mojih popravil od začetka do konca: vrata in okna, fuge, odtoki, košnja in drobna popravila. Vsak video s povzetkom in poglavji.',
           'h1': 'Videi popravil', 'crumb': 'Videi', 'nav': VIDEO_HUB, 'page_type': 'CollectionPage',
           'lead': 'Snemam pri strankah, ki to dovolijo: kaj je bilo narobe, kako sem poiskal vzrok in kako sem ga odpravil. Vsak video ima svojo stran s povzetkom, poglavji in povezavo na storitev.'}
    hub['published'] = min(iso_dt(x['v']['upload_date'])[:10] for x in VIDEOS)
    hub['modified'] = max(iso_dt(x['v']['upload_date'])[:10] for x in VIDEOS)
    cards = ''.join(
        f'<li><a href="{x["watch"]}"><img src="{video_thumb(x["v"])}" alt="" width="480" height="360" loading="lazy">'
        f'<strong>{esc(x["v"]["name"])}</strong><span>{yt_time(x["v"]["seconds"])} · {sl_date(iso_dt(x["v"]["upload_date"])[:10])} · '
        f'{esc(x["crumb"])}</span></a></li>' for x in VIDEOS)
    hbody = (f'<ul class="list-cards video-cards">{cards}</ul>\n<p>Vse videe najdete tudi na YouTubu: '
             f'<a href="https://www.youtube.com/@popravimvse" target="_blank" rel="noopener">@popravimvse</a>.</p>\n')
    m, ld = inner(hub, hbody, VIDEO_HUB.strip('/'), [])
    ld.append({'@type': 'ItemList', 'itemListElement': [
        {'@type': 'ListItem', 'position': i, 'url': SITE + x['watch'], 'name': x['v']['name']} for i, x in enumerate(VIDEOS, 1)]})
    write(VIDEO_HUB, page(hub, m, VIDEO_HUB, ld))
    urls.append((VIDEO_HUB, '0.7', hub['modified'], hub))


def guides_llms(m):
    gs = [(s, m[f'/{s}/']) for s, _ in GUIDES if f'/{s}/' in m]
    if not gs:
        return ''
    out = ''
    for parent, label in (('ciscenje-kanalizacije', 'kanalizacija'), ('popravilo-vrat-in-oken', 'okna in vrata')):
        sub = [(s, g) for s, g in gs if s.startswith(parent + '/')]
        if sub:
            out += f'## Vodniki: {label}\n' + ''.join(f'- [{g["h1"]}]({SITE}/{s}/): {g["description"]}\n' for s, g in sub) + '\n'
    return out


def imenik_rows():
    import json as _j
    f = ROOT / 'content' / 'proizvajalci-oken.json'
    return _j.loads(f.read_text(encoding='utf-8')) if f.exists() else []


IMENIK_REGIJE = ['podravje', 'koroska', 'pomurje', 'savinjska', 'posavje', 'dolenjska', 'zasavje', 'osrednja', 'gorenjska', 'notranjska', 'jugovzhodna', 'goriska', 'obala-kras', 'drugo']


def imenik_html():
    rows = imenik_rows()
    by = {}
    for r in rows:
        by.setdefault(r['regija'], []).append(r)
    reg = [k for k in IMENIK_REGIJE if k in by]
    nav = ' · '.join(f'<a href="#{k}">{by[k][0]["regija_ime"].split(":")[0]}</a> ({len(by[k])})' for k in reg)
    out = [f'<p class="imenik-nav">{nav}</p>']
    for k in reg:
        rs = sorted(by[k], key=lambda r: r['ime'].upper())
        trs = ''.join(f'<tr><th scope="row">{esc(r["ime"])}</th><td data-label="Kraj">{esc(r["kraj"]) or "–"}</td><td data-label="Vrsta">{esc(r["vrsta"])}</td><td data-label="Stanje">{esc(r["status"])}</td></tr>' for r in rs)
        out.append(f'<h3 id="{k}">{esc(by[k][0]["regija_ime"])}</h3>\n<div class="table-wrap">\n<table class="walls imenik">\n<thead><tr><th scope="col">Podjetje</th><th scope="col">Kraj</th><th scope="col">Vrsta</th><th scope="col">Stanje</th></tr></thead>\n<tbody>{trs}</tbody>\n</table>\n</div>')
    return '\n'.join(out)


def imenik_ld():
    items = []
    for i, r in enumerate(sorted(imenik_rows(), key=lambda r: r['ime'].upper()), 1):
        org = {'@type': 'Organization', 'name': r['ime'], 'address': {'@type': 'PostalAddress', 'addressCountry': 'SI'}}
        if r.get('kraj'):
            org['address']['addressLocality'] = r['kraj']
        if r.get('od'):
            org['foundingDate'] = r['od']
        if r.get('do') and not r.get('aktivno'):
            org['dissolutionDate'] = r['do']
        items.append({'@type': 'ListItem', 'position': i, 'item': org})
    return {'@type': 'ItemList', 'name': 'Proizvajalci, monterji in prodajalci oken in vrat v Sloveniji', 'numberOfItems': len(items), 'itemListElement': items}


def videos_llms():
    if not VIDEOS:
        return ''
    return ('## Videi\n'
            f'- [Videi popravil]({SITE}{VIDEO_HUB}): vsi videi; vsak ima svojo stran s povzetkom, poglavji in povezavo na storitev\n'
            + ''.join(f'- [{x["v"]["name"]}]({SITE}{x["watch"]}): {yt_time(x["v"]["seconds"])}, '
                      + (f'https://youtu.be/{x["v"]["youtube_id"]}' if x['v'].get('youtube_id') else SITE + x['v']['src'])
                      + f'; storitev: {SITE}{x["page"]}\n' for x in VIDEOS) + '\n')


def stories_box(svc, body, stories):
    """Notranje povezave: zgodbe s terena (REFS, 'about' ali ožji 'primer_za'), ki se tičejo storitve in jih vsebina še ne omenja."""
    items = [(s, m) for s, m in stories.items() if m and svc in m.get('primer_za', m.get('about', [])) and f'/{s}/' not in body]
    if not items:
        return body
    box = ('<h2 id="primeri">Primeri iz prakse</h2>\n<ul class="list-cards">'
           + ''.join(f'<li><a href="/{s}/"><strong>{esc(m["h1"])}</strong><span>{esc(m["description"])}</span></a></li>' for s, m in items)
           + '</ul>\n')
    i = body.find('<h2>Pogosta vprašanja</h2>')
    return body[:i] + box + body[i:] if i >= 0 else body + box


def check_font_chars():
    """Opozori, če so na straneh znaki, ki jih podmnožica pisave nima (takrat zaženi tools/pisava.py)."""
    try:
        from fontTools.ttLib import TTFont
    except ImportError:
        return
    have = set()
    for f in (ROOT / 'static' / 'fonts').glob('archivo-sl-*.woff2'):
        have |= set(TTFont(f).getBestCmap())
    seen = set()
    for f in OUT.rglob('*.html'):
        t = re.sub(r'<script.*?</script>|<style.*?</style>', '', f.read_text(encoding='utf-8'), flags=re.S)
        seen |= set(html.unescape(re.sub(r'<[^>]+>', ' ', t)))
    # puščice, kljukice ipd. namenoma prikaže nadomestna pisava
    missing = sorted(c for c in seen if ord(c) > 0x7e and ord(c) not in have and not (0x2190 <= ord(c) <= 0x27bf or 0x2200 <= ord(c) <= 0x22ff)
                     and ord(c) not in (0x2116,) and not c.isspace())
    if missing:
        print('OPOZORILO: pisava nima znakov', ''.join(missing), '→ python3 tools/pisava.py, nato build znova')


if __name__ == '__main__':
    main()
