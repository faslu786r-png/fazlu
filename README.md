# Fazlu

Website for the **Fazlu** YouTube channel — AI tools, mobile video making and AI updates, in Malayalam, for Malayali youth in Kerala and the Gulf.

Single-page static site (`index.html`), served with GitHub Pages.

**TODO:** add the YouTube channel link to the two Subscribe buttons (`#subscribe`, `#subscribe2`).

## Intro video

`video/fazlu-intro.mp4` — a 6-second 1920×1080 channel intro with sound, drawn in code by `video/intro.py` (Python + Pillow + ffmpeg).

- Render it yourself: `python video/intro.py`
- Or let GitHub do it: change `video/intro.py` (text, colours, timing) and push — the **Render intro video** workflow in the Actions tab renders it again and commits the new MP4. You can also start it by hand there with **Run workflow**.
