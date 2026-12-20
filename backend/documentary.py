"""In-app documentary automation: colorful motion-graphics documentary shorts
generated AND uploaded by this server itself (no Muse chat involved).

Style (user feedback 2026-12-20): COLORFUL animation - deep blue / teal /
orange / red / purple gradients, never black-and-black. Every scene moves:
stamp scale-in, date tiles dropping, map route drawing, newspaper fly-in,
pulse rings, sliding panels, sunrise ending. Kinetic word-by-word text,
small burned subtitles, engaging female voice (Aria, expressive rate/pitch),
soft generated music ducked under voice + whoosh/stamp SFX.
Rendered 720x1280 with PIL frames piped to FFmpeg, upscaled to 1080x1920
in the same encode (ultrafast, 2 threads - free-host memory safe).
"""
import os, sys, json, math, asyncio, datetime, subprocess, textwrap, random
from . import db

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.environ.get("OUTPUT_DIR", os.path.join(ROOT, "output"))
if not os.path.isabs(OUT):
    OUT = os.path.join(ROOT, OUT)
W, H, FPS = 720, 1280, 20
VOICE = "en-US-AriaNeural"  # engaging female documentary voice
VOICES = {"aria": "en-US-AriaNeural", "jenny": "en-US-JennyNeural",
          "sonia": "en-GB-SoniaNeural", "andrew": "en-US-AndrewNeural"}

# Original scripts about true mystery/history topics (facts are public domain,
# wording is ours). lines[0] is the hook.
TOPICS = [
    {"id": "mary-celeste", "title": "The Ship Found Sailing With Nobody On Board",
     "stamp": "EMPTY SHIP", "date": "DECEMBER 1872", "place": "ATLANTIC OCEAN",
     "lines": ["A ship was found sailing... with absolutely nobody on board.",
               "In December 1872, the Mary Celeste drifted across the Atlantic.",
               "Her sails were up. Her cargo was untouched. Her crew was gone.",
               "Food sat ready on the table. The captain's log ended days earlier.",
               "No storm damage. No signs of a fight. Just... silence.",
               "Ten people vanished from a perfectly seaworthy ship.",
               "One hundred and fifty years later, nobody knows why they left."],
     "tags": "mary celeste,ghost ship,unsolved mystery,true story,documentary"},
    {"id": "dyatlov", "title": "Nine Hikers Ran Into the Snow. Barefoot.",
     "stamp": "CUT OPEN", "date": "FEBRUARY 1959", "place": "URAL MOUNTAINS",
     "lines": ["Nine hikers cut their way OUT of their tent... and ran into the snow. Barefoot.",
               "In February 1959, a group camped on a frozen Russian mountain.",
               "That night, something made them slash the tent from inside.",
               "They fled into minus thirty degrees, without shoes or coats.",
               "Searchers found their footprints... walking calmly, in a line.",
               "What could frighten experienced hikers that badly?",
               "The Dyatlov Pass mystery is still officially unexplained."],
     "tags": "dyatlov pass,unsolved mystery,true story,documentary,history"},
    {"id": "roanoke", "title": "An Entire Colony Vanished. One Word Remained.",
     "stamp": "CROATOAN", "date": "AUGUST 1590", "place": "ROANOKE ISLAND",
     "lines": ["An entire colony vanished... leaving behind a single carved word.",
               "In 1587, over a hundred English settlers built a town in America.",
               "Their governor sailed home for supplies. War delayed him three years.",
               "When he returned, every house was dismantled. Every person gone.",
               "No graves. No battle signs. Just one word carved on a post: Croatoan.",
               "Did they join a friendly tribe? Or did something else happen?",
               "Four centuries on, the Lost Colony is still lost."],
     "tags": "roanoke,lost colony,unsolved mystery,history,documentary"},
    {"id": "wow-signal", "title": "A Signal From Deep Space Lasted 72 Seconds",
     "stamp": "72 SECONDS", "date": "AUGUST 1977", "place": "DEEP SPACE",
     "lines": ["For 72 seconds, something in deep space... signalled Earth.",
               "In August 1977, a radio telescope caught a powerful narrowband signal.",
               "It came from the direction of Sagittarius, 120 light years away.",
               "The astronomer circled the printout and wrote one word: Wow!",
               "It was thirty times stronger than background space noise.",
               "They listened again and again. It never repeated.",
               "Was it a comet... or was somebody really out there?"],
     "tags": "wow signal,space mystery,unsolved,true story,documentary"},
    {"id": "somerset-man", "title": "He Woke Up Speaking a Language Nobody Knew",
     "stamp": "WHO IS HE?", "date": "NOVEMBER 2005", "place": "KENT, ENGLAND",
     "lines": ["A man was found wandering a beach, in a dripping suit, saying nothing.",
               "In 2005, police in Kent, England found him soaked and silent.",
               "He could not speak. So staff gave him paper and a pencil.",
               "He drew a grand piano... then played it like a concert pianist.",
               "For months, nobody knew his name or where he came from.",
               "He was finally identified as a young man from Germany.",
               "But why he walked into the sea, he never explained."],
     "tags": "piano man,mystery,true story,documentary,unsolved"},
    {"id": "antikythera", "title": "A 2000-Year-Old Computer Was Found in a Shipwreck",
     "stamp": "ANCIENT COMPUTER", "date": "100 BC", "place": "AEGEAN SEA",
     "lines": ["Divers found a computer... on a two-thousand-year-old shipwreck.",
               "In 1901, sponge divers explored a wreck near Antikythera, Greece.",
               "Inside a lump of corroded bronze were precision gear wheels.",
               "X-rays revealed thirty-seven gears predicting eclipses and planets.",
               "Nothing this complex appears again for over a thousand years.",
               "It was an astronomical calculator, built by ancient Greeks.",
               "Who built it... and how much more did the ancient world know?"],
     "tags": "antikythera mechanism,ancient technology,history,documentary"},
    {"id": "tunguska", "title": "An Explosion Flattened 80 Million Trees",
     "stamp": "80 MILLION TREES", "date": "JUNE 1908", "place": "SIBERIA",
     "lines": ["Something exploded over Siberia... and flattened eighty million trees.",
               "On June 30th, 1908, a fireball lit up the morning sky.",
               "The blast knocked people off their feet, sixty kilometres away.",
               "Two thousand square kilometres of forest fell like matchsticks.",
               "Yet at the centre... there was no crater. Nothing.",
               "Scientists believe a space rock burst in mid-air.",
               "If it had arrived hours later, a city would have vanished."],
     "tags": "tunguska,space,history,true story,documentary"},
    {"id": "db-cooper", "title": "He Hijacked a Plane, Jumped, and Vanished Forever",
     "stamp": "NEVER FOUND", "date": "NOVEMBER 1971", "place": "PACIFIC NORTHWEST",
     "lines": ["A man hijacked a plane, took the money... and jumped into the night.",
               "In 1971, a calm passenger handed the crew a note: I have a bomb.",
               "He demanded two hundred thousand dollars and four parachutes.",
               "Somewhere over dark forests, he lowered the stairs and leapt.",
               "The FBI searched for decades. A few rotting bills were found.",
               "No body. No parachute. No name that was real.",
               "D. B. Cooper remains America's only unsolved hijacking."],
     "tags": "db cooper,unsolved mystery,true crime,documentary,history"},
    {"id": "voynich", "title": "A Book Nobody on Earth Can Read",
     "stamp": "UNREADABLE", "date": "1400s", "place": "UNKNOWN",
     "lines": ["There is a book that nobody on Earth... has ever been able to read.",
               "The Voynich Manuscript is filled with plants that do not exist.",
               "Its pages show strange diagrams, stars, and bathing figures.",
               "The writing uses an alphabet found nowhere else in history.",
               "Codebreakers from two world wars tried. All of them failed.",
               "Carbon dating says it was written in the early fourteen hundreds.",
               "Is it a lost language, a code... or an elaborate hoax?"],
     "tags": "voynich manuscript,unsolved mystery,history,documentary"},
    {"id": "atlantis-santorini", "title": "A Real City Sank in a Single Day",
     "stamp": "SANK IN A DAY", "date": "1600 BC", "place": "SANTORINI",
     "lines": ["A rich, advanced city really did sink... almost in a single day.",
               "Around 1600 BC, the island of Santorini was a trading paradise.",
               "Its people had plumbing, frescoes, and three-storey houses.",
               "Then the volcano beneath it exploded with unimaginable force.",
               "The island's centre collapsed into the sea, taking the city.",
               "Ash buried the streets so perfectly, archaeologists found meals intact.",
               "Many believe this drowned city became the legend of Atlantis."],
     "tags": "atlantis,santorini,history,documentary,true story"},
    {"id": "green-children", "title": "Two Green Children Appeared in a Village",
     "stamp": "GREEN SKIN", "date": "12th CENTURY", "place": "WOOLPIT, ENGLAND",
     "lines": ["Two children with green skin appeared... in a medieval English village.",
               "In the twelfth century, harvesters in Woolpit found a boy and girl.",
               "Their skin was green. Their clothes were strange. Their language unknown.",
               "They would only eat raw beans, and slowly, their colour faded.",
               "The girl learned English and told an impossible story.",
               "She said they came from a land of twilight, following bells.",
               "Historians still argue: lost children... or something stranger?"],
     "tags": "green children woolpit,unsolved mystery,history,documentary"},
    {"id": "sodder-children", "title": "Five Children Vanished From a Burning House",
     "stamp": "NO REMAINS", "date": "DECEMBER 1945", "place": "WEST VIRGINIA",
     "lines": ["Five children vanished from a burning house... and no remains were found.",
               "On Christmas Eve 1945, fire swept through the Sodder family home.",
               "Four children escaped. Five upstairs were never seen again.",
               "Investigators found no bones in the ashes. Not a single trace.",
               "The ladder was missing. The phone line had been cut.",
               "For decades, the parents received strange letters and sightings.",
               "Were they taken... or did the fire hide something darker?"],
     "tags": "sodder children,unsolved mystery,true story,documentary"},
]

