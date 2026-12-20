"""In-app documentary automation: colorful motion-graphics documentary shorts
generated AND uploaded by this server itself (no Muse chat involved).

Style (user feedback 2026-12-20): natural story environments only -
blue sky+clouds, city, forest, ocean, mountain, space. NO flat red/orange
gradient backgrounds, NO hazard stripes. Character walks in every scene. Every scene moves:
stamp scale-in, date tiles dropping, map route drawing, newspaper fly-in,
pulse rings, sliding panels, sunrise ending. Kinetic word-by-word text,
small burned subtitles, engaging female voice (Aria, expressive rate/pitch),
soft generated music ducked under voice + whoosh/stamp SFX.
Rendered 720x1280 with PIL frames piped to FFmpeg, upscaled to 1080x1920
in the same encode (ultrafast, 2 threads - free-host memory safe).
"""
import os, sys, json, math, asyncio, datetime, subprocess, textwrap, random
from . import db, studio_core

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.environ.get("OUTPUT_DIR", os.path.join(ROOT, "output"))
if not os.path.isabs(OUT):
    OUT = os.path.join(ROOT, OUT)
W, H, FPS = 720, 1280, 20
VOICE = "en-US-AriaNeural"  # engaging female documentary voice
VOICES = {"aria": "en-US-AriaNeural", "jenny": "en-US-JennyNeural",
          "sonia": "en-GB-SoniaNeural", "andrew": "en-US-AndrewNeural",
          "christopher": "en-US-ChristopherNeural", "eric": "en-US-EricNeural",
          "guy": "en-US-GuyNeural", "ryan": "en-GB-RyanNeural",
          "neerja": "en-IN-NeerjaNeural", "prabhat": "en-IN-PrabhatNeural"}
# Real edge-tts voices (Microsoft neural, free). Preview plays actual audio.
VOICE_CATALOG = [
 {"id":"aria","voice":"en-US-AriaNeural","name":"Aria","language":"English","accent":"American","gender":"Female","style":"Engaging documentary narrator"},
 {"id":"jenny","voice":"en-US-JennyNeural","name":"Jenny","language":"English","accent":"American","gender":"Female","style":"Friendly conversational narrator"},
 {"id":"sonia","voice":"en-GB-SoniaNeural","name":"Sonia","language":"English","accent":"British","gender":"Female","style":"Calm educational narrator"},
 {"id":"neerja","voice":"en-IN-NeerjaNeural","name":"Neerja","language":"English","accent":"Indian","gender":"Female","style":"Clear news narrator"},
 {"id":"christopher","voice":"en-US-ChristopherNeural","name":"Christopher","language":"English","accent":"American","gender":"Male","style":"Deep documentary narrator"},
 {"id":"andrew","voice":"en-US-AndrewNeural","name":"Andrew","language":"English","accent":"American","gender":"Male","style":"Warm cinematic storyteller"},
 {"id":"eric","voice":"en-US-EricNeural","name":"Eric","language":"English","accent":"American","gender":"Male","style":"Calm mystery narrator"},
 {"id":"guy","voice":"en-US-GuyNeural","name":"Guy","language":"English","accent":"American","gender":"Male","style":"Energetic explainer"},
 {"id":"ryan","voice":"en-GB-RyanNeural","name":"Ryan","language":"English","accent":"British","gender":"Male","style":"Professional news narrator"},
 {"id":"prabhat","voice":"en-IN-PrabhatNeural","name":"Prabhat","language":"English","accent":"Indian","gender":"Male","style":"Conversational narrator"},
]
NARRATION_STYLES = {"deep":{"rate":-12,"pitch":-4},"news":{"rate":0,"pitch":0},
 "calm":{"rate":-8,"pitch":0},"cinematic":{"rate":-10,"pitch":-2},
 "mystery":{"rate":-14,"pitch":-3},"energetic":{"rate":8,"pitch":3},
 "conversational":{"rate":-2,"pitch":1},"engaging":{"rate":-5,"pitch":2}}
def _setting_f(key, default):
    try: return float(db.get_setting(key, str(default)))
    except Exception: return float(default)
def studio_settings():
    return {"voice_rate": _setting_f("voice_rate", -5), "voice_pitch": _setting_f("voice_pitch", 2),
      "narration_style": db.get_setting("narration_style","engaging"),
      "default_voice": db.get_setting("documentary_voice","aria"),
      "vol_voice": _setting_f("vol_voice", 1.0), "vol_music": _setting_f("vol_music", 0.55),
      "vol_sfx": _setting_f("vol_sfx", 0.35), "vol_ambient": _setting_f("vol_ambient", 0.15),
      "subtitle_size": _setting_f("subtitle_size", 27),
      "subtitle_position": db.get_setting("subtitle_position","bottom")}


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
    ((24, 78, 190), (125, 199, 248), (250, 204, 21), (255, 255, 255)),   # blue sky
    ((14, 116, 144), (103, 232, 249), (250, 204, 21), (255, 255, 255)),  # teal sea sky
    ((21, 101, 52), (134, 239, 172), (254, 240, 138), (255, 255, 255)),  # forest green
    ((12, 30, 90), (56, 120, 210), (125, 211, 252), (255, 255, 255)),    # space navy
    ((2, 132, 199), (186, 230, 253), (22, 163, 74), (255, 255, 255)),    # mountain sky
    ((8, 90, 140), (45, 212, 191), (254, 240, 138), (255, 255, 255)),    # ocean teal
    ((30, 90, 160), (165, 220, 250), (34, 197, 94), (255, 255, 255)),    # city morning
    ((16, 70, 120), (110, 200, 235), (250, 204, 21), (255, 255, 255)),   # deep sky
]
KINDS = ["hook", "date", "map", "chart", "timeline", "news", "infographic", "pulse", "panels", "news"]
STYLES = {
 "vox": {"label":"VOX Explainer","kinds":KINDS,"caption":27},
 "cartoon": {"label":"Cartoon Documentary","kinds":["hook","date","map","panels","news","pulse","timeline","panels"],"caption":34},
 "cinematic": {"label":"Cinematic Documentary","kinds":["hook","map","date","news","pulse","timeline","infographic","panels"],"caption":27},
 "educational": {"label":"Educational Documentary","kinds":["hook","chart","timeline","infographic","map","chart","timeline","infographic"],"caption":29},
 "cartoon_history": {"label":"Cartoon History (PDF)","kinds":["hook","date","panels","news","pulse","timeline","panels","news"],"caption":30},
 "stickman": {"label":"Stickman Explainer (PDF)","kinds":["hook","panels","chart","panels","infographic","panels","chart","pulse"],"caption":36},
 "family_3d": {"label":"3D Family Moment (PDF approx)","kinds":["hook","panels","panels","pulse","panels","timeline","panels","pulse"],"caption":30},
 "coded_3d": {"label":"Coded 3D Shorts (PDF approx)","kinds":["hook","infographic","map","chart","panels","timeline","infographic","pulse"],"caption":32},
}
DURATIONS = {"short":{"lines":7,"label":"Short ~40s vertical","landscape":False},
 "long":{"lines":26,"label":"Long ~3min vertical","landscape":False},
 "doc5":{"lines":40,"label":"Documentary ~5min 16:9","landscape":True},
 "doc10":{"lines":64,"label":"Documentary ~8min cap (10min manga)","landscape":True},
 "doc15":{"lines":64,"label":"Documentary ~8min cap (15min manga)","landscape":True},
 "doc20":{"lines":64,"label":"Documentary ~8min cap (20min manga)","landscape":True},
 "doc30":{"lines":64,"label":"Documentary ~8min cap (30min manga)","landscape":True}}
