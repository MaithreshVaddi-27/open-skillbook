# Apple HIG Platform Ergonomics & Web Anti-Slop Checklist

## Platform Navigation & Target Norms

| Platform | Primary Navigation | Minimum Tap / Target | Typography & Dynamic Scaling | Material / Chrome Guidance |
| :--- | :--- | :--- | :--- | :--- |
| **iOS / iPadOS** | Bottom `TabView` / floating tab bar (iOS) or split sidebar (iPadOS) | `44 x 44 pt` minimum interactive region | `.body` (`17pt` base), semantic styles scaling cleanly with Dynamic Type | Content-first; reserve `.glassEffect` / translucent chrome for floating controls, never cluttered cards |
| **macOS** | Navigation split view + toolbar + native menu bar shortcuts | `24 x 24 pt` pointer / ergonomic toolbar spacing | Native text styles + crisp `tabular-nums` in tables/inspectors | Support keyboard shortcuts, context menus, and double-click/inspector conventions |
| **Web (Mobile & Desktop)** | Top nav / responsive drawer / sidebar preserving URL state | `>= 24x24px` WCAG `2.5.8` AA floor; `~44x44px` ergonomic touch target | Semantic clamp scales, `max-width: 65ch` prose, `tabular-nums` on KPIs | Use `100svh` / `min-h-[100svh]` to avoid Safari URL-bar cutoff (`100vh` / `h-screen`) |

## Anti-Slop Discipline Across All Stacks

1. **Banned Visual Crutches:**
   - Default AI purple/indigo-to-cyan gradients and glowing neon borders.
   - Boxing every 2-line metric inside nested borders + drop shadows inside high-density Operate screens (use whitespace and hairline dividers instead).
   - Emojis (`🚀`, `✨`, `🔥`) in product headings, navigation items, or icon buttons—use consistent SVG primitives or SF Symbols.
2. **Required Interactive Completeness:**
   - Every async view or actionable flow defines Loading (delayed skeleton `> 250ms`), Empty (clear prompt + next action), Error (What -> Why -> How recovery), and Disabled/Success states.
   - Modality minimization: reserve modal dialogs for irreversible/high-stake boundaries (`Delete Account`); prefer undo toasts (`5s` undo window) and inline confirmation elsewhere.
3. **Typography Pairings by Surface:**
   - Reserve `Inter`/system UI strictly when matching native OS integration (`-apple-system`, `SF Pro`); pick purposeful grotesque/mono pairings for editorial Persuade/Read surfaces and keep `tabular-nums` enabled on numeric columns.
