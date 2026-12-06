"""Build the standard demo video from a spec. See STANDARD.md.

    python shared/demo/make_video.py builds/<build>/assets/demo_spec.json

Spec (paths relative to the spec file):
{
  "hook": "6 paid leads nobody called back",   # shown over the first 3.5 s of footage
  "hook_sub": "Lead leak audit for home-services agencies",
  "footage": "_video/raw.webm", "footage_start": 0.0, "footage_end": 14.0,
  "crop": [x, y, w, h],                      # optional, in footage pixels
  "captions": [[0, 5, "One month of a client's calls"], [5, 10, "..."]],
  "results": [["20 / 25", "months exactly right"], ["0", "spam calls counted as leads"]],
  "data_line": "25 synthetic months, 3 runs, GPT-6.2 Sol",
  "breaks": "Where it breaks: ...", "breaks_sub": "What it does about it ...",
  "end": "White-label for agencies", "end_sub": "2-week fixed build  ·  Parth"
}
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1080, 1350, 30
NAVY, WHITE, ACCENT, MUTED = (15, 23, 42), (255, 255, 255), (45, 212, 191), (148, 163, 184)
FONT = "/System/Library/Fonts/Avenir Next.ttc"


if not Path(FONT).exists():
    sys.exit(f"font missing: {FONT} (macOS only). Set FONT to a bundled .ttf.")


def font(size, bold=False):
    return ImageFont.truetype(FONT, size, index=2 if bold else 0)  # 0 regular, 2 demi bold


def wrap(d, text, f, maxw):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f) <= maxw:
            cur = t
        else:
            lines.append(cur)
            cur = w
    return lines + [cur] if cur else lines


def block(d, y, text, f, fill, maxw=W - 160, gap=1.18):
    for line in wrap(d, text, f, maxw):
        d.text((80, y), line, font=f, fill=fill)
        y += int(f.size * gap)
    return y


def card(kind, s, out):
    img = Image.new("RGB", (W, H), NAVY)
    d = ImageDraw.Draw(img)
    d.rectangle([80, 120, 200, 128], fill=ACCENT)
    if kind == "hook":
        y = block(d, 420, s["hook"], font(86, True), WHITE)
        block(d, y + 40, s.get("hook_sub", ""), font(40), MUTED)
    elif kind == "results":
        y = 260
        for num, label in s["results"][:3]:
            d.text((80, y), num, font=font(120, True), fill=ACCENT)
            y = block(d, y + 140, label, font(42), WHITE) + 60
        block(d, H - 220, s.get("data_line", ""), font(32), MUTED)
    elif kind == "breaks":
        d.text((80, 200), "WHERE IT BREAKS", font=font(34, True), fill=ACCENT)
        y = block(d, 300, s["breaks"], font(60, True), WHITE)
        block(d, y + 50, s.get("breaks_sub", ""), font(40), MUTED)
    elif kind == "end":
        y = block(d, 520, s.get("end", "White-label for agencies"), font(80, True), WHITE)
        block(d, y + 30, s.get("end_sub", ""), font(42), MUTED)
    img.save(out)


def caption_png(text, out):
    img = Image.new("RGBA", (W, 220), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([60, 40, W - 60, 190], 24, fill=(15, 23, 42, 235))
    f = font(44, True)
    lines = wrap(d, text, f, W - 200)[:2]
    y = 115 - len(lines) * 28
    for line in lines:
        d.text(((W - d.textlength(line, font=f)) / 2, y), line, font=f, fill=WHITE)
        y += 56
    img.save(out)


def hook_png(s, out):
    img = Image.new("RGBA", (W, 330), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 330], fill=(15, 23, 42, 245))
    d.rectangle([80, 60, 200, 66], fill=ACCENT)
    y = block(d, 90, s["hook"], font(64, True), WHITE)
    block(d, y + 10, s.get("hook_sub", ""), font(34), MUTED)
    img.save(out)


def check_numbers(s, base):
    """Every number on screen must appear in the eval reports or LEARNINGS.md (incl. its Problem evidence section)."""
    import re
    reports = " ".join(p.read_text() for p in (base.parent / "eval").glob("report*.md"))
    reports += " " + (base.parent / "LEARNINGS.md").read_text() if (base.parent / "LEARNINGS.md").exists() else ""
    flat = re.sub(r"\s+", "", reports)
    texts = [s["hook"], s.get("hook_sub", ""), *(n for n, _ in s["results"]), s.get("data_line", ""), s.get("breaks", ""),
             *(c[2] for c in s.get("captions", []))]
    missing = []
    for t in texts:
        for num in re.findall(r"\d+(?:\.\d+)?", t):
            if num not in flat:
                missing.append(f"{num} (in '{t}')")
    if missing:
        sys.exit("numbers not found in eval reports/LEARNINGS: " + "; ".join(missing))


def run(cmd):
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)


def main(spec_path):
    spec_path = Path(spec_path).resolve()
    s = json.loads(spec_path.read_text())
    base, assets = spec_path.parent, spec_path.parent
    check_numbers(s, base)
    tmp = Path(tempfile.mkdtemp())
    card("hook", s, tmp / "hook.png")   # used as poster only
    hook_png(s, tmp / "hookbar.png")

    # footage: crop, fit into 1080 width on navy, captions bottom
    src = base / s["footage"]
    t0, t1 = s.get("footage_start", 0), s["footage_end"]
    crop = s.get("crop")
    vf = []
    if crop:
        vf.append("crop={2}:{3}:{0}:{1}".format(*crop))
    vf.append(f"scale={W - 80}:{H - 320}:force_original_aspect_ratio=decrease:flags=lanczos")
    vf.append(f"pad={W}:{H}:(ow-iw)/2:40:color=0x0F172A")
    caps = []
    inputs = ["-ss", str(t0), "-t", str(t1 - t0), "-i", str(src), "-i", str(tmp / "hookbar.png")]
    for i, (a, b, text) in enumerate(s.get("captions", [])):
        p = tmp / f"cap{i}.png"
        caption_png(text, p)
        inputs += ["-i", str(p)]
        caps.append((i + 2, a, b))
    hook_s = s.get("hook_seconds", 3.5)
    chain = f"[0:v]{','.join(vf)},fps={FPS},setsar=1[v00];[v00][1:v]overlay=0:0:enable='lt(t,{hook_s})'[v0]"
    last = "v0"
    for k, (idx, a, b) in enumerate(caps):
        chain += f";[{last}][{idx}:v]overlay=0:{H - 240}:enable='between(t,{a},{b})'[v{k + 1}]"
        last = f"v{k + 1}"
    foot = tmp / "footage.mp4"
    run(["ffmpeg", "-y", *inputs, "-filter_complex", chain, "-map", f"[{last}]", "-c:v", "libx264",
         "-pix_fmt", "yuv420p", "-r", str(FPS), str(foot)])

    for kind, secs in (("results", 5), ("breaks", 5), ("end", 3)):
        card(kind, s, tmp / f"{kind}.png")

    def still(png, secs, out):
        run(["ffmpeg", "-y", "-loop", "1", "-t", str(secs), "-i", str(png), "-vf", f"fps={FPS},format=yuv420p",
             "-c:v", "libx264", str(out)])
    parts = [foot]
    for i, (kind, secs) in enumerate((("results", 5), ("breaks", 5), ("end", 3)), 1):
        still(tmp / f"{kind}.png", secs, tmp / f"p{i}.mp4")
        parts.append(tmp / f"p{i}.mp4")
    lst = tmp / "list.txt"
    lst.write_text("".join(f"file '{p}'\n" for p in parts))
    out = assets / "demo.mp4"
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-f", "lavfi", "-i",
         "anullsrc=channel_layout=stereo:sample_rate=48000", "-shortest", "-c:v", "libx264", "-pix_fmt", "yuv420p",
         "-crf", "20", "-c:a", "aac", "-b:a", "64k", "-movflags", "+faststart", str(out)])
    Image.open(tmp / "hook.png").save(assets / "poster.png")
    gif = assets / "demo.gif"
    run(["ffmpeg", "-y", "-i", str(foot), "-vf",
         "fps=8,scale=720:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=128[p];[b][p]paletteuse", str(gif)])
    if gif.stat().st_size > 8_000_000:
        print(f"WARNING: {gif.name} is {gif.stat().st_size // 1_000_000} MB; shorten the footage for the README")
    dur = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(out)],
                         capture_output=True, text=True).stdout.strip()
    print(f"wrote {out} ({float(dur):.1f} s), {gif}, poster.png")


if __name__ == "__main__":
    main(sys.argv[1])
