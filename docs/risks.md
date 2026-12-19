# Risks to the submission, and what to do about each

Written 16 Dec 2026, after the owner said they cannot ride or record video before the deadline
(decisions D16, D17). It compares the 14 Dec plan with what can now be delivered. Each risk has
what is already done, an alternative, and what the owner must do.

Status words: **closed** (handled in the repo), **open** (owner action needed), **accepted**
(cannot be fixed before 19 Dec; say it plainly in the submission).

## A. Risks that can get the entry rejected

### A1. No measured road safety outcome. Open, highest risk

The rules say ideas "with no road safety outcome are not shortlisted", and road safety impact is
25 of 100 marks. The plan's outcome was E5 (approach speed with warnings on vs off), which needs
riders. Without rides, E1, E3, E4 and E5 have no real data.

Alternatives, best first. Any one of them changes the entry more than any other item in this file.

1. **Someone else rides.** The owner does not have to ride. A friend, a family member, a colleague
   or a paid delivery rider can do one evening: two riders, 4 laps each, with the ride-day kit
   (`docs/ride-day.md`). The phone does everything; the rider never touches it. Even one rider and
   one evening gives a real E5 with N, and real E1 and E4.
2. **The owner rides as a passenger.** In an auto-rickshaw, cab or bus, collect mode records real
   motion on Chennai roads. The owner taps MARK at each pothole. That gives real E1 (detection vs
   taps) and E3 (map vs walk), labelled as a three- or four-wheeler, not a two-wheeler. It cannot
   give E5, because the passenger does not control speed.
3. **Ground-truth walk only.** A 1 to 2 km walk filling `eval/field_log.csv` (no riding) gives a
   real Chennai hazard list for the map, the "fix-first" report and the feed. It is a field
   observation, which the "problem and evidence" marks reward.
4. **No field data at all.** Then the safety outcome is argued, not measured. Use the camera
   results (E2, real), the sourced evidence rows, the E5 protocol ready to run (counterbalanced
   laps, paired analysis, power estimate) and the pilot plan that measures E5 in week 1. Say in
   one line that the on/off study has not been run. This is the weakest version: expect fewer
   marks under impact and proof of concept.

### A2. The video must show the product working, from the repo. Open

Without rides there is no on-bike footage. What can still be shown, all running from the repo:

- `make demo`: the map, replay and ride screen on the demo data. The data is synthetic and every
  screen says so (D10, D14). Say "demo data" in the voice-over.
- The camera model labelling real public images: RDD2022 test images through the model, with the
  chosen thresholds (CC BY-SA images, attributed on screen). Never MWPD images (third-party photos).
- The ride screen on a phone on a desk, with the warning heard in Tamil and English.
- If alternative A1.1 or A1.2 happens, record the phone screen during that ride.

### A3. Invented or inflated results. Closed, keep it that way

- `test_docs_guard` fails if a doc quotes a synthetic number.
- E2 files are only written by `ml/pipeline.py`, and `eval/results/e2_summary.md` is generated.
- The MWPD night and rain tags were made by Claude from thumbnails. The `tag_source` column and
  `ml/DATASET_CARD.md` say so. The owner checks them (`ml/data/mwpd_review.html`) before quoting.
- The Road-AI baseline may have been trained on RDD2022 India images. Its India row is marked
  optimistic. Compare models on the motorbike and MWPD test sets instead.
- The smoke-test weights (1 epoch on 5 % of the data) were used only to rehearse the pipeline. Their
  outputs were deleted. Never quote them.

### A4. Incomplete submission. Open

Deck, idea document, ZIP, video link and Unstop form are all required. `submission/checklist.md`
lists them. The Unstop form fields are not checked yet. The deadline in `PLAN.md` is 19 Dec
20:00 (the new CLAUDE.md says 21:00): use 20:00.

## B. Camera model

### B1. Training data is not a handlebar view. Partly closed

RDD2022 India is a phone on a car windshield. Closed as far as public data allows: RDD2022
China_MotorBike (camera on a motorbike) joins training, and its held-out 30 % is the test set
closest to BumpAhead's view. Accepted: no Chennai or handlebar-phone image exists, so that view is
**not tested**. Say so in the README and deck.

### B2. Small test sets. Accepted, reported with N and intervals

The motorbike test set has 88 pothole boxes; MWPD night has 22 images (33 boxes); MWPD rain has 37
images (163 boxes). `e2_operating.csv` gives a 95 % Wilson interval for precision and recall, and every
number in the README must carry its N.

### B2b. Near-duplicate leakage between train and test. Found, labelled (D18)

