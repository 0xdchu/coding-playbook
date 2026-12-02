# Prioritization, Confidence Meter & OKR Reference

## 1. Itamar Gilad's Confidence Meter (`0.0 – 10.0`)
| Evidence Level | Allowed Score | Examples |
|---|---|---|
| **Opinion / Thematic** | `0.0 – 0.1` | Founder/PM conviction, "fits our vision", pitch deck |
| **External / Competitor** | `0.1 – 0.3` | Competitor launched it, Gartner/blog trend, stakeholder request |
| **Anecdotal + Rough Math** | `0.5 – 1.0` | `1–3` customer requests, back-of-envelope funnel model |
| **Triangulated Research** | `1.5 – 3.0` | `5–10` Mom Test interviews + product analytics cohort signal + tech estimate |
| **Behavioral Smoke / Prototype** | `4.0 – 6.5` | Fake-door CTR, concierge pilot, usability + WTP test on real prospects |
| **Live Market / Experiment** | `7.5 – 10.0` | Statistically powered A/B test, paid beta cohort retention, full rollout readout |

*Rule:* When an idea has high potential `Impact` (`8–10`) but `Confidence <= 1.0`, the winning move is **never** a 6-week build and **never** deleting it — schedule a **1–3 day experiment** (`pm-discovery`) to jump Confidence from `0.5` to `5.0` or kill it cleanly!

## 2. Opportunity Score (Dan Olsen)
Rate customer needs (`0.0` to `1.0` normalized):
$$\text{Opportunity Score} = \text{Importance} \times (1 - \text{Satisfaction})$$
- High Importance (`0.9`) + Low Satisfaction (`0.2`) = **`0.72` (Underserved Goldmine)**
- High Importance (`0.9`) + High Satisfaction (`0.85`) = **`0.135` (Table Stakes — don't over-invest)**
- Low Importance (`0.3`) + Low Satisfaction (`0.1`) = **`0.27` (Noise — ignore)**

## 3. Anti-Anchoring Rule for Team Scoring
Never ask a group to debate scores out loud while the founder/lead speaks first. Collect independent estimates asynchronously, surface only items with **high variance** (`e.g., Eng says Effort=8w, PM thought 1w`), and spend meeting time exclusively on those gaps.
