# Production QA checklist

## Component integrity

- [ ] Detached instances = 0.
- [ ] Unapproved custom UI components = 0.
- [ ] Every instance source belongs to the approved local kit or allowlisted library.
- [ ] Variant/property values match approved recipe.
- [ ] No modified master component.

## Tokens and assets

- [ ] Hardcoded design values = 0 when library token/style exists.
- [ ] Typography uses approved text styles/font.
- [ ] Icon family/treatment is consistent.
- [ ] Illustration source or custom approval is recorded.
- [ ] Local kit/live library version is recorded.
- [ ] No recreated logo/brand asset.

## Layout

- [ ] No clipped or overflowing CTA/text.
- [ ] Auto Layout responds to realistic copy lengths.
- [ ] App bar/footer/safe area is consistent.
- [ ] No accidental fill/stroke/shadow.
- [ ] State family shares anchors and dimensions.
- [ ] Journey progress is consistent.

## Interaction

- [ ] Primary, secondary and back actions work.
- [ ] Loading/error/retry/permission/confirmation paths work.
- [ ] Overlay dismiss works.
- [ ] No unreachable screen.
- [ ] No unintended dead end.
- [ ] External URL/action is approved.

## Content

- [ ] No placeholder text unless explicitly labeled.
- [ ] Copy matches canonical artifact.
- [ ] Data examples are non-sensitive and clearly synthetic.
- [ ] Legal/privacy/business claims have owner approval.

## Evidence summary

| Metric | Expected | Actual | Status |
|---|---:|---:|---|
| Detached instances | 0 |  |  |
| Unmapped visible elements | 0 |  |  |
| Unapproved custom components | 0 |  |  |
| Hardcoded token deviations | 0 |  |  |
| Screens without approved option | 0 |  |  |
| Broken prototype transitions | 0 |  |  |
| Open blocking warnings | 0 |  |  |
