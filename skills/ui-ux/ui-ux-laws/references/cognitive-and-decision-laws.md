# Cognitive, Decision & Information Architecture Laws

Each principle below includes its mechanism, practical web patterns, anti-patterns, applicability/limitations, and measurable evaluation criteria.

---

## 1. Hick's Law (Hick-Hyman Law)
- **Mechanism:** Decision time increases logarithmically with the number and complexity of unfamiliar options (`T = b * log2(n + 1)`).
- **Design Patterns:** Categorize large catalogs with clear filters/facets; highlight 1 recommended plan in pricing tables; limit top-level primary navigation to clear, mutually exclusive categories; use step-by-step wizards for complex multi-branch workflows.
- **Anti-Patterns:** Dumping 15 ungrouped action buttons in a card header; showing 6 equal-weight CTAs above the fold; mega-menus with flat uncategorized lists.
- **Applicability & Limitations:** Applies to *decision* tasks where users must evaluate alternatives—**not** scanning known directories, search results, or alphabetical lists. Artificially splitting 6 clear links into 3 hidden sub-menus increases navigation cost without helping users decide.
- **Measurable Criteria:** Primary viewport presents 1 primary action (max 1 secondary); pricing/plan comparisons <= 3–4 tiers or clear comparison groups; multi-choice menus grouped into labeled categories.

## 2. Miller's Law
- **Mechanism:** Average working memory holds roughly `7 ± 2` chunks of novel information; **chunking** expands effective comprehension.
- **Design Patterns:** Format phone numbers/cards/OTPs in 3–4 character chunks; group long forms into logical sections (`Contact`, `Shipping`, `Payment`); structure dashboards into 3–5 metric groups; limit table columns to decision-relevant fields with row expansion.
- **Anti-Patterns:** Wall-of-text paragraphs (>75 chars/line, no subheadings); 18-field ungrouped forms; dense unchunked number strings (`4111111111111111`).
- **Applicability & Limitations:** Governs *working memory retention*, **not** a rigid rule that navigation menus or lists cannot exceed 7 items. A well-structured, scannable list of 12 items relies on visual recognition, not working memory.
- **Measurable Criteria:** Form sections contain ~3–5 related inputs per chunk; prose line measure 45–75 characters; numeric codes/IDs visually formatted in chunks.

## 3. Jakob's Law
- **Mechanism:** Users spend most of their time on *other* websites, so they transfer mental models and expect familiar conventions to work the same way.
- **Design Patterns:** Logo top-left links home; primary nav at top (or standard mobile drawer); shopping cart/account top-right; underline/color signifiers for inline text links; standard `Enter` submit / `Esc` close modal; familiar form field order (email before password, card -> expiry -> CVC); **URL State & Deep-Linkability** so active tabs, filters, search queries, pagination, and open modals survive refresh, back/forward, and link sharing.
- **Anti-Patterns:** Reinventing scroll direction (forced horizontal scroll for standard articles); hiding basic navigation behind mystery gestures or unlabeled icons; custom checkboxes that behave like toggles; trapping filter/tab/modal state solely in ephemeral memory.
- **Applicability & Limitations:** Break convention **only** when the domain genuinely gains measurable efficiency and provides unmistakable signifiers + onboarding + recovery. Never break standard accessibility semantics.
- **Measurable Criteria:** Standard controls use native semantics (`<a href>`, `<button>`, `<input>`); meaningful view/filter state reflects in URL params; navigation/modal dismissal follow platform conventions.

## 4. Recognition Rather Than Recall (Nielsen #6)
- **Mechanism:** Retrieving cues from memory is error-prone and slow; recognizing visible options, context, and examples is fast and reliable.
- **Design Patterns:** Keep form `<label>`s permanently visible above inputs (never placeholder-only labels); show format examples (`YYYY-MM-DD`, `e.g., +1 415 555 0199`) as helper text; display active filter chips, current breadcrumb/step, and recent searches/items; label icon buttons (or provide clear visible text on primary nav items).
- **Anti-Patterns:** Placeholder text disappearing on focus leaving the user guessing what the box expects; unlabeled icon-only toolbars; forcing users to remember an ID from Page 1 while filling Page 3 (also violates WCAG 2.2 `3.3.7` Redundant Entry).
- **Applicability & Limitations:** Applies nearly universally, except deliberately minimalist power-user command palettes (`Cmd+K`)—which should still show recent commands and hints when opened.
- **Measurable Criteria:** Zero placeholder-only form inputs; active nav/tab/filter states visibly marked; multi-step summaries carry forward user-entered data.

