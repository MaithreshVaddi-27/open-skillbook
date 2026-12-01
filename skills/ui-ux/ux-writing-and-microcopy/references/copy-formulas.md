# Interface Microcopy Formulas & Patterns

## 1. Action Buttons & Links
- **Formula:** `[Specific Verb] + [Object]` (frontload the verb so scannable users see the action first).
- **Avoid:** `"Submit"`, `"OK"`, `"Yes"`, `"Confirm"`, `"Click here"`, `"Learn more"` (out of context).
- **Use:** `"Save changes"`, `"Create project"`, `"Send reset link"`, `"Pay $29"`, `"View invoice details"`.
- **Label in Name (`WCAG 2.5.3`):** If a button has both visible text and an `aria-label`, the `aria-label` must start with or contain the exact visible text.

---

## 2. Error Messages: `What -> Why -> How`
Every error must answer up to three questions in 1–2 short sentences without jargon or blame:
1. **What happened** (plain terms matching the field label)
2. **Why** (only if non-obvious)
3. **How to fix it** (concrete next step)

| Bad (Vague / Blaming / Jargon) | Good (`What -> Why -> How`) |
| :--- | :--- |
| `"Invalid input"` | `"Enter an email address in the format name@company.com."` |
| `"Error 500: Request failed"` | `"We couldn't save your changes right now. Wait a moment and try again, or copy your draft before refreshing."` |
| `"You forgot to add a password"` | `"Enter a password with at least 12 characters."` |
| `"File upload error"` | `"receipt.pdf is 18 MB, which exceeds the 10 MB limit. Compress the file or upload a smaller PDF."` |

- **Field Matching:** If the field label is `"Billing postal code"`, the error says `"Enter a valid billing postal code"`, not `"Zip invalid"`.
- **Network / Partial Failure:** Tell users whether their work is still preserved (`"Your draft is still here—try saving again."`).

---

## 3. Destructive & High-Stakes Confirmations (`WCAG 3.3.4`) & Anti-Dark-Pattern Copy
Never ask `"Are you sure?"` with `"Yes"` / `"Cancel"` buttons, and match friction to stakes:
- **Reversible Actions:** Use an inline status/toast with immediate `"Undo"` instead of blocking modals (`"Archived thread [Undo]"`).
- **Irreversible Confirmations:**
  - **Title:** Ask the exact consequence: `"Delete 'Marketing Site'?"`
  - **Body:** State what happens, whether it is reversible, and what data disappears (`"This permanently deletes 14 pages and 3 API keys. Team members will lose access immediately."`).
  - **Buttons:** Primary destructive button restates `[Verb] + [Object]` (`"Delete project"`); safe escape stays `"Cancel"`.
  - **High-Blast-Radius:** Add an explicit type-to-confirm gate (e.g., `"Type DELETE or the project name to confirm"`).
- **Zero Confirmshaming / Manipulative Consent:** Keep opt-out and decline options neutral (`"Reject non-essential"`, `"No thanks"`, never `"No, I prefer paying full price"`), giving `Accept` and `Reject` equal clarity and weight.

---

## 4. Form Labels, Helper Text & Placeholders
- **Labels:** Always visible outside the input; concise noun phrases (`"Full name"`, `"Work email"`). Never rely on placeholder text as the sole label.
- **Helper Text:** Place persistent formatting/privacy hints *above or below* the field (`"We'll only use this for order receipts."`), never inside the placeholder where typing erases it.
- **Placeholders:** Use optional examples (`"e.g., alex@company.com"`) only when helpful—never repeat the label (`"Enter email"`).
- **Optional vs. Required:** Mark whichever is the minority (e.g., label optional fields `"(optional)"` when most fields are required).

---

## 5. Empty States & Toasts
- **Empty State Formula:** `[Clear State Title] + [1-line value/reason] + [Single Primary CTA]`.
  - First use: `"No invoices yet. Create your first invoice to track payments."` + `[Create invoice]`.
  - Filtered zero results: `"No orders match 'paid' in the last 7 days."` + `[Clear filters]`.
  - Zero as real data: Display `"0"`, never `"-"` or blank space that looks broken.
- **Toasts:** Confirm completed low-risk actions in <= 6 words (`"Project settings saved"`). Never put multi-sentence instructions or sole irreversible-action undo inside a 3-second disappearing toast.
