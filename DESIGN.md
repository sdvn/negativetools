# Design System — Negative Tools

## Overview

Negative Tools is a **dark-only, tool-first UI** for converting film negatives to positives. The design language is deliberately dense and professional — closer to Lightroom or DaVinci Resolve than a consumer app. Every decision optimizes for focus, not decoration.

**Style:** Dark utility / professional creative tool
**Mood:** Focused, precise, zero-distraction
**Reference class:** Lightroom, Capture One, DaVinci Resolve

The warm amber accent (`#e8c97a`) against deep charcoal grays is the single expressive choice — everything else recedes to let the image preview dominate.

---

## Color System

### Surface Layers

The UI uses a fine-grained elevation system through subtle gray steps. From deepest to shallowest:

| Token | Value | Role |
|-------|-------|------|
| `surface.canvas` | `#111111` | Preview/canvas — the "stage" for images |
| `surface.strip` | `#141414` | Batch thumbnail strip |
| `surface.input` | `#161616` | Input fields, file drop zones |
| `surface.app` | `#1a1a1a` | Main application background |
| `surface.divider` | `#1c1c1c` | Thumb item separators |
| `surface.sidebar` | `#1e1e1e` | Sidebar panel |
| `surface.modal` | `#222222` | Modal dialogs |
| `surface.thumb-active` | `#252525` | Selected thumbnail |
| `surface.raised` | `#2a2a2a` | Secondary buttons and controls |
| `surface.border` | `#333333` | All borders and separators |
| `surface.hover` | `#363636` | Button hover states |
| `surface.pressed` | `#404040` | Active/pressed states |
| `surface.scroll` | `#444444` | Scrollbar thumbs in modals |

**Rationale:** ~13 distinct dark gray levels create perceived depth hierarchy without any shadows or gradients. The preview canvas sits "deepest" at `#111`, drawing focus to the image.

### Text Layers

| Token | Value | Role |
|-------|-------|------|
| `text.faint` | `#3a3a3a` | Index numbers — near-invisible metadata |
| `text.ghost` | `#555555` | Thumbnail names |
| `text.sub` | `#777777` | Section titles, muted labels ⚠️ fails WCAG AA |
| `text.muted` | `#888888` | Secondary interactive text |
| `text.secondary` | `#bbbbbb` | Changelog body, list content |
| `text.hover-sub` | `#cccccc` | Hover on muted text |
| `text.primary` | `#e0e0e0` | All primary readable text |
| `text.on-dark` | `#ffffff` | Text on colored surfaces |

> **⚠️ Accessibility issue:** `text.sub` (#777) on `surface.app` (#1a1a1a) = ~3.5:1 contrast ratio, below WCAG AA minimum of 4.5:1. Fix: raise to `#8a8a8a`.

### Accent — `#e8c97a`

Warm amber/gold. Used exclusively for:
- Active tab indicator (border-bottom)
- Slider track and thumb (`accent-color`)
- Focus borders on inputs and modals
- Active picker/format button border + text
- Changelog version tags
- Loading spinner arc
- Active thumbnail left-border (inset box-shadow)

**Rationale:** One accent, applied consistently. The warm tone creates a "darkroom amber safelight" association appropriate for film photography.

### Channel Colors

| Token | Value | Role |
|-------|-------|------|
| `channel.red` | `#c0392b` | R channel label badge |
| `channel.green` | `#27ae60` | G channel label badge |
| `channel.blue` | `#2980b9` | B channel label badge |

Standard R/G/B indicator colors — immediately recognizable to photographers.

---

## Typography

**Font stack:** System UI (`-apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif`)

System fonts are intentional — no external loading, faster startup, native OS feel appropriate for a desktop-class tool.

### Size Scale (9–18px)

| Token | Value | Usage |
|-------|-------|-------|
| `xs` | 9px | Thumbnail index numbers, file names in strip |
| `sm` | 10px | Section titles, labels, status text |
| `base` | 11px | Primary UI text — values, names, tabs |
| `md` | 12px | Body text, action buttons |
| `lg` | 13px | App title, modal headings |
| `icon` | 15px | Rotation control icons |
| `close` | 16px | Modal close × |
| `nav` | 18px | Prev/next arrows |

The hierarchy is established through `color`, `text-transform: uppercase`, and `letter-spacing` rather than large size jumps — common in professional creative tool UIs.

---

## Spacing

Base unit: **4px**. Most values are multiples of 4 with practical exceptions for small gaps (5px, 7px).

| Token | Value | Primary use |
|-------|-------|-------------|
| `spacing.1` | 4px | Thumb margins |
| `spacing.3` | 6px | Row and slider gaps |
| `spacing.5` | 8px | Standard gap, section title margin |
| `spacing.6` | 10px | Section vertical padding |
| `spacing.7` | 12px | Actions section gap |
| `spacing.8` | 14px | Section horizontal padding |
| `spacing.9` | 16px | Modal horizontal padding |

---

## Border Radius

| Token | Value | Usage |
|-------|-------|-------|
| `sm` | 2px | Thumbnails, scrollbar thumbs |
| `md` | 3px | **Default** — buttons, inputs, rows |
| `lg` | 6px | Modals (elevated surfaces) |
| `pill` | 20px | Preview navigation bar |
| `full` | 50% | Circular remove buttons |

Very low default radius (3px) gives a sharp, professional feel. Avoids the "everything-is-rounded" pattern.

---

## Transitions

All use `ease`. No spring/bounce — inappropriate for a precision tool.

| Token | Duration | Usage |
|-------|----------|-------|
| `fast` | 100ms | Thumbnail hover |
| `normal` | 120ms | Most buttons, borders |
| `opacity` | 150ms | Opacity-based state changes |
| `primary` | 200ms | Primary button enable/disable |
| `spinner` | 700ms linear | Loading spinner |

---

## Component Patterns

### Button Hierarchy

1. **Primary** (`.btn-primary`) — Accent background, full-width. The one main action.
2. **Secondary** (`.btn-secondary`, `.btn-export-zip`) — Transparent + border. Supporting actions.
3. **Ghost** (`.picker-btn`, `.batch-open-btn`, `.rot-btn`) — Raised `#2a2a2a` background. Tool controls.
4. **Text** (`.reset-link`) — No background. Non-critical resets.

### Sliders

Range input + inline numeric field (`.slider-val`) for precise entry + reset icon. All use `accent-color` for the filled track.

### Channel Rows

Color badge → file drop zone (with thumbnail preview when loaded) → clear button. `has-file` class drives the state change.

### Modals

Two modals: **Save Export** and **Changelog**. Both use `border-radius: 6px` + `box-shadow: 0 8px 32px rgba(0,0,0,.5)`.

---

## Known Issues

| Priority | Issue |
|----------|-------|
| HIGH | `text.sub` (#777) fails WCAG AA contrast — raise to `#8a8a8a` |
| HIGH | Icon-only buttons (`✕`, rotation) missing `aria-label` |
| HIGH | `.picker-btn`, `.changelog-btn` lack `:focus-visible` ring |
| MEDIUM | Raw hex values in components not mapped to `:root` tokens |
| LOW | No media queries — desktop-only by design (should be documented) |

---

## File Reference

| File | Role |
|------|------|
| `index.html` | Single-file web app — CSS embedded lines 7–311 |
| `main.py` | Python/Tkinter desktop app — mirrors web logic |
| `design-tokens.json` | Machine-readable token definitions |
| `design-preview.html` | Interactive visual reference |
