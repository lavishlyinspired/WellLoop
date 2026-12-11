# 90-second demo script

Record the graph-first app at <http://127.0.0.1:8000> after `make demo`.

The UI is a calm dashboard with five pages: Today, Evidence, Experiments,
Graph and Relate. The 3D timeline lives on its own full-screen Graph page, so
the dashboard stays readable and the graph gets the whole canvas.

| Time | Screen | Narration |
|---|---|---|
| 0–6s | Today page | "I have 90 days of my own sleep, habits and energy in one local Relate graph." |
| 6–20s | Evidence page | "On caffeine days, sleep onset was 45 minutes later and next-day energy was lower. That is an association in my own data, not proof. Here is the window, the sample size and the missing days." |
| 20–34s | Experiments page | "I turn it into an experiment: a 14-day baseline, a 20-day intervention, a plan locked before the data. The stored result is 41 minutes earlier, 88% adherence, with confounders flagged." |
| 34–48s | Graph page | "The graph is the product. Date on x, outcome on y, phase on z, with the experiment and evidence band above. Orbit, zoom and filter labels." |
| 48–58s | Graph search + inspector | "Search any day or habit. Click a node to see its properties and every relationship." |
| 58–70s | Relate page | "The Relate console runs read-only Cypher against the same file. Here is caffeine today → sleep tomorrow, with the rows and query time." |
| 70–80s | Relate page / header | "Every number is traceable. The graph is one file, and Relate runs inside the app." |

Keep the mouse moving slowly. The story is the loop and the graph, not a tour of
every card.

## Optional automatic draft

`scripts/record_demo.py` can record a captioned draft from the same flow
(`make video`), but it is optional and not required for the current submission.
