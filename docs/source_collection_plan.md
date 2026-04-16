# Source Collection Plan

This project should collect **clauses first**, not entire agreements.

## Why clauses first

- easier to label
- faster to compare
- cleaner for the flywheel
- better for playbook tuning

Use full agreements later for document parsing and segmentation tests.

## Collection workflow

1. Pick one clause family.
2. Start with open standards for balanced baselines.
3. Copy only the relevant clause text.
4. Save the clause into `backend/app/data/review_set.json` or through `POST /api/flywheel/records`.
5. Label it immediately with:
   - expected decision
   - expected risk
   - review note
   - source name
   - source URL
   - tags
6. Run `GET /api/flywheel/evaluate`.
7. Refine the playbook when examples mismatch.

## Reliable source tiers

### Tier 1: Open standards

Use for balanced baseline clauses.

- Common Paper Standards: `payment`, `termination`, `liability`, `indemnity`, `privacy`
- oneNDA / oneDPA: `confidentiality`, `privacy`

### Tier 2: Public real-world agreements

Use for messier and more vendor-favorable language.

- SEC EDGAR exhibits
- public vendor terms pages
- public DPAs and security addenda

## Initial source targets by clause family

### Payment

- Common Paper Cloud Service Agreement
- vendor terms / order form payment sections
- SEC exhibits with SaaS or services agreements

### Termination

- Common Paper Cloud Service Agreement
- SEC exhibits for software/services agreements
- vendor public MSA/CSA pages

### Liability

- Common Paper Cloud Service Agreement
- SEC exhibits with limitation-of-liability sections
- vendor public terms

### Confidentiality

- oneNDA
- Common Paper Cloud Service Agreement
- vendor public NDA / MSA pages

### Data Privacy & Security

- Common Paper DPA
- oneDPA
- vendor public DPA/security addenda

### Indemnity

- Common Paper Cloud Service Agreement
- SEC exhibits
- vendor public MSA / terms

## Recommended first batch

For each clause family, collect:

- 3 balanced examples
- 3 needs-review examples
- 3 redline examples

That gives you a first pass of 54 clauses across 6 families.

## Starter sources already seeded

- Common Paper Cloud Service Agreement v1.0
- Common Paper Data Processing Agreement
- oneNDA Template
