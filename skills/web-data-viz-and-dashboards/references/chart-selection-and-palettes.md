# Chart Selection, KPI Hierarchy & Colorblind-Safe Palettes

## 1. Visual Question -> Chart Selection Matrix

| User Question | Best Choice | Avoid | Notes |
| :--- | :--- | :--- | :--- |
| **Exact value lookup / multi-metric compare** | Semantic HTML `<table>` (sortable/filterable) | Pie/radar charts | Right-align numeric columns with `tabular-nums`. |
| **Single headline metric + delta** | KPI card (Value + Period + Delta + Context) | Standalone gauge/speedometer | Show comparison baseline (`+12% vs prior 30d`). |
| **Trend over time** | Line chart (multi-line `<= 4–5` series) | Clustered 3D bars | Direct-label lines at the right end when possible instead of distant legends. |
| **Category comparison / Ranking** | Horizontal bar chart (sorted descending) | Pie / donut with `> 4` slices | Horizontal bars give long category labels room without angled text. |
| **Part-to-whole** | Stacked bar (few categories) or horizontal bar of `%` | Pie charts with `> 5` slices or tiny `< 3%` slivers | Humans judge bar length far more accurately than angles/areas. |
| **Distribution** | Histogram / Box or Strip plot | Averaged single bar | Averages hide bimodal or skewed distributions. |
| **Correlation (2 variables)** | Scatter plot | Connected line chart over unordered categories | Add trendline only when statistically justified. |

---

## 2. Colorblind-Safe Categorical Palette (Okabe-Ito)

Verified across protanopia, deuteranopia, and tritanopia. Limit categorical series to `<= 6–8` distinct hues; group remaining tail values into `"Other"`.

| Series | Name | Hex | Accessibility Note |
| :---: | :--- | :--- | :--- |
| 1 | Orange | `#E69F00` | High visibility; pair with `#000000` text if used as fill |
| 2 | Sky Blue | `#56B4E9` | Light luminance—use dark `#000000` label text, not white |
| 3 | Bluish Green | `#009E73` | Strong categorical contrast |
| 4 | Yellow | `#F0E442` | Low contrast on white backgrounds—outline or use dark borders/text |
| 5 | Blue | `#0072B2` | Passes strong contrast on light surfaces for text/lines |
| 6 | Vermillion | `#D55E00` | Distinct warm red-orange |
| 7 | Reddish Purple | `#CC79A7` | Distinct cool magenta |
| 8 | Black | `#000000` | Structural / reference baseline |

- **Sequential Data (Low -> High):** Single-hue lightness ramp (light -> dark) so grayscale printing still reads accurately.
- **Diverging Data (Negative <-> Neutral <-> Positive):** Two contrasting hues meeting at a neutral midpoint (e.g., Blue `#0072B2` <-> Neutral `#F4F4F5` <-> Vermillion `#D55E00`—avoid pure red/green pairs without icon/pattern differentiation).

---

## 3. Dishonest & Cluttered Chart Anti-Patterns
- Truncating bar chart Y-axis away from `0` (distorts relative magnitude).
- Missing units (`ms`, `$`, `%`), unclear timezones, or hidden sample size (`n`).
- Putting `> 5` overlapping lines ("spaghetti chart") without small multiples or focus filtering.
- Using decorative gradients/glows behind data lines that reduce contrast.
