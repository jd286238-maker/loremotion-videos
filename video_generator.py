import asyncio, json, math, os, textwrap, wave, edge_tts
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from moviepy.editor import AudioFileClip, CompositeAudioClip, VideoClip, concatenate_videoclips

W, H, FPS = 1920, 1080, 24

def get_font(sz):
    for p in ("/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
        if os.path.exists(p):
            return ImageFont.truetype(p, sz)
    return ImageFont.load_default()

F_TIT, F_BIG, F_SUB, F_HUD, F_NUM = get_font(60), get_font(82), get_font(46), get_font(34), get_font(42)

def make_amb(path, dur):
    sr = 22050
    t = np.linspace(0, dur, int(sr * dur), False)
    pad = 0.03 * np.sin(2 * np.pi * 110 * t) + 0.02 * np.sin(2 * np.pi * 165 * t)
    with wave.open(path, "w") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr)
        wf.writeframes(np.int16(pad * 32767).tobytes())

async def tts(txt, mp3):
    await edge_tts.Communicate(txt, "en-US-AndrewNeural", rate="+2%").save(mp3)

def draw_host(d, cx, cy, t, mood="normal", sc=1.0):
    cy = int(cy + math.sin(t * 4.5) * 6 * sc)
    d.ellipse((cx - int(150*sc), cy + int(250*sc), cx + int(150*sc), cy + int(280*sc)), fill=(10, 18, 24, 255))
    d.rounded_rectangle((cx - int(130*sc), cy + int(75*sc), cx + int(130*sc), cy + int(270*sc)), radius=int(50*sc), fill=(22, 42, 78, 255), outline=(15, 20, 30, 255), width=5)
    d.line(((cx - int(35*sc), cy + int(90*sc)), (cx - int(35*sc), cy + int(175*sc))), fill=(230, 240, 250, 255), width=4)
    d.line(((cx + int(35*sc), cy + int(90*sc)), (cx + int(35*sc), cy + int(175*sc))), fill=(230, 240, 250, 255), width=4)
    r = int(112 * sc)
    d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(250, 250, 252, 255), outline=(18, 22, 28, 255), width=6)
    d.rounded_rectangle((cx - int(92*sc), cy - int(25*sc), cx - int(8*sc), cy + int(22*sc)), radius=9, fill=(15, 18, 22, 255))
    d.rounded_rectangle((cx + int(8*sc), cy - int(25*sc), cx + int(92*sc), cy + int(22*sc)), radius=9, fill=(15, 18, 22, 255))
    d.line(((cx - int(10*sc), cy - int(12*sc)), (cx + int(10*sc), cy - int(12*sc))), fill=(15, 18, 22, 255), width=6)
    d.line(((cx - int(75*sc), cy + int(14*sc)), (cx - int(55*sc), cy - int(16*sc))), fill=(255, 255, 255, 255), width=4)
    d.line(((cx + int(25*sc), cy + int(14*sc)), (cx + int(45*sc), cy - int(16*sc))), fill=(255, 255, 255, 255), width=4)
    if mood in ("shock", "frustrated"):
        d.line(((cx - int(65*sc), cy - int(55*sc)), (cx - int(18*sc), cy - int(36*sc))), fill=(20, 20, 20, 255), width=5)
        d.line(((cx + int(65*sc), cy - int(55*sc)), (cx + int(18*sc), cy - int(36*sc))), fill=(20, 20, 20, 255), width=5)
        d.arc((cx - int(36*sc), cy + int(42*sc), cx + int(36*sc), cy + int(82*sc)), 195, 345, fill=(20, 20, 20, 255), width=5)
    elif mood == "happy":
        d.arc((cx - int(38*sc), cy + int(28*sc), cx + int(38*sc), cy + int(70*sc)), 10, 170, fill=(20, 20, 20, 255), width=5)
    else:
        d.line(((cx - int(28*sc), cy + int(52*sc)), (cx + int(28*sc), cy + int(52*sc))), fill=(20, 20, 20, 255), width=5)

