"""Record crisp footage for the standard demo video (shared/demo/STANDARD.md).
Screenshots at device scale 3, ~8 fps, stitched by ffmpeg (Playwright's own video ignores the scale).

    streamlit run app.py --server.port 8598 --server.headless true &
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


with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page(viewport={"width": 760, "height": 900}, device_scale_factor=3)
    page.goto("http://localhost:8598")
    page.get_by_role("button", name="Run audit").wait_for()
    page.wait_for_timeout(800)
    hold(page, 2.5)
    page.get_by_role("button", name="Run audit").click()
    page.get_by_text("job requests missed and never reached").wait_for()
    hold(page, 5)
    page.mouse.wheel(0, 640)
    page.wait_for_timeout(300)
    hold(page, 6)
    b.close()
out = ROOT / "assets" / "_video" / "raw.mp4"
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", str(FR / "%05d.png"),
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "16", str(out)], check=True)
print(f"footage: {out} ({n} frames)")
