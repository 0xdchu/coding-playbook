# High-Stakes Decisions, Pre-Mortems & Conflict Query Reference

## 1. Finding the Eigenquestion (Shishir Mehrotra)
When a team argues over 6 tangled questions (pricing, onboarding flow, API limits, sales compensation), ask:
> *"If we could get a guaranteed answer from a crystal ball to ONE question here, which single answer would automatically make the other 5 choices obvious?"*
Put that Eigenquestion at the top of the memo; refuse to bikeshed downstream UI details until the Eigenquestion is settled.

## 2. Shreyas Doshi's Tigers, Paper Tigers & Elephants
During a pre-mortem or PRD review, classify raised risks into three buckets:
- **Tiger:** A genuine, high-probability/high-severity threat that will quietly sink the launch if unaddressed -> *Requires an owner, mitigation, or kill criterion.*
- **Paper Tiger:** Sounds scary in a meeting (e.g., *"What if 100k concurrent users hit export on Day 1?"* when you have 40 DAU) -> *Acknowledge and explicitly defer.*
- **Elephant:** Unspoken truth everyone feels but avoids saying (e.g., *"Nobody on the team actually uses this workflow ourselves"*) -> *Surface in writing before committing engineering weeks.*

## 3. Pre-Commitment Kill Criteria Examples
- **Weak (Unfalsifiable):** *"We will monitor adoption and iterate if engagement is low."* (Escalation-of-commitment trap).
- **Strong (Pre-Committed):** *"If fewer than 15% of activated Pro workspaces run a second batch within 14 days after 200 workspaces onboard, we freeze Phase 2 connectors and run 8 churn interviews within 5 business days."*
