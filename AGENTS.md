# AGENTS.md

Instructions for AI coding agents working in this repository.

## Project overview

Website and videos for **Fazlu**, a Malayalam YouTube channel about AI tools and mobile video making, for Malayali youth in Kerala and the Gulf.

- `index.html`: the whole website, one static page with its CSS and script inside. Served with GitHub Pages.
- `video/*.py`: scripts that draw each video in code (Python, Pillow, numpy, ffmpeg).
- `video/*.mp4`: the rendered videos.
- `.github/workflows/render-video.yml`: renders all four videos again when a script or font changes on `main`, and commits the new MP4 files.

## Setup

- The website needs nothing installed.
- The videos need ffmpeg and `pip install pillow numpy`.

## Commands

- See the website: open `index.html` in a browser.
- Preview one frame of a video, given its time in seconds:
  - `python video/intro.py --frame 3`
  - `python video/trailer.py --frame 12.5`
  - `python video/character.py --frame 7.5`
  - `python video/nightguard.py --frame 27`
- Render a full video: run the same script without `--frame`. `nightguard.py` takes a few minutes.
- There are no automated tests and no linter.

## Style

- Page text is Malayalam written in Latin letters, mixed with English, like "Channel-il enthellam". Keep that voice.
- Use the colour variables at the top of `index.html` (`--bg`, `--panel`, `--line`, `--text`, `--muted`, `--red`, `--amber`). Don't add new colours without asking.
- Keep the site to one page with no frameworks or build step, unless the owner asks for one.

## Rules

- This repository is public. Never commit passwords, API keys, phone numbers or other private details.
- Never edit an `.mp4` by hand. Change its script.
- Don't invent links. The two Subscribe buttons (`#subscribe`, `#subscribe2`) still need the real channel link from the owner.
- Work on a new branch and open a pull request. The owner decides what is merged into `main`.

## Before finishing a change

- Website: check the page at phone width and at desktop width.
- Video: preview frames from the scenes you changed, then delete the preview PNG files from `video/`.
- Keep changes focused on the task. Don't refactor unrelated code.
- Tell the owner what changed in simple Malayalam, in Malayalam script.
