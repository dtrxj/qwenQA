---
name: "QwenQA Precision"
description: "Crisp light-mode SaaS design system inspired by modern fintech analytics: pure white elevated cards on a soft neutral canvas, deep ink pill navigation, cobalt data bars with diagonal stripe motifs, and high-legibility tabular metrics."
---

## Overview

QwenQA Precision is a calm, high-clarity enterprise QA and AI evaluation workspace designed for test engineers and project managers. Drawing directly from modern fintech analytics dashboards, it pairs an airy off-white canvas with crisp white cards, pill-shaped segmented navigation, diagonal-striped progress and chart bars, and integrated AI prompt strips. Information density is balanced so complex five-dimensional quality scores, requirement traceability, and version diffs remain scannable without visual clutter.

**Style:** Corporate / Modern Minimalism with crisp hairline boundaries, tabular numerals, and restrained semantic accents.

## Colors

The palette anchors on a near-achromatic neutral hierarchy (`#F4F5F6` canvas, `#FFFFFF` cards, `#141416` active ink pills) so data visualizations and status signals carry immediate meaning.

- **Primary (Cobalt Blue):** Drives chart highlights, active evaluation bars, and primary focus rings.
- **Ink (Inverse Surface):** Used for the active top-navigation pill and high-emphasis primary action buttons.
- **Semantic Status:** Emerald green for passed/covered metrics, warm amber for AI insight chips and pending states, rose for secondary retention/trend series, and crimson for failed/missing coverage alerts.

```yaml
colors:
  success: "#15803D"
  on-success: "#FFFFFF"
  success-container: "#DCFCE7"
  on-success-container: "#166534"
  warning: "#B45309"
  on-warning: "#FFFFFF"
  warning-container: "#FEF3C7"
  on-warning-container: "#92400E"
  rose-accent: "#DB2777"
  rose-container: "#FCE7F3"
  on-rose-container: "#9D174D"
  light:
    primary: "#0037B0"
    on-primary: "#FFFFFF"
    primary-container: "#1D4ED8"
    on-primary-container: "#FFFFFF"
    secondary: "#4D5B94"
    on-secondary: "#FFFFFF"
    secondary-container: "#DCE1FF"
    on-secondary-container: "#1D2C63"
    tertiary: "#B45309"
    on-tertiary: "#FFFFFF"
    tertiary-container: "#FEF3C7"
    on-tertiary-container: "#92400E"
    error: "#BA1A1A"
    on-error: "#FFFFFF"
    error-container: "#FEE2E2"
    on-error-container: "#991B1B"
    background: "#F4F5F6"
    on-background: "#111827"
    surface: "#F4F5F6"
    surface-dim: "#E5E7EB"
    surface-bright: "#FFFFFF"
    surface-container-lowest: "#FFFFFF"
    surface-container-low: "#F8F9FA"
    surface-container: "#F1F3F5"
    surface-container-high: "#E5E7EB"
    surface-container-highest: "#D1D5DB"
    on-surface: "#111827"
    surface-variant: "#E5E7EB"
    on-surface-variant: "#626875"
    outline: "#9CA3AF"
    outline-variant: "#E5E7EB"
    inverse-surface: "#141416"
    inverse-on-surface: "#FFFFFF"
    inverse-primary: "#91A7FF"
    shadow: "#000000"
    scrim: "#000000"
  dark:
    primary: "#B7C4FF"
    on-primary: "#002682"
    primary-container: "#1D4ED8"
    on-primary-container: "#FFFFFF"
    secondary: "#B7C4FF"
    on-secondary: "#1D2C63"
    secondary-container: "#35437B"
    on-secondary-container: "#DCE1FF"
    tertiary: "#FCD34D"
    on-tertiary: "#451A03"
    tertiary-container: "#78350F"
    on-tertiary-container: "#FEF3C7"
    error: "#FFB4AB"
    on-error: "#690005"
    error-container: "#93000A"
    on-error-container: "#FFDAD6"
    background: "#0C1322"
    on-background: "#F3F4F6"
    surface: "#0C1322"
    surface-dim: "#070E1D"
    surface-bright: "#1F2937"
    surface-container-lowest: "#111827"
    surface-container-low: "#141B2B"
    surface-container: "#191F2F"
    surface-container-high: "#232A3A"
    surface-container-highest: "#2E3545"
    on-surface: "#F3F4F6"
    surface-variant: "#374151"
    on-surface-variant: "#A5ACB6"
    outline: "#6B7280"
    outline-variant: "#374151"
    inverse-surface: "#F3F4F6"
    inverse-on-surface: "#111827"
    inverse-primary: "#1D4ED8"
    shadow: "#000000"
    scrim: "#000000"
```

## Typography

**Chivo** delivers crisp geometric authority for page titles and large KPI numerals, **Plus Jakarta Sans** keeps table cells, labels, and Chinese/English mixed UI copy clean and scannable, and **Geist Mono** renders test case IDs (`TC-001`), requirement IDs (`REQ-04`), and version tags (`V1.2`) with tabular precision.

