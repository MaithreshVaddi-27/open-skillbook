# Perceptual, Visual Hierarchy & Gestalt Laws

Each principle below defines how users parse structure, focal points, and visual affordances before reading a single word.

---

## 1. Aesthetic-Usability Effect
- **Mechanism:** Users perceive aesthetically coherent, balanced interfaces as easier to use and more trustworthy, making them more tolerant of minor friction.
- **Design Patterns:** Consistent typographic scale, harmonious spacing rhythm, unified border radii, restrained color hierarchy, crisp vector icons, and high-resolution media.
- **Anti-Patterns:** Treating visual polish as a substitute for working usability; letting low-contrast "glassmorphism" or fancy scroll effects break readability, keyboard focus, or performance.
- **Applicability & Limitations:** **Does NOT mask severe usability bugs**—attractive interfaces with broken forms or confusing navigation fail fast in real usage (and worsen perceived deception).
- **Measurable Criteria:** Consistent token scale across typography, spacing, radii, and elevation; zero broken images or layout collisions; usability & WCAG AA gates pass independently of visual styling.

## 2. Visual Hierarchy
- **Mechanism:** Size, weight, contrast, position, and whitespace establish reading order (F-pattern for text/lists, Z-pattern/focal scanning for landing pages) so users grasp importance instantly.
- **Design Patterns:** Clear typographic ratio (`H1` -> `H2` -> `H3` -> `Body` -> `Caption`); 1 dominant focal element per viewport; muted secondary metadata; high-contrast primary CTA above the fold.
- **Anti-Patterns:** Competing bold headlines of equal size; 5 colorful badges per card; low-contrast body text (`#999` on `#fff`) paired with loud borders; wall-to-wall centered text blocks.
- **Applicability & Limitations:** Strong hierarchy must match semantic DOM heading order (`h1`..`h6`) for screen-reader navigation, not just visual CSS font sizes.
- **Measurable Criteria:** Clear scale separation between heading levels; unambiguous primary focal point within 3 seconds of viewport scan; semantic headings align with visual hierarchy.

## 3. Law of Proximity (Gestalt)
- **Mechanism:** Elements positioned closer together are perceived as related; elements separated by whitespace are perceived as distinct groups.
- **Design Patterns:** Tight gap (`4–8px`) between a `<label>` and its `<input>`, larger gap (`16–24px`) between separate form fields, and even larger gap (`32–64px`) between form sections; card actions anchored closely to the item they affect.
- **Anti-Patterns:** Equal vertical spacing everywhere (users cannot tell whether a label belongs to the input above or below); floating `"Save"` button detached far from the form it submits.
- **Applicability & Limitations:** Rely on spacing *before* adding heavy boxes or divider lines—over-boxing creates visual clutter.
- **Measurable Criteria:** `gap(label, input) < gap(field, next_field) < gap(section, next_section)`; contextual actions sit adjacent to their target content.

## 4. Law of Similarity (Gestalt)
- **Mechanism:** Elements sharing color, shape, size, or typography are perceived as belonging to the same functional category.
- **Design Patterns:** All primary buttons share one fill/shape; all secondary/cancel actions share an outline/ghost style; all clickable text links share a consistent underline/color convention; read-only tags/pills look visibly distinct from clickable buttons.
- **Anti-Patterns:** Styling clickable filter chips identically to non-clickable status badges; mixing 3 button shapes/colors for equivalent actions; styling decorative headings in the exact link accent color.
- **Applicability & Limitations:** Never rely on color similarity alone for status or interactivity—pair with shape, icon, or underline (WCAG `1.4.1` Use of Color).
- **Measurable Criteria:** One consistent visual signature per interactive role (primary button, secondary button, destructive button, link, static badge).

