# Demo video standard

Audience: agency owners and business leaders scrolling LinkedIn with the sound off. They give it 3
seconds. The video must say, without audio or the post text: what problem, what it does, how
well it did, where it breaks, who to call.

## Outputs (one spec -> all three)
- `assets/demo.mp4`  1080x1350 (4:5), H.264 yuv420p, faststart, silent AAC track, 33-40 s.
- `assets/demo.gif`  960 px wide, the footage part only, for the README.
- `assets/poster.png` the first frame, for the DM thumbnail.

## Structure (fixed order)
| Part | Length | Content |
|---|---|---|
| 1+2. Footage with hook | 22-28 s | Hook banner over the first 3.5 s of moving footage (no static first frame): whose problem it is, in plain words (question or sourced number), plus a sub line with the trusted problem number or who it is for. Numbers must be in LEARNINGS.md "Problem evidence" or the eval report (make_video checks hook and sub). |
| | | The app doing the thing, real data where possible. Cropped to what matters, no browser chrome. 2-4 captions in a bar at the bottom, each on screen at least 5 s, max 8 words, footage slowed so a first-time viewer can follow (one action per caption), 44 px+ text, plain English. Record at a narrow near-portrait viewport (760x900 CSS px, device scale 3) so text is phone-readable so it isn't tiny in 4:5. |
| 3. Result card | 5 s | Max 3 numbers, each with a 4-6 word label. One line on data ("30 real public photos" / "synthetic"). |
| 4. Where it breaks | 5 s | The failure in one sentence and what the system does about it. This is the trust signal. |
| 5. End card | 3 s | "White-label for agencies · 2-week fixed build" + name. No URLs (they're in the post). |

## Look
- Cards: dark navy background #0F172A, white text, one accent #2DD4BF for numbers. Avenir Next (macOS; the script stops if it's missing).
- Footage: app on a light background with Streamlit chrome hidden (`.streamlit/config.toml`:
  `toolbarMode = "viewer"`, theme primaryColor #0F766E), recorded at 2x device scale, framed on
  the navy background with a small rounded margin.
- Sample names a business would read ("Ridgeway HVAC, November calls"), never file ids ("log-09").
- No emojis, no em dashes, no hype words. Numbers come from the build's eval report only.

## How
Each build writes `assets/demo_spec.json` (texts + footage file + caption times) and records
footage with Playwright (`record_video_dir`, `device_scale_factor=2`). Then:

    python ../../shared/demo/make_video.py assets/demo_spec.json

## Checklist before posting
- First frame alone tells an agency owner what this is.
- Every number on screen appears in eval/report*.md or LEARNINGS.md (the script refuses to render otherwise).
- One private/draft upload, viewed on a real phone, before the first real post.
- Real vs synthetic data is stated on the result card.
- Watched once, muted, on a phone-sized window.