```yaml
typography:
  display-lg:
    fontFamily: "Chivo"
    fontSize: 40px
    fontWeight: 700
    lineHeight: 48px
    letterSpacing: -0.75px
  display-lg-mobile:
    fontFamily: "Chivo"
    fontSize: 28px
    fontWeight: 700
    lineHeight: 34px
    letterSpacing: -0.5px
  headline-lg:
    fontFamily: "Chivo"
    fontSize: 32px
    fontWeight: 600
    lineHeight: 40px
    letterSpacing: -0.5px
  headline-lg-mobile:
    fontFamily: "Chivo"
    fontSize: 24px
    fontWeight: 600
    lineHeight: 30px
    letterSpacing: -0.25px
  headline-md:
    fontFamily: "Chivo"
    fontSize: 22px
    fontWeight: 600
    lineHeight: 28px
    letterSpacing: -0.25px
  title-lg:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 18px
    fontWeight: 600
    lineHeight: 26px
    letterSpacing: 0px
  title-md:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 16px
    fontWeight: 600
    lineHeight: 24px
    letterSpacing: 0px
  title-sm:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 14px
    fontWeight: 600
    lineHeight: 20px
    letterSpacing: 0px
  body-lg:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 15px
    fontWeight: 400
    lineHeight: 22px
    letterSpacing: 0px
  body-md:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 14px
    fontWeight: 400
    lineHeight: 20px
    letterSpacing: 0px
  body-sm:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 12px
    fontWeight: 400
    lineHeight: 18px
    letterSpacing: 0px
  label-lg:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 14px
    fontWeight: 500
    lineHeight: 20px
    letterSpacing: 0px
  label-md:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 12px
    fontWeight: 500
    lineHeight: 16px
    letterSpacing: 0.1px
  label-sm:
    fontFamily: "Plus Jakarta Sans"
    fontSize: 11px
    fontWeight: 500
    lineHeight: 14px
    letterSpacing: 0.2px
  mono-sm:
    fontFamily: "Geist Mono"
    fontSize: 12px
    fontWeight: 500
    lineHeight: 16px
    letterSpacing: 0px
```

## Layout & Spacing

Desktop screens use a centered max-width container (`1280px`–`1360px`) with `24px` horizontal page padding and a 12-column CSS Grid (`16px`–`20px` card gutters). Cards maintain `20px`–`24px` internal padding. On narrow viewports (`< 768px`), multi-column grids collapse to a single column and top pill navigation condenses into a compact menu.

```yaml
spacing:
  gutter-xs: 4px
  gutter-sm: 8px
  gutter-md: 16px
  gutter-lg: 20px
  gutter-xl: 24px
  section: 32px
  page-margin: 24px
```

## Elevation & Depth

Hierarchy relies on tonal contrast (`#F4F5F6` canvas against `#FFFFFF` cards) paired with crisp `1px` hairline borders (`outline-variant`) and subtle ambient shadows (`0 1px 3px rgba(0,0,0,0.04)`). Floating tooltips, popovers, and the top active navigation pill use elevated contrast or soft diffused shadows without heavy drop-shadow clutter.

## Shapes

Cards use generous `16px` (`rounded-lg`) corners, nested inner panels and inputs use `12px` (`rounded-md`) or `8px` (`rounded`), and top navigation items, filter selectors, status badges, and primary action buttons use full pill radii (`9999px`).

```yaml
rounded:
  sm: 6px
  DEFAULT: 8px
  md: 12px
  lg: 16px
  xl: 24px
  full: 9999px
```

## Motion & Micro-interaction

Transitions are crisp and understated (`120ms` ease-out for hover/pill switches, `200ms` cubic-bezier for drawer/modal entry). No decorative looping animations.

```yaml
motion:
  state-change:
    duration: 120ms
    delay: 0ms
    timingFunction: ease-out
  surface-enter:
    duration: 200ms
    delay: 0ms
    timingFunction: cubic-bezier(0.2, 0, 0, 1)
  surface-exit:
    duration: 150ms
    delay: 0ms
    timingFunction: cubic-bezier(0.3, 0, 1, 1)
```

## Voice & Content Strategy

- **Tone:** Clear, restrained, technical, and objective in Simplified Chinese (`zh-CN`).
- **Terminology:** Consistent across all screens: 「项目」「用例集」「需求点」「工作稿」「正式版本」「五维评估」「优化建议」「采纳」「拒绝」「复评」.
- **Labels:** Action-oriented verbs (e.g., 「新建用例集」「发起五维评估」「生成优化建议」「导出 Excel」).
- **Numbers:** All scores, percentages, counts, and timestamps use `tabular-nums` and consistent formatting (`V1.0` / `V2.0`, `86.4 分`, `2026-12-02 14:30`).

## Components

Component implementations live as individual HTML sticker sheet files in
`components/`. Each file contains the canonical, styled HTML components with
`<!-- COMPONENT: name -->` comment markers. Read each file before use.

- **Button** → `@components/button.html` — `button-primary`, `button-icon`, `button-with-icon`
- **Card** → `@components/card.html` — `card-elevated`, `card-action`, `card-interactive`, `card-interactive-2`
- **Input Field** → `@components/input-field.html` — `input-field-text`, `input-field-icon`
- **Table** → `@components/table.html` — `table-standard`, `table-interactive`, `table-selectable`
- **Tabs** → `@components/tabs.html` — `tabs-horizontal`, `tabs-with-icon`