RDD2022 file numbers are not in driving order, so the 50-name blocks did not keep sequences apart.
`ml/leakage_check.py` (pHash, Hamming distance 6 or less) finds a train near-duplicate for 31.3 %
of China_MotorBike held-out images and 7.8 % of India val images (`e2_leakage.csv`). The
motorbike result is labelled an optimistic upper bound everywhere, India val is the headline,
and leakage-free subsets are scored as a second view. A sequence-aware re-split needs retraining
and is left for after the deadline.

### B3. MWPD is web photos. Closed

Stock-photo watermarks (Getty Images, Alamy), many countries, rotated copies. It tests "does the
model still find a pothole at night or in rain", not "does it work on a Chennai handlebar". It is
used for testing only, and no MWPD image is committed, shown or put in the failure gallery. The
licence (CC BY 4.0) warns that third-party content may need permission; testing without
redistribution avoids that.

### B4. Thresholds chosen on India validation may not transfer. Closed

They are chosen once on RDD2022 India val and then held fixed. The motorbike and MWPD rows show
what happens off that domain. If precision drops below 0.8 there, report it as a failure case.

### B5. Training time, heat and slow disk. Open (owner runs it)

Both runs take an estimated 7 to 8 hours (not measured end to end). The smoke test ran at about
2 minutes an epoch and Ultralytics warned of slow image reads (5 MB/s). Done: `cache: disk`, a
preflight check, and the pipeline continues if one run fails. Owner: charger plugged in, Best
performance mode, Defender exclusion for `ml/data`, start in the evening. Fallback: if R2 fails,
R1 is used; if both fail, run R1 alone with `--models yolo11n.pt` (about half the time).

### B6. One seed, no run-to-run spread. Accepted

Each model is trained once (seed 42). Differences of a point or two of mAP between YOLO11n and
YOLO26n may be noise. Say "one run each". If a night is spare, a second seed with
`--models yolo26n.pt` and a different `seed` in the config shows the spread.

### B7. No speed-breaker class. Accepted

No public dataset labels speed breakers. The camera labels pothole or crack only; speed breakers
are told apart by the pillion's taps and, later, by the jolt-type model. E6 (jolt-type model) is
skipped: it needs labelled rides (write `eval/results/e6_skipped.txt` with the reason).

### B8. Licences of the weights. Closed, one note

Ultralytics YOLO is AGPL-3.0, so the repo is AGPL-3.0. The weights are trained on CC BY-SA 4.0
data. Whether ShareAlike reaches trained weights is unsettled; to be safe, say in CREDITS.md and
the release notes that the weights are also offered under CC BY-SA 4.0 with RDD2022 attribution.

### B9. ONNX and CPU speed on the Dell. Open

YOLO26 exports an end-to-end ONNX model without a separate NMS step; `bumpahead verify` loads it
through Ultralytics, which handles both model types. The latency in `e2_latency.csv` must be
measured on the Dell (`ml/export.py`), because `verify` runs there.

### B10. The Road-AI baseline file is not on the HP. Open

`ml/weights/baselines/roadai_may2026_best.pt` must be copied from the Dell before training, or
the baseline rows are skipped.

## C. Plan items that no longer fit

| Plan item | Status | What replaces it |
|---|---|---|
| E5 on/off study (2 riders, ABBA/BAAB) | Open | A1 alternatives |
| Ground-truth walk (E3) | Open | Possible without riding: a walk only. `eval/field_log.csv` is still empty |
| Mapping rides with video | Accepted: not possible | Public camera test sets (D17) |
| R3 Chennai fine-tune | Dropped | China_MotorBike in training (D17) |
| Chennai day / night / rain test | Dropped | Motorbike test set + MWPD night / rain |
| E6 jolt-type classifier | Skipped | Write the skip file with the reason |
| Real ride in `data/sample/` | Open | Stays synthetic and watermarked until a second ride confirms hazards on the Ride 2 route (D20) |
| Measured kB per km | Done | Rider and Field-trial levels in `eval/results/data_cost.csv` |

## D. Other open items

| Item | Risk | What to do |
|---|---|---|
| `TODO(cite)` markers | Evidence marks (10) | Done: every row in evidence.md has a source and URL or is marked "not found" and cut. 19 Dec 2026: 13 of 17 rows found in the source and marked `verified: yes`; the other 4 are not used in the pitch |
| GCC WhatsApp number and X handle | A wrong civic contact in the app | Leave empty until confirmed on GCC's own site |
| Mappls pothole alerts (MoRTH, MapmyIndia, IIT Madras) | Judges see BumpAhead as a rival | Pitch it as a feed those systems can take in |
| Phone on the handlebar | Legal grey area | Voice only, rider never touches the phone; say it on the safety slide |
| Online final demo | Live ride cannot be shown | Replay page with sound, plus a recorded backup |
| Same organisers saw Road-AI in 2026 | "Old project" | Call it a rebuild with a new safety goal; Road-AI appears only as the E2 baseline |