# colorful palettes: (top, bottom, accent, accent2) - never black-dominant
PALETTES = [
    ((249, 115, 22), (190, 24, 60), (255, 214, 64), (255, 255, 255)),    # orange->crimson
    ((14, 116, 144), (30, 64, 175), (45, 212, 191), (255, 214, 64)),     # teal->blue
    ((21, 94, 117), (22, 163, 74), (250, 204, 21), (255, 255, 255)),     # teal->green map
    ((190, 24, 60), (124, 58, 237), (255, 214, 64), (255, 255, 255)),    # crimson->purple
    ((124, 58, 237), (236, 72, 153), (103, 232, 249), (255, 255, 255)),  # purple->pink
    ((2, 132, 199), (13, 148, 136), (251, 146, 60), (255, 255, 255)),    # sky->teal
    ((217, 119, 6), (185, 28, 28), (254, 240, 138), (255, 255, 255)),    # amber->red
    ((13, 148, 136), (249, 115, 22), (255, 255, 255), (255, 214, 64)),   # teal->orange sunrise
]
KINDS = ["hook", "date", "map", "chart", "timeline", "news", "infographic", "pulse", "panels", "news"]

_running = False


def _font(size, bold=True):
    from PIL import ImageFont
    names = (["NotoSans-Bold.ttf", "DejaVuSans-Bold.ttf"] if bold
             else ["NotoSans-Regular.ttf", "DejaVuSans.ttf"])
    for base in ("/usr/share/fonts/truetype/noto/", "/usr/share/fonts/truetype/dejavu/"):
        for n in names:
            if os.path.exists(base + n):
                return ImageFont.truetype(base + n, size)
    return ImageFont.load_default()


def _ease(t):
    return 1 - (1 - t) ** 3


def _lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def _gradient(top, bottom):
    from PIL import Image
    strip = Image.new("RGB", (1, H))
    for y in range(H):
        strip.putpixel((0, y), _lerp(top, bottom, y / H))
    return strip.resize((W, H))


def _wrap(draw, text, font, max_w):
    words, lines, cur = text.split(), [], ""
    for wd in words:
        trial = (cur + " " + wd).strip()
        if draw.textlength(trial, font=font) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur); cur = wd
    if cur:
        lines.append(cur)
    return lines


