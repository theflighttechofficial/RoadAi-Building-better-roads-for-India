# Final submission checklist

From PLAN.md Section 10.5. Tick each item only after checking it yourself.

- [ ] Idea PDF covers all 8 points (`python scripts/export_idea.py`, then read `dist/idea.pdf`)
- [ ] ZIP contains code, config, sample data, weights (or a Drive link to weights), README with 8 sections (`make zip`)
- [ ] Fresh unzip, then `make setup && make test && make demo` works
- [ ] Video is 2:00 or shorter and shows the working product
- [ ] Deck is 10 slides or fewer, PDF, 50 MB or less, novelty first, covers all 8 topics
- [ ] README links to the video and the deck
- [ ] Every Drive link opens in an incognito window without sign-in
- [ ] Every number in the idea, deck and video matches `eval/results/` (and `summary.md` says `Data source: real`)
- [ ] CREDITS.md lists every dataset, model, library and source with licences
- [ ] Submitted on Unstop before 19 Dec, 8 PM

## Open items to close before ticking

- [ ] No `TODO(result)`, `TODO(cite)`, `TODO(cost)`, `TODO(link)`, `TODO(owner)` or `TODO(licence)` left:
  `grep -rn "TODO(" README.md docs submission CREDITS.md ml/README.md web/index.html`
- [ ] Tamil strings and voice clips reviewed by a native speaker (`TODO(ta-review)` in `web/js/i18n.js`)
- [ ] RDD2022 licence confirmed and written in CREDITS.md
- [ ] `data/sample/` holds the real sample cut with `scripts/make_sample.py` after Ride 1