def draw_crowd_character(d, cx, cy, t, shirt_col, mood="normal", label=""):
    cy = int(cy + math.sin(t * 4.0 + cx) * 4)
    d.line(((cx - 18, cy + 160), (cx - 18, cy + 255)), fill=(22, 26, 34, 255), width=12)
    d.line(((cx + 18, cy + 160), (cx + 18, cy + 255)), fill=(22, 26, 34, 255), width=12)
    d.rounded_rectangle((cx - 56, cy + 52, cx + 56, cy + 175), radius=24, fill=shirt_col + (255,), outline=(18, 22, 28, 255), width=4)
    d.ellipse((cx - 54, cy - 54, cx + 54, cy + 54), fill=(250, 250, 252, 255), outline=(18, 22, 28, 255), width=5)
    d.ellipse((cx - 26, cy - 14, cx - 10, cy + 4), fill=(15, 18, 22, 255))
    d.ellipse((cx + 10, cy - 14, cx + 26, cy + 4), fill=(15, 18, 22, 255))
    if mood in ("shock", "frustrated"):
        d.line(((cx - 32, cy - 28), (cx - 8, cy - 18)), fill=(20, 20, 20, 255), width=4)
        d.line(((cx + 32, cy - 28), (cx + 8, cy - 18)), fill=(20, 20, 20, 255), width=4)
        d.arc((cx - 18, cy + 18, cx + 18, cy + 38), 195, 345, fill=(20, 20, 20, 255), width=4)
    elif mood == "happy":
        d.arc((cx - 18, cy + 8, cx + 18, cy + 32), 10, 170, fill=(20, 20, 20, 255), width=4)
    else:
        d.line(((cx - 14, cy + 22), (cx + 14, cy + 22)), fill=(20, 20, 20, 255), width=4)
    if label:
        bx = d.textbbox((0, 0), label, font=F_NUM)
        d.text((cx - (bx[2] - bx[0]) // 2, cy - 115), label, font=F_NUM, fill=(255, 255, 255, 255))

def render_scene(sc, idx):
    mp3 = f"v_{idx}.mp3"
    asyncio.run(tts(sc["texto"], mp3))
    v = AudioFileClip(mp3)
    dur = v.duration + 0.35
    tema, ano, tit, dest, mood = sc.get("tema", "office"), sc.get("ano", "2001"), sc.get("titulo", ""), sc.get("destaque", ""), sc.get("mood", "normal")

    def frame(t):
        prog = min(1.0, t / max(0.1, dur))
        bg = (36, 16, 22, 255) if tema == "rrod" else (24, 28, 36, 255) if tema == "crowd" else (14, 38, 25, 255)
        acc = (225, 65, 75, 255) if tema == "rrod" else (85, 175, 235, 255) if tema == "crowd" else (45, 195, 95, 255)
        img = Image.new("RGBA", (W, H), bg)
        d = ImageDraw.Draw(img, "RGBA")
        d.rectangle((0, 820, W, H), fill=(14, 18, 24, 255))
        d.rounded_rectangle((70, 52, 350, 118), radius=18, fill=(12, 20, 28, 255), outline=acc, width=4)
        d.text((100, 68), f"YEAR: {ano}", font=F_HUD, fill=(255, 255, 255, 255))
        d.text((390, 68), tit, font=F_HUD, fill=acc)

        if tema == "crowd":
            for wx in (260, 680, 1100, 1520):
                d.rectangle((wx, 160, wx + 220, 440), fill=(75, 135, 175, 255), outline=(15, 20, 28, 255), width=6)
                d.line(((wx + 110, 160), (wx + 110, 440)), fill=(15, 20, 28, 255), width=6)
            overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            od = ImageDraw.Draw(overlay, "RGBA")
            od.polygon(((960, 0), (320, 820), (1600, 820)), fill=(255, 255, 255, 34))
            od.ellipse((340, 775, 1580, 845), fill=(255, 255, 255, 48))
            img = Image.alpha_composite(img, overlay)
            d = ImageDraw.Draw(img, "RGBA")
            labels = sc.get("numeros", ["24M", "84M", "58M", "150M"])
            cols = [(65, 115, 145), (55, 155, 125), (175, 75, 85), (45, 175, 95)]
            for i, cx in enumerate((480, 790, 1110, 1430)):
                lbl = labels[i] if i < len(labels) else ""
                draw_crowd_character(d, cx, 535, t, cols[i], mood, lbl)
        else:
            draw_host(d, 440, 540, t, mood)
            if tema == "rrod":
                d.rounded_rectangle((1080, 240, 1300, 720), radius=24, fill=(26, 30, 36, 255), outline=(70, 80, 90, 255), width=5)
                red = (int(160 + 95 * (math.sin(t * 8.0) + 1) * 0.5), 20, 25, 255)
                for a1, a2 in ((95, 175), (185, 265), (5, 85)):
                    d.arc((1142, 462, 1238, 558), a1, a2, fill=red, width=14)
                d.arc((1142, 462, 1238, 558), 275, 355, fill=(40, 200, 80, 255), width=14)
                d.text((880, 750), dest, font=F_TIT, fill=(245, 75, 85, 255))
            elif tema in ("chart_up", "chart_down"):
                d.rounded_rectangle((840, 210, 1720, 730), radius=20, fill=(16, 28, 36, 255), outline=(55, 85, 105, 255), width=4)
                pts = ((0.08, 0.8), (0.35, 0.7), (0.65, 0.4), (0.94, 0.14)) if tema == "chart_up" else ((0.08, 0.2), (0.35, 0.4), (0.65, 0.7), (0.94, 0.88))
                col = (34, 215, 96, 255) if tema == "chart_up" else (235, 55, 65, 255)
                spts = tuple((840 + int(px * 880), 210 + int(py * 520)) for px, py in pts[:max(2, int(4 * min(1.0, prog * 1.4)))])
                d.line(spts, fill=col, width=12)
                d.text((880, 240), dest, font=F_TIT, fill=col)
            else:
                d.rounded_rectangle((820, 240, 1740, 640), radius=26, fill=(18, 32, 44, 255), outline=acc, width=5)
                d.multiline_text((870, 320), textwrap.fill(dest, width=25), font=F_BIG if tema == "panel" else F_TIT, fill=(255, 255, 255, 255))

        words = sc["texto"].split()
        chunks = tuple(" ".join(words[i:i+11]) for i in range(0, len(words), 11))
        if chunks:
            w_sub = textwrap.fill(chunks[min(len(chunks)-1, int(prog * len(chunks)))], width=54)
            bx = d.multiline_textbbox((0, 0), w_sub, font=F_SUB, align="center")
            d.multiline_text(((W - (bx[2] - bx[0])) // 2, 915), w_sub, font=F_SUB, fill=(255, 255, 255, 255), stroke_width=5, stroke_fill=(10, 12, 16, 255), align="center")
        return np.array(img.convert("RGB"))

    return VideoClip(frame, duration=dur).set_fps(FPS).set_audio(v)

def main():
    with open("roteiro.json", "r", encoding="utf-8") as f:
        cenas = json.load(f)["cenas"]
    clips = [render_scene(c, i) for i, c in enumerate(cenas)]
    final = concatenate_videoclips(clips, method="compose")
    make_amb("amb.wav", final.duration)
    final = final.set_audio(CompositeAudioClip([final.audio, AudioFileClip("amb.wav").volumex(0.25)]))
    final.write_videofile("output.mp4", fps=FPS, codec="libx264", audio_codec="aac", threads=4, preset="veryfast")

main()
