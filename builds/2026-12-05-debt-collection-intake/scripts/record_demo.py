"""Record footage for the standard demo video (shared/demo/STANDARD.md), slow pacing.

    streamlit run app.py --server.port 8599 --server.headless true &
    python scripts/record_demo.py && python ../../shared/demo/make_video.py assets/demo_spec.json
"""
import shutil
import subprocess
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
FR = ROOT / "assets" / "_video" / "frames"
shutil.rmtree(FR, ignore_errors=True)
FR.mkdir(parents=True)
FPS = 8
n = 0


def hold(page, seconds):
    global n
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        t = time.monotonic()
        page.screenshot(path=str(FR / f"{n:05d}.png"))
        n += 1
        time.sleep(max(0, 1 / FPS - (time.monotonic() - t)))


def scroll(page, dy, steps=12):
    for _ in range(steps):
        page.mouse.wheel(0, dy / steps)
        hold(page, 0.06)


with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page(viewport={"width": 760, "height": 900}, device_scale_factor=3)
    page.goto("http://localhost:8599")
    page.get_by_text("Attorney today").first.wait_for()
    page.wait_for_timeout(1000)
    hold(page, 5)                                   # inbox overview
    page.get_by_text("Attorney today (says they were sued)").first.click()
    hold(page, 2)
    scroll(page, 330)
    hold(page, 5.5)                                 # sued case: quotes
    scroll(page, 330)
    hold(page, 5.5)                                 # fact sheet
    page.get_by_text("Attorney today (says they were sued)").first.click()
    page.wait_for_timeout(400)
    page.locator("summary", has_text="Not our area").first.scroll_into_view_if_needed()
    hold(page, 1)
    page.locator("summary", has_text="Not our area").first.click()
    hold(page, 1.2)
    scroll(page, 280)
    hold(page, 5.5)                                 # negative case
    b.close()
out = ROOT / "assets" / "_video" / "raw.mp4"
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", str(FR / "%05d.png"),
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "16", str(out)], check=True)
print(f"footage: {out} ({n} frames, {n / FPS:.1f} s)")
