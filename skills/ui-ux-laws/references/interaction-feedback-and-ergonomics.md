# Interaction, Feedback, Ergonomics & Micro-Interactions

Each principle below governs how interfaces respond to pointer, touch, keyboard, and real-world user input.

---

## 1. Fitts's Law
- **Mechanism:** Time to acquire a target depends on distance to the target and its size (`MT = a + b * log2(2D / W)`). Larger, closer targets are faster and less error-prone.
- **Design Patterns:** Make primary CTAs generously sized with full-button clickable padding (not just the text span inside); place primary actions near the user's current focal point (e.g., submit button directly below form fields, row actions aligned with the row, and **mobile Thumb Zone** actions in the lower two-thirds of the viewport reachable one-handed rather than tucked in top corners); enlarge hitboxes via padding even on compact icon buttons.
- **Anti-Patterns:** Tiny `16×16px` close/delete icons packed `2px` apart; placing destructive `"Delete"` right next to `"Save"` with equal size and zero gap; splitting clickable card title from dead whitespace when the whole card is meant to navigate.
- **Applicability & Limitations:** Do **not** make destructive actions huge or effortless—Fitts's Law also works in reverse (keep irreversible actions smaller, visually secondary, or spatially separated from frequent confirm buttons). Also distinguish **WCAG 2.2 AA `2.5.8` minimum (`24×24` CSS px or spacing)** from ergonomic mobile touch goals (`44×44` CSS px).
- **Measurable Criteria:** Interactive controls >= `24×24` CSS px minimum (`>=44×44` px preferred on mobile touch); adequate gap (`>=8px`) between adjacent destructive and primary controls; full target area clickable.

## 2. Doherty Threshold
- **Mechanism:** Productivity and engagement stay seamless when system-user interaction pace stays at **≤ 400 ms** so neither party waits on the other.
- **Design Patterns:** Instant client feedback (`<100ms` active/hover/pressed state, immediate input echo); optimistic UI **only for safe, easily reversible actions** (likes, bookmarks, local toggles) with rollback on failure; for >400ms network/compute tasks, delay skeletons ~250–300ms to prevent flicker, and match feedback to what is known: **Skeleton screens** when incoming layout is predictable, **Spinners** for short unpreviewable waits, and **Progress bars** *only* when completion is genuinely measurable (uploads/jobs—never fake animated progress bars).
- **Anti-Patterns:** Unresponsive submit buttons with zero pending state (causing rage-clicks and duplicate submissions); instant skeleton flash on 50ms cached loads; faking success via optimistic UI on irreversible payments, auth, or deletions.
- **Applicability & Limitations:** Real backend latency cannot always fit in 400ms; perceived responsiveness (immediate acknowledgment + progress + streaming) bridges the gap honestly without lying about completion.
- **Measurable Criteria:** Interactive feedback `<100ms`; pending async actions disable duplicate submits and show status within `400ms`; optimistic updates restricted to reversible actions with explicit error rollback.

## 3. Feedback Loops (Visibility of System Status — Nielsen #1)
- **Mechanism:** Every user action needs an immediate, unambiguous signal confirming receipt, current state, and outcome—for both visual and assistive-technology users.
- **Design Patterns:** Implement the **4-State UI Contract** on every data-dependent or async component:
  1. **Loading:** Layout-matched skeleton or `aria-busy="true"` indicator with stable dimensions (no CLS jump).
  2. **Empty:** Explanatory message + clear primary next action (never a blank void).
  3. **Error:** Plain-language explanation blaming the system/condition (not the user), preserving user input, with safe retry or recovery path.
  4. **Success:** Clear confirmation (`toast`, inline banner, or state change) announced via `role="status"` / `aria-live="polite"` where dynamic.
- **Anti-Patterns:** Silent failures; generic `"Something went wrong"` dead ends; toasts that vanish in 2 seconds as the *only* undo mechanism for permanent deletions; wiping a 10-field form after one server validation error.
- **Applicability & Limitations:** Avoid noisy toast spam for routine typing or auto-saves—use subtle inline status (`"Saved"`) instead of modal/toast interruptions.
- **Measurable Criteria:** All 4 states defined for async views/forms; dynamic status updates exposed via ARIA live regions (`4.1.3`); user input preserved on error.

