# Final submission checklist

From PLAN.md Section 10.5. Tick each item only after checking it yourself.

- [ ] Idea PDF covers all 8 points (`python scripts/export_idea.py`, then read `dist/idea.pdf`)
- [ ] ZIP contains code, config, sample data, weights (or a Drive link to weights), README with 8 sections (`make zip`)
- [x] Fresh unzip, then `make setup && make test && make demo` works
- [ ] Video is 2:00 or shorter and shows the working product
- [ ] Deck is 10 slides or fewer, PDF, 50 MB or less, novelty first, covers all 8 topics
- [ ] README links to the video and the deck
- [ ] Every Drive link opens in an incognito window without sign-in
- [x] Every number in the idea, deck and video matches `eval/results/` (and `summary.md` says `Data source: real`)
- [ ] CREDITS.md lists every dataset, model, library and source with licences
- [ ] Submitted on Unstop before 19 Dec, 8 PM

## Open items to close before ticking

- [ ] No `TODO(result)`, `TODO(cite)`, `TODO(cost)`, `TODO(link)`, `TODO(owner)` or `TODO(licence)` left:
  `grep -rn "TODO(" README.md docs submission CREDITS.md ml/README.md web/index.html`
- [ ] Tamil strings and voice clips reviewed by a native speaker (`TODO(ta-review)` in `web/js/i18n.js`)
- [x] RDD2022 licence confirmed and written in CREDITS.md (CC BY-SA 4.0; rechecked 19 Dec 2026)
- [ ] `data/sample/` holds the real sample cut with `scripts/make_sample.py` after Ride 1.
  Not possible: one tracked ride and no confirmed hazards; the demo stays SYNTHETIC and watermarked (D20, D21)

## Strategy C items (docs/ADDENDUM_C.md)

- [x] **ASK:** feed licence chosen and written in `FEED_LICENCE` (`bumpahead/config.py`) and
  `docs/data-feed.md`: CC BY 4.0 (D21)
- [x] **ASK:** GCC WhatsApp number and X handle checked on an official GCC page, then put in
  `CITY_WHATSAPP` and `CITY_X_HANDLE`, or left empty (the links still work without them). Left empty (D21)
- [x] **ASK:** ward boundary file added at `data/boundaries/gcc_wards.geojson` with its licence in
  CREDITS.md, or the report stays on the 1 km grid. Stays on the 1 km grid (D21)
- [x] Every row in `docs/evidence.md` says `verified: yes`, or the claim is cut from the pitch (13 yes; E3, E4, E13, E15 not in the pitch)
- [x] DPDP Act dates in `docs/privacy.md` checked against the official notification (gazette date 13 Nov 2025, via evidence.md E10)
- [x] Grievance contact in `docs/privacy.md`: not needed for the owner's test rides; the pilot partner names one before any pilot starts
- [x] No page or doc says an integration with GCC, Namma Salai, Mappls or the IIT Madras dashboard
  exists. Allowed wording: "designed to feed"
- [ ] Field trial with 2 or more riders done; `bumpahead trial-summary` written to `eval/results/`.
  Not possible: no more rides (D21). `trial_summary.csv` reports the two rides done
- [x] No E5 number is quoted anywhere: E5 is "not tested" (D21), and the docs guard test blocks SYNTHETIC numbers
- [x] Data cost row in the README comes from `eval/results/data_cost.csv` on real rides
