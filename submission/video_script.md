# Demo video script (Card 03)

2:00 at most. English subtitles throughout. Voice warnings must be audible. Everything shown runs
from this repository. No new ride is needed: every shot is a screen recording on the laptop or on a
phone that is standing still, plus footage from the two real rides if any was kept. Numbers on
screen come from `eval/results/` or `verified: yes` rows of `docs/evidence.md`. A result that was
not measured is never shown as a number. Any shot of the demo data must keep its SYNTHETIC banner
visible, and the words must say "demo data".

## 0:00–0:20 Problem and the first result (20 s)

| Time | Picture | Words (voice-over and subtitle) |
| --- | --- | --- |
| 0:00 | Text card on a dark background: "82 % of the 14,587 potholes GCC found after the 2026 rains were on interior roads" (evidence.md E3b). If any clip from the 17 or 19 Dec rides was kept, play it underneath | "After the rains, most of Chennai's potholes were on interior roads." |
| 0:06 | Text card: "Two-wheeler riders: 46.2 % of India's road deaths in 2024" (evidence.md E2) | "Riders cross these roads every day. A survey vehicle visits them now and then." |
| 0:12 | Text card: "14 of 20 potholes and 48 of 59 speed breakers caught on our first two real rides" (`e1_by_type.csv`, ALL) | "On our first two real rides, the phone caught 14 of the 20 potholes and 48 of the 59 speed breakers we marked." |

## 0:20–1:30 Solution working (70 s)

| Time | Picture | Words |
| --- | --- | --- |
| 0:20 | Phone screen recording, phone on a table: consent screen ("Rider" level), pre-ride checklist, Start | "BumpAhead runs in the phone's browser. By default it sends no route at all." |
| 0:30 | Same recording: the ride screen with the large POTHOLE, SPEED BREAKER and OTHER buttons; tap POTHOLE once | "The motion sensor feels the jolt. The pillion marks pothole, speed breaker or other. The rider never touches the phone." |
| 0:40 | Laptop, real-data server (`bumpahead serve`): the map of the two real rides, grey candidate hazards | "These are the hazards from our real rides. Each is a candidate until a second rider hits it." |
| 0:50 | Laptop, demo data (`make demo`, SYNTHETIC banner visible): replay page at 4×; the Tamil voice warning plays; the warning circle and tick | "In this demo data, the next rider hears a warning in Tamil, timed to their speed." |
| 1:02 | Same replay: "pillion marked HEARD" in the feed | "Replay shows when each warning played, and whether the rider heard it." |
| 1:12 | Map drawer: danger factors, then "Send to the city" opening the share sheet | "Each hazard is ranked by danger to riders. Anyone can send it to the city in one tap." |
| 1:22 | Fix-first list grouped by area; the GeoJSON feed in a browser tab, with its CC BY 4.0 licence | "The city gets a fix-first list and an open feed designed for the systems it already runs." |

## 1:30–2:00 Impact and next (30 s)

| Time | Picture | Words |
| --- | --- | --- |
| 1:30 | Text card: E1 by type and the camera result | "The optional camera model labels potholes; on Indian dashcam images it scores 0.434 mAP50." |
| 1:40 | Text card: measured data per km, phone and mount | "It sends about 5 kilobytes per kilometre. The rider needs only a phone and a handlebar mount." |
| 1:48 | Text card: "Next: do warned riders slow down? A 4-week pilot in one GCC zone measures it." | "Whether warned riders slow down is not measured yet. We want a 4-week pilot in one GCC zone with about 50 riders to measure it." |
| 1:56 | Logo, tagline, github.com/theflighttechofficial/RoadAi-Building-better-roads-for-India | "BumpAhead. Riders warn riders, and the city hears it." |

## Recording notes

- Phone shots: use the phone's screen recorder with the phone standing still. Do not record while
  riding.
- Real map (0:40): run `bumpahead serve` on the laptop with the real database, not `make demo`.
  That database also holds the demo rides, so the page shows a synthetic-data notice: zoom to the
  ride area in west Chennai, where every hazard comes from the real rides, and say so.
- Demo shots (0:50, 1:02): `make demo`, then http://localhost:8000. Keep the SYNTHETIC banner in
  frame.
- Do not show any personal data: no phone numbers, no faces or number plates in frames. On the
  real map, zoom so that no home or start point can be read; the first and last 200 m are trimmed.
