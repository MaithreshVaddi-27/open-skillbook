# RTL Mirroring & Multilingual Expansion Resilience

## 1. CSS Logical Properties Mapping

| Physical (Avoid in Components) | Logical Equivalent (Use) |
| :--- | :--- |
| `width` / `height` (when flow-relative) | `inline-size` / `block-size` |
| `margin-left` / `margin-right` | `margin-inline-start` / `margin-inline-end` |
| `padding-left` / `padding-right` | `padding-inline-start` / `padding-inline-end` |
| `left` / `right` | `inset-inline-start` / `inset-inline-end` |
| `border-left` / `border-right` | `border-inline-start` / `border-inline-end` |
| `border-top-left-radius` | `border-start-start-radius` |
| `text-align: left` / `right` | `text-align: start` / `end` |

*(Reserve physical `left`/`right` strictly for hardware coordinates or physical edge safe-area insets.)*

---

## 2. What Flips in RTL vs. What Stays LTR

| UI Element | RTL Behavior (`dir="rtl"`) | Implementation |
| :--- | :--- | :--- |
| **Navigation, breadcrumbs, reading flow** | **Flip** | Logical CSS Grid/Flex (`start` -> `end`) mirrors automatically. |
| **Directional icons** (back/next chevrons, reply/indent arrows) | **Flip** | `[dir="rtl"] .icon-directional { transform: scaleX(-1); }` |
| **Non-directional icons** (checkmarks, search glass, trash, lock) | **Do NOT flip** | Keep upright—mirroring checkmarks or clocks looks broken. |
| **Phone numbers, URLs, emails, code, cards** | **Keep LTR** | `<span dir="ltr">+1 415-555-0199</span>` (`unicode-bidi: isolate`) prevents punctuation/digits scrambling. |
| **Media player controls & timelines** | **Keep LTR** | Play/rewind/fast-forward follow universal tape-transport direction. |

---

## 3. Multilingual Expansion & Script Wrapping
- **Text Expansion Budget (+30–40%):** German, Finnish, and French strings routinely expand short English CTA/nav labels (`"Save"` -> `"Speichern"`). Use `min-width` + `padding-inline`, allow wrapping on nav/filter bars (`flex-wrap: wrap`), and never lock button heights (`height: 36px` -> `min-height: 36px`).
- **Line Height & Non-Latin Scripts:** Arabic, Thai, and Devanagari have tall ascenders and diacritics; keep `line-height >= 1.5` and avoid tight `overflow: hidden` wrappers that slice diacritics.
- **CJK & Compound-Word Wrapping:** Set accurate `<html lang="...">` so browser line-breaking (`word-break: normal`, `overflow-wrap: anywhere` for long URLs/hashes, optional `hyphens: auto`) wraps cleanly without breaking mid-word in English.
- **Bidirectional User Input:** Use `dir="auto"` on user-generated text inputs and comment blocks so mixed LTR/RTL content aligns naturally.
