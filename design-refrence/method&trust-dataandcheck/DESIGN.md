---
name: VANTAGE Editorial
colors:
  surface: '#f0fdf3'
  surface-dim: '#d0ddd4'
  surface-bright: '#f0fdf3'
  surface-container-lowest: '#ffffff'
  surface-container-low: '#eaf7ed'
  surface-container: '#e4f1e7'
  surface-container-high: '#dfebe2'
  surface-container-highest: '#d9e6dc'
  on-surface: '#131e18'
  on-surface-variant: '#3f4946'
  inverse-surface: '#28332d'
  inverse-on-surface: '#e7f4ea'
  outline: '#6f7976'
  outline-variant: '#bec9c5'
  surface-tint: '#0e6a5b'
  primary: '#005145'
  on-primary: '#ffffff'
  primary-container: '#0f6b5c'
  on-primary-container: '#99e8d5'
  inverse-primary: '#86d5c3'
  secondary: '#416181'
  on-secondary: '#ffffff'
  secondary-container: '#badaff'
  on-secondary-container: '#40607f'
  tertiary: '#8c1a04'
  on-tertiary: '#ffffff'
  tertiary-container: '#ae321a'
  on-tertiary-container: '#ffcec4'
  error: '#ba1a1a'
  on-error: '#ffffff'
  error-container: '#ffdad6'
  on-error-container: '#93000a'
  primary-fixed: '#a2f2de'
  primary-fixed-dim: '#86d5c3'
  on-primary-fixed: '#00201a'
  on-primary-fixed-variant: '#005144'
  secondary-fixed: '#cfe5ff'
  secondary-fixed-dim: '#a9caee'
  on-secondary-fixed: '#001d33'
  on-secondary-fixed-variant: '#284968'
  tertiary-fixed: '#ffdad3'
  tertiary-fixed-dim: '#ffb4a4'
  on-tertiary-fixed: '#3e0500'
  on-tertiary-fixed-variant: '#8b1903'
  background: '#f0fdf3'
  on-background: '#131e18'
  surface-variant: '#d9e6dc'
typography:
  display-lg:
    fontFamily: Newsreader
    fontSize: 40px
    fontWeight: '500'
    lineHeight: 46px
    letterSpacing: -0.02em
  display-lg-mobile:
    fontFamily: Newsreader
    fontSize: 30px
    fontWeight: '500'
    lineHeight: 36px
    letterSpacing: -0.015em
  headline-lg:
    fontFamily: Newsreader
    fontSize: 32px
    fontWeight: '500'
    lineHeight: 38px
    letterSpacing: -0.015em
  headline-lg-mobile:
    fontFamily: Newsreader
    fontSize: 26px
    fontWeight: '500'
    lineHeight: 32px
    letterSpacing: -0.01em
  headline-md:
    fontFamily: Newsreader
    fontSize: 24px
    fontWeight: '500'
    lineHeight: 30px
    letterSpacing: -0.01em
  headline-sm:
    fontFamily: Newsreader
    fontSize: 20px
    fontWeight: '600'
    lineHeight: 26px
  title-md:
    fontFamily: Source Sans 3
    fontSize: 16px
    fontWeight: '600'
    lineHeight: 22px
  body-lg:
    fontFamily: Source Sans 3
    fontSize: 17px
    fontWeight: '400'
    lineHeight: 26px
  body-md:
    fontFamily: Source Sans 3
    fontSize: 15px
    fontWeight: '400'
    lineHeight: 22px
  body-sm:
    fontFamily: Source Sans 3
    fontSize: 13px
    fontWeight: '400'
    lineHeight: 18px
  label-lg:
    fontFamily: Source Sans 3
    fontSize: 14px
    fontWeight: '600'
    lineHeight: 18px
    letterSpacing: 0.01em
  label-md:
    fontFamily: Source Sans 3
    fontSize: 12px
    fontWeight: '600'
    lineHeight: 16px
    letterSpacing: 0.03em
  label-sm:
    fontFamily: Source Sans 3
    fontSize: 11px
    fontWeight: '600'
    lineHeight: 14px
    letterSpacing: 0.04em
