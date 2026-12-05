"""Record the Streamlit demo with Playwright and turn it into assets/demo.gif (under 40s).

    streamlit run app.py --server.port 8599 --server.headless true &
    python scripts/record_demo.py
The recording starts on the result (the page load and first click are trimmed off), so the
first seconds of the gif show the Thanksgiving date and the reason.
"""
import subprocess
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
URL = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8599"
VID = ROOT / "assets" / "_video"
VID.mkdir(parents=True, exist_ok=True)
for f in VID.glob("*.webm"):
    f.unlink()

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context(viewport={"width": 1280, "height": 1000}, record_video_dir=str(VID),
                        record_video_size={"width": 1280, "height": 1000}, accept_downloads=True)
    page = ctx.new_page()
    t_start = time.monotonic()
    page.goto(URL)
    page.get_by_role("button", name="Read contract").click()
    page.get_by_text("Business day 10 after acceptance").wait_for()
    page.wait_for_timeout(400)
    trim_from = time.monotonic() - t_start - 0.3     # result is on screen from here
    page.wait_for_timeout(3200)                       # hold on the payoff
    page.mouse.wheel(0, 300)
    page.wait_for_timeout(1500)
    boxes = page.get_by_text("Approve", exact=True)
    boxes.nth(1).click()                              # inspection
    page.wait_for_timeout(900)
    boxes.nth(2).click()                              # financing
    page.wait_for_timeout(900)
    page.mouse.wheel(0, 900)
    page.wait_for_timeout(1200)
    with page.expect_download() as dl:
        page.get_by_role("button", name="Download .ics (2 approved)").click()
    dl.value.save_as(ROOT / "assets" / "_video" / "demo.ics")
    page.wait_for_timeout(1500)
    # a contract the system refuses to guess on
    page.mouse.wheel(0, -3000)
    sb = page.get_by_test_id("stSidebar")
    sb.get_by_role("combobox").first.click()
    page.keyboard.type("cc-16")
    page.wait_for_timeout(500)
    page.keyboard.press("Enter")
    page.wait_for_timeout(600)
    sb.get_by_role("button", name="Read contract").click()
    page.get_by_text("Needs a human. No date was guessed.").first.wait_for()
    page.wait_for_timeout(3800)
    ctx.close()
    b.close()

webm = next(VID.glob("*.webm"))
out = ROOT / "assets" / "demo.gif"
subprocess.run(["ffmpeg", "-y", "-ss", f"{trim_from:.2f}", "-i", str(webm), "-t", "34",
                "-vf", "fps=10,scale=960:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=96[p];[b][p]paletteuse=dither=bayer:bayer_scale=4",
                str(out)], check=True, capture_output=True)
dur = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(out)],
                     capture_output=True, text=True).stdout.strip()
print(f"wrote {out} ({out.stat().st_size / 1e6:.1f} MB, {dur}s)")
