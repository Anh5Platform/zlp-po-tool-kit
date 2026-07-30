# Breakdown Template

Use this structure when producing the Phase 2 output. Adapt the number of modules and stories to the feature complexity — this is a template, not a straitjacket.

---

## Module Map

| # | Module | Description | Entry Point |
|---|--------|-------------|-------------|
| M1 | [Name] | One-line purpose | How user gets here |
| M2 | [Name] | One-line purpose | How user gets here |
| M3 | [Name] | One-line purpose | How user gets here |

**Navigation flow:** M1 → M2 → M3 (linear) or describe branching if applicable.

---

## Feature List

### M1: [Module Name]
- F1.1: [Concrete feature description]
- F1.2: [Concrete feature description]
- F1.3: [Concrete feature description]

### M2: [Module Name]
- F2.1: [Concrete feature description]
- F2.2: [Concrete feature description]

*(continue for each module)*

---

## User Stories

### Happy Path
1. As a [role], I want to [action] so that [outcome].
2. As a [role], I want to [action] so that [outcome].
3. As a [role], I want to [action] so that [outcome].

### Error / Edge Cases
4. As a [role], when [error condition], I want to [see/do what] so that [I can recover].
5. As a [role], when [edge case], I want to [see/do what] so that [outcome].

### Non-Functional
6. As a [role], I want [performance/accessibility requirement] so that [outcome].

---

## Out of Scope (Explicit)

List 3-5 things that are explicitly NOT in this feature. This prevents scope creep and helps the designer know where the boundaries are.

- [Thing that might seem related but is not included]
- [Future phase item]
- [Adjacent feature that stays unchanged]

---

## Example: ZaloPay HKD Upgrade

### Module Map

| # | Module | Description | Entry Point |
|---|--------|-------------|-------------|
| M1 | Entry & Upload | Merchant sees upgrade CTA + uploads business registration doc | Profile page or Homepage drawer |
| M2 | OCR Processing | System extracts data from uploaded document | Auto after upload |
| M3 | Business Form | Two-section form for HKD business + owner info | Auto after OCR (pre-filled or empty) |
| M4 | Bank Setup | Link enterprise bank account with name matching | After form completion |
| M5 | Verification | Face verify + DKQG national registry check | After bank setup |
| M6 | Result | Success or failure with next steps | After verification |

### Feature List

**M1: Entry & Upload**
- F1.1: Display linked banks from API with add-bank CTA
- F1.2: Upgrade banner with benefit summary
- F1.3: Upload drawer with 3 methods (gallery, camera, file)
- F1.4: Multi-file upload with per-file progress indicators
- F1.5: Background upload — merchant can navigate away

**M2: OCR Processing**
- F2.1: Loading state with progress indicator
- F2.2: Pass state → auto-navigate to pre-filled form
- F2.3: Fail state → error screen with example carousel + manual entry CTA

*(and so on)*

### User Stories

**Happy Path**
1. As a merchant, I want to upload my GPKD from my photo library so that I don't need to type all the fields manually.
2. As a merchant, I want OCR to pre-fill the form so that I only review and correct instead of entering from scratch.
3. As a merchant, I want to link my enterprise bank account so that settlement goes to my business account.

**Error / Edge Cases**
4. As a merchant, when OCR fails to read my document, I want to see example images of valid documents so that I know what format to use.
5. As a merchant, when my bank account name doesn't match my HKD name, I want a clear error message telling me why so that I can use the correct account.
6. As a merchant, when the system is temporarily down, I want to retry later without losing my uploaded documents.

### Out of Scope
- Admin review dashboard (Phase 2)
- Periodic re-verification for onboarded merchants
- GDT (Tổng cục Thuế) validation
- Third-party vendor validation (Casso, VNPT, FPT)
