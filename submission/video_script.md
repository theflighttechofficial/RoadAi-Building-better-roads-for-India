# Demo video script (Card 03)

2:00 at most. English subtitles throughout. Voice warnings must be audible. Everything shown runs
from this repository. Real footage only comes from Ride 1 and later rides; until then, mark shots
as TODO(footage). Numbers on screen come from `eval/results/`, else TODO(result).

## 0:00–0:20 Problem (20 s)

| Time | Picture | Words (voice-over and subtitle) |
| --- | --- | --- |
| 0:00 | TODO(footage): Chennai road at night, a pothole full of water | "You cannot see how deep this pothole is." |
| 0:07 | TODO(footage): a two-wheeler hitting it, the rider wobbling | "Two-wheeler riders hit it every day." |
| 0:13 | Text card: TODO(cite) MoRTH figure | "And the city finds out weeks later." |

## 0:20–1:30 Solution working (70 s)

| Time | Picture | Words |
| --- | --- | --- |
| 0:20 | Phone in the handlebar mount; pre-ride checklist; tap Start | "BumpAhead runs in the phone's browser. Mount it, tap Start, ride." |
| 0:30 | Ride screen; the bump counter goes up at the pothole | "The motion sensor feels the jolt and records where it happened." |
| 0:40 | Laptop: map with a grey candidate, then a coloured confirmed hazard after the second ride | "When a second rider hits the same spot, the hazard is confirmed." |
| 0:52 | TODO(footage): helmet or pillion view approaching the pothole; the voice plays; the rider slows | "The next rider hears a warning, timed to their speed." (Tamil warning audible) |
| 1:05 | Replay page at 4×: the warning-distance circle, the warning tick on the scrubber | "Replay shows when and where each warning played." |
| 1:15 | Hazard drawer: danger factor bars, camera photo | "Each hazard is ranked by danger to riders. The camera labels it offline." |
| 1:22 | Fix-first list, printable page | "The city gets a fix-first list. Riders passing a repaired spot clear it." |

## 1:30–2:00 Impact and next (30 s)

| Time | Picture | Words |
| --- | --- | --- |
| 1:30 | `eval/results/e5_approach.png` (real run) | "With warnings on, riders slowed TODO(result) km/h more before hazards, N TODO(result)." |
| 1:42 | Text card: phone and mount, TODO(cost) | "All it needs is a phone and a mount." |
| 1:50 | Text card: pilot ask | "We want a 4-week pilot with the Greater Chennai Corporation and one delivery fleet." |
| 1:57 | Logo, GitHub TODO(link) | "BumpAhead." |

## Recording notes

- Record the ride screen with the phone's screen recorder. Never handle the phone while moving: a
  pillion or a fixed camera films.
- Laptop shots: `make demo`, then http://localhost:8000. The demo data shows a SYNTHETIC banner; use a
  real-data server for shots that show numbers.
