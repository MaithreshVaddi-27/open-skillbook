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

| UI Element | RTL Behavior (`dir="rtl"`) | Why / Implementation |
| :--- | :--- | :--- |
| **Navigation, breadcrumbs, reading flow** | **Flip** | Logical CSS Grid/Flex (`start` -> `end`) handles automatically. |
| **Directional UI icons** (back/next chevrons, reply/indent arrows) | **Flip** | `[dir="rtl"] .icon-directional { transform: scaleX(-1); }` |
| **Non-directional icons** (checkmarks, search glass, trash, lock) | **Do NOT flip** | Universal physical symbols should remain upright/unmirrored. |
| **Phone numbers, URLs, emails, code snippets, credit cards** | **Keep LTR** | Wrap or style with `dir="ltr"` / `unicode-bidi: isolate` so punctuation/digits never scramble. |
| **Media player controls & timelines** | **Keep LTR** | Play/rewind/fast-forward follow universal tape-transport direction. |

---

## 3. Multilingual Expansion & Script Wrapping
- **Text Expansion Budget (+30–40%):** Languages like German, Finnish, and French routinely expand short English CTA/nav labels (`"Save"` -> `"Speichern"`, `"Settings"` -> `"Einstellungen"`). Give buttons and nav items flexible inline padding, wrapping allowance, or graceful truncation with accessible full text—never fixed pixel widths.
- **Line Height & Scripts:** Arabic, Thai, and Devanagari require generous line-height (`1.5–1.7`) so ascenders/diacritics do not clip against `overflow: hidden`.
- **CJK & Long Words:** Set accurate `<html lang="...">` so browser word-breaking (`word-break: normal` for CJK vs hyphenation `hyphens: auto` for long German compound nouns) works cleanly without breaking mid-word in English.
- **Bidirectional User Input:** Use `dir="auto"` on user-generated text inputs/comments so mixed LTR/RTL strings align naturally.
