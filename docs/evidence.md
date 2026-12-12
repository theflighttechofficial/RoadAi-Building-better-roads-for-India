# Evidence: every external figure

Every number from outside this project that appears anywhere (README, docs, idea, deck, video)
has a row here. Only rows marked `verified: yes` may be used in the idea document, the deck and
the video. A row becomes `yes` only after the owner has opened the source and found the figure
(with the table or page number filled in).

Seeded from the owner's research report (`docs/research/BumpAhead_best_approach.pdf`; not in the
repository at the time of writing). None of these rows has been checked against its source yet.

| # | Figure | Source | URL | Date | Verified |
|---|---|---|---|---|---|
| E1 | Pothole deaths in 2024: 2,385 of 1,77,175 road deaths (about 1.3 %) | MoRTH, *Road Accidents in India 2024*, Table 3.5 | TODO(cite) | 2024 data | no |
| E2 | Two-wheeler riders were 46.2 % and pedestrians 20.6 % of road deaths in 2024 | MoRTH, *Road Accidents in India 2024* (also quoted on the hackathon page) | TODO(cite) | 2024 data | no |
| E3 | After the 2026 rains GCC counted 13,227 potholes on 2,953 roads: 2,766 interior roads and 187 bus routes; 1,531 fixed | NewsBytes, figures attributed to GCC | TODO(cite) | 8 Nov 2026 | no |
| E4 | Kodambakkam zone: 1,204 potholes on 205 roads | NewsBytes (same article as E3) | TODO(cite) | 8 Nov 2026 | no |
| E5 | GCC smartphone-camera AI road survey (RoadMetrics): 419 km of bus routes and 100 km of footpaths, twice a year | NITI Aayog Frontier Tech report | TODO(cite) | Jun 2025 | no |
| E6 | Mobile data costs about ₹9.11 per GB | TRAI Annual Report 2024-25, Table 5 | TODO(cite) | 2024-25 | no |
| E7 | Boston Street Bump ran 2011–2014 | City of Boston / published evaluations | TODO(cite) | 2011–2014 | no |
| E8 | MoRTH, IIT Madras and MapmyIndia signed an MoU (Dec 2021); Mappls gives pothole voice alerts | MoRTH / MapmyIndia press release | TODO(cite) | Dec 2021 | no |
| E9 | BIMSTEC 2026 "RoadWatch" citizen reporting problem statement | BIMSTEC hackathon page | TODO(cite) | 2026 | no |
| E10 | DPDP Rules notified 14 Nov 2025; duties apply from 13 May 2027 | Gazette of India notification | TODO(cite) | 14 Nov 2025 | no |
| E11 | Motor Vehicles (Driving) Amendment Regulations 2020 allow a hand-held device used only for navigation, fixed so as not to distract; the wording refers to the dashboard | MoRTH notification | TODO(cite) | 2020 | no |
| E12 | Apple warns that high-amplitude motorcycle vibration can damage iPhone camera stabilisation | Apple Support article | TODO(cite) | | no |
| E13 | Smart Cities Mission ended on 31 Mar 2025 | MoHUA | TODO(cite) | 31 Mar 2025 | no |
| E14 | Government of India policy on adopting open-source software | MeitY policy document | TODO(cite) | | no |

## How the figures are used

- **Impact framing.** Potholes are a small recorded cause of road deaths (E1, about 1.3 % in 2024),
  and recording looks uneven between states. BumpAhead's case does not rest on crash totals. It
  rests on measured rider behaviour (E5 of our own evaluation: approach speed with warnings on and
  off, and the heard rate) and on the interior-road gap below. Speed breakers hit the same riders.
- **Interior-road gap.** E3 and E5: most pothole roads GCC counted were interior roads (2,766 of
  2,953), while the paid survey covers 419 km of bus routes twice a year. Riders use interior roads
  every day. Pitch line: "A survey vehicle sees a road twice a year. Riders see it every day, at
  near-zero marginal cost." No rupees-per-km claim until `eval/results/data_cost.csv` has a
  measured number from real rides.
- **Data cost.** `bumpahead eval cost` multiplies the measured MB per km by E6
  (`DATA_PRICE_INR_PER_GB` in config.py). The result is usable only when E6 is verified.