## 5. Law of Common Region (Gestalt)
- **Mechanism:** Elements enclosed within a shared boundary (card, tinted surface, border, or container) are perceived as a unified group, even if spacing varies.
- **Design Patterns:** Distinct cards for pricing plans, dashboard KPIs, or checkout order summaries; subtle background tint (`surface-subtle`) grouping related filters or callout warnings; clear modal/drawer containers.
- **Anti-Patterns:** Nesting 4 levels of bordered cards inside cards ("card-ception"); wrapping every single paragraph or link in its own bordered box.
- **Applicability & Limitations:** Use Common Region sparingly when Proximity alone cannot separate dense adjacent groups (e.g., multi-column dashboards or side-by-side plan comparisons).
- **Measurable Criteria:** Maximum 1–2 levels of visual containment; boundaries clearly separate unrelated functional regions without noisy border clutter.

## 6. Von Restorff Effect (Isolation Effect)
- **Mechanism:** Among multiple similar objects, the one that differs visually in color, size, weight, or whitespace is most noticed and remembered.
- **Design Patterns:** Highlighting the single primary CTA (`"Start Free Trial"`) or the `"Most Popular"` pricing tier with a distinct accent fill, elevated contrast, or badge; distinct red styling for irreversible destructive actions (`"Delete Account"`).
- **Anti-Patterns:** Applying accent fills, `"NEW"` badges, and pulsing animations to 4–5 elements on the same screen—destroying isolation and creating banner blindness.
- **Applicability & Limitations:** Overusing isolation nullifies it. Reserve visual isolation for the **one** highest-value user action or critical warning per view.
- **Measurable Criteria:** At most 1–2 visually isolated focal elements per screen/section; isolated CTA passes WCAG contrast (`>=4.5:1` text, `>=3:1` boundary).

## 7. Serial Position Effect (Primacy & Recency)
- **Mechanism:** Users recall and notice the **first** (primacy) and **last** (recency) items in a sequence or navigation list best; middle items receive less attention.
- **Design Patterns:** Place core entry points (`Home`/`Product`, `Pricing`) first and primary conversion action (`Sign Up` / `Get Started`) last (far right) in top navigation; lead landing sections with the core value proposition and end with a clear summary CTA; place primary action buttons consistently at the start/end of action bars.
- **Anti-Patterns:** Burying the primary CTA or `"Pricing"` in the middle of an 8-item nav bar; placing critical account actions in the middle of a long ungrouped settings list.
- **Applicability & Limitations:** Middle items still matter for scanning—group or highlight middle items with clear visual hierarchy if they represent high-priority tasks.
- **Measurable Criteria:** Top nav and action bars anchor highest-value orientation first and primary action last; key takeaways appear at start and end of long sections.

## 8. Complementary Perceptual Principles & Ethical Guardrails
- **Figure-Ground, Continuity & Prägnanz (Gestalt + Norman):** Interactive controls must signal clickability; align elements along shared grid axes (Continuity); prefer simple geometric layouts over staggered noise (Prägnanz); dim/separate modals clearly and trap/restore keyboard focus (`WCAG 2.4.11`).
- **Anti-Generic-AI Coherence Check:**
  - **One radius system** (sharp, soft, or pill—never random mixes across buttons/cards/inputs).
  - **One primary accent + semantic status colors** (neutral grey for normal states; color reserved for primary action and genuine success/warning/error states).
  - **One icon family & stroke weight** (SVG icons in `currentColor`; avoid emojis as structural UI icons).
  - **Nested radius discipline:** Inner rounded element radius <= outer radius minus container padding.
- **Ethical Guardrails — Dark Patterns Ban (Never Ship):**
  - **Roach Motel & Forced Continuity:** Cancellation/unsubscribe must be at least as easy as signup; notify clearly before trial-to-paid charges.
  - **Confirmshaming & Sneaking:** Keep accept/decline labels neutral (`"No thanks"`, never `"No, I prefer losing money"`); never pre-check paid add-ons or spring hidden checkout fees.
  - **Fake Urgency & Manipulative Consent:** Never invent countdown timers/scarcity; give cookie/tracking `Accept` and `Reject` buttons equal visual weight and click count.
