# YouTube upload — WellLoop demo

Everything below is paste-ready for the **@thinkingwithgraphs** channel.

- **Video:** `docs/demo/wellloop-demo.mp4` (identical copy: `artifacts/wellloop-demo.mp4`)
- **Specs:** 70.6 s, 1280×720, H.264 + AAC mono, 3.3 MB
- **Thumbnail:** `docs/demo/youtube-thumbnail.jpg` (1280×720, 113 KB)
  - alternative: `docs/demo/youtube-thumbnail-alt.jpg` (Experiments page, −41 min / 88 %)

## Manual upload (Studio)

1. Open <https://studio.youtube.com> → **Create** → **Upload videos**.
2. Drop `docs/demo/wellloop-demo.mp4`.
3. Paste **Title**, **Description** and **Tags** from below.
4. Thumbnail → upload `docs/demo/youtube-thumbnail.jpg` (auto-frames are worse; the
   burned-in captions make them look like a subtitle grab).
5. Audience: **No, it's not made for kids**. Age restriction: none.
6. Show more → Category **Science & Technology**, Language **English (US)**,
   video language English.
7. Altered content: **No** (it is a screen recording; the synthetic-data
   disclaimer is in the description). Comments: **On**.
8. Visibility **Public**, then **Publish** and copy the URL into `docs/DEVPOST.md`
   and `README.md`.

## Title (88 / 100 chars)

```
Sleep, habits and energy in one local graph — WellLoop (Neo4j Relate hackathon demo)
```

## Description

```
WellLoop is a personal wellness experiment OS built on one local graph file.

It answers a single question end to end: on days with afternoon caffeine, sleep onset came about 45 minutes later and next-day energy was lower — an association in 90 days of my own data, not proof. From there it defines a 14-day baseline and a 20-day intervention, locks the analysis plan before the data, records adherence and confounders, and evaluates the change (41 minutes earlier, 88% adherence). The graph keeps every number traceable: days, sleep, mood, habits and experiment phases are nodes and edges in one embedded Relate store.

Chapters
0:00 Today — one day at a glance
0:10 Evidence — what the data says, with the window and missing days
0:20 Experiments — lock a plan, run it, evaluate it
0:35 Journal and Ask the Graph — every day is one row; a question becomes exact Cypher
0:50 The 3D graph — date on x, outcome on y, phase on z

Built for the Neo4j + Relate hackathon. The graph is a single .rl file and Relate runs inside the app — no cloud account, no graph server.

Repo: https://github.com/lavishlyinspired/WellLoop

The demo runs on synthetic data. This is a personal data tool, not a medical device, and nothing here is medical advice.

#Neo4j #GraphDatabase #QuantifiedSelf #Sleep #SelfTracking #Hackathon
```

## Tags (comma separated, 435 / 500 chars)

```
WellLoop, Neo4j, Neo4j Relate, graph database, knowledge graph, embedded graph, Cypher, n-of-1 trial, self tracking, quantified self, sleep tracking, habit tracking, health data, local first, graph visualization, hackathon demo
```

## Suggested extras

- **Pinned comment:**
  `Graph, code and the 70s narrated cut: https://github.com/lavishlyinspired/WellLoop — happy to explain any query in the video.`
- **Playlist:** create `WellLoop` and add the video (helps the channel page).
- **End screen:** none on a 70 s video; the last frame already carries the repo line.

## Notes / gotchas

- Chrome being signed in does **not** grant API upload. The YouTube Data API
  needs an OAuth client + refresh token (Google removed cookie-based upload), so
  an automated `videos.insert` script would still require a one-time browser
  consent with `YOUTUBE_CLIENT_SECRETS` / `YOUTUBE_TOKEN` put in `.env`. Ask if
  you want that script written; otherwise the Studio flow above is faster.
- Captions are burned into the pixels and `scripts/record_demo.py` does not
  emit a `.srt`, so YouTube's auto-captions would duplicate them badly. In
  Studio → Subtitles, delete the auto-generated track and leave English
  (auto) off.
- Do not regenerate the video from `make demo` before uploading unless you intend
  to rebuild the store; see the note in `README.md` about `--reset`.