def zero_token(): return db.get_setting("zero_token_mode","0")=="1"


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


def _subtitle(draw, text, size=27, progress=1.0):
    size = int(_setting_f("subtitle_size", size))
    font = _font_dev(size+2) if _is_devanagari(text) else _font(size, bold=False)
    lines = _wrap(draw, text, font, W - 150)[:2]
    lh, pad = 36, 16
    bh = lh * len(lines) + pad * 2
    y0 = (120 if db.get_setting('subtitle_position','bottom')=='top' else H - 70 - bh)
    draw.rounded_rectangle([45, y0, W - 45, y0 + bh], 22, fill=(15, 23, 60))
    # word-sync: spoken words yellow, upcoming white (progress = scene p)
    total_words = max(1, len(text.split()))
    spoken = int(total_words * min(1.0, progress / 0.92))
    y = y0 + pad; wi = 0
    for ln in lines:
        widths = [draw.textlength(wd + " ", font=font) for wd in ln.split()]
        x = W // 2 - sum(widths) / 2
        for wd, wd_w in zip(ln.split(), widths):
            draw.text((x, y), wd, font=font,
                      fill=(250, 204, 21) if wi < spoken else (255, 255, 255))
            x += wd_w; wi += 1
        y += lh



def _cartoon_character(img, t, accent):
    """Simple original 2D cartoon presenter: walking bob, waving arm, blink,
    talking mouth, speech bubble. Drawn bottom-left, consistent outfit."""
    from PIL import ImageDraw
    d = ImageDraw.Draw(img, "RGBA")
    bob = abs(math.sin(t*5.2))*16
    cx, cy = 128, int(H-300-bob)
    # legs walking
    sw = math.sin(t*5.2)*30
    d.line([(cx-8,cy+118),(cx-8+sw,cy+188)], fill=(30,27,75), width=17)
    d.line([(cx+16,cy+118),(cx+16-sw,cy+188)], fill=(30,27,75), width=17)
    d.ellipse([cx-30+sw,cy+180,cx+6+sw,cy+200], fill=(2,132,199))
    d.ellipse([cx-2-sw,cy+180,cx+34-sw,cy+200], fill=(2,132,199))
    # body jacket
    d.rounded_rectangle([cx-46,cy+18,cx+54,cy+132],26,fill=(13,148,136))
    d.polygon([(cx-6,cy+24),(cx+22,cy+24),(cx+8,cy+86)],fill=(255,255,255))
    # waving arm
    wave = math.sin(t*7.0)*26
    d.line([(cx+46,cy+42),(cx+104,cy-28+wave)], fill=(13,148,136), width=19)
    d.ellipse([cx+88,cy-48+wave,cx+122,cy-14+wave], fill=(255,205,160))
    d.line([(cx-42,cy+42),(cx-84,cy+104)], fill=(13,148,136), width=19)
    d.ellipse([cx-100,cy+92,cx-68,cy+124], fill=(255,205,160))
    # head, hair, face
    d.ellipse([cx-52,cy-92,cx+58,cy+24], fill=(255,205,160))
    d.pieslice([cx-56,cy-100,cx+62,cy+8],180,360,fill=(76,29,149))
    blink = (t % 2.7) > 2.52
    for ex in (cx-24,cx+24):
        if blink: d.line([(ex-11,cy-34),(ex+11,cy-34)],fill=(30,27,75),width=5)
        else:
            d.ellipse([ex-11,cy-46,ex+11,cy-22],fill=(255,255,255))
            d.ellipse([ex-5,cy-40,ex+5,cy-28],fill=(30,27,75))
    d.arc([cx-26,cy-52,cx-2,cy-30],200,340,fill=(30,27,75),width=4)
    d.arc([cx+12,cy-52,cx+36,cy-30],200,340,fill=(30,27,75),width=4)
    mh = 8+int(abs(math.sin(t*9.0))*13)  # talking
    d.ellipse([cx-13,cy-8,cx+15,cy-8+mh],fill=(146,64,64))
    d.ellipse([cx-44,cy-16,cx-22,cy+2],fill=(251,146,60,150))
    d.ellipse([cx+30,cy-16,cx+52,cy+2],fill=(251,146,60,150))
    # speech bubble
    bp = min(1.0,t/0.45)
    if bp>0:
        bw=int(190*bp)
        d.rounded_rectangle([cx+92,cy-128,cx+92+bw,cy-66],20,fill=(255,255,255,242))
        d.polygon([(cx+104,cy-66),(cx+128,cy-66),(cx+92,cy-34)],fill=(255,255,255,242))
        if bp>0.7: d.text((cx+112,cy-112),"WOW!",font=_font(34),fill=(21,94,160))

KEYWORD_KINDS = [
 (("number","numbers","percent","million","millions","thousand","grew","rose","fell","data","record","feet","kilometre","degrees","journeys"), "chart"),
 (("newspaper","headline","reported","news","letter","log","book","manuscript","written","document","file"), "news"),
 (("why","mystery","unknown","nobody knows","silence","vanished","disappeared","strange"), "pulse"),
 (("year","century","decade","timeline","ago","later","then","history","ancient"), "timeline"),
 (("map","route","island","ocean","sea","mountain","forest","journey","sailed","drifted","coast","world","earth","globe"), "map"),
 (("people","crew","hikers","children","man ","woman","family","witness","city","street","streets","train","bus","car","traffic"), "panels"),
]
def scene_kind(topic, i, style="vox"):
    if i == 0: return "hook"
    if i == len(topic["lines"]) - 1: return "ending"
    line = topic["lines"][i].lower()
    kind = None
    for words, k in KEYWORD_KINDS:
        if any(w in line for w in words): kind = k; break
    if kind is None:
        kinds = STYLES.get(style, STYLES["vox"])["kinds"]
        kind = kinds[i % len(kinds)]
    # variety: never repeat previous scene kind (audit fix)
    if i > 1:
        prev_line = topic["lines"][i-1].lower()
        prev = None
        for words, k in KEYWORD_KINDS:
            if any(w in prev_line for w in words): prev = k; break
        if prev == kind:
            kinds = STYLES.get(style, STYLES["vox"])["kinds"]
            for cand in kinds:
                if cand != kind and cand not in ("hook", "ending"): return cand
    return kind
SFX_FOR = {"hook":"impact","news":"paper","date":"camera","map":"whoosh",
           "chart":"whoosh","timeline":"whoosh","pulse":"impact",
           "infographic":"reveal","panels":"whoosh","ending":"reveal"}
VISUAL_FOR = {"hook":"Stamp hook + kinetic title","date":"Date tiles + place label",
 "map":"Animated map, route draws itself","chart":"Animated bar chart / numbers",
 "timeline":"Timeline with year markers","news":"Newspaper card fly-in",
 "infographic":"Big-number infographic","pulse":"Mystery pulse rings",
 "panels":"Numbered story panels","ending":"Sunrise ending + channel name"}
