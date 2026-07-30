# Designer Handoff Checklist

Use this checklist before producing the Phase 7 handoff package. Every item should be covered in one of the 4 deliverables.

---

## Prototype HTML — Flow & Interaction Coverage

- [ ] All screens/steps are present and navigable (forward and back)
- [ ] Step progress indicator shows current position
- [ ] Every form field is present with correct input type
- [ ] Required fields are visually marked
- [ ] Simulation toggles cover all key decision points
- [ ] Each toggle demonstrates both pass and fail states
- [ ] Loading states are shown for async operations
- [ ] Error states display correct Vietnamese error messages
- [ ] Success/completion screen is reachable
- [ ] Failure/rejection screen is reachable
- [ ] Navigation dead-ends are eliminated (every screen has a way out)

## PRD Final — Logic & Spec Coverage

- [ ] All field specs have: name, required flag, type, validation rule, error message
- [ ] Error handling matrix covers every error type
- [ ] Validation rules include concrete examples (input → output)
- [ ] States are defined for every screen (default, loading, success, error)
- [ ] Business rules are documented with decision matrices where applicable
- [ ] Out of scope section is explicit
- [ ] Open questions are resolved or have documented defaults

## Change Log — Delta Coverage

- [ ] Every deviation from original PRD is documented
- [ ] Format: Step/Component | Original Spec | Changed To | Reason
- [ ] New fields or states discovered during prototype are noted
- [ ] Removed or deferred features are noted with reason

## Interaction Notes — Beyond-Prototype Coverage

These are things the HTML prototype cannot adequately demonstrate:

- [ ] **Gestures:** Swipe to dismiss, long-press, pull-to-refresh, etc.
- [ ] **Animation timing:** Drawer slide duration, transition easing, stagger delays
- [ ] **Haptic feedback:** Which actions trigger haptic (success vibration, error shake)
- [ ] **Keyboard behavior:** Auto-focus on screen load, next-field auto-advance, keyboard type per input (numeric, email, text)
- [ ] **Accessibility:** Screen reader order, focus trap in modals/drawers, minimum touch targets (44×44pt)
- [ ] **Responsive notes:** Behavior on smaller screens (iPhone SE), landscape, tablets if applicable
- [ ] **Platform differences:** iOS vs Android behavioral differences (back gesture, status bar, safe areas)
- [ ] **Offline/connectivity:** What happens on network loss mid-flow
- [ ] **Deep linking:** Can user enter mid-flow via push notification or link?

Not all items will apply to every feature. Include only what's relevant.

---

## Handoff Message Template

When presenting the handoff to the PO (before forwarding to designer), use this structure:

```
## Handoff Package: [Feature Name]

### Deliverables
1. **Prototype:** [link to HTML file] — Open in browser, use simulation toggles to test all paths
2. **PRD Final:** [link to MD file] — Field specs, validation rules, error matrix
3. **Change Log:** [link or section] — N changes from original PRD
4. **Interaction Notes:** [link to MD file] — Gestures, animation, accessibility notes

### For the Designer
- Start by clicking through the prototype to understand the flow
- Use simulation toggles to see every error/success state
- Reference PRD for exact field specs and validation rules
- Check interaction notes for gesture/animation/accessibility specs the prototype can't show
- The prototype shows WHAT + FLOW — your job is HOW IT LOOKS + FEELS

### Key Decision Points
- [List 2-3 important design decisions the designer should pay attention to]
```
