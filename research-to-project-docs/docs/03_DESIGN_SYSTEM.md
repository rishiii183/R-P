# 03 — Neo-Brutalist Design System

## 1. Design direction

The interface should feel like a contemporary research workshop or technical editorial publication: direct, tactile, structured and confident. It should not look like a generic AI dashboard with a brutalist color palette pasted on top.

**Style:** Neo-Brutalism / editorial technical utility  
**Core qualities:** high contrast, hard edges, clear typography, visible borders, strong grid, deliberate asymmetry and functional labels.

## 2. Visual principles

1. **Content before decoration.** The research title, date, fit and evidence must be more prominent than ornament.
2. **Hard geometry.** Use square or minimally rounded surfaces, visible borders and offset shadows.
3. **Controlled color.** A mostly neutral canvas with one primary accent and one secondary warning/action accent.
4. **Editorial typography.** Oversized headlines for entry points; highly readable body typography for abstracts and methodology.
5. **Structured density.** Metadata can be compact and monospace; explanatory prose needs comfortable line length and line height.
6. **Consistent interactions.** Buttons, chips, tabs and cards should share a small set of repeatable rules.

## 3. Suggested color tokens

These are initial design tokens, not mandatory final brand colors.

| Token | Hex | Use |
|---|---|---|
| `--paper` | `#F5F0E6` | Main warm background |
| `--surface` | `#FFFDF7` | Cards and reading surfaces |
| `--ink` | `#171717` | Main text and borders |
| `--muted-ink` | `#62615B` | Secondary text |
| `--acid` | `#D9FF3F` | Primary highlight / main CTA |
| `--coral` | `#FF7058` | Secondary highlight / caution |
| `--line` | `#171717` | Strong border |
| `--success` | `#2B7657` | Success / verified state |
| `--warning` | `#9B5A13` | Caution / partial evidence |

Use `--paper` and `--ink` as the foundation. Do not use all colors at equal intensity on one screen.

## 4. Typography

Suggested type pairing:

- Display: `Space Grotesk`, `Archivo` or another heavy grotesk.
- Body: `Inter`, `Geist Sans` or system sans.
- Metadata / technical labels: `IBM Plex Mono` or system monospace.

Guidelines:

- Use bold display type for short headings, not long paragraphs.
- Use sentence case for explanatory copy.
- Reserve uppercase for short section identifiers, status labels and buttons.
- Keep body text 15–18px on desktop where possible; never use tiny type for abstracts.
- Use a 60–75 character target line length for long explanatory content.

## 5. Shape, border and shadow tokens

```css
:root {
  --border-width: 2px;
  --border-color: #171717;
  --radius-card: 2px;
  --radius-control: 2px;
  --shadow-hard: 4px 4px 0 #171717;
  --shadow-hard-sm: 2px 2px 0 #171717;
  --space-1: 4px;
  --space-2: 8px;
  --space-3: 12px;
  --space-4: 16px;
  --space-6: 24px;
  --space-8: 32px;
  --space-12: 48px;
  --space-16: 64px;
}
```

Use hard shadows sparingly for interactive surfaces, not on every nested panel. A border is often enough.

## 6. Components

### Navigation

- Dark ink sidebar or top rail.
- Numbered navigation labels (01 Discover, 02 Saved, 03 Projects).
- Active item uses acid highlight and clear contrast.
- Compact mobile navigation should retain the same hierarchy.

### Buttons

- Primary: ink background with white text or acid background with ink text.
- Secondary: paper/surface background, ink border.
- Destructive: coral background with ink border and explicit wording.
- Hover: small hard-shadow shift or slight translate; no glow.
- Focus: visible 3px outline with offset.
- Disabled: retain readable text and explain why unavailable.

### Paper cards

- Surface background, 2px ink border.
- Title occupies the strongest typographic position.
- Metadata is a compact mono row.
- Fit and evidence chips are text-labelled, not color-only.
- Keep source link and save action predictable.
- Do not show fake charts or invented confidence values.

### Inputs

- Thick, visible border.
- Label above input; helper text below.
- Multi-select tags have a clear selected state.
- Errors use both text and visual emphasis.
- Do not rely on placeholder text as the only label.

### Evidence status

Use a stable vocabulary:

- `IN PAPER` — explicitly supported by the accessible paper.
- `METADATA` — supported by a scholarly metadata record.
- `INFERRED` — model or rules-derived interpretation.
- `NOT FOUND` — not found in inspected material.
- `NEEDS CHECK` — conflicting or incomplete data.

### Project roadmap

- Strong numbered steps.
- Thin connecting line or block timeline.
- Status uses text plus icon/shape, not color alone.
- Separate source method from student implementation plan.

## 7. Layout rules

- Use an editorial grid: 12 columns desktop, 6 tablet, 4 mobile as a starting point.
- Dashboard max width around 1440px; reading content around 900px.
- Preserve generous spacing between major content regions.
- Dense data tables may scroll horizontally on small screens, but provide card fallback for core paper data.
- Align metadata consistently so users can compare papers quickly.

## 8. Interaction and motion

- Interaction duration: generally 100–180ms.
- Prefer direct state changes over decorative animation.
- Use small translate or shadow changes for pressed states.
- Loading states must communicate actual work; no fake progress percentages.
- Avoid glassmorphism, blur overlays, gradient blobs, neon glows and excessive pill shapes.

## 9. Brand voice

- Direct, curious, practical and academically respectful.
- Explain technical concepts without talking down to students.
- Avoid inflated claims like "perfect paper match" or "guaranteed project success".
- Prefer "Why this paper fits" over "AI magic match".
- Make uncertainty visible: "The accessible text does not specify a dataset" rather than inventing one.

## 10. Design QA checklist

- [ ] Strong visual hierarchy without excessive oversized type.
- [ ] Warm neutral canvas and restrained accent usage.
- [ ] All core elements have visible borders/focus states.
- [ ] Body content remains readable in long paper-analysis sections.
- [ ] Evidence status labels are consistent.
- [ ] Mobile layout preserves the reading and decision workflow.
- [ ] Contrast meets WCAG AA for normal text.
- [ ] No decorative AI-dashboard gradients, glows or glass cards.
