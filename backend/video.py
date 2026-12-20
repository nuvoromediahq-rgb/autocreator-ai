"""FFmpeg video pipeline: Pillow scene cards -> zoompan -> voice (edge-tts) ->
generated royalty-free ambient music -> subtitles -> final MP4 + thumbnail."""
import os, subprocess, json, textwrap, sys
from . import db

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.environ.get("OUTPUT_DIR", os.path.join(ROOT, "output"))
if not os.path.isabs(OUT): OUT = os.path.join(ROOT, OUT)
VOICES = {"hi": "hi-IN-MadhurNeural", "hi-male": "hi-IN-MadhurNeural",
          "en": "en-US-AndrewNeural", "en-male": "en-US-AndrewNeural"}
VOICE_CHOICES = [
    ("en-US-AndrewNeural", "Andrew - American male, warm (default)"),
    ("en-US-GuyNeural", "Guy - American male, energetic"),
    ("en-US-ChristopherNeural", "Christopher - American male, deep narrator"),
    ("en-US-EricNeural", "Eric - American male, calm"),
    ("en-US-AriaNeural", "Aria - American female, bright"),
    ("en-US-JennyNeural", "Jenny - American female, friendly"),
    ("en-GB-RyanNeural", "Ryan - British male"),
    ("en-GB-SoniaNeural", "Sonia - British female"),
    ("en-IN-PrabhatNeural", "Prabhat - Indian English male"),
    ("en-IN-NeerjaNeural", "Neerja - Indian English female"),
    ("hi-IN-MadhurNeural", "Madhur - Hindi male"),
    ("hi-IN-SwaraNeural", "Swara - Hindi female"),
]
PALETTES = [((24,18,64),(124,58,237)), ((8,47,73),(14,165,233)), ((69,10,10),(249,115,22)),
            ((5,46,22),(34,197,94)), ((59,7,100),(236,72,153))]

def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0: raise RuntimeError(f"{cmd[0]} failed: {r.stderr[-800:]}")
    return r