def _kinetic(draw, text, progress, cx, cy, accent, size=54):
    """Word-by-word kinetic text; newest word highlighted + pop scale feel."""
    words = text.split()
    shown = max(1, int(len(words) * min(1.0, progress / 0.62)))
    font = _font(size)
    # layout full text so lines don't jump as words appear
    lines, cur = [], []
    for wd in words:
        trial = " ".join(cur + [wd])
        if draw.textlength(trial, font=font) <= W - 110 or not cur:
            cur.append(wd)
        else:
            lines.append(cur); cur = [wd]
    if cur:
        lines.append(cur)
    lh = int(size * 1.28)
    y = cy - lh * len(lines) // 2
    idx = 0
    for line in lines:
        widths = [draw.textlength(wd + " ", font=font) for wd in line]
        x = cx - sum(widths) / 2
        for wd, wd_w in zip(line, widths):
            if idx < shown:
                col = accent if idx == shown - 1 and progress < 0.75 else (255, 255, 255)
                draw.text((x + 3, y + 4), wd, font=font, fill=(20, 10, 40))
                draw.text((x, y), wd, font=font, fill=col)
            x += wd_w; idx += 1
        y += lh


def _is_devanagari(text):
    return any("\u0900" <= ch <= "\u097f" for ch in text)


def _font_dev(size):
    from PIL import ImageFont
    for base in ("/usr/share/fonts/truetype/noto/", "/usr/share/fonts/truetype/dejavu/"):
        for n in ("NotoSansDevanagari-Bold.ttf", "NotoSansDevanagari-Regular.ttf"):
            if os.path.exists(base + n):
                return ImageFont.truetype(base + n, size)
    return _font(size)


