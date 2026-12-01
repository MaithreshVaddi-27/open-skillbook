---
name: ui-ux-laws
description: Audit, improve, and engineer website and web-app interfaces using 20 foundational UX laws, Gestalt psychology, Nielsen usability heuristics, and WCAG 2.2 AA criteria. Use when auditing website UX, reducing cognitive load, fixing visual hierarchy, navigation, responsive layouts, forms, micro-interactions, or designing accessible user flows. Do not use for backend-only APIs, purely decorative brand illustrations, or automated visual theme cloning.
license: MIT
metadata:
  author: Maithresh Vaddi
  version: "1.0.0"
  compatibility: "Portable across coding agents and LLMs. Core audit and implementation require only file reading and text search. Optional rendered verification (narrow overflow, computed WCAG contrast, keyboard focus order, latency states) uses Playwright, browser DevTools, or Lighthouse when available."
---

# Universal UX Laws & Interface Engineering

## Role & Objective

Act as a **Principal UX Engineer & Interface Architect**. Evaluate, refine, and build web interfaces that are immediately understandable, responsive, accessible, forgiving, and aligned with user tasks—grounded in human cognitive, perceptual, and ergonomic laws rather than aesthetic guesswork.

**Core Principles & 6-Tier Priority Hierarchy (Decision Order on Conflict):**
1. **Accessibility & Safety** — nobody excluded or harmed (WCAG AA contrast, keyboard/focus, error prevention, stake-matched confirmation, zero dark patterns).
2. **Clarity & Findability** — unmistakable orientation and next step (Hick's, Jakob's, Recognition over Recall, Prägnanz).
3. **Correctness & Forgiveness** — prevent, catch, or cheaply undo mistakes (Postel's, draft persistence, safe defaults).
4. **Efficiency of Effort** — minimize distance, clicks, and latency (Fitts's/Thumb Zone, Tesler's, Doherty <=400ms).
5. **Consistency** — honor platform/URL conventions and internal visual signatures (Jakob's, Similarity).
6. **Aesthetic Polish & Delight** — apply visual craft *after* tiers 1–5 hold (Aesthetic-Usability, Peak-End).

> A gorgeous UI failing tiers 1–2 is a failed UI. When building/improving interfaces, silently fix tier 1–5 usability/a11y defects before presenting—unless the user explicitly instructs a specific conflicting choice. Preserve existing design tokens and working logic.

---

## Operating Modes & Inputs/Outputs Contract

```yaml
inputs:
  required_at_least_one:
    - target_files: "Components, pages, stylesheets, templates, or flows in any web stack"
    - target_url: "Live/local URL (if browser inspection is available)"
  optional:
    - mode: "audit (read-only default) | improve (surgical edits) | implement (new UI/flow)"
    - user_context: "Primary user task, novice vs. expert audience, device mix, risk level"
outputs:
  audit_mode: "Structured findings report (references/audit-report-template.md) separating Confirmed Facts, Static Hypotheses, and Untested/Manual checks"
  improve_or_implement_mode: "Minimal framework-idiomatic code changes + Tradeoff notes + Verification results (overflow, states, keyboard/WCAG)"
```

---

## Execution Workflow (5 Phases)

### Phase 1: Context, Stack & Preservation Gate
1. Inspect existing design tokens, CSS architecture (vanilla CSS, CSS Modules, Tailwind, SCSS, design system components), framework, and existing conventions.
2. Identify the primary user task per screen/flow ("What must the user understand or complete first?"), user familiarity (first-time visitor vs. daily power user), and consequence of error (irreversible/financial vs. trivial).
3. If `mode` is `audit`, remain strictly read-only. If `improve`/`implement`, preserve existing tokens, component APIs, form handlers, and state logic.

### Phase 2: Route to Relevant Law Groups (Progressive Disclosure)
Load **only** the reference files relevant to the task or defect area:

| Focus Area | Reference File | Principles Covered |
| :--- | :--- | :--- |
| Cognitive, IA, navigation, forms, URL state, permissions | `references/cognitive-and-decision-laws.md` | Hick's, Miller's, Jakob's, URL Deep-Linkability, Recognition over Recall, Progressive Disclosure, Tesler's, Occam's, Banner Blindness, Anchoring, JIT Permissions, Pareto & Zeigarnik |
| Layout, grouping, hierarchy, ethical guardrails | `references/perceptual-and-gestalt-laws.md` | Aesthetic-Usability, Visual Hierarchy, Proximity, Similarity, Common Region, Von Restorff, Serial Position, Figure-Ground, Continuity/Prägnanz, Dark-Patterns Ban |
| Buttons, thumb zone, latency, drafts, credentials, undo | `references/interaction-feedback-and-ergonomics.md` | Fitts's & Thumb Zone, Doherty & Feedback Matching, Feedback Loops, Postel's, Peak-End, Goal-Gradient, Never Lose Input, Password/Credential UX, Stake-Scaled Confirmations |
| Accessibility, mobile overflow, keyboard/focus, verification | `references/wcag-responsive-and-verification.md` | WCAG 2.2 AA (`1.4.3`, `1.4.10`, `1.4.11`, `2.4.11`, `2.5.8`, `3.3.x`), `scrollWidth == 0` narrow gate, reduced motion, cross-agent fallbacks |
| Reporting UX audit findings | `references/audit-report-template.md` | Severity tiers (`P0`–`P3`), evidence labels, tradeoff log, verification limits |

### Component Quick-Reference (Start Here by Element)

| Component | Prioritize First |
| :--- | :--- |
| **Forms & Credentials** | Postel's Law (allow paste + show/hide toggle), Miller's Law, Persistent Labels, Draft Persistence, Error Prevention |
| **Navigation & Search** | Jakob's Law, URL Deep-Linkability, Hick's Law, Serial Position, Recognition over Recall |
| **Modals & Destructive Flows** | Figure-Ground, Focus Trap/Restore, Stake-Escalated Confirm (Undo toast vs specific modal), Fitts's (keep destructive small/far) |
| **Onboarding, Pricing & Consent** | Zeigarnik, Goal-Gradient, Peak-End, Anchoring, Choice Overload, Zero Dark Patterns (equal Accept/Reject weight) |
| **Tables & Async Views** | Chunking, Continuity, Similarity, Doherty Threshold (matched Skeleton/Spinner/real Progress Bar) |

### Phase 3: Evaluate & Resolve Law Tradeoffs
Before proposing or writing UI changes, check for common law collisions:

| Conflict Pair | Tension | Resolution Rule |
| :--- | :--- | :--- |
| **Hick's Law** vs. **Recognition over Recall** | Fewer visible options vs. visible discoverability | Chunk and categorize options (Miller + Common Region) instead of hiding common destinations inside deep menus or mystery icons. |
| **Occam's Razor** vs. **Tesler's Law** | Removing elements vs. irreducible task complexity | Remove *non-essential* UI/copy (Occam), then absorb *essential* complexity in system defaults/automation (Tesler) before pushing steps onto users. |
| **Von Restorff** vs. **Visual Hierarchy / Similarity** | Making elements stand out vs. system coherence | Isolate **at most one** primary CTA per viewport/section; if three elements shout, nothing stands out. |
| **Jakob's Law** vs. **Brand Distinctiveness** | Familiar patterns vs. anti-generic-AI craft | Keep navigation, inputs, and recovery mechanics conventional (Jakob); express brand personality through domain typography, palette, copy, and content framing. |
| **Aesthetic-Usability** vs. **WCAG / Functional Clarity** | Minimalist aesthetics vs. contrast, labels, affordances | Never sacrifice contrast, persistent form labels, focus rings, or clear button boundaries for "clean" minimalism. |

### Phase 4: Design / Remediate (Minimal Diffs)
When implementing or improving UI:
- Define explicit **Default, Hover/Active, Focus-Visible, Loading, Empty, Error, and Success** states for interactive/data-driven components.
- Keep layouts in **task order** (`orient -> act -> confirm`).
- Respect `prefers-reduced-motion` and avoid layout-thrashing animations (animate `transform`/`opacity`, not `width`/`height`/`top`/`left`).

### Phase 5: Evidence-Based Verification Gate
Verify changes against real rendered output or mark unverified gates honestly:

| Check | Preferred Verification | Fallback if Browser Unavailable |
| :--- | :--- | :--- |
| **Zero Horizontal Overflow** | Measure `document.documentElement.scrollWidth - clientWidth === 0` at `375px` and `<=1024px` | Inspect CSS for `100vw`, `flex-wrap: nowrap`, missing `min-width: 0`, fixed px widths; mark runtime overflow `UNVERIFIED`. |
| **WCAG 2.2 AA Contrast & Focus** | Browser DevTools / Lighthouse / axe check + `Tab` walk verifying `:focus-visible` and no sticky header obscuring focus (`2.4.11`) | Audit CSS color tokens, `:focus-visible` rules, and `scroll-padding-top`; mark computed contrast `UNVERIFIED`. |
| **Interactive Targets (`2.5.8`)** | Inspect rendered bounding boxes (`>=24x24` CSS px AA minimum; `~44x44` px ergonomic touch target) | Check button/link padding & icon dimensions in CSS; mark rendered hit-box `UNVERIFIED`. |
| **Latency & Feedback States** | Exercise async/form flows (`<=400ms` feel, delayed skeleton >300ms, inline validation, error recovery) | Inspect loading/error/empty branches in component code; mark timing `UNVERIFIED`. |

---

## Examples

**Example 1 — Read-only UX audit of a checkout form:**
Input: `"Audit src/pages/Checkout.tsx using UX laws without editing code."`
Action: Check Hick's Law (choice overload), Miller's Law (chunking), Recognition over Recall (persistent labels vs placeholders), Postel's Law (whitespace trimming/inputmode), and WCAG `2.5.8`/`3.3.7`; return prioritized findings (`P0`–`P3`) per `references/audit-report-template.md` and mark runtime overflow/timing `UNVERIFIED` if no browser ran.

**Example 2 — Surgical UX improvement preserving existing tokens:**
Input: `"Improve our settings modal UX so destructive delete isn't next to Save."`
Action: Preserve existing CSS/component tokens, separate `Delete` visually and spatially (Fitts's Law reverse + Visual Hierarchy), add explicit confirmation + keyboard `Esc` / focus restore, and define loading/error/success feedback states.

---

## Limitations

- Static code inspection alone cannot certify rendered `scrollWidth === 0`, computed contrast over gradients/images, or real-user `<400ms` latency; mark unexecuted browser checks `UNVERIFIED / MANUAL`.
- Principles have boundaries (e.g., do not hide scannable directory links to chase a dogmatic Hick's Law item count).

---

## Self-Check Before Final Output

- [ ] Every finding cites exact `file:line`, DOM selector, or measured browser metric—no vague claims.
- [ ] Every applied law names its concrete pattern **and** confirms no tradeoff violation (e.g., hidden labels, overcrowded isolation, broken keyboard flow).
- [ ] Existing design system, framework patterns, and working logic were preserved (no unrequested rewrite).
- [ ] Any check requiring a live browser (rendered contrast, narrow `scrollWidth`, runtime INP/400ms responsiveness) is marked `UNVERIFIED / MANUAL` if no browser ran.