## 4. Postel's Law (Robustness Principle)
- **Mechanism:** *"Be conservative in what you send; be liberal in what you accept."* Tolerate natural human input variation while normalizing cleanly on the backend.
- **Design Patterns:** Accept spaces, dashes, or parentheses in phone numbers and credit cards; trim accidental leading/trailing whitespace in emails/usernames; accept case-insensitive lookups; support `Enter` or button click; provide flexible date entry alongside pickers; auto-match appropriate mobile keyboards (`type="email"`, `inputmode="numeric"`, `autocomplete="..."`).
- **Anti-Patterns:** Rejecting `" (555) 123-4567 "` because a regex demanded digits-only; failing on trailing space after pasted email; blocking password paste (`onPaste` preventDefault); cryptic regex error messages (`"Invalid format"`).
- **Applicability & Limitations:** **Never** confuse UX input tolerance with weak security validation—sanitize, type-check, and enforce strict server-side allowlists/escaping after normalizing safe formatting variations.
- **Measurable Criteria:** Forms trim whitespace, permit paste, set semantic `inputmode`/`autocomplete`, and normalize harmless punctuation before strict server validation.

## 5. Peak-End Rule
- **Mechanism:** Users judge an entire flow primarily by its **emotional peak** (most intense/memorable moment—positive or frustrating) and its **ending**, rather than the mathematical average of every step.
- **Design Patterns:** Eliminate sharp pain peaks (surprise fees at checkout step 4, lost form data, opaque error walls); craft crisp, reassuring completion screens (clear confirmation number, next steps, summary, receipt/export option); provide gracious 404/empty/cancellation recovery.
- **Anti-Patterns:** Smooth onboarding ending in a dead-end `"Thank you"` page with no next step; surprise shipping charges or forced account creation right before payment; harsh error modals at the final step.
- **Applicability & Limitations:** Smooth endings do not excuse broken middle steps—fix P0 friction peaks first, then polish completion moments.
- **Measurable Criteria:** Pricing/requirements disclosed upfront (zero late-stage fee shocks); completion states confirm outcome + next action; error/404 states offer immediate recovery.

## 6. Goal-Gradient Effect
- **Mechanism:** Motivation and completion rate rise as users perceive themselves getting closer to completing a goal.
- **Design Patterns:** Show clear step indicators (`"Step 2 of 3"`) or completion bars on multi-step onboarding/checkout; pre-populate or start at visible progress where justified (e.g., account already created -> Step 1 complete); surface remaining items clearly (`"1 field left"`).
- **Anti-Patterns:** Endless multi-step forms with hidden total step counts; fake progress bars that jump backward or stall at 99%; overwhelming progress bars with 12 micro-steps.
- **Applicability & Limitations:** Best for finite, linear tasks (checkout, onboarding, profile setup). Do not manufacture artificial steps just to draw a progress bar.
- **Measurable Criteria:** Multi-step flows (>1 screen) display accurate total steps, current position, and real completion state.

## 7. Complementary Principles: Error Prevention, Input Safety & Stake-Scaled Confirmations
- **Constraints, Drafts & Never Lose User Input:** Disable invalid date ranges upfront; display input constraints before typing fails; persist draft state (autosave/`localStorage`) on multi-field forms and warn before navigating away from unsaved edits.
- **Security & Credential Fields Ergonomics:** Always allow paste into password/OTP fields (blocking paste breaks password managers), offer a visible show/hide toggle, set semantic `autocomplete`/`inputmode`, and give clear real-time strength/rule feedback.
- **Escalate Confirmation to the Stakes (`WCAG 3.3.4`):** Match friction to reversibility—give cheap, reversible actions (archive, remove list item) an inline toast with `"Undo"` rather than modal fatigue; require explicit blocking confirmation with named consequence (`"Delete 12 photos? This can't be undone"`) for irreversible, financial, or destructive actions.
- **Zero Redundant Entry (`WCAG 3.3.7`):** Auto-populate or offer one-click selection for data already entered in the same flow.