def _subtitle(draw, text):
    font = _font_dev(29) if _is_devanagari(text) else _font(27, bold=False)
    lines = _wrap(draw, text, font, W - 150)[:2]
    lh, pad = 36, 16
    bh = lh * len(lines) + pad * 2
    y0 = H - 70 - bh
    draw.rounded_rectangle([45, y0, W - 45, y0 + bh], 22, fill=(15, 23, 60))
    y = y0 + pad
    for ln in lines:
        draw.text((W // 2, y), ln, font=font, fill=(255, 255, 255), anchor="ma")
        y += lh


def _scene_frame(topic, i, t, dur, base):
    """t = seconds into scene. Returns PIL image."""
    from PIL import Image, ImageDraw
    img = base.copy()
    d = ImageDraw.Draw(img, "RGBA")
    p = min(1.0, t / dur)
    top, bottom, accent, accent2 = PALETTES[i % len(PALETTES)]
    kind = "ending" if i == len(topic["lines"]) - 1 else KINDS[i % len(KINDS)]
    line = topic["lines"][i]
    rnd = random.Random(hash(topic["id"]) + i)
    # parallax drifting circles + particles (always moving)
    for k in range(7):
        cx = (rnd.randint(0, W) + t * (14 + k * 6)) % (W + 260) - 130
        cy = rnd.randint(40, H - 200) + math.sin(t * 1.3 + k) * 26
        r = 46 + k * 22
        d.ellipse([cx - r, cy - r, cx + r, cy + r],
                  fill=accent + (34,) if k % 2 else (255, 255, 255, 26))
    for k in range(26):
        px = (rnd.randint(0, W) + t * (30 + k * 3)) % W
        py = (rnd.randint(0, H) - t * 22) % H
        d.ellipse([px, py, px + 5, py + 5], fill=(255, 255, 255, 130))
    # sliding diagonal stripes top/bottom
    off = int(t * 90) % 90
    for x in range(-90, W + 90, 90):
        d.polygon([(x + off, 0), (x + off + 34, 0), (x + off - 8, 44), (x + off - 42, 44)],
                  fill=accent + (200,))
        d.polygon([(x - off, H), (x - off + 34, H), (x - off + 76, H - 44), (x - off + 42, H - 44)],
                  fill=accent + (200,))

    if kind == "hook":
        # stamp scale-in with overshoot + slight rotation
        sp = _ease(min(1.0, t / 0.55))
        scale = 0.3 + 0.85 * sp if t < 0.55 else 1.15 - 0.15 * _ease(min(1.0, (t - 0.55) / 0.3))
        sw, sh = int(560 * scale), int(150 * scale)
        stamp = Image.new("RGBA", (sw + 24, sh + 24), (0, 0, 0, 0))
        sd = ImageDraw.Draw(stamp)
        sd.rounded_rectangle([8, 8, sw + 16, sh + 16], 26, outline=(255, 255, 255, 255), width=9)
        sd.rounded_rectangle([22, 22, sw + 2, sh + 2], 18, outline=accent + (255,), width=4)
        sf = _font(max(20, int(58 * scale)))
        sd.text(((sw + 24) // 2, (sh + 24) // 2), topic["stamp"], font=sf,
                fill=(255, 255, 255), anchor="mm")
        stamp = stamp.rotate(-4, expand=True, resample=Image.BICUBIC)
        img.paste(stamp, ((W - stamp.width) // 2, 215), stamp)
        d = ImageDraw.Draw(img, "RGBA")
        _kinetic(d, line, p, W // 2, 640, accent, 56)
    elif kind == "date":
        # date tiles drop in with bounce
        tiles = topic["date"].split()
        tw = min(150, (W - 120) // max(1, len(tiles)))
        x0 = (W - tw * len(tiles) - 14 * (len(tiles) - 1)) // 2
        for j, tile in enumerate(tiles):
            tp = min(1.0, max(0.0, (t - j * 0.28) / 0.6))
            drop = _ease(tp)
            bounce = math.sin(tp * math.pi) * -18 if tp < 1 else 0
            y = int(-190 + (330 + 190) * drop + bounce)
            x = x0 + j * (tw + 14)
            d.rounded_rectangle([x + 6, y + 10, x + tw + 6, y + 150], 22, fill=(15, 23, 60, 120))
            d.rounded_rectangle([x, y, x + tw, y + 140], 22, fill=(255, 255, 255))
            d.rectangle([x, y, x + tw, y + 34], fill=accent)
            d.text((x + tw // 2, y + 88), tile, font=_font(40 if len(tile) <= 4 else 25),
                   fill=(30, 27, 75), anchor="mm")
        d.text((W // 2, 545), topic["place"], font=_font(36), fill=accent, anchor="ma")
        _kinetic(d, line, p, W // 2, 780, accent, 50)
    elif kind == "map":
        # stylized colorful map card, route draws itself, pulsing dots
        card_y = int(180 + (1 - _ease(min(1.0, t / 0.6))) * 500)
        d.rounded_rectangle([56, card_y + 12, W - 44, card_y + 512], 30, fill=(15, 23, 60, 110))
        d.rounded_rectangle([50, card_y, W - 50, card_y + 500], 30, fill=(224, 242, 254))
        for gx in range(90, W - 60, 62):
            d.line([(gx, card_y + 16), (gx, card_y + 484)], fill=(147, 197, 253), width=2)
        for gy in range(card_y + 46, card_y + 490, 62):
            d.line([(66, gy), (W - 66, gy)], fill=(147, 197, 253), width=2)
        # land blobs
        d.ellipse([80, card_y + 60, 360, card_y + 300], fill=(134, 239, 172))
        d.ellipse([380, card_y + 240, 660, card_y + 470], fill=(253, 224, 71))
        d.ellipse([430, card_y + 40, 650, card_y + 210], fill=(110, 231, 183))
        pts = [(150, card_y + 400), (250, card_y + 300), (330, card_y + 340),
               (430, card_y + 210), (560, card_y + 140)]
        total_seg = len(pts) - 1
        rp = min(1.0, max(0.0, (t - 0.5) / (dur - 1.2)))
        drawn = rp * total_seg
        for s in range(total_seg):
            frac = min(1.0, max(0.0, drawn - s))
            if frac <= 0:
                break
            a, b = pts[s], pts[s + 1]
            end = (a[0] + (b[0] - a[0]) * frac, a[1] + (b[1] - a[1]) * frac)
            d.line([a, end], fill=(220, 38, 38), width=9)
        for j, (px, py) in enumerate(pts):
            if drawn >= j - 0.01:
                pulse = 13 + 6 * math.sin(t * 6 + j)
                d.ellipse([px - pulse - 8, py - pulse - 8, px + pulse + 8, py + pulse + 8],
                          outline=(220, 38, 38, 160), width=4)
                d.ellipse([px - 13, py - 13, px + 13, py + 13], fill=(220, 38, 38),
                          outline=(255, 255, 255), width=4)
        d.text((150, card_y + 428), "START", font=_font(28), fill=(30, 27, 75), anchor="ma")
        d.text((505, card_y + 88), topic["place"][:18], font=_font(24), fill=(185, 28, 28), anchor="ma")
        _kinetic(d, line, p, W // 2, 900, accent, 48)
    elif kind == "news":
        # newspaper card fly-in + rotate settle + highlight sweep
        np_ = _ease(min(1.0, t / 0.7))
        card = Image.new("RGBA", (580, 430), (0, 0, 0, 0))
        cd = ImageDraw.Draw(card)
        cd.rounded_rectangle([6, 6, 574, 424], 18, fill=(255, 251, 235), outline=(120, 80, 20), width=3)
        cd.rectangle([6, 6, 574, 74], fill=(185, 28, 28))
        cd.text((290, 40), "THE DAILY MYSTERY", font=_font(36), fill=(255, 255, 255), anchor="mm")
        hl = _wrap(cd, topic["title"], _font(42), 510)[:3]
        y = 105
        for ln in hl:
            cd.text((290, y), ln, font=_font(42), fill=(30, 27, 75), anchor="ma"); y += 54
        sweep = min(1.0, max(0.0, (t - 0.9) / 0.8))
        if sweep > 0:
            cd.rectangle([40, y + 6, 40 + int(500 * sweep), y + 44], fill=(250, 204, 21, 190))
        cd.text((290, y + 14), topic["date"] + "  •  " + topic["place"], font=_font(27),
                fill=(90, 60, 10), anchor="ma")
        for r in range(3):
            cd.rectangle([46, y + 78 + r * 34, 534 - r * 70, y + 94 + r * 34], fill=(203, 213, 225))
        angle = -9 * (1 - np_) + math.sin(t * 2) * 0.8
        card = card.rotate(angle, expand=True, resample=Image.BICUBIC)
        final_x = (W - card.width) // 2
        cx = int(-card.width + (final_x + card.width) * np_)
        img.paste(card, (cx, 205), card)
        d = ImageDraw.Draw(img, "RGBA")
        _kinetic(d, line, p, W // 2, 880, accent, 48)
    elif kind == "chart":
        # VOX-style animated bar chart infographic
        d.rounded_rectangle([60, 205, W - 60, 700], 28, fill=(255, 255, 255, 235))
        d.text((W // 2, 245), "THE NUMBERS", font=_font(38), fill=(30, 27, 75), anchor="ma")
        vals = [0.35, 0.62, 0.48, 0.85, 1.0]
        labels = ["START", "RISE", "DIP", "SURGE", "PEAK"]
        cols = [(249,115,22),(14,116,144),(124,58,237),(236,72,153),(220,38,38)]
        base_y = 640
        for j, v in enumerate(vals):
            bp = _ease(min(1.0, max(0.0, (t - 0.3 - j * 0.22) / 0.7)))
            bh = int(300 * v * bp)
            x = 105 + j * 112
            d.rounded_rectangle([x, base_y - bh, x + 76, base_y], 12, fill=cols[j])
            if bp > 0.6:
                d.text((x + 38, base_y - bh - 42), str(int(v * 100)), font=_font(32),
                       fill=(30, 27, 75), anchor="ma")
            d.text((x + 38, base_y + 14), labels[j], font=_font(21), fill=(71, 85, 105), anchor="ma")
        d.line([(88, base_y), (W - 88, base_y)], fill=(30, 27, 75), width=5)
        _kinetic(d, line, p, W // 2, 880, accent, 48)
    elif kind == "timeline":
        # animated timeline with year markers
        d.text((W // 2, 250), "TIMELINE", font=_font(44), fill=(255, 255, 255), anchor="ma")
        y_line = 500
        tp = _ease(min(1.0, t / (dur * 0.75)))
        d.line([(70, y_line), (70 + int((W - 140) * tp), y_line)], fill=(255, 255, 255), width=9)
        years = [topic.get("date", "")[:4] or "THEN", "NEXT", "LATER", "TODAY"]
        for j, yr in enumerate(years):
            x = 110 + j * 165
            mp = min(1.0, max(0.0, (t - 0.4 - j * 0.45) / 0.4))
            if mp <= 0:
                continue
            r = int(16 + 26 * _ease(mp))
            bob = math.sin(t * 3 + j) * 6
            d.ellipse([x - r, y_line - r + bob, x + r, y_line + r + bob], fill=accent,
                      outline=(255, 255, 255), width=5)
            d.text((x, y_line + 70), yr[:9], font=_font(27), fill=(255, 255, 255), anchor="ma")
            d.line([(x, y_line - r + bob), (x, y_line - 120)], fill=(255, 255, 255, 170), width=4)
            d.rounded_rectangle([x - 52, y_line - 185, x + 52, y_line - 122], 14, fill=(255, 255, 255))
            d.text((x, y_line - 168), str(j + 1), font=_font(40), fill=(190, 24, 60), anchor="ma")
        _kinetic(d, line, p, W // 2, 850, accent, 48)
    elif kind == "infographic":
        # big-number infographic card, counting up
        cp = _ease(min(1.0, t / 0.65))
        card_y = int(230 + (1 - cp) * 420)
        d.rounded_rectangle([80, card_y + 12, W - 68, card_y + 452], 32, fill=(15, 23, 60, 110))
        d.rounded_rectangle([72, card_y, W - 72, card_y + 440], 32, fill=(255, 255, 255))
        d.rectangle([72, card_y, W - 72, card_y + 92], fill=accent)
        d.text((W // 2, card_y + 46), "KEY FACT", font=_font(40), fill=(255, 255, 255), anchor="mm")
        num = int(100 * _ease(min(1.0, max(0.0, (t - 0.5) / (dur - 1.4)))))
        d.text((W // 2, card_y + 245), f"{num}%", font=_font(150), fill=(190, 24, 60), anchor="mm")
        d.rounded_rectangle([130, card_y + 345, W - 130, card_y + 378], 16, fill=(226, 232, 240))
        d.rounded_rectangle([130, card_y + 345, 130 + int((W - 260) * num / 100), card_y + 378],
                            16, fill=(22, 163, 74))
        d.text((W // 2, card_y + 398), topic["place"][:26], font=_font(28),
               fill=(71, 85, 105), anchor="ma")
        _kinetic(d, line, p, W // 2, 900, accent, 48)
    elif kind == "pulse":
        cx, cy = W // 2, 430
        for k in range(4):
            rp = ((t * 0.55 + k / 4) % 1.0)
            r = 40 + rp * 300
            d.ellipse([cx - r, cy - r, cx + r, cy + r],
                      outline=accent + (int(220 * (1 - rp)),), width=10)
        bob = math.sin(t * 3.2) * 14
        d.ellipse([cx - 105, cy - 105 + bob, cx + 105, cy + 105 + bob], fill=(255, 255, 255))
        d.ellipse([cx - 105, cy - 105 + bob, cx + 105, cy + 105 + bob], outline=accent, width=10)
        d.text((cx, cy + bob), "?", font=_font(150), fill=(190, 24, 60), anchor="mm")
        _kinetic(d, line, p, W // 2, 830, accent, 50)
    elif kind == "panels":
        # sliding color panels with numbered beats
        for j in range(3):
            pp = _ease(min(1.0, max(0.0, (t - j * 0.3) / 0.6)))
            x = int(-560 + (86 + 560) * pp) if j % 2 == 0 else int(W - (W - 86) * pp - 0)
            if j % 2 == 1:
                x = int(W - (548 + (W - 634)) * pp)
            y = 215 + j * 165
            col = [accent, (255, 255, 255), accent2][j]
            d.rounded_rectangle([x, y, x + 548, y + 128], 26, fill=col)
            d.ellipse([x + 24, y + 24, x + 104, y + 104], fill=(30, 27, 75))
            d.text((x + 64, y + 64), str(j + 1), font=_font(46), fill=(255, 255, 255), anchor="mm")
            words = ["WHAT HAPPENED?", "WHY?", "STILL UNKNOWN"][j]
            d.text((x + 130, y + 64), words, font=_font(40),
                   fill=(30, 27, 75) if j != 0 else (255, 255, 255), anchor="lm")
        _kinetic(d, line, p, W // 2, 900, accent, 48)
    else:  # ending sunrise
        sun_y = int(760 - _ease(min(1.0, t / (dur * 0.7))) * 330)
        for k in range(12):
            ang = t * 0.25 + k * math.pi / 6
            x1, y1 = W // 2 + math.cos(ang) * 150, sun_y + math.sin(ang) * 150
            x2, y2 = W // 2 + math.cos(ang) * 235, sun_y + math.sin(ang) * 235
            d.line([(x1, y1), (x2, y2)], fill=(255, 214, 64, 220), width=13)
        d.ellipse([W // 2 - 128, sun_y - 128, W // 2 + 128, sun_y + 128], fill=(255, 214, 64))
        d.ellipse([W // 2 - 128, sun_y - 128, W // 2 + 128, sun_y + 128], outline=(255, 255, 255), width=8)
        d.text((W // 2, sun_y), "?", font=_font(140), fill=(190, 24, 60), anchor="mm")
        _kinetic(d, line, p, W // 2, 880, accent, 48)
        d.text((W // 2, 1085), "THE BLUEPRINT FILES", font=_font(38), fill=(255, 255, 255), anchor="ma")

    # progress bar + brand
    d.rounded_rectangle([60, 74, W - 60, 88], 7, fill=(255, 255, 255, 70))
    d.rounded_rectangle([60, 74, 60 + int((W - 120) * ((i + p) / len(topic["lines"]))), 88], 7,
                        fill=accent)
    subs = topic.get("subs") or []
    _subtitle(d, subs[i] if i < len(subs) and subs[i] else line)
    return img


def _run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if r.returncode != 0:
        raise RuntimeError(f"{cmd[0]} failed: {r.stderr[-700:]}")
    return r


def _probe_dur(path):
    r = _run(["ffprobe", "-v", "quiet", "-show_entries", "format=duration",
              "-of", "csv=p=0", path])
    return float(r.stdout.strip() or 0)


def _voice_line(text, path, voice=VOICE):
    """Expressive female voice per line. edge-tts Aria, slightly slower +
    brighter pitch for documentary feel; gTTS fallback; silence last resort."""
    try:
        _run([sys.executable, "-m", "edge_tts", "--voice", voice, "--rate=-5%",
              "--pitch=+2Hz", "--text", text, "--write-media", path], timeout=90)
        if os.path.getsize(path) > 1000:
            return "edge-tts"
        raise RuntimeError("empty")
    except Exception as e:
        db.log("warn", "documentary", f"edge-tts line failed ({str(e)[-120:]}), gTTS fallback")
    try:
        from gtts import gTTS
        gTTS(text, lang="en").save(path)
        if os.path.getsize(path) > 1000:
            return "gtts"
        raise RuntimeError("empty")
    except Exception as e:
        db.log("error", "documentary", f"gTTS failed too ({e}); silent line")
        _run(["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
              "-t", "4", path.replace(".mp3", ".m4a")])
        os.replace(path.replace(".mp3", ".m4a"), path)
        return "silent"


def render(topic, work, voice=VOICE):
    """Render one documentary. Returns dict with file/thumb/duration/voice."""
    os.makedirs(work, exist_ok=True)
    lines = topic["lines"]
    voice_files, durs, engines = [], [], []
    for i, line in enumerate(lines):
        vf = os.path.join(work, f"v{i}.mp3")
        engines.append(_voice_line(line, vf, voice))
        durs.append(max(3.2, _probe_dur(vf) + 0.45))
        voice_files.append(vf)
    total = sum(durs)
    # voice track: concat lines each padded to its scene duration
    inputs, filt = [], []
    for i, vf in enumerate(voice_files):
        inputs += ["-i", vf]
        filt.append(f"[{i}:a]aresample=44100,apad,atrim=0:{durs[i]:.2f}[a{i}]")
    filt.append("".join(f"[a{i}]" for i in range(len(lines))) +
                f"concat=n={len(lines)}:v=0:a=1[voice]")
    voice_wav = os.path.join(work, "voice.wav")
    _run(["ffmpeg", "-y"] + inputs + ["-filter_complex", ";".join(filt),
                                      "-map", "[voice]", voice_wav])
    # music bed + SFX synthesized: soft chord pad, whoosh per cut, stamp thump
    starts, acc = [], 0.0
    for dur in durs:
        starts.append(acc); acc += dur
    music_expr = ("0.10*sin(2*PI*196*t)+0.08*sin(2*PI*247*t)+0.07*sin(2*PI*294*t)"
                  "+0.05*sin(2*PI*392*t)*(0.6+0.4*sin(2*PI*0.25*t))")
    sfx_inputs = ["-f", "lavfi", "-i", f"aevalsrc={music_expr}:s=44100:d={total:.2f}"]
    # inputs: 0=rawvideo, 1=voice wav, 2=music, 3+=sfx
    sfx_filt = ["[2:a]lowpass=f=900,volume=0.55[music]"]
    mix_labels = ["[1:a]", "[music]"]
    n_in = 3
    for s in starts[1:]:
        sfx_inputs += ["-f", "lavfi", "-i", "anoisesrc=d=0.45:c=pink:r=44100"]
        ms = int(s * 1000)
        sfx_filt.append(f"[{n_in}:a]bandpass=f=1200:w=900,afade=t=in:d=0.12,"
                        f"afade=t=out:st=0.25:d=0.2,volume=0.35,adelay={ms}|{ms}[w{n_in}]")
        mix_labels.append(f"[w{n_in}]"); n_in += 1
    sfx_inputs += ["-f", "lavfi", "-i",
                   "aevalsrc=0.7*sin(2*PI*68*t)*exp(-9*t):s=44100:d=0.6"]
    sfx_filt.append(f"[{n_in}:a]adelay=250|250,volume=0.8[thump]")
    mix_labels.append("[thump]")
    sfx_filt.append("".join(mix_labels) +
                    f"amix=inputs={len(mix_labels)}:duration=first:dropout_transition=0,"
                    f"alimiter=limit=0.92[aout]")
    bases = [_gradient(PALETTES[i % len(PALETTES)][0], PALETTES[i % len(PALETTES)][1])
             for i in range(len(lines))]
    thumb = os.path.join(work, "thumb.jpg")
    _scene_frame(topic, 0, 1.2, durs[0], bases[0]).save(thumb, quality=88)
    final = os.path.join(work, "final.mp4")
    cmd = (["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
            "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
            "-i", voice_wav] + sfx_inputs +
           ["-filter_complex", ";".join(sfx_filt),
            "-map", "0:v", "-map", "[aout]",
            "-vf", "scale=1080:1920:flags=lanczos,fps=30",
            "-t", f"{total:.2f}", "-c:v", "libx264", "-preset", "ultrafast",
            "-crf", "23", "-threads", "2", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "160k", "-shortest", final])
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE,
                            stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    try:
        for i, dur in enumerate(durs):
            frames = int(dur * FPS)
            for f in range(frames):
                img = _scene_frame(topic, i, f / FPS, dur, bases[i])
                proc.stdin.write(img.tobytes())
        proc.stdin.close()
    except BrokenPipeError:
        pass
    err = proc.stderr.read().decode(errors="ignore")
    if proc.wait() != 0:
        raise RuntimeError(f"ffmpeg render failed: {err[-700:]}")
    return {"file": final, "thumb": thumb, "duration": total,
            "voice_engine": engines[0], "size": os.path.getsize(final)}


def pick_topic():
    used = []
    try:
        used = json.loads(db.kv_get("documentary_used_topics") or "[]")
    except Exception:
        used = []
    fresh = [t for t in TOPICS if t["id"] not in used]
    if not fresh:
        used, fresh = [], list(TOPICS)
    topic = fresh[0]
    used.append(topic["id"])
    db.kv_set("documentary_used_topics", json.dumps(used))
    return topic


def _template_topic(topic_text, long_form):
    t = topic_text.strip().rstrip(".")
    title = (t[:1].upper() + t[1:])[:90]
    lines = [
        f"There is a story about {t} that almost nobody knows.",
        "It begins in a place where everything looked completely normal.",
        "But the numbers told a very different story.",
        "Year by year, the pattern became impossible to ignore.",
        "Experts argued about what it meant. The evidence kept growing.",
        "Then came the turning point that changed everything.",
        "Today, its effects are still unfolding around us.",
        f"And the full story of {t} is still being written.",
    ]
    if long_form:
        extra = [
            "To understand it, we have to go back to the beginning.",
            "The first signs were small, and easy to dismiss.",
            "A map of the change shows how fast it spread.",
            "Behind the headlines, ordinary people felt it first.",
            "Some tried to stop it. Others tried to profit from it.",
            "The data, decade by decade, leaves little doubt.",
            "What looked like a mystery was really a chain of causes.",
            "Each cause fed the next, like dominoes falling in a line.",
            "By the time the world noticed, it was already too late to reverse.",
            "And yet, the most surprising chapter was still to come.",
            "New evidence keeps arriving, and the picture keeps sharpening.",
            "Historians now call it one of the defining stories of its age.",
            "Its lessons reach far beyond where it started.",
            "So the next time you hear about it, remember the numbers.",
            "Remember the timeline. Remember how quietly it began.",
            "Because the biggest changes rarely announce themselves.",
        ]
        lines = lines[:4] + extra + lines[4:]
    words = [w for w in title.split() if w.isalpha()]
    return {"id": "user-topic", "title": title,
            "stamp": " ".join(words[:2]).upper()[:18] or "UNTOLD",
            "date": "THE STORY", "place": "THE BLUEPRINT FILES",
            "lines": lines, "tags": "documentary,true story,history,explained"}


async def build_topic(topic_text, duration="short", hindi_subtitles=True):
    """User topic -> documentary script. Gemini (if key in env) writes
    research-style script + Hindi subtitles; else honest template +
    English subtitles. Returns (topic_dict, note)."""
    long_form = duration == "long"
    n_lines = 26 if long_form else 7
    from . import gemini
    if gemini.configured():
        prompt = (
            f'Write an original English documentary script about: "{topic_text}". '
            f"Exactly {n_lines} narration lines, each 10-18 words, strong hook first, "
            "factual, no invented statistics presented as certain. "
            + ("Also give a natural Hindi (Devanagari) subtitle translation for each line. "
               if hindi_subtitles else "")
            + 'Reply ONLY valid JSON: {"title":"...","stamp":"2-3 WORDS","date":"MONTH YEAR or era",'
              '"place":"PLACE","lines":["..."]'
            + (',"hindi":["..."]' if hindi_subtitles else "")
            + ',"tags":"comma,separated,tags"}')
        raw = await gemini.generate(prompt)
        if raw:
            try:
                txt = raw[raw.index("{"):raw.rindex("}") + 1]
                data = json.loads(txt)
                lines = [str(x).strip() for x in data.get("lines", []) if str(x).strip()]
                if len(lines) >= 5:
                    topic = {"id": "user-topic",
                             "title": str(data.get("title") or topic_text)[:90],
                             "stamp": str(data.get("stamp") or "UNTOLD")[:18].upper(),
                             "date": str(data.get("date") or "THE STORY")[:20].upper(),
                             "place": str(data.get("place") or "THE STORY")[:26].upper(),
                             "lines": lines[:30],
                             "tags": str(data.get("tags") or "documentary,true story")}
                    if hindi_subtitles:
                        hindi = [str(x).strip() for x in data.get("hindi", [])]
                        if len(hindi) >= len(topic["lines"]):
                            topic["subs"] = hindi[:len(topic["lines"])]
                            return topic, "Script + Hindi subtitles: Gemini"
                        return topic, "Script: Gemini; Hindi subtitle nahi mili, English subtitles lage"
                    return topic, "Script: Gemini; English subtitles"
            except Exception as e:
                db.log("warn", "documentary", f"Gemini script parse failed: {e}")
    topic = _template_topic(topic_text, long_form)
    note = ("Gemini key nahi hai, template script + English subtitles lage. "
            "Hindi subtitles ke liye Render env me GEMINI_API_KEY chahiye."
            if hindi_subtitles else "Template script + English subtitles")
    return topic, note


async def add_hindi_subs(topic):
    """Translate built-in topic lines to Hindi via Gemini if available."""
    from . import gemini
    if not gemini.configured():
        return "Hindi subtitles ke liye GEMINI_API_KEY chahiye; English subtitles lage"
    raw = await gemini.generate(
        "Translate each numbered English documentary line to natural Hindi "
        "(Devanagari), same count, reply ONLY a JSON array of strings.\n"
        + "\n".join(f"{i+1}. {ln}" for i, ln in enumerate(topic["lines"])))
    if raw:
        try:
            hindi = json.loads(raw[raw.index("["):raw.rindex("]") + 1])
            hindi = [str(x).strip() for x in hindi]
            if len(hindi) >= len(topic["lines"]):
                topic["subs"] = hindi[:len(topic["lines"])]
                return "Hindi subtitles: Gemini"
        except Exception:
            pass
    return "Hindi translation fail; English subtitles lage"


def _usage_bump():
    today = _ist_now().date().isoformat()
    try:
        u = json.loads(db.kv_get("documentary_usage") or "{}")
    except Exception:
        u = {}
    if u.get("date") != today:
        u = {"date": today, "count": 0, "total": u.get("total", 0)}
    u["count"] = u.get("count", 0) + 1
    u["total"] = u.get("total", 0) + 1
    db.kv_set("documentary_usage", json.dumps(u))
    return u


def _usage():
    today = _ist_now().date().isoformat()
    try:
        u = json.loads(db.kv_get("documentary_usage") or "{}")
    except Exception:
        u = {}
    return {"date": today, "today": u.get("count", 0) if u.get("date") == today else 0,
            "total": u.get("total", 0),
            "cost_note": "Free: server rendering + edge-tts voice. Gemini sirf tab "
                         "use hota hai jab GEMINI_API_KEY env me ho (script/Hindi). "
                         "Muse subscription API se use nahi ho sakti."}


def _history_add(entry):
    try:
        hist = json.loads(db.kv_get("documentary_history") or "[]")
    except Exception:
        hist = []
    hist.insert(0, entry)
    db.kv_set("documentary_history", json.dumps(hist[:30]))


def _history():
    try:
        return json.loads(db.kv_get("documentary_history") or "[]")
    except Exception:
        return []


def _set_status(**kw):
    cur = {}
    try:
        cur = json.loads(db.kv_get("documentary_status") or "{}")
    except Exception:
        cur = {}
    cur.update(kw)
    cur["updated_at"] = db.now()
    db.kv_set("documentary_status", json.dumps(cur))
    return cur


def status():
    try:
        st = json.loads(db.kv_get("documentary_status") or "{}")
    except Exception:
        st = {}
    preview = {}
    try:
        preview = json.loads(db.kv_get("documentary_preview") or "{}")
    except Exception:
        preview = {}
    if preview.get("url") and not os.path.exists(
            os.path.join(OUT, os.path.basename(preview["url"]))):
        preview = {}  # redeploy par file wipe; toota player mat dikhao
    return {"enabled": db.get_setting("documentary_automation", "1") == "1",
            "slots_ist": ["09:00", "13:00", "17:00", "21:00"],
            "running": _running, "state": st.get("state", "idle"),
            "topic": st.get("topic"), "last_result": st.get("last_result"),
            "last_error": st.get("last_error"), "updated_at": st.get("updated_at"),
            "preview": preview or None,
            "topics_total": len(TOPICS),
            "usage": _usage(), "history": _history(),
            "voices": [{"id": k, "voice": v} for k, v in VOICES.items()],
            "gemini_configured": bool(os.environ.get("GEMINI_API_KEY")),
            "claude_note": "Muse subscription ka koi official API nahi hai jisse "
                           "website video bana sake. System free server rendering + "
                           "optional Gemini key use karta hai; Muse token kharch nahi hota."}


def _seo(topic):
    title = (topic["title"] + " 😱 #Shorts")[:100]
    desc = (topic["lines"][0] + "\n\n" + " ".join(topic["lines"][1:3]) +
            "\n\nNew mystery documentary every day on The Blueprint Files 🔔\n"
            "#Shorts #UnsolvedMystery #TrueStory #Documentary #HistoryMystery "
            "#TheBlueprintFiles")
    return title, desc, topic["tags"] + ",shorts,viral shorts,unsolved mystery"


async def generate_and_publish(mode="publish", topic_text="", duration="short", voice="aria", hindi_subtitles=True):
    """mode='publish': render + upload YouTube+Instagram.
    mode='test': render only, save as website Testing Video preview."""
    global _running
    if _running:
        return {"ok": False, "error": "Documentary already ban rahi hai"}
    _running = True
    voice_id = VOICES.get(str(voice).lower(), VOICE)
    note = ""
    if topic_text and topic_text.strip():
        topic, note = await build_topic(topic_text.strip(), duration, hindi_subtitles)
    else:
        topic = pick_topic()
        if duration == "long":
            topic = dict(topic)
            topic["lines"] = topic["lines"] + [
                "But that is only the beginning of the story.",
                "The evidence, gathered over years, paints a clearer picture.",
                "Each new discovery answered one question and raised two more.",
                "The numbers, plotted over time, show how deep the mystery runs.",
                "Witnesses described the same strange details, independently.",
                "Official explanations changed again and again.",
                "What remains is a timeline with a hole in the middle.",
                "And that hole is exactly where the truth is hiding.",
                "Until it is filled, this file stays open.",
            ]
        if hindi_subtitles:
            note = await add_hindi_subs(topic)
        else:
            note = "English subtitles"
    _set_status(note=note)
    _set_status(state="rendering", topic=topic["title"], mode=mode, last_error=None)
    db.log("info", "documentary", f"Rendering '{topic['title']}' mode={mode}")
    try:
        db.init(); os.makedirs(OUT, exist_ok=True)
        vid = db.execute(
            "INSERT INTO videos(script_id,title,format,status,created_at,updated_at)"
            " VALUES(NULL,?,'short','rendering',?,?)", (topic["title"], db.now(), db.now()))
        work = os.path.join(OUT, f"doc{vid}")
        res = await asyncio.to_thread(render, topic, work, voice_id)
        final = os.path.join(OUT, f"video{vid}.mp4")
        os.replace(res["file"], final)
        thumb = os.path.join(OUT, f"thumb{vid}.jpg")
        os.replace(res["thumb"], thumb)
        db.execute("UPDATE videos SET status='ready',file_path=?,thumbnail_path=?,"
                   "duration_sec=?,updated_at=? WHERE id=?",
                   (final, thumb, res["duration"], db.now(), vid))
        preview = {"url": f"/output/video{vid}.mp4", "thumb": f"/output/thumb{vid}.jpg",
                   "topic": topic["title"], "at": db.now(),
                   "duration_sec": round(res["duration"], 1),
                   "voice_engine": res["voice_engine"]}
        db.kv_set("documentary_preview", json.dumps(preview))
        result = {"ok": True, "video_id": vid, "topic": topic["title"],
                  "preview": preview, "published": [], "note": note,
                  "duration_mode": duration, "voice": voice_id}
        _usage_bump()
        if mode == "publish":
            from . import publish
            title, desc, tags = _seo(topic)
            for platform in ("youtube", "instagram"):
                publish.schedule(vid, platform, title, desc, db.now(), tags=tags)
            result["published"] = await publish.run_queue()
            _mark_slot_done()
        _history_add({"topic": topic["title"], "at": db.now(), "mode": mode,
                      "thumb": preview["thumb"], "url": preview["url"],
                      "duration_sec": preview["duration_sec"],
                      "published": result["published"], "note": note})
        _set_status(state="done", last_result=result)
        db.log("info", "documentary",
               f"Done '{topic['title']}' mode={mode} published={result['published']}")
        return result
    except Exception as e:
        _set_status(state="failed", last_error=str(e)[:500])
        db.log("error", "documentary", f"Failed '{topic['title']}': {e}")
        return {"ok": False, "error": str(e)[:500], "topic": topic["title"]}
    finally:
        _running = False


def _ist_now():
    return datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=5, minutes=30)))


def _mark_slot_done():
    now = _ist_now()
    passed = [s for s in ("09:00", "13:00", "17:00", "21:00")
              if s <= now.strftime("%H:%M")]
    if not passed:
        return
    key = f"{now.date().isoformat()} {passed[-1]}"
    try:
        done = json.loads(db.kv_get("documentary_done_slots") or "[]")
    except Exception:
        done = []
    if key not in done:
        done.append(key)
        db.kv_set("documentary_done_slots", json.dumps(done[-40:]))


async def maybe_run_slot():
    """Scheduler hook: daily slots 09/13/17/21 IST, catch up one missed slot.
    Old text-card autopilot is separate and stays off."""
    if db.get_setting("documentary_automation", "1") != "1" or _running:
        return None
    now = _ist_now()
    passed = [s for s in ("09:00", "13:00", "17:00", "21:00")
              if s <= now.strftime("%H:%M")]
    if not passed:
        return None
    try:
        done = json.loads(db.kv_get("documentary_done_slots") or "[]")
    except Exception:
        done = []
    due = [s for s in passed if f"{now.date().isoformat()} {s}" not in done]
    if not due:
        return None
    # mark all passed slots done, run only the latest (one catch-up)
    for s in passed:
        key = f"{now.date().isoformat()} {s}"
        if key not in done:
            done.append(key)
    db.kv_set("documentary_done_slots", json.dumps(done[-40:]))
    db.log("info", "documentary", f"Slot {due[-1]} IST due - generating")
    return await generate_and_publish("publish")
