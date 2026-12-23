# Fazlu

Website for the **Fazlu** YouTube channel — AI tools, mobile video making and AI updates, in Malayalam, for Malayali youth in Kerala and the Gulf.

Static site served with GitHub Pages: `index.html`, plus `2126.html`, an art page with a 3D scene (`art/beneath.js`, plain WebGL) and two posters (`art/*.svg`).

**TODO:** add the YouTube channel link to the two Subscribe buttons (`#subscribe`, `#subscribe2`).

## Intro video

`video/fazlu-intro.mp4` — a 6-second 1920×1080 channel intro with sound, drawn in code by `video/intro.py` (Python + Pillow + ffmpeg).

- Render it yourself: `python video/intro.py`
- Or let GitHub do it: change `video/intro.py` (text, colours, timing) and push — the **Render intro video** workflow in the Actions tab renders it again and commits the new MP4. You can also start it by hand there with **Run workflow**.

## Channel trailer (30 s)

`video/fazlu-trailer.mp4` — a 30-second 1920×1080 channel trailer with music, drawn in code by `video/trailer.py` (Python + Pillow + numpy + ffmpeg): hook → Fazlu logo → three topics (AI tools, mobile video, AI updates) → "Aazhchayil 2 puthiya videos" → Subscribe.

Render it yourself with `python video/trailer.py`, or edit the text in `trailer.py` and push — the **Render videos** workflow renders both videos again.

## Character animation (Shorts / Reels)

`video/fazlu-character-short.mp4` — a 26-second 1080×1920 cartoon animation with music, drawn in code by `video/character.py`: the Fazlu character walks in and says hi, raises his phone to record, asks an AI assistant for a video idea, shows Shoot → Edit → Upload, and ends with "Subscribe cheyyu!".

Render it yourself with `python video/character.py`; the **Render videos** workflow re-renders it when the file changes.

## NIGHT GUARD — superhero series

An original superhero cartoon series. **Episode 1: Shakthi** (`video/nightguard-ep1.mp4`, 57 s, 1920×1080, with sound effects) is drawn in code by `video/nightguard.py`.

Story: Abu Dhabi, 2:13 at night. A Malayali security supervisor on night shift sees a CCTV screen glitch; a surge from the monitor wall gives him a new power, he becomes **Night Guard**, flies across the city and stops a thief in the parking lot with an energy ring. *Episode 2 udan varunnu…*

Render it yourself with `python video/nightguard.py` (takes a few minutes).
