# INP, Bundle Splitting & Third-Party Script Governance

## 1. Interaction to Next Paint (INP <= 200ms)

INP tracks the **worst** interaction latency (input delay + main-thread processing + next frame presentation) across a session—not just page load!
- **Keep Event Handlers Short (`< 50ms`):** When a click triggers expensive parsing, markdown formatting, or chart filtering, show immediate visual acknowledgement (`aria-busy` / button press state) and yield heavy computation or run in a Web Worker.
- **Virtualize Long Lists:** Never mount `1,000+` complex DOM rows simultaneously (`DOM bloat > 1,500 nodes` slows every layout recalculation on click/type); paginate or window-virtualize long lists.
- **Prefer CSS Transitions (`transform`/`opacity`) Over JS Frame Loops:** (`interface-craft-and-hig` motion rules).

---

## 2. Third-Party Scripts & Bundle Discipline

| Anti-Pattern | Cost | Fix |
| :--- | :--- | :--- |
| Synchronous `<script src="https://...">` in `<head>` | Freezes HTML parser before first paint | Add `defer`/`async`, or load chat/analytics widgets after hydration / user interaction. |
| Root imports (`import _ from 'lodash'`, `moment`) | Pulls `60KB–300KB+` of unused locales/helpers into critical JS | Replace `moment` with native `Intl` or subpath ESM helpers (`lodash-es/debounce`). |
| Bundling Admin/Editor/PDF chunks on Marketing Routes | Forces landing visitors to parse megabytes of unused code | Route-level & component-level dynamic `import()` (`React.lazy` / dynamic imports). |
