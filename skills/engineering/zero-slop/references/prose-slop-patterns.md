# Prose, README & Documentation Slop Patterns

Fix **structural tells** first—swapping individual words while keeping synthetic sentence architecture still reads like AI output.

---

## 1. Structural Tells (High Priority)

| Pattern | How It Manifests | Practical Fix |
| :--- | :--- | :--- |
| **Staged Opener** | `"In today's rapidly evolving landscape..."`, `"Let's dive into..."` | Delete the throat-clearing sentence; start directly with the point or decision. |
| **Not-X-But-Y Contrast** | `"It's not just a tool—it's a paradigm shift."` | State what it actually does in one plain clause. |
| **Forced Tricolon / Rule of 3** | `"fast, reliable, and scalable"`, `"clarity, speed, and confidence"` | Keep only the 1–2 properties backed by real specifics. |
| **Performative Closer** | `"Ultimately, this serves as a testament to..."` | End on the last real fact, command, or next step. |
| **Em-Dash Sprawl** | Two or more `—` interruptions in nearly every paragraph | Replace parenthetical dashes with periods or commas; keep at most rare intentional pauses. |
| **Bold Lead-In Lists** | `- **Speed:** Fast execution.` on every single bullet | Use plain bullets or tables when labels are redundant. |
| **Hype & Hedge Padding** | *leverage, utilize, robust, seamless, delve, foster, holistic, pivotal, embark, game-changer* | Use plain verbs (*use, solid, smooth, explore, build*)—**except** when exact technical meaning requires the term (e.g., `"robust regression"`). |

---

## 2. Voice Calibration (Top-1% Craft, Not Robotic Minimalism)

- **Match the User's Sample First:** If a `README`, post, or existing doc already has a distinct cadence (short punchy sentences, occasional dry humor, conversational contractions), preserve that rhythm.
- **Vary Sentence Length Naturally:** Mix crisp 6-word statements with concrete 18-word explanations instead of uniform 15-word symmetrical sentences.
- **Replace Adjectives with Evidence:** Swap `"blazing-fast performance"` for `"runs in 120ms on a 10k-row fixture"` (only if observed; otherwise omit the boast).
- **Technical Invariants (Never Touch):** Preserve fenced code blocks, inline `` `identifiers` ``, CLI flags, URLs, file paths, YAML frontmatter, numbers, and direct quotes verbatim.

---

## 3. Domain Voice Calibration (Generic AI vs. Top-1% Human)

| Artifact | Generic AI Output | Top-1% Human-Engineered Output |
| :--- | :--- | :--- |
| **README Lead** | `"A robust, next-gen CLI built to seamlessly empower developers."` | `"Parses OpenAPI 3.1 specs in 40ms and exits non-zero on breaking schema diffs."` |
| **PR Summary** | `"Refactored the auth module to enhance security and reliability."` | `"Reject expired refresh tokens before rotation; adds replay regression test."` |
| **Failure Note** | `"Oops! Something went wrong while processing your request."` | `"Invoice #409 wasn't sent: SMTP timed out after 5s. Retry from Billing -> Queue."` |
