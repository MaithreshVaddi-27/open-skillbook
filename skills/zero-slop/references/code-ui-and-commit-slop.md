# Code, UI Tropes & Commit Slop Patterns

## 1. Code & Comment Slop

| Smell | Example | Action |
| :--- | :--- | :--- |
| **Narrator Comments** | `# Loop through items` / `// Set loading to true` | Delete. Keep comments only for non-obvious *why* (invariants, workarounds, ordering constraints). |
| **Swallowed Errors** | `except Exception: pass` or `catch (e) {}` | **P0/P1 Flag.** Surface, log with context, or return an explicit error state; never fail silently. |
| **Stubs Left Behind** | `TODO: implement`, `pass # placeholder`, `throw new Error("Not implemented")` | Flag as unfinished blocker; never treat stubbed paths as complete. |
| **Single-Use Boilerplate** | 3-layer factory/wrapper around one 4-line function | Inline into a clean, readable helper unless a second caller or boundary requires it. |
| **Orphaned & Debug Artifacts** | Unused imports after edits, `console.log("here")`, `print("DEBUG")` | Remove unused artifacts introduced by current edits; report pre-existing dead code separately. |

---

## 2. Generic AI UI Tropes (Frontend Restraint)
Avoid replacing broken/bland UI with cliché "AI template" tropes:
- Blurred purple/indigo corner radial blobs (`bg-indigo-600/20 blur-3xl`) used on unrelated products.
- Decorative `"✨ AI-Powered"` / `"99.9% Satisfaction"` fake metric cards or emoji-as-UI-icons (`🚀`, `🔥`, `⚡` as navigation/feature markers).
- Uniform 3-column centered card grids where every card has an identical icon circle + 2-line AI-padded paragraph.
- **Top-1% Alternative:** Lead with real product structure, concrete task controls, restrained 1-accent hierarchy, and domain-accurate copy.

---

## 3. Human-Grade Commits & PR Descriptions
- **Format:** `<type>(<scope>): <imperative summary>` (`<= 50–72` chars, no trailing period).
- **Strip:** `"This commit..."`, `"comprehensive solution"`, `"seamlessly"`, `"robust"`, `"leverage"`, `"enhance"`.
- **Write:** `fix(auth): reject expired refresh tokens before session rotation` + concise body *only* for non-obvious *why*, migrations, or breaking changes.