def font(size):
    from PIL import ImageFont
    for p in ["/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]:
        if os.path.exists(p): return ImageFont.truetype(p, size)
    return ImageFont.load_default()

def scene_image(text, w, h, idx, path, title="", palette=None):
    from PIL import Image, ImageDraw
    c1, c2 = palette or PALETTES[idx % len(PALETTES)]
    strip = Image.new("RGB", (1, h))
    for y in range(h):
        t = y / h
        strip.putpixel((0, y), tuple(int(c1[i] + (c2[i]-c1[i])*t) for i in range(3)))
    img = strip.resize((w, h))
    d = ImageDraw.Draw(img)
    d.ellipse([-w*0.3, -h*0.15, w*0.5, h*0.35], fill=tuple(min(255, c+40) for c in c2))
    body = font(max(28, w//18)); small = font(max(20, w//34))
    if title:
        d.text((w//2, int(h*0.10)), "\n".join(textwrap.wrap(title, 22)),
               font=small, fill=(255,255,255), anchor="ma", align="center")
    wrapped = "\n".join(textwrap.wrap(text, 24 if w < h else 38))
    d.multiline_text((w//2, h//2), wrapped, font=body, fill=(255,255,255),
                     anchor="mm", align="center", spacing=14)
    d.text((w//2, int(h*0.93)), "AutoCreator AI", font=small, fill=(255,255,255), anchor="ma")
    img.save(path); return path

def make_thumbnail(title, w, h, path):
    scene_image(title, w, h, 1, path)
    return path

def srt_time(s):
    ms = int((s - int(s)) * 1000); s = int(s)
    return f"{s//3600:02d}:{s%3600//60:02d}:{s%60:02d},{ms:03d}"

def make_srt(scenes, path):
    t = 0; lines = []
    for i, sc in enumerate(scenes, 1):
        dur = sc.get("duration_sec", 6)
        lines += [str(i), f"{srt_time(t)} --> {srt_time(t+dur)}", sc["narration"], ""]
        t += dur
    open(path, "w", encoding="utf-8").write("\n".join(lines)); return path

def make_voice_named(text, voice, path, rate=-5, pitch=2):
    try:
        run([sys.executable, "-m", "edge_tts", "--voice", voice,
             f"--rate={int(rate):+d}%", f"--pitch={int(pitch):+d}Hz",
             "--text", text, "--write-media", path])
        return os.path.getsize(path) > 1000
    except Exception as e:
        db.log("warn", "voice", f"preview {voice} failed: {str(e)[-150:]}")
        return False

def make_voice(text, language, path):
    """edge-tts (free Microsoft neural voices). Honest fallback: silence + log."""
    voice = db.get_setting("voice_name") or VOICES.get(language, VOICES["en"])
    try:
        run([sys.executable, "-m", "edge_tts", "--voice", voice, "--rate=+8%", "--text", text,
             "--write-media", path])
        if os.path.getsize(path) > 1000:
            db.log("info", "voice", f"edge-tts voice generated ({voice})"); return True
        raise RuntimeError("empty audio")
    except Exception as e:
        db.log("warn", "voice", f"edge-tts failed, trying gTTS fallback: {str(e)[-200:]}")
        try:
            from gtts import gTTS
            gTTS(text[:900], lang="hi" if language.startswith("hi") else "en").save(path)
            if os.path.getsize(path) > 1000:
                db.log("info", "voice", "gTTS fallback voice generated"); return True
            raise RuntimeError("empty gTTS audio")
        except Exception as e2:
            db.log("error", "voice", f"gTTS also failed ({e2}); using SILENT audio")
        run(["ffmpeg", "-y", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
             "-t", "30", "-q:a", "9", path.replace(".mp3", ".m4a")])
        os.replace(path.replace(".mp3", ".m4a"), path); return False

def probe(path):
    r = run(["ffprobe", "-v", "quiet", "-print_format", "json",
             "-show_format", "-show_streams", path])
    return json.loads(r.stdout)

def render_video(script, fmt="short", language="hi", burn_subtitles=True, music_path=None, style=None):
    db.init(); os.makedirs(OUT, exist_ok=True)
    # 720p defaults: free hosts (512MB RAM) OOM-crash rendering 1080x1920,
    # which also wipes the ephemeral DB. Still HD for Shorts/Reels.
    w, h = (720, 1280) if fmt in ("short", "reel") else (1280, 720)
    scenes = script["scenes"]; total = sum(s.get("duration_sec", 6) for s in scenes)
    vid = db.execute("INSERT INTO videos(script_id,title,format,status,created_at,updated_at) VALUES(?,?,?,'rendering',?,?)",
                     (script.get("id"), script["title"], fmt, db.now(), db.now()))
    work = os.path.join(OUT, f"job{vid}"); os.makedirs(work, exist_ok=True)
    try:
        clips = []
        for i, sc in enumerate(scenes):
            pal = None
            if style and style.get("colors"):
                cols = style["colors"]
                def _rgb(hx): return tuple(int(hx[j:j+2], 16) for j in (1, 3, 5))
                pal = (_rgb(cols[i % len(cols)]), _rgb(cols[(i + 1) % len(cols)]))
            img = scene_image(sc["narration"], w, h, i, os.path.join(work, f"s{i}.png"), script["title"], palette=pal)
            clip = os.path.join(work, f"s{i}.mp4"); dur = sc.get("duration_sec", 6)
            run(["ffmpeg", "-y", "-loop", "1", "-i", img, "-vf",
                 f"scale={w}:{h},zoompan=z='min(zoom+0.0012,1.18)':d={dur*25}:s={w}x{h}:fps=25",
                 "-t", str(dur), "-c:v", "libx264", "-preset", "ultrafast", "-crf", "24",
                 "-threads", "2", "-pix_fmt", "yuv420p", clip])
            clips.append(clip)
        lst = os.path.join(work, "list.txt")
        open(lst, "w").write("\n".join(f"file '{c}'" for c in clips))
        silent = os.path.join(work, "silent.mp4")
        run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", silent])
        voice = os.path.join(work, "voice.mp3")
        voice_ok = make_voice(script["full_text"], language, voice)
        music = music_path
        if not music or not os.path.exists(music):
            music = os.path.join(work, "music.wav")  # generated royalty-free ambient chord
            run(["ffmpeg", "-y", "-f", "lavfi", "-i",
                 "aevalsrc=0.12*sin(2*PI*220*t)+0.09*sin(2*PI*277*t)+0.07*sin(2*PI*330*t):s=44100",
                 "-t", str(total), music])
        srt = make_srt(scenes, os.path.join(work, "subs.srt"))
        final = os.path.join(OUT, f"video{vid}.mp4")
        vf = f"subtitles={srt}:force_style='FontSize=20,Bold=1,PrimaryColour=&Hffffff,Outline=3,Shadow=1,MarginV=60'" if burn_subtitles else "null"
        run(["ffmpeg", "-y", "-i", silent, "-i", voice, "-i", music, "-filter_complex",
             f"[0:v]{vf}[v];[1:a]volume=1.0[vo];[2:a]volume=0.25,atrim=0:{total}[mu];"
             f"[vo][mu]amix=inputs=2:duration=first:dropout_transition=0[a]",
             "-map", "[v]", "-map", "[a]", "-t", str(total),
             "-c:v", "libx264", "-preset", "ultrafast", "-crf", "24", "-threads", "2",
             "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", final])
        thumb = make_thumbnail(script["title"], 720 if w < h else 1280,
                               1280 if w < h else 720, os.path.join(OUT, f"thumb{vid}.jpg"))
        info = probe(final); dur = float(info["format"]["duration"])
        db.execute("UPDATE videos SET status='ready',file_path=?,thumbnail_path=?,subtitle_path=?,duration_sec=?,updated_at=? WHERE id=?",
                   (final, thumb, srt, dur, db.now(), vid))
        db.log("info", "video", f"Video #{vid} rendered {w}x{h} {dur:.1f}s voice_ok={voice_ok}")
        return {"id": vid, "status": "ready", "file": final, "thumbnail": thumb, "srt": srt,
                "duration_sec": dur, "size_bytes": os.path.getsize(final), "voice_ok": voice_ok,
                "width": w, "height": h}
    except Exception as e:
        db.execute("UPDATE videos SET status='failed',error=?,updated_at=? WHERE id=?", (str(e)[:1000], db.now(), vid))
        db.log("error", "video", f"Video #{vid} failed: {e}"); raise

def reference_style(path):
    """Analyze a reference video's EDIT STYLE only (pace, cuts, colors,
    format) - never copies its content, frames, audio or text."""
    import re as _re
    info = probe(path); v = next((x for x in info["streams"] if x["codec_type"] == "video"), {})
    dur = float(info["format"].get("duration", 0) or 0)
    cuts = []
    try:
        r = subprocess.run(["ffmpeg", "-i", path, "-vf",
                            "select='gt(scene,0.35)',showinfo", "-f", "null", "-"],
                           capture_output=True, text=True, timeout=120)
        cuts = [float(x) for x in _re.findall(r"pts_time:([0-9.]+)", r.stderr)]
    except Exception:
        pass
    shots = len(cuts) + 1
    colors = []
    try:
        for frac in (0.1, 0.3, 0.5, 0.7, 0.9):
            r = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(max(0, dur * frac)),
                                "-i", path, "-vf", "scale=1:1", "-frames:v", "1",
                                "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                               capture_output=True, timeout=30)
            if len(r.stdout) >= 3:
                hx = "#%02x%02x%02x" % tuple(r.stdout[:3])
                if hx not in colors: colors.append(hx)
    except Exception:
        pass
    w, h = v.get("width") or 0, v.get("height") or 0
    return {"duration_sec": round(dur, 1), "width": w, "height": h,
            "vertical": h > w, "fps": v.get("avg_frame_rate"),
            "cuts": len(cuts), "avg_shot_sec": round(dur / shots, 1) if dur else 0,
            "colors": colors,
            "has_audio": any(x["codec_type"] == "audio" for x in info["streams"]),
            "note": "Style only (pace/colors/format); reference content is not copied."}