rounded:
  sm: 0.125rem
  DEFAULT: 0.25rem
  md: 0.375rem
  lg: 0.5rem
  xl: 0.75rem
  full: 9999px
spacing:
  gutter: 1.5rem
  margin: 2rem
  space-xs: 0.25rem
  space-sm: 0.5rem
  space-md: 1rem
  space-lg: 1.5rem
  space-xl: 2.5rem
---

## Brand & Style

This design system establishes an editorial data-journalism aesthetic for VANTAGE, an EV charging decision tool for Delhi-NCR. Inspired by the clarity of *Financial Times* and *Our World in Data*, it prioritizes analytical rigor, calm authority, and scannable data density over decorative flair.

The target audience comprises urban planners, fleet operators, policy analysts, and infrastructure investors who require trustworthy, unambiguous evidence to make capital-intensive siting decisions. The UI should evoke the feeling of reading a well-typeset broadsheet or research briefing: composed, objective, and intellectually grounded.

The visual language blends **Minimalism** with **Editorial Print** conventions:
- Generous editorial whitespace paired with crisp `1px` structural rules.
- Zero drop shadows, no glassmorphism, no gradients, no neon, and strictly no purple.
- Flat, paper-like surfaces that recede so charts, maps, and tabular figures remain the primary focus.

## Colors

The design system operates strictly in **light mode**, anchored by warm paper-toned neutrals and high-contrast ink.

### Surfaces & Ink
- **Page Background:** `#F7F4EE` (warm paper off-white)
- **Card Surface:** `#FFFFFF` (crisp white)
- **Sidebar / Navigation Surface:** `#EFEAE0` (slightly darker cream)
- **Border / Hairline Rule:** `#E3DDD0` (`1px solid` structural dividers)
- **Primary Ink:** `#1F2A24` (deep green-black for headings, primary body, and key figures)
- **Muted Ink:** `#5E675F` (secondary labels, captions, axis ticks, and metadata)

### Semantic & Data Accents
- **Primary Accent / Observed / Good (`#0F6B5C`):** Deep green used for primary actions, active navigation states, and `Observed` data indicators.
- **Gap / Problem (`#C8452B`):** Burnt orange-red used for infrastructure deficits, bottlenecks, and critical alerts.
- **Assumed (`#B7791F`):** Amber used for modeled assumptions, estimated parameters, and cautionary states.
- **Scenario (`#4A6A8A`):** Slate blue used for projected scenarios, comparative baselines, and secondary data series.

All semantic colors must maintain a minimum 4.5:1 contrast ratio against `#FFFFFF` and `#F7F4EE` when used for text. When used as chip backgrounds, pair a 10–12% tint of the semantic color with the full-strength semantic hex for text and a subtle `1px` border.

## Typography

The type system pairs **Newsreader** for editorial authority with **Source Sans 3** for high-legibility UI and dense analytical tables.

- **Headings & Display Numerals:** Use `Newsreader` for page titles, section headers, and large KPI numerals (`display-lg`, `headline-lg`). Its subtle editorial contrast evokes broadsheet journalism.
- **Body, Labels & UI:** Use `Source Sans 3` for all analytical prose, navigation, form controls, and table cells.
- **Tabular Figures:** Enforce `font-variant-numeric: tabular-nums` across all data tables, KPI cards, chart axes, and comparison matrices so columns of numbers align vertically without jitter.
- **Responsive Scaling:** On viewports below `768px`, `display-lg` and `headline-lg` step down to their `-mobile` tokens to preserve comfortable line lengths and prevent wrapping collisions.

## Layout & Spacing

The design system uses a **12-column fluid grid** with generous editorial breathing room, anchored by a persistent left sidebar on desktop.

