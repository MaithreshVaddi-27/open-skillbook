# Token Architecture, W3C DTCG 2025.10 & Color Ramps

## 1. Three-Tier Token Architecture

| Tier | Purpose | Naming Rule | Example | Who Uses It |
| :--- | :--- | :--- | :--- | :--- |
| **1. Primitive** | Raw palette & scale values | Hue + step (`neutral-50..950`) | `--neutral-900`, `--blue-600` | Semantic tokens only |
| **2. Semantic** | UI role & intent | Role + state (`text-primary`, `surface-raised`) | `--color-text-primary: var(--neutral-900)` | All components & themes |
| **3. Component** *(Optional)* | Scoped overrides for complex widgets | Component + part + state | `--button-primary-bg: var(--color-accent-solid)` | Only when global semantic tokens are insufficient |

**Rule:** Theme switching (light -> dark -> high-contrast) happens **only** at the Semantic tier. Components never carry `dark:` color overrides if semantic variables swap cleanly under `[data-theme="dark"]` or `@media (prefers-color-scheme: dark)`.

---

## 2. W3C DTCG (2025.10) Format Standard

Use `$type`, `$value`, and optional `$description` with `{group.token}` alias references:

```json
{
  "color": {
    "primitive": {
      "$type": "color",
      "brand-500": {
        "$description": "Primary perceptual brand step",
        "$value": { "colorSpace": "oklch", "components": [0.58, 0.19, 255], "alpha": 1.0 }
      },
      "neutral-50": { "$value": { "colorSpace": "srgb", "components": [0.98, 0.98, 0.99] } },
      "neutral-950": { "$value": { "colorSpace": "srgb", "components": [0.06, 0.07, 0.09] } }
    },
    "semantic": {
      "$type": "color",
      "bg-canvas": { "$value": "{color.primitive.neutral-50}" },
      "text-primary": { "$value": "{color.primitive.neutral-950}" },
      "accent-solid": { "$value": "{color.primitive.brand-500}" }
    }
  }
}
```

---

## 3. Portable CSS & Tailwind v4 `@theme` Mapping

```css
:root {
  --neutral-50: oklch(0.985 0.004 250);
  --neutral-950: oklch(0.145 0.012 250);
  --brand-600: oklch(0.52 0.19 255);

  --color-bg-canvas: var(--neutral-50);
  --color-text-primary: var(--neutral-950);
  --color-accent-solid: var(--brand-600);
  --color-accent-text: oklch(0.99 0 0);
}

[data-theme="dark"] {
  --color-bg-canvas: var(--neutral-950);
  --color-text-primary: var(--neutral-50);
}
```
For Tailwind v4, expose semantic tokens inside `@theme inline { --color-canvas: var(--color-bg-canvas); }` so utilities stay tied to semantic roles.

---

## 4. OKLCH Ramp & Contrast Targets

- **Why OKLCH:** Equal numeric lightness (`L` from `0` to `1`) maps consistently to human perceived brightness across hues, unlike HSL where yellow at `50%` lightness looks far brighter than blue at `50%`.
- **Gamut Safety:** High-chroma OKLCH values can exceed sRGB on standard displays; keep UI surface/text chromas moderate and verify sRGB fallback rendering.
- **Normative WCAG 2.2 AA Contrast Floors:**
  - Normal text (`< 24px` regular / `< 18.67px` bold): **`>= 4.5:1`**
  - Large text (`>= 24px` regular / `>= 18.67px` bold): **`>= 3.0:1`**
  - Interactive borders, icons, focus indicators (`1.4.11`): **`>= 3.0:1`**
  - *(Note: APCA Lc values are helpful perceptual heuristics during palette design, but WCAG 2.2 AA luminance ratio remains the normative standard.)*
- **Role-Based Minimums:** Never invent a second accent hue unless two distinct data/action classes must be separated at a glance. Keep semantic status colors (`success`, `warning`, `danger`, `info`) strictly tied to state—never decorative badges.