STYLE_PROMPT = {
 "cartoon_history":"2D cel-animated, bold uneven ink outlines, cross-hatched shading, dramatic light, consistent character from reference sheet, no text",
 "stickman":"flat vector stickman, bright game-like environment, bold outlines, funny physical demo, consistent character, no text",
 "family_3d":"premium stylised 3D animation, big expressive eyes, soft cinematic light, consistent characters, no text",
 "coded_3d":"flat toon colours, dark ink outline, simple 3D shapes, pop-in objects, camera always moving, no text",
 "vox":"clean explainer motion graphics, animated map/chart/infographic, kinetic type, no text",
 "cartoon":"2D cartoon documentary, expressive character, historical environment, no text",
 "cinematic":"cinematic environment, atmospheric light, depth and parallax, no text",
 "educational":"educational diagram, animated chart and labels, clean colours, no text"}
def _scene_prompts(topic, line, kind, style):
    base = STYLE_PROMPT.get(style, STYLE_PROMPT["vox"])
    img = f"{base}. Scene showing: {line} Setting: {topic.get('place','')}. Visual: {VISUAL_FOR.get(kind,kind)}."
    vid = f"Animate the reference image: slow camera push-in, subject performs the action in '{line}', environment moves with parallax, smooth ease, end on a held pose. No text, no camera shake except tiny hit shake."
    return img, vid
def storyboard(topic, durs=None, style="vox"):
    out=[]
    for i,line in enumerate(topic["lines"]):
        kind=scene_kind(topic,i,style)
        out.append({"scene":i+1,"narration":line,"visual":VISUAL_FOR.get(kind,kind),
          "kind":kind,"animation":style,"camera":"slow zoom/pan",
          "on_screen_text":(topic.get("stamp") if kind=="hook" else topic.get("place","")),
          "sfx":SFX_FOR.get(kind,"whoosh"),"music":"soft documentary bed",
          "duration_sec":round(durs[i],1) if durs and i<len(durs) else 5.0,
          "transition":"whoosh cut",
          "image_prompt": _scene_prompts(topic,line,kind,style)[0],
          "video_prompt": _scene_prompts(topic,line,kind,style)[1]})
    return {"topic":topic["title"],"style":style,"scenes":out}
def _illustration(d, line, t, accent):
    """Meaningful drawn element matching narration keywords (not random)."""
    low=line.lower(); cx,cy=W//2,430; bob=math.sin(t*2.4)*10
    if any(w in low for w in ("ship","sail","ocean","sea","boat","wreck")):
        for k in range(3):
            y=cy+150+k*34; off=int(math.sin(t*2+k)*22)
            pts=[(x, y+int(math.sin((x+off)/46)*12)) for x in range(70,W-60,24)]
            d.line(pts, fill=(125,211,252,220), width=8)
        d.polygon([(cx-170,cy+120+bob),(cx+180,cy+120+bob),(cx+120,cy+185+bob),(cx-110,cy+185+bob)],fill=(120,53,15))
        d.line([(cx,cy+120+bob),(cx,cy-190+bob)],fill=(255,255,255),width=10)
        d.polygon([(cx+8,cy-185+bob),(cx+8,cy+60+bob),(cx+150,cy+60+bob)],fill=(255,251,235))
        d.polygon([(cx-8,cy-150+bob),(cx-8,cy+60+bob),(cx-125,cy+60+bob)],fill=accent)
    elif any(w in low for w in ("mountain","snow","tent","hiker","frozen","winter")):
        d.polygon([(60,cy+210),(300,cy-160),(520,cy+210)],fill=(241,245,249))
        d.polygon([(300,cy-160),(380,cy-10),(300,cy+40),(225,cy-5)],fill=(186,230,253))
        d.polygon([(330,cy+210),(540,cy-60),(680,cy+210)],fill=(203,225,245))
        d.polygon([(cx-90,cy+210),(cx,cy+70+bob*0.3),(cx+95,cy+210)],fill=(13,148,136))
        d.polygon([(cx-32,cy+210),(cx,cy+125),(cx+34,cy+210)],fill=(120,53,15))
    elif any(w in low for w in ("city","town","colony","village","house","building")):
        rnd=random.Random(7); x=70
        while x<W-90:
            bw=rnd.randint(64,104); bh=rnd.randint(150,330)
            d.rectangle([x,cy+215-bh,x+bw,cy+215],fill=rnd.choice([(37,99,235),(14,116,144),(21,94,160),(8,145,178)]))
            for wy in range(cy+235-bh,cy+185,42):
                d.rectangle([x+14,wy,x+32,wy+20],fill=(255,214,64))
            x+=bw+14
    elif any(w in low for w in ("book","manuscript","letter","written","read","page")):
        d.rounded_rectangle([cx-190,cy-170+bob,cx+190,cy+190+bob],18,fill=(255,251,235),outline=(120,80,20),width=5)
        d.line([(cx,cy-170+bob),(cx,cy+190+bob)],fill=(203,213,225),width=5)
        for r in range(6):
            y=cy-110+r*44+bob
            d.line([(cx-155,y),(cx-30,y)],fill=(100,116,139),width=7)
            d.line([(cx+30,y),(cx+155,y)],fill=(100,116,139),width=7)
    elif any(w in low for w in ("plane","flight","jumped","parachute","sky")):
        px=cx-220+int((t*70)%440)
        d.ellipse([px-130,cy-40+bob,px+140,cy+45+bob],fill=(255,255,255))
        d.polygon([(px-10,cy),(px+80,cy-105+bob),(px+125,cy)],fill=accent)
        d.polygon([(px-125,cy-15+bob),(px-185,cy-95+bob),(px-90,cy+5+bob)],fill=(2,132,199))
    elif any(w in low for w in ("clock","time","seconds","night","morning","signal","radio","space","star")):
        d.ellipse([cx-155,cy-155+bob,cx+155,cy+155+bob],fill=(255,251,235),outline=accent,width=14)
        for k in range(12):
            a=k*math.pi/6
            d.line([(cx+math.cos(a)*125,cy+bob+math.sin(a)*125),(cx+math.cos(a)*142,cy+bob+math.sin(a)*142)],fill=(30,27,75),width=7)
        a1=-math.pi/2+t*0.9; a2=-math.pi/2+t*0.15
        d.line([(cx,cy+bob),(cx+math.cos(a1)*105,cy+bob+math.sin(a1)*105)],fill=(2,132,199),width=10)
        d.line([(cx,cy+bob),(cx+math.cos(a2)*72,cy+bob+math.sin(a2)*72)],fill=(30,27,75),width=13)
    else:
        return False
    return True