- **Desktop (`>= 1024px`):** Fixed `260px` sidebar (`#EFEAE0`) separated by a `1px solid #E3DDD0` vertical rule. The main content canvas (`#F7F4EE`) uses a 12-column fluid grid with `24px` (`1.5rem`) gutters and `32px` (`2rem`) outer margins, capped at a `1360px` max-width for optimal reading and chart legibility.
- **Tablet (`768px – 1023px`):** Collapsible drawer sidebar. The main canvas shifts to an 8-column grid with `20px` gutters and `24px` margins.
- **Mobile (`< 768px`):** Single-column or 4-column compact grid with `16px` gutters and `16px` margins. Multi-column KPI rows stack vertically, and wide data tables scroll horizontally within their card container.

## Elevation & Depth

This design system uses **low-contrast outlines and tonal surface stepping** rather than shadows or blurs.

- **Zero Drop Shadows:** Cards, modals, dropdowns, and popovers must never use box shadows, ambient glows, or backdrop-filter blurs.
- **Surface Hierarchy:** Depth is communicated through three flat, distinct paper tones:
  1. **Canvas (`#F7F4EE`):** Base reading plane.
  2. **Sidebar (`#EFEAE0`):** Slightly recessed navigation plane.
  3. **Card / Elevated Panel (`#FFFFFF`):** Crisp white foreground plane, bounded by a `1px solid #E3DDD0` hairline border.
- **Dividers:** Use crisp `1px solid #E3DDD0` horizontal rules to separate editorial sections, table rows, and card headers.

## Shapes

The shape language is **restrained and soft-edged**, balancing print precision with modern usability.

- **Standard Radius (`6px`):** Cards, input fields, buttons, and data containers use a `6px` border radius (`rounded` / `0.375rem` equivalent within the soft scale).
- **Small Radius (`4px`):** Checkboxes, compact badges, and inline code/data tags use a `4px` radius.
- **Pill Radius (`9999px`):** Reserved exclusively for status chips (`Observed`, `Scenario`, `Assumed`) and radio buttons so they are immediately distinguishable from rectangular action buttons.

## Components

All components use **thin-line icons** (`1.5px` stroke width), crisp `1px` borders, and high-contrast typography.

### Buttons
- **Primary:** Solid `#0F6B5C` fill, `#FFFFFF` text, `6px` radius, `10px 16px` padding. Hover darkens to `#0B5347`.
- **Secondary:** `#FFFFFF` fill, `1px solid #E3DDD0` border, `#1F2A24` text, `6px` radius. Hover shifts background to `#EFEAE0`.
- **Ghost / Text:** Transparent background, `#0F6B5C` text, underline on hover.

### Status Chips (`Observed`, `Scenario`, `Assumed`)
- Pill-shaped (`9999px` radius), `12px` `Source Sans 3` semibold, `4px 10px` padding, paired with a `6px` leading dot or thin-line icon:
  - **Observed:** `#0F6B5C` text on `#E7F1EF` background, `1px solid #B8D8D2` border.
  - **Scenario:** `#4A6A8A` text on `#EDF1F5` background, `1px solid #C5D2DF` border.
  - **Assumed:** `#B7791F` text on `#FBF4E8` background, `1px solid #E8D2A6` border.

### Cards
- `#FFFFFF` background, `1px solid #E3DDD0` border, `6px` radius, `20px`–`24px` internal padding, zero shadow.
- Card headers include a `Newsreader` title (`headline-sm`), optional muted subtitle (`#5E675F`), and a `1px solid #E3DDD0` bottom rule when housing dense tables or charts.

### Input Fields & Selectors
- `#FFFFFF` background, `1px solid #E3DDD0` border, `6px` radius, `38px` height.
- Focus state uses a crisp `1.5px solid #0F6B5C` border without outer glow rings.
- Labels sit above inputs in `label-md` (`#1F2A24`).

### Checkboxes & Radio Buttons
- `1.5px solid #5E675F` border on `#FFFFFF` background.
- Active/checked state fills with `#0F6B5C` and a crisp `#FFFFFF` checkmark or inner dot.

### Data Tables & Lists
- Full-width rows separated by `1px solid #E3DDD0` horizontal rules (no vertical cell borders).
- Column headers in `label-md` uppercase (`#5E675F`), right-aligned for numerical columns.
- All numerical cells enforce `tabular-nums`.