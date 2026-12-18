# Demo video script (Card 03)

2:00 at most. English subtitles throughout. Voice warnings must be audible. Everything shown runs
from this repository. The A/B result appears inside the first 20 seconds. Real footage only comes
from Ride 1 and later rides; until then, shots are marked TODO(footage). Numbers on screen come from
`eval/results/` or `verified: yes` rows of `docs/evidence.md`, else TODO(result) / TODO(cite).
Any footage or number from a car ride (phone on the dashboard) carries an on-screen "car proxy"
label and is never presented as a two-wheeler result.

## 0:00–0:20 Problem and headline (20 s)

| Time | Picture | Words (voice-over and subtitle) |
| --- | --- | --- |
| 0:00 | TODO(footage): Chennai interior road at night, a pothole full of water | "You cannot see how deep this pothole is." |
| 0:06 | TODO(footage): a two-wheeler hitting it, the rider wobbling | "Riders cross this road every day. A survey vehicle visits it now and then." |
| 0:12 | Text card: "13 of 15 potholes caught on our first real ride" (`e1_by_type.csv`). If the A/B rides are done, use `eval/results/e5_approach.png` instead | "On our first real ride, the phone caught 13 of the 15 potholes we marked." A/B version: "With BumpAhead warnings, riders came in TODO(result) km/h slower over the last 50 metres." |

## 0:20–1:30 Solution working (70 s)

| Time | Picture | Words |
| --- | --- | --- |
| 0:20 | Phone in the mount; consent screen ("Rider" level); pre-ride checklist; Start | "BumpAhead runs in the phone's browser. By default it sends no route at all." |
| 0:30 | Ride screen; the pillion taps POTHOLE at the pothole | "The motion sensor feels the jolt. The pillion can mark pothole, speed breaker or other." |
| 0:40 | Laptop: map with a grey candidate, then a coloured confirmed hazard after a second rider | "When a second rider hits the same spot, the hazard is confirmed." |
| 0:50 | TODO(footage): helmet or pillion view approaching; the Tamil voice plays; the pillion taps HEARD | "The next rider hears a warning, timed to their speed." |
| 1:02 | Replay page at 4×: the warning circle, the warning tick, "pillion marked HEARD" in the feed | "Replay shows when each warning played, and whether the rider heard it." |
| 1:12 | Map drawer: danger factors, then "Send to the city" opening WhatsApp | "Each hazard is ranked by danger to riders. Anyone can send it to the city in one tap." |
| 1:22 | Fix-first list grouped by area; the GeoJSON feed in a browser tab | "The city gets a fix-first list and an open feed designed for the systems it already runs." |

## 1:30–2:00 Impact and next (30 s)

| Time | Picture | Words |
| --- | --- | --- |
| 1:30 | Text card: E1 by type and the camera result | "It caught 15 of 21 speed breakers. The optional camera model labels potholes; on Indian dashcam images it scores 0.434 mAP50." If the A/B rides are done: "Riders heard TODO(result) of the warnings." |
| 1:40 | Text card: measured data per km, phone and mount | "It sends about 5 kilobytes per kilometre. The rider needs only a phone and a handlebar mount." |
| 1:48 | Text card: pilot ask | "We want a 4-week pilot in one GCC zone with about 50 riders." |
| 1:56 | Logo, tagline, github.com/theflighttechofficial/RoadAi-Building-better-roads-for-India | "BumpAhead. Riders warn riders, and the city hears it." |

## Recording notes

- Record the ride screen with the phone's screen recorder. Never handle the phone while moving: a
  pillion or a fixed camera films.
- Laptop shots: `make demo`, then http://localhost:8000. The demo data shows a SYNTHETIC banner; use a
  real-data server for any shot that shows numbers.
- Do not show any personal data: no phone numbers, no faces or number plates in frames.
