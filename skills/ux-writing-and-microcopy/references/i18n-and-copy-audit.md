# i18n String Safety & Pre-Ship Microcopy Audit Checklist

## 1. Localization-Safe String Rules

### Never Concatenate Sentence Fragments
```js
// BAD: Breaks word order, gender, and pluralization in Japanese, German, Arabic, Polish
const label = "You have " + count + " " + (count === 1 ? "file" : "files") + " left";

// GOOD: Single parameterized ICU / i18n template
const label = t("quota.filesRemaining", { count });
// en: "{count, plural, =0 {No files left} one {# file left} other {# files left}}"
```

### Never Split Inline Links Across Keys
```js
// BAD: Translators cannot reorder clause around link
t("consent.prefix") + "<a href='/terms'>" + t("consent.link") + "</a>" + t("consent.suffix")

// GOOD: Embed tag placeholder inside one whole sentence
t("consent.agree", {
  terms: (chunks) => <a href="/terms">{chunks}</a>,
})
// en: "By continuing, you agree to the <terms>Terms of Service</terms>."
```

- **Expansion Budget (+30–40%):** German, Finnish, and French strings routinely expand short English labels (`"Save"` -> `"Speichern"`). Keep CTA verbs concise (1–3 words) and verify layouts allow wrapping without fixed button widths.
- **No `"item(s)"` Hacks:** Always provide proper plural categories (`zero`, `one`, `two`, `few`, `many`, `other`) supported by your i18n library.

---

## 2. Inclusive & Plain-Language Rules
- Replace ableist or violent idioms (`"sanity check"`, `"blind spot"`, `"kill process"` -> `"quick check"`, `"gap"`, `"stop process"`).
- Avoid regional sports/cultural idioms (`"ballpark"`, `"hit a home run"` -> `"estimate"`, `"succeed"`).
- Use digits for numbers (`"5 minutes"`, `"3 errors"`)—users scan numerals faster than spelled-out words.
- Use consistent entity terminology across every screen (never alternate `"Workspace"`, `"Organization"`, and `"Team"` for the same object).

---

## 3. Pre-Ship Copy Audit Checklist
- [ ] **Zero placeholders:** No `Lorem ipsum`, `TBD`, `TODO`, `example.com` (outside labeled examples), or starter titles.
- [ ] **Specific CTAs:** No `"Submit"`, `"OK"`, `"Yes"`, or standalone `"Click here"` / `"Learn more"`.
- [ ] **Actionable errors:** Every error follows `What -> Why -> How`, matches the field label, and preserves input.
- [ ] **Destructive clarity (`WCAG 3.3.4`):** Delete/cancel modals name the target object and consequence on both heading and button.
- [ ] **Empty & zero honesty:** Real zero values show `"0"`; empty lists explain why and offer one clear next step.
- [ ] **i18n clean:** Parameterized whole-sentence templates used everywhere; zero concatenated fragments.
