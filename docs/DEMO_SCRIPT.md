# 90-second demo script

Record the browser at <http://127.0.0.1:8000> after `make demo`.

To produce a captioned draft automatically (starts its own throwaway server on
a temporary copy of the store, drives the tabs and the 3D ribbon, burns in the
captions, writes an MP4):

```bash
uv pip install --python .venv/bin/python -e ".[video]"   # once
make video                                                # -> artifacts/wellloop-demo.mp4
```

`ffmpeg` must be on `PATH`. Replace the draft narration with your own voice if
you prefer; the timings below line up with the automatic recording.

| Time | Screen | Narration |
|---|---|---|
| 0--10s | Today tab | "I have 90 days of my own sleep, habits and energy. My wellness app shows a chart; it cannot tell me what connects to what." |
| 10--25s | Evidence tab | "On days with afternoon caffeine, sleep onset was 45 minutes later and next-day energy was lower. That is an association in 90 days of my own data, not proof. Here is the exact window, sample size and the days behind it." |
| 25--40s | Evidence timeline | "Each point is a day in the graph. The amber points are caffeine days. The × marks are missing outcomes; they are not scored as zero." |
| 40--55s | Experiment Studio | "I can turn this into a measurable experiment: a 14-day baseline, a 20-day intervention, a primary outcome, an adherence question, and a plan locked before the data." |
| 55--70s | Experiment result | "The stored result: sleep onset moved 41 minutes earlier, adherence was 88%, and the confounders in the window are visible. The evaluator can also say inconclusive." |
| 70--85s | 3D ribbon | "The 3D view uses time as an axis: date, outcome and phase. Baseline is behind, intervention in front, and the evidence window is a slab." |
| 85--90s | Footer / store | "Every number is traceable. The graph is the product. Relate runs inside the app, and the whole store is one file." |

Keep the mouse moving slowly and avoid scrolling through the full 90-row
supporting-records table. The story is the loop, not the table.