## 5. Progressive Disclosure
- **Mechanism:** Deferring secondary, advanced, or infrequent options to secondary surfaces reduces initial cognitive load and error rates while keeping power accessible.
- **Design Patterns:** Summary cards with `"View details"` drill-downs; `"Advanced settings"` collapsible `<details>`/accordion; inline contextual drawers for optional filters; staged onboarding collecting only essentials upfront.
- **Anti-Patterns:** Hiding critical pricing, shipping fees, destructive warnings, or required fields behind collapsed toggles; burying frequently used actions 3+ clicks deep.
- **Applicability & Limitations:** Do not hide information users need *to make the current decision* (e.g., hiding prerequisites or constraints until after submission).
- **Measurable Criteria:** Initial view exposes 100% of primary-task controls and mandatory constraints; secondary/expert controls sit behind clearly labeled, keyboard-accessible disclosures (`aria-expanded`).

## 6. Tesler's Law (Conservation of Complexity)
- **Mechanism:** Every application has irreducible inherent complexity; it cannot be erased, only shifted between the system (engineering) and the user (manual steps).
- **Design Patterns:** Auto-detect timezone, currency, or city/state from postal code (with easy override); auto-format card/phone strings; infer sensible defaults (`Billing same as shipping`); pre-fill authenticated user details.
- **Anti-Patterns:** Exposing raw backend enum keys, cron syntax, or manual tax-rate math to end users; simplifying UI by deleting essential controls so users cannot complete edge-case tasks.
- **Applicability & Limitations:** Over-automation without manual override frustrates users when inference is wrong (e.g., forcing a country/language redirect with no switcher). Always keep inferred values editable.
- **Measurable Criteria:** System handles formatting, defaults, and calculations wherever deterministic; user overrides remain one click away.

## 7. Occam's Razor
- **Mechanism:** Among competing solutions that satisfy the user task equally well, the simplest interface with the fewest moving parts wins.
- **Design Patterns:** Remove decorative dividers when whitespace already groups items; cut redundant hero badges, duplicate nav links, and unused dashboard widgets; merge redundant confirmation steps for low-risk actions.
- **Anti-Patterns:** Removing required labels, error explanations, or accessibility landmarks in the name of "minimalism"; forcing users to guess hidden interactions.
- **Applicability & Limitations:** Stop removing elements once clarity, feedback, or task capability drops (**Tesler's Law** boundary).
- **Measurable Criteria:** Every visible element on a screen maps to either user orientation, primary/secondary task execution, trust, or system status.

## 8. Complementary Principles: Attention, Permissions, Anchoring, Pareto & Zeigarnik
- **Selective Attention / Banner Blindness:** Users tune out regions shaped like promos or sidebars. Keep real errors, warnings, and primary actions inline with user content—never styled like ad banners or auto-rotating carousels.
- **Just-in-Time Permission Requests:** Never prompt for notifications, camera, mic, or location on initial page load (users reflexively deny permanently). Request permission only when the user clicks an action requiring it, with a clear 1-line reason.
- **Anchoring Bias & Plan Ordering:** The first number/tier shown anchors expectations for subsequent options; highlight 1 recommended default clearly without deceptive fake discounts.
- **Pareto Principle (80/20):** Focus audit and engineering effort on the ~20% of screens and flows driving ~80% of user value or drop-off (landing hero, navigation, signup/checkout, core workspace) before micro-polishing low-traffic edge pages.
- **Zeigarnik Effect:** People remember incomplete tasks better than completed ones. Use saved-draft indicators, incomplete checklist steps (`"2 of 4 steps remaining"`), and clear resume points in multi-step onboarding—without nagging dark patterns.
