# Feedback Guide

This guide is shown to the PO during Phase 5 feedback rounds. It helps them give efficient, actionable feedback that minimizes token usage.

---

## How to Give Great Feedback

### Use Anchored References

Every screen and component has an ID. Use it.

**Good:** "Step 3 > OCR fail > carousel → add swipe dots indicator"  
**Bad:** "That screen where the OCR doesn't work, the part where you see example images, can you add those little dots at the bottom?"

Both say the same thing. The good version is 12 words. The bad version is 27 words and ambiguous.

### The Feedback Template

Copy this structure for each piece of feedback:

```
Screen: [Step number or screen name]
Component: [specific element — button, field, banner, drawer, etc.]
Change: [what to do — add, remove, move, resize, restyle, reword]
Detail: [1-2 lines max of specifics]
Priority: [must-have / nice-to-have]
```

**Example:**
```
Screen: Step 5 (bank setup)
Component: Account number field
Change: Show inline verification status instead of banner
Detail: "Đang xác thực..." text below the field, remove the blue info banner
Priority: must-have
```

### Batch by Screen

If you have 4 changes on the bank setup screen, send them all in one message. Each back-and-forth round costs token overhead. Five changes in one message costs roughly the same as one change — but five separate messages costs 5x.

**Good:**
```
Step 5 (bank setup):
1. Account field → inline verify status, not banner
2. Bank dropdown → add bank logo icons  
3. Error state → allow retry 3x before hotline CTA
4. Settlement banner → move below form, not above
```

**Bad:** Sending each of these as 4 separate messages.

### Screenshot + Circle

If something looks wrong visually, take a screenshot and circle the problem area. An image communicates the issue in ~1K tokens with zero ambiguity, vs 300-500 tokens of text description that might still be misunderstood.

### Say What's Good Too

If a screen looks right, a quick "Step 3 looks good, no changes" saves time — it confirms I should NOT touch it, which prevents unnecessary edits.

---

## Feedback Round Structure

### Round A: Layout + Validation Logic
Focus on:
- Are fields in the right order?
- Is validation triggering at the right time?
- Do error states show the right messages?
- Are simulation toggles covering all scenarios?

### Round B: Visual Polish + States
Focus on:
- Do colors, spacing, and typography feel right?
- Are all states (loading, empty, disabled, focused) present?
- Do cards, buttons, and banners look consistent?

### Round C: Micro-interactions + Copy
Focus on:
- Are transitions smooth?
- Is Vietnamese copy natural and helpful?
- Do progress indicators make sense?
- Any missing toast/feedback moments?

You don't have to follow this exact split — it's a suggestion for keeping each round focused and efficient.