def _scene_frame(topic, i, t, dur, base, style="vox"):
    """t = seconds into scene. Returns PIL image."""
    from PIL import Image, ImageDraw
    top, bottom, accent, accent2 = PALETTES[i % len(PALETTES)]
    from . import studio_core as _sky
    img = _sky.draw_sky(base.copy(), t + i * 3.7, top, bottom, seed=i + 1)
    d = ImageDraw.Draw(img, "RGBA")
    p = min(1.0, t / dur)
    kind = scene_kind(topic, i, style)
    line = topic["lines"][i]
    rnd = random.Random(hash(topic["id"]) + i)
    # parallax drifting circles + particles (always moving)
    for k in range(3):
        cx = (rnd.randint(0, W) + t * (14 + k * 6)) % (W + 260) - 130
        cy = rnd.randint(40, H - 200) + math.sin(t * 1.3 + k) * 26
        r = 46 + k * 22
        d.ellipse([cx - r, cy - r, cx + r, cy + r],
                  fill=accent + (20,) if k % 2 else (255, 255, 255, 16))
    for k in range(12):
        px = (rnd.randint(0, W) + t * (30 + k * 3)) % W
        py = (rnd.randint(0, H) - t * 22) % H
        d.ellipse([px, py, px + 5, py + 5], fill=(255, 255, 255, 130))
    # (hazard stripes removed per user feedback)

    from . import studio_core as _envcore
    _env_early = _envcore.env_for(line) or _envcore.env_for(topic.get("title",""))
    if not _env_early:
        _env_early = ["city", "forest", "ocean", "mountain", "city", "forest"][i % 6]  # har scene alag natural background
    import re as _re
    _journey = bool(_re.search(r"\b(train|journey|bridge|rail|travel|cloud|clouds|sky|flight|plane)\b", line.lower()))
    if _journey:
        _envcore.draw_perspective_journey(img, t, accent)
        d = ImageDraw.Draw(img, "RGBA")
    elif _env_early == "city":
        _envcore.draw_city3d(img, t, ground=H - 300)
        d = ImageDraw.Draw(img, "RGBA")
    elif _env_early:
        _envcore.draw_environment(img, _env_early, t)
        d = ImageDraw.Draw(img, "RGBA")
    if _journey:
        _kinetic(d, line, p, W // 2, 300, accent, 54)
    elif kind == "hook":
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
            d.line([a, end], fill=(2, 132, 199), width=9)
        for j, (px, py) in enumerate(pts):
            if drawn >= j - 0.01:
                pulse = 13 + 6 * math.sin(t * 6 + j)
                d.ellipse([px - pulse - 8, py - pulse - 8, px + pulse + 8, py + pulse + 8],
                          outline=(220, 38, 38, 160), width=4)
                d.ellipse([px - 13, py - 13, px + 13, py + 13], fill=(2, 132, 199),
                          outline=(255, 255, 255), width=4)
        d.text((150, card_y + 428), "START", font=_font(28), fill=(30, 27, 75), anchor="ma")
        d.text((505, card_y + 88), topic["place"][:18], font=_font(24), fill=(21, 94, 160), anchor="ma")
        _kinetic(d, line, p, W // 2, 900, accent, 48)
    elif kind == "news":
        # newspaper card fly-in + rotate settle + highlight sweep
        np_ = _ease(min(1.0, t / 0.7))
        card = Image.new("RGBA", (580, 430), (0, 0, 0, 0))
        cd = ImageDraw.Draw(card)
        cd.rounded_rectangle([6, 6, 574, 424], 18, fill=(255, 251, 235), outline=(120, 80, 20), width=3)
        cd.rectangle([6, 6, 574, 74], fill=(21, 94, 160))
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
        cols = [(13,148,136),(14,116,144),(37,99,235),(34,197,94),(2,132,199)]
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
            d.text((x, y_line - 168), str(j + 1), font=_font(40), fill=(21, 94, 160), anchor="ma")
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
        d.text((W // 2, card_y + 245), f"{num}%", font=_font(150), fill=(21, 94, 160), anchor="mm")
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
        d.text((cx, cy + bob), "?", font=_font(150), fill=(21, 94, 160), anchor="mm")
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
        d.text((W // 2, sun_y), "?", font=_font(140), fill=(21, 94, 160), anchor="mm")
        _kinetic(d, line, p, W // 2, 880, accent, 48)
        d.text((W // 2, 1085), "THE BLUEPRINT FILES", font=_font(38), fill=(255, 255, 255), anchor="ma")


    if kind in ("pulse",):
        _illustration(d, line, t, accent)
    # ---- style overlays: VFX / character / environment / lower-third ----
    from PIL import ImageFilter
    if style in ("cinematic","vox"):
        # light rays + glow
        for k in range(5):
            ang = -0.9 + k*0.45 + math.sin(t*0.7+k)*0.08
            x2 = W//2 + int(math.cos(ang)*900); y2 = 180 + int(math.sin(ang)*900)
            d.polygon([(W//2,180),(x2-46,y2),(x2+46,y2)], fill=(255,240,180,26))
        gr = 190+int(24*math.sin(t*2.2))
        d.ellipse([W//2-gr,430-gr,W//2+gr,430+gr], outline=accent+(90,), width=16)
    if style == "educational":
        for gx in range(40,W,80): d.line([(gx,60),(gx,H-60)], fill=(255,255,255,28), width=2)
        for gy in range(60,H,80): d.line([(40,gy),(W-40,gy)], fill=(255,255,255,28), width=2)
        d.rounded_rectangle([48,118,330,168],14,fill=(255,255,255,230))
        d.text((66,130),"DIAGRAM",font=_font(30),fill=(30,27,75))
    # layered environment (fg/mg/bg parallax) when narration implies a place
    from . import studio_core as _core
    _env = _core.env_for(line)
    _low = (line + " " + topic.get("title", "")).lower()
    if kind == "map" or (kind == "hook" and any(w in _low for w in ("city", "world", "earth", "million"))):
        _core.draw_globe(img, t, cy=445 if kind == "map" else 425,
                         R=168 if kind == "map" else 112, accent=accent)
        d = ImageDraw.Draw(img, "RGBA")
    pass  # environment already drawn under scene content
    # character MOVES every scene: walks across frame, gestures, talks, points
    _walk_cx = int(95 + _ease(p) * (W - 190)) if i % 2 == 0 else int(W - 95 - _ease(p) * (W - 190))
    _state = "walk" if p < 0.72 else _core.RIG_STATE_FOR.get(kind, "point")
    if _state in ("idle", "talk"):
        _state = "point" if kind in ("map", "timeline") else "explain"
    _core.draw_rig(img, t + i * 1.37, accent, state=_state, cx=_walk_cx, ground=H-64, scale=0.82)
    d = ImageDraw.Draw(img, "RGBA")
    # lower third
    lt = _ease(min(1.0,t/0.5))
    lx = int(-430 + 478*lt)
    d.rounded_rectangle([lx,150,lx+430,206],16,fill=(15,23,60,205))
    d.rectangle([lx,150,lx+14,206],fill=accent)
    d.text((lx+30,163), (topic.get("place") or "THE BLUEPRINT FILES")[:24], font=_font(27), fill=(255,255,255))
    # smooth zoom/pan camera + timeline keyframes (zoom% crop/resize, pan start->end)
    _ed = (topic.get("scene_edits") or [{}]*len(topic["lines"]))[i] if i < len(topic.get("scene_edits") or []) else {}
    _z0 = float(_ed.get("zoom_start") or _ed.get("zoom") or 100) / 100.0
    _z1 = float(_ed.get("zoom_end") or _ed.get("zoom") or 100) / 100.0
    zoom = (1.0 + 0.075*p) * (_z0 + (_z1 - _z0) * _ease(p))
    zoom = max(1.0, min(2.2, zoom))
    cw,ch = int(W/zoom), int(H/zoom)
    _px = float(_ed.get("pan_start") or 0) + (float(_ed.get("pan_end") or 0) - float(_ed.get("pan_start") or 0)) * _ease(p)
    ox = int((W-cw)*max(0.0, min(1.0, 0.5+0.28*math.sin(i*1.7+p*2.2)+_px/200.0))); oy = int((H-ch)*p*0.7)
    img = img.crop((ox,oy,ox+cw,oy+ch)).resize((W,H), Image.LANCZOS)
    d = ImageDraw.Draw(img, "RGBA")
    # progress bar + brand
    d.rounded_rectangle([60, 74, W - 60, 88], 7, fill=(255, 255, 255, 70))
    d.rounded_rectangle([60, 74, 60 + int((W - 120) * ((i + p) / len(topic["lines"]))), 88], 7,
                        fill=accent)
    subs = topic.get("subs") or []
    _sub = _ed.get("subtitle") or (subs[i] if i < len(subs) and subs[i] else line)
    if db.get_setting("subtitles_enabled", "1") != "0":
        _subtitle(d, _sub, STYLES.get(style,STYLES["vox"])["caption"], progress=p)
    if _ed.get("overlay"):
        _kinetic(d, str(_ed["overlay"])[:60], min(1.0, t/0.6), W//2, 300, accent, 44)
    _tr = str(_ed.get("transition") or "")
    if _tr == "fade" and t < 0.45:
        from PIL import Image as _Im
        img = _Im.blend(_Im.new("RGB", (W, H), (18, 24, 70)), img, t/0.45)
    elif _tr == "flash" and t < 0.3:
        from PIL import Image as _Im
        img = _Im.blend(_Im.new("RGB", (W, H), (255, 255, 255)), img, t/0.3)
    elif i > 0 and t < 0.32:
        # whip/crossfade in from previous palette sky
        from PIL import Image as _Im, ImageDraw as _ID
        _pt, _pb = PALETTES[(i - 1) % len(PALETTES)][:2]
        _prev = studio_core.draw_sky(_Im.new("RGB", (W, H)), t + (i - 1) * 3.7, _pt, _pb, seed=i)
        img = _Im.blend(_prev, img, _ease(t / 0.32))
        _wd = _ID.Draw(img, "RGBA")
        _streak = int((1 - t / 0.32) * 160)
        for _sy in range(120, H - 120, 130):
            _wd.line([(0, _sy), (_streak * 3, _sy)], fill=(255, 255, 255, 90), width=7)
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
        st = studio_settings()
        rate = int(max(-40, min(40, st["voice_rate"]))); pitch = int(max(-20, min(20, st["voice_pitch"])))
        _run([sys.executable, "-m", "edge_tts", "--voice", voice, f"--rate={rate:+d}%",
              f"--pitch={pitch:+d}Hz", "--text", text, "--write-media", path], timeout=90)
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


def render(topic, work, voice=VOICE, style="vox", landscape=False):
    """Render one documentary. Returns dict with file/thumb/duration/voice."""
    os.makedirs(work, exist_ok=True)
    lines = topic["lines"]
    voice_files, durs, engines = [], [], []
    for i, line in enumerate(lines):
        vf = os.path.join(work, f"v{i}.mp3")
        engines.append(_voice_line(line, vf, voice))
        _ed = (topic.get("scene_edits") or [{}]*len(lines))[i] if i < len(topic.get("scene_edits") or []) else {}
        _ov = float(_ed.get("duration_sec") or 0)
        durs.append(max(1.5, _ov) if _ov else max(3.2, _probe_dur(vf) + 0.45))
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
    ss = studio_settings()
    sfx_filt = [f"[2:a]lowpass=f=900,volume={ss['vol_music']:.2f}[music]", f"[1:a]volume={ss['vol_voice']:.2f}[voicev]"]
    mix_labels = ["[voicev]", "[music]"]
    n_in = 3
    for si, s in enumerate(starts[1:], start=1):
        kind = scene_kind(topic, si, style); sfx = SFX_FOR.get(kind, "whoosh")
        if sfx == "paper":
            sfx_inputs += ["-f", "lavfi", "-i", "anoisesrc=d=0.7:c=white:r=44100"]
            filt_sfx = "highpass=f=2500,afade=t=in:d=0.08,afade=t=out:st=0.4:d=0.3"
        elif sfx == "camera":
            sfx_inputs += ["-f", "lavfi", "-i", "aevalsrc=0.8*sin(2*PI*2400*t)*exp(-60*t):s=44100:d=0.25"]
            filt_sfx = "afade=t=out:st=0.12:d=0.12"
        elif sfx in ("impact", "reveal"):
            sfx_inputs += ["-f", "lavfi", "-i", "aevalsrc=0.75*sin(2*PI*72*t)*exp(-7*t):s=44100:d=0.7"]
            filt_sfx = "afade=t=out:st=0.45:d=0.25"
        else:
            sfx_inputs += ["-f", "lavfi", "-i", "anoisesrc=d=0.45:c=pink:r=44100"]
            filt_sfx = "bandpass=f=1200:w=900,afade=t=in:d=0.12,afade=t=out:st=0.25:d=0.2"
        ms = int(s * 1000)
        sfx_filt.append(f"[{n_in}:a]{filt_sfx},volume={ss['vol_sfx']:.2f},adelay={ms}|{ms}[w{n_in}]")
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
    _scene_frame(topic, 0, 1.2, durs[0], bases[0], style).save(thumb, quality=88)
    final = os.path.join(work, "final.mp4")
    cmd = (["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
            "-s", ("1280x720" if landscape else f"{W}x{H}"), "-r", str(FPS), "-i", "-",
            "-i", voice_wav] + sfx_inputs +
           ["-filter_complex", ";".join(sfx_filt),
            "-map", "0:v", "-map", "[aout]",
            "-vf", ("scale=1920:1080:flags=lanczos,fps=30" if landscape else "scale=1080:1920:flags=lanczos,fps=30"),
            "-t", f"{total:.2f}", "-c:v", "libx264", "-preset", "ultrafast",
            "-crf", "23", "-threads", "2", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "160k", "-shortest", final])
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE,
                            stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    try:
        for i, dur in enumerate(durs):
            frames = int(dur * FPS)
            for f in range(frames):
                img = _scene_frame(topic, i, f / FPS, dur, bases[i], style)
                if landscape:
                    from PIL import ImageFilter
                    bg = img.resize((1280,720)).filter(ImageFilter.GaussianBlur(28))
                    fg = img.resize((405,720))
                    bg.paste(fg,(437,0)); img = bg
                proc.stdin.write(img.tobytes())
        proc.stdin.close()
    except BrokenPipeError:
        pass
    err = proc.stderr.read().decode(errors="ignore")
    if proc.wait() != 0:
        raise RuntimeError(f"ffmpeg render failed: {err[-700:]}")
    return {"file": final, "thumb": thumb, "duration": total, "scene_durs": durs,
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
    low = t.lower()
    if "brain" in low:
        lines = [
            "Right now, eighty six billion neurons in your brain are firing.",
            "Every signal travels like a train through a city of streets.",
            "The numbers are staggering, millions of messages every second.",
            "A map of the brain shows memory, vision and emotion in separate districts.",
            "People think the brain is a computer, but it rewires itself daily.",
            "Then a signal crosses a synapse, and a thought is born.",
            "Today scientists chart this network year by year.",
            "Your brain is the most complex map we have ever tried to draw.",
        ]
    elif "internet" in low:
        lines = [
            "Under the ocean, cables carry almost the entire internet.",
            "A message crosses the world map in less than a blink.",
            "Billions of people send data through these routes every day.",
            "The numbers grew from a few computers to a planet wide network.",
            "People see a screen, but the real journey is under the sea.",
            "Then routers pass your message from city to city like trains.",
            "Today a single cable cut can silence a whole country.",
            "The internet is a map drawn on the floor of the ocean.",
        ]
    elif "city" in low:
        lines = [
            "Before sunrise, a city of millions is already moving.",
            "Trains, buses and cars pour into the streets like rivers.",
            "The numbers are huge, millions of journeys every single day.",
            "A map of the routes shows the city breathing in and out.",
            "People plan their lives around a train that must not be late.",
            "Then rush hour hits, and every street fills at once.",
            "Today smart signals time the traffic second by second.",
            "A city moves because millions of strangers move together.",
        ]
    else:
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
    if (long_form if isinstance(long_form, int) else 26 if long_form else 7) > 8:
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
    want = long_form if isinstance(long_form,int) else (26 if long_form else 7)
    beats = ["The timeline shows the change was not sudden at all.",
      "A closer look at the map reveals where it truly began.",
      "The numbers rose quietly, year after year.",
      "People closest to it noticed long before the headlines did.",
      "Every explanation raised a new and harder question.",
      "The turning point came when the evidence could not be ignored.",
      "What followed reshaped everything that came after it.",
      "Historians still debate the exact moment it changed.",
      "The records, read carefully, tell a human story.",
      "And that story is why it still matters today."]
    k=0
    while len(lines) < want:
        lines.insert(-1, beats[k % len(beats)]); k+=1
    lines = lines[:want]
    words = [w for w in title.split() if w.isalpha()]
    return {"id": "user-topic", "title": title,
            "stamp": " ".join(words[:2]).upper()[:18] or "UNTOLD",
            "date": "THE STORY", "place": "THE BLUEPRINT FILES",
            "lines": lines, "tags": "documentary,true story,history,explained"}



def _wiki_topic(topic_text, n_lines):
    """Free research: Wikipedia REST summary (no key/token). Falls back to
    template. Returns (topic, note)."""
    import urllib.request, urllib.parse
    t = topic_text.strip()
    try:
        q = urllib.parse.quote(t.replace(" ", "_"))
        req = urllib.request.Request(
            f"https://en.wikipedia.org/api/rest_v1/page/summary/{q}",
            headers={"User-Agent": "AutoCreatorAI/1.0 (documentary research)"})
        with urllib.request.urlopen(req, timeout=12) as r:
            data = json.loads(r.read().decode())
        extract = (data.get("extract") or "").strip()
        if len(extract) > 120:
            sents = [x.strip() for x in extract.replace("\n"," ").split(". ") if len(x.strip())>25]
            base = _template_topic(t, n_lines)
            lines = [base["lines"][0]] + [x.rstrip(".")+"." for x in sents[:max(2,n_lines-3)]]
            k=0
            while len(lines) < n_lines-1:
                lines.append(base["lines"][1 + (k % (len(base["lines"])-2))]); k+=1
            lines.append(base["lines"][-1])
            base["lines"] = lines[:n_lines]
            base["sources"] = [data.get("content_urls",{}).get("desktop",{}).get("page","Wikipedia")]
            base["research"] = extract[:600]
            return base, "Research: Wikipedia summary (free). English subtitles."
    except Exception as e:
        db.log("warn","documentary",f"Wikipedia research failed: {str(e)[:120]}")
    return _template_topic(t, n_lines), "Wikipedia par exact page nahi mila; template script."

async def build_topic(topic_text, duration="short", hindi_subtitles=True):
    """User topic -> documentary script. Gemini (if key in env) writes
    research-style script + Hindi subtitles; else honest template +
    English subtitles. Returns (topic_dict, note)."""
    n_lines = DURATIONS.get(duration, DURATIONS["short"])["lines"]
    long_form = n_lines
    from . import gemini
    if zero_token():
        topic, note = _wiki_topic(topic_text, n_lines)
        return topic, note + " Zero Website Token Mode ON: Gemini use nahi hua."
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
                             "lines": lines[:70],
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
    topic, wnote = _wiki_topic(topic_text, n_lines)
    note = wnote + (" Gemini key nahi hai, template/Wikipedia script + English subtitles lage. "
            "Hindi subtitles ke liye Render env me GEMINI_API_KEY chahiye."
            if hindi_subtitles else "Template script + English subtitles")
    return topic, note


async def add_hindi_subs(topic):
    """Translate built-in topic lines to Hindi via Gemini if available."""
    from . import gemini
    if zero_token():
        return "Zero Website Token Mode ON: Gemini skip, English subtitles lage"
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


def _kv_json(key):
    try: return json.loads(db.kv_get(key) or "null")
    except Exception: return None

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


def _pipeline_status():
    try:
        from . import pipeline as _pl
        return _pl.pipeline_status(_usage())
    except Exception as e:
        return {"error": str(e)[:160]}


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
    # Stable preview file: render ke dauran purani preview chalti rahe.
    _stable = os.path.join(OUT, "preview_latest.mp4")
    if os.path.exists(_stable) and os.path.getsize(_stable) > 10000:
        preview = dict(preview or {})
        preview["url"] = "/output/preview_latest.mp4"
        if os.path.exists(os.path.join(OUT, "preview_latest.jpg")):
            preview["thumb"] = "/output/preview_latest.jpg"
        preview.setdefault("topic", (st.get("last_result") or {}).get("topic", "Latest documentary"))
    elif preview.get("url") and not os.path.exists(
            os.path.join(OUT, os.path.basename(preview["url"]))):
        preview = {"missing": True,
                   "message": "Preview file server restart par ud gayi hai - nayi documentary bante hi yahi dikhegi. Neeche history me purani videos ki list hai."}
    return {"enabled": db.get_setting("documentary_automation", "1") == "1",
            "slots_ist": ["09:00", "13:00", "17:00", "21:00"],
            "running": _running, "state": st.get("state", "idle"),
            "topic": st.get("topic"), "last_result": st.get("last_result"),
            "last_error": st.get("last_error"), "updated_at": st.get("updated_at"),
            "preview": preview or None,
            "topics_total": len(TOPICS),
            "usage": _usage(), "history": _history(),
            "voices": VOICE_CATALOG, "studio_settings": studio_settings(),
            "narration_styles": list(NARRATION_STYLES),
            "storyboard": _kv_json("documentary_storyboard"),
            "gemini_configured": bool(os.environ.get("GEMINI_API_KEY")),
            "styles": [{"id":k,"label":v["label"]} for k,v in STYLES.items()],
            "durations": [{"id":k,"label":v["label"]} for k,v in DURATIONS.items()],
            "zero_token_mode": zero_token(),
            "manual_approval": db.get_setting("manual_approval","0")=="1",
            "daily_limit": int(db.get_setting("documentary_daily_limit","4") or 4),
            "seo": _kv_json("documentary_seo"),
            "thumbnails": _kv_json("documentary_thumbs"),
            "srt_url": "/api/documentary/srt" if db.kv_get("documentary_srt") else None,
            "service_table": [
              {"task":"Render/animation","service":"Server PIL+FFmpeg (free)","cost":"₹0"},
              {"task":"Voice-over","service":"edge-tts (free)","cost":"₹0"},
              {"task":"Script/Hindi subtitles","service":("Template+Wikipedia (Zero Token ON)" if zero_token() else "Gemini API key / template fallback"),"cost":"₹0 / free-tier"},
              {"task":"Publish","service":"YouTube + Instagram official APIs","cost":"₹0"},
              {"task":"Muse subscription","service":"No official API - use nahi hoti","cost":"₹0"}],
            "stages": st.get("stages"), "identity": st.get("identity"),
            "model_router": {
              "script": "template+Wikipedia (Zero Token ON)" if zero_token() else ("Gemini" if os.environ.get("GEMINI_API_KEY") else "template"),
              "voice": "edge-tts Aria expressive -> gTTS fallback",
              "visuals": "programmatic pseudo-3D PIL (globe/city3d/rig) + FFmpeg; Blender/Remotion need worker",
              "music_sfx": "synthesized, ducked under voice"},
            "capacity": studio_core.capacity(),
            "pipeline": _pipeline_status(),
            "unique_metrics": studio_core.unique_metrics(),
            "tech_note": studio_core.TECH_NOTE,
            "render_worker": (os.environ.get("RENDER_WORKER_URL") or
                              "not set - local PIL+FFmpeg engine; Blender/Remotion/"
                              "Motion Canvas ke liye alag worker server chahiye "
                              "(RENDER_WORKER_URL env set karo)"),
            "hosting_note": "Free Render server idle par so jata hai; 24/7 nahi hai. Slots server jaagne par catch-up hote hain.",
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


async def generate_and_publish(mode="publish", topic_text="", duration="short", voice="aria", hindi_subtitles=True, style="vox", parent_job_id=None):
    """mode='publish': render + upload YouTube+Instagram.
    mode='test': render only, save as website Testing Video preview."""
    global _running
    if _running:
        return {"ok": False, "error": "Documentary already ban rahi hai"}
    _running = True
    from . import jobs as _jobs
    _job = _jobs.create({"mode": mode, "topic_text": topic_text,
                         "duration": duration, "voice": voice,
                         "hindi_subtitles": hindi_subtitles, "style": style,
                         "parent_id": parent_job_id})
    _job_id = _job["id"]
    _jobs.update(_job_id, status="running", stage="research",
                 started_at=db.now())
    _set_status(job_id=_job_id)
    # Optional external rendering worker (Blender/Remotion/Motion Canvas host):
    # set RENDER_WORKER_URL to delegate; unset = local PIL+FFmpeg engine.
    _worker = os.environ.get("RENDER_WORKER_URL", "").strip()
    if _worker and topic_text != "__last__":
        try:
            import urllib.request as _rq
            _payload = json.dumps({"topic": topic_text, "mode": mode,
                                   "duration": duration, "voice": voice,
                                   "style": style}).encode()
            _req = _rq.Request(_worker.rstrip("/") + "/render", data=_payload,
                               headers={"Content-Type": "application/json"})
            with _rq.urlopen(_req, timeout=20) as _r:
                _res = json.loads(_r.read().decode() or "{}")
            if _res.get("ok"):
                _jobs.update(_job_id, status="done", stage="done",
                             finished_at=db.now(),
                             result={"delegated_to_worker": _worker})
                _running = False
                _set_status(state="delegated", last_result={"ok": True,
                            "worker": _worker, "result": _res})
                return {"ok": True, "delegated_to_worker": _worker, "result": _res}
        except Exception as e:
            db.log("warn", "documentary", f"Render worker fail, local engine: {e}")
    voice_id = VOICES.get(str(voice).lower(), VOICE)
    style = style if style in STYLES else "vox"
    if duration not in DURATIONS: duration = "short"
    cap_note = ""
    if duration in ("doc10","doc15","doc20","doc30"):
        cap_note = " Free server limit: 10/15/20/30 min ki jagah ~8 min cap par banayi (render timeout se bachne ke liye)."
    if mode=="publish" and db.get_setting("manual_approval","0")=="1":
        mode="test"; cap_note += " Manual approval ON: sirf preview bana, publish nahi hua."
    note = ""
    if topic_text == "__last__":
        saved = _kv_json("documentary_last_topic")
        if saved and saved.get("lines"):
            topic = saved; note = "Editor regenerate: wahi script, nayi settings ke saath."
        else:
            topic = pick_topic(); note = "Pichli script nahi mili, naya topic liya."
    elif topic_text and topic_text.strip():
        topic, note = await build_topic(topic_text.strip(), duration, hindi_subtitles)
    else:
        topic = pick_topic()
        if DURATIONS[duration]["lines"] > 7:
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
            beats=["The timeline, year by year, makes the pattern clear.",
             "On the map, every clue points to the same place.",
             "The numbers were checked again and again.",
             "Witnesses who never met described the same details.",
             "Official files were opened, then quietly closed.",
             "New technology gave old evidence a second life.",
             "Each answer opened a deeper question.",
             "And the file, to this day, remains open."]
            k=0
            while len(topic["lines"]) < DURATIONS[duration]["lines"]:
                topic["lines"].insert(-1, beats[k%len(beats)]); k+=1
        if hindi_subtitles:
            note = await add_hindi_subs(topic)
        else:
            note = "English subtitles"
    note = (note or "") + cap_note
    from . import studio_core as _core
    _stages = {}
    def _stage(name):
        _stages[name] = db.now(); _set_status(stages=dict(_stages))
        try: _jobs.update(_job_id, stage=name, topic=topic["title"])
        except Exception: pass
    for _n in ("research", "script", "storyboard"):
        _stage(_n)
    identity = _core.content_identity(topic, style)
    _set_status(note=note, identity=identity)
    db.kv_set("documentary_last_topic", json.dumps(topic))
    db.kv_set("documentary_storyboard", json.dumps(storyboard(topic, style=style)))
    _set_status(state="rendering", topic=topic["title"], mode=mode, last_error=None)
    db.log("info", "documentary", f"Rendering '{topic['title']}' mode={mode}")
    try:
        db.init(); os.makedirs(OUT, exist_ok=True)
        vid = db.execute(
            "INSERT INTO videos(script_id,title,format,status,created_at,updated_at)"
            " VALUES(NULL,?,'short','rendering',?,?)", (topic["title"], db.now(), db.now()))
        work = os.path.join(OUT, f"doc{vid}_{_job_id}")
        if _jobs.cancel_requested(_job_id):
            _jobs.update(_job_id, status="cancelled", stage="storyboard",
                         finished_at=db.now(),
                         error="User ne cancel kiya (render se pehle)")
            _set_status(state="cancelled", topic=topic["title"])
            return {"ok": False, "cancelled": True, "job_id": _job_id,
                    "topic": topic["title"]}
        _stage("animation"); _stage("voice")
        _t0 = __import__("time").time()
        res = await asyncio.to_thread(render, topic, work, voice_id, style, DURATIONS[duration]["landscape"])
        _core.record_render_time(__import__("time").time() - _t0)
        _stage("render")
        final = os.path.join(OUT, f"video{vid}_{_job_id}.mp4")
        os.replace(res["file"], final)
        thumb = os.path.join(OUT, f"thumb{vid}_{_job_id}.jpg")
        os.replace(res["thumb"], thumb)
        # Stable preview: copy to temp then atomic swap only on success,
        # taaki render/redeploy ke beech purani preview 404 na ho.
        try:
            import shutil as _sh
            _tmp = os.path.join(OUT, "preview_latest.tmp.mp4")
            _sh.copyfile(final, _tmp)
            os.replace(_tmp, os.path.join(OUT, "preview_latest.mp4"))
            _ttmp = os.path.join(OUT, "preview_latest.tmp.jpg")
            _sh.copyfile(thumb, _ttmp)
            os.replace(_ttmp, os.path.join(OUT, "preview_latest.jpg"))
        except Exception as e:
            db.log("warn", "documentary", f"preview_latest copy fail: {e}")
        db.execute("UPDATE videos SET status='ready',file_path=?,thumbnail_path=?,"
                   "duration_sec=?,updated_at=? WHERE id=?",
                   (final, thumb, res["duration"], db.now(), vid))
        db.kv_set("documentary_storyboard", json.dumps(storyboard(topic, res.get("scene_durs"), style)))
        preview = {"url": "/output/preview_latest.mp4", "thumb": "/output/preview_latest.jpg",
                   "topic": topic["title"], "at": db.now(),
                   "duration_sec": round(res["duration"], 1),
                   "voice_engine": res["voice_engine"]}
        db.kv_set("documentary_preview", json.dumps(preview))
        from . import studio
        try:
            db.kv_set("documentary_srt", studio.make_srt(topic, res.get("scene_durs") or []))
            seo_pack = studio.build_seo(topic, res.get("scene_durs") or [])
            db.kv_set("documentary_seo", json.dumps(seo_pack))
            thumbs = studio.make_thumbnails(topic["title"], topic.get("stamp",""))
            db.kv_set("documentary_thumbs", json.dumps(thumbs))
        except Exception as e:
            db.log("warn","documentary",f"SEO/thumb/SRT pack failed: {e}")
            seo_pack = None
        _stage("quality_check")
        qc = _core.qc_check(final, topic,
                            [scene_kind(topic, i, style) for i in range(len(topic["lines"]))],
                            identity)
        db.kv_set("documentary_motion_plan",
                  json.dumps(_core.motion_plan(topic, style, res.get("scene_durs"))))
        result = {"ok": True, "video_id": vid, "topic": topic["title"],
                  "preview": preview, "published": [], "note": note,
                  "duration_mode": duration, "voice": voice_id, "style": style,
                  "identity": identity, "qc": qc, "stages": dict(_stages)}
        _usage_bump()
        if mode == "publish" and not qc["passed"]:
            mode = "test"
            result["note"] = (note + " QC fail/duplicate - publish roka gaya, "
                              "sirf preview bana.").strip()
        if _jobs.cancel_requested(_job_id):
            mode = "test"
            result["note"] = (result.get("note","") +
                " Cancel manga gaya tha - preview bana, publish/backup nahi hua.").strip()
            result["cancelled"] = True
            # Independent Telegram + Drive backups + guarded temp cleanup
        try:
            if result.get("cancelled"): raise RuntimeError("cancelled - backup skip")
            from . import backup as _bk, telegram_archive as _tg
            _pub_ok = bool(result["published"]) and any(
                x.get("result") == "published" for x in result["published"])
            _bk_entry = await _bk.run_backups(identity["video_uuid"],
                                              topic["title"], final, vid)
            result["backups"] = {"telegram": _bk_entry["telegram"],
                                 "drive": _bk_entry["drive"],
                                 "local_retained": _bk_entry["local_retained"]}
            _both = (_bk_entry["telegram"]["status"] == "Uploaded"
                     and _bk_entry["drive"]["status"] == "Uploaded")
            result["temp_cleanup"] = _tg.guarded_cleanup(
                final, {"status": "archived" if _both else "pending"}, _pub_ok)
        except Exception as e:
            db.log("warn", "backup", f"Backup hook fail: {e}")
        _core.ledger_add({**identity, "topic": topic["title"], "at": db.now(),
                              "published": False, "rejected": True, "qc": qc["passed"]})
        if mode == "publish":
            _stage("publish")
            from . import publish
            if seo_pack:
                title, desc, tags = seo_pack["title"], seo_pack["description"], seo_pack["tags"]
            else:
                title, desc, tags = _seo(topic)
            for platform in ("youtube", "instagram"):
                publish.schedule(vid, platform, title, desc, db.now(), tags=tags)
            result["published"] = await publish.run_queue()
            # selected thumbnail -> YouTube (official API; may fail unverified)
            try:
                thumbs = _kv_json("documentary_thumbs") or {}
                sel = thumbs.get("selected",0); files = thumbs.get("files") or []
                yt_pub = next((x for x in result["published"]
                               if x.get("result")=="published" and x.get("external_id")), None)
                if yt_pub and files:
                    tpath = os.path.join(OUT, os.path.basename(files[min(sel,len(files)-1)]))
                    result["thumbnail_upload"] = await publish.set_youtube_thumbnail(
                        yt_pub["external_id"], tpath)
            except Exception as e:
                result["thumbnail_upload"] = {"ok": False, "error": str(e)[:300]}
            _mark_slot_done()
        # Telegram archive (if configured in website) + guarded temp cleanup
        try:
            if result.get("cancelled"): raise RuntimeError("cancelled - archive skip")
            from . import telegram_archive as _tg
            _pub_ok = bool(result["published"]) and any(
                x.get("result") == "published" for x in result["published"])
            _tg_entry = await asyncio.to_thread(
                _tg.archive_video, final, topic["title"], vid, identity["video_uuid"])
            if _tg_entry:
                result["telegram_archive"] = {k: _tg_entry.get(k) for k in
                    ("status", "message_id", "file_id", "size_bytes", "log")}
                result["temp_cleanup"] = _tg.guarded_cleanup(final, _tg_entry, _pub_ok)
        except Exception as e:
            db.log("warn", "telegram", f"Archive hook fail: {e}")
        _core.ledger_add({**identity, "topic": topic["title"], "at": db.now(),
                          "published": bool(result["published"]) and any(
                              x.get("result") == "published" for x in result["published"]),
                          "rejected": False, "qc": qc["passed"], "mode": mode})
        _history_add({"topic": topic["title"], "at": db.now(), "mode": mode,
                      "thumb": preview["thumb"], "url": preview["url"],
                      "duration_sec": preview["duration_sec"],
                      "published": result["published"], "note": note})
        result["job_id"] = _job_id
        _jobs.update(_job_id,
                     status="cancelled" if result.get("cancelled") else "done",
                     stage="done", finished_at=db.now(),
                     result={"video_id": vid, "topic": topic["title"],
                             "published": result["published"],
                             "qc_passed": qc["passed"]})
        _set_status(state="cancelled" if result.get("cancelled") else "done",
                    last_result=result)
        db.log("info", "documentary",
               f"Done '{topic['title']}' mode={mode} published={result['published']}")
        return result
    except Exception as e:
        try: _jobs.update(_job_id, status="failed", finished_at=db.now(),
                          error=str(e)[:500])
        except Exception: pass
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
    try:
        limit = int(db.get_setting("documentary_daily_limit","4") or 4)
    except Exception:
        limit = 4
    if _usage()["today"] >= limit:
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
    return await generate_and_publish("publish", voice=db.get_setting("documentary_voice","aria"))
