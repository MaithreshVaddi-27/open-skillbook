# i18n String Safety & Pre-Ship Microcopy Audit Checklist

## 1. Localization-Safe String Rules
- **No Concatenation:**
  - *Bad:* `"Showing " + count + " of " + total + " results"`
  - *Good:* `"Showing {count} of {total} results"` (allows translators to reorder variables for Japanese, German, Arabic, etc.).
- **ICU Pluralization:** Use proper plural keys (`one`, `other`, `zero`, `few`, `many`) rather than `"item(s)"` hacks or `count === 1 ? "item" : "items"`.
- **No Embedded Markup Splitting Sentences:** Avoid splitting a sentence into 3 separate translation keys around a `<a>` link; pass link tags into a single message template (`"Read our <termsLink>Terms of Service</termsLink>."`).
- **Expansion Budget:** Assume translated European copy grows 30–40% longer than English; keep button labels concise (1–3 words) so navigation and CTAs do not clip or wrap awkwardly.

---

## 2. Inclusive & Plain-Language Rules
- Avoid ableist or violent metaphors (`"sanity check"`, `"blind spot"`, `"kill process"` -> use `"quick check"`, `"gap"`, `"stop process"`).
- Avoid cultural idioms and sports metaphors (`"hit it out of the park"`, `"ballpark"` -> use `"estimate"`).
- Write numbers with digits (`"5 minutes"`, `"3 files"`), not spelled-out words, for faster scanning.
- Keep reading level crisp: active voice, second person (`"you"` / `"your"`), short clauses.

---

## 3. Pre-Ship Copy Audit Checklist
- [ ] **Zero placeholders:** No `Lorem ipsum`, `TBD`, `TODO`, `example.com` (unless labeled example), or starter titles.
- [ ] **No generic CTAs:** No `"Submit"`, `"Click here"`, `"OK"`, or `"Learn more"` without context.
- [ ] **Errors recover gracefully:** Every error names the problem, avoids blaming the user, and gives a recovery path.
- [ ] **Destructive clarity:** Delete/cancel modals name the object and permanence clearly.
- [ ] **Consistent terminology:** Same concept uses one noun everywhere (do not mix `"Workspace"`, `"Organization"`, and `"Team"` for the same entity).
- [ ] **i18n clean:** Parameterized templates used everywhere; zero concatenated sentence fragments.
