# Focus Lifecycle, Native Semantics, Dialogs & Live Regions

## 1. Focus Order & Suppression Laws

1. **First Rule of ARIA:** Native `<button>`, `<a href>`, `<input>`, `<select>`, `<details>`, and `<dialog>` carry built-in keyboard handling, role semantics, and form submission behavior that custom `<div>`s lack.
2. **Never Use `tabIndex > 0`:** Positive values (`tabIndex={1}`, `tabIndex={5}`) override natural reading/DOM order and confuse keyboard users. Only `0` (include in tab sequence) and `-1` (programmatically focusable only, e.g. roving tabindex targets or initial heading focus) belong in application code.
3. **Never Hide Focusable Elements With `aria-hidden="true"`:** Screen readers skip reading the element while `Tab` still lands invisibly inside it! Use native `disabled`, `hidden`, or HTML `inert` attribute to remove subtrees from both focus and accessibility tree cleanly.
4. **Pair `outline: none` With `:focus-visible`:** Never drop browser focus rings globally (`*:focus { outline: none }`); style clear `2px` `:focus-visible` rings instead.

---

## 2. Modal Dialog & Drawer Contract

Use native `<dialog>` with `.showModal()` whenever browser targets allow (it gives top-layer rendering, `Escape`, backdrop, and background `inert` automatically). When implementing custom ARIA dialogs:
- Set `role="dialog"`, `aria-modal="true"`, and `aria-labelledby="modal-title-id"` (or `aria-label`).
- Save `document.activeElement` right before opening; move focus inside the dialog (`autofocus` close button or heading with `tabIndex={-1}` for long reading).
- Trap `Tab` and `Shift+Tab` inside focusable dialog children (`inert` on app root outside portal!).
- Close on `Escape` and restore focus back to the saved trigger element (`triggerRef.current?.focus()`)—Wait: skip restoring if the trigger was deleted (e.g., `"Delete item"` modal), and instead move focus to the next logical sibling or list heading!

---

## 3. Live Region (`aria-live`) Rules

- **Pre-Mount Empty Container:** Assistive technologies track changes *inside* an existing live region—mounting `<div aria-live="polite">Saved</div>` all at once often fails silently. Mount the container on load and update its text content.
- **Politeness Tiers:** Use `aria-live="polite"` / `role="status"` for saves, filter counts, and loading updates; reserve `aria-live="assertive"` / `role="alert"` exclusively for urgent errors or session expiry warnings.
