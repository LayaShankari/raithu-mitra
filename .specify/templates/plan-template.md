# 🗓️ Plan Template

> Copy this file to `specs/<feature-name>/plan.md` and fill it in.

---

## Feature Name

`<feature-name>`

## Owner

`@username`

## Estimated Effort

`[ ] XS (<2h)` | `[ ] S (2–4h)` | `[ ] M (4–8h)` | `[ ] L (1–2d)` | `[ ] XL (>2d)`

## Due Date

`YYYY-MM-DD`

---

## Approach

> How will you implement this? Describe the technical approach in 3–5 sentences.

---

## Implementation Steps

> Break the work into concrete, ordered tasks. Each step should be completable in < 2 hours.

1. [ ] Step 1 — `<file or module>`: description
2. [ ] Step 2 — `<file or module>`: description
3. [ ] Step 3 — `<file or module>`: description
4. [ ] Step 4 — Write tests
5. [ ] Step 5 — Manual smoke test (offline, no network)

---

## Testing Plan

| Test | Type | Expected Result |
|---|---|---|
| | Unit | |
| | Integration | |
| | Offline smoke test | |

---

## Risks

| Risk | Likelihood | Mitigation |
|---|---|---|
| | Low/Med/High | |

---

## Definition of Done

- [ ] All acceptance criteria from `spec.md` pass
- [ ] Unit tests written and passing
- [ ] Offline smoke test passes (Wi-Fi off)
- [ ] No external API calls introduced
- [ ] Code reviewed by at least one teammate
- [ ] `tasks.md` updated to reflect completion