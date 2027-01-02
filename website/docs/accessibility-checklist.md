# Accessibility review checklist

## Etch website review · 2027-01-01

Reviewed the homepage and Getting Started in Chromium at 1280 × 740 and
320 × 740. The skip link focused the main landmark. On mobile, the arrow
keys scrolled the focused terminal without moving the page horizontally.
The plan, quickstart, and documentation code shared a 24px inset.

The demo starts paused and shows a static poster. Native video controls let
visitors play, pause, and seek. The visible caption names both destinations
and describes the result without requiring motion. The browser suite checks
playback, seeking, reduced motion, navigation, and all four themes.

## Original Forge baseline

- **Date:** 2026-08-30
- **Environment:** Chromium via Playwright 1.62.1 against the production preview
- **Viewport coverage:** desktop and 320 × 640 mobile
- **Input:** keyboard and pointer
- **Result:** passed without a release-blocking accessibility issue

## Manual checks

- [x] Keyboard order starts with the skip link and then follows the visible
      page order without trapping focus.
- [x] Every interactive element displays a visible focus indicator in light
      and dark modes.
- [x] Activating **Skip to content** moves focus to the single main landmark.
- [x] Text, controls, focus indicators, and linked text remain distinguishable
      in the default Latte and Mocha themes.
- [x] Reduced-motion preference removes smooth scrolling and shortens CSS
      animations and transitions.
- [x] Representative pages contain one descriptive level-one heading and do
      not skip heading levels.
- [x] Public pages expose a banner, named primary navigation, one main landmark,
      and a content information landmark.
- [x] Desktop and mobile navigation remain operable using only the keyboard.
- [x] The custom 404 page identifies the error and provides a clear route home.

## Automated companion checks

Run `npm run test:a11y` after each manual review. The suite applies axe-core's
WCAG 2.0, 2.1, and 2.2 A/AA rules to representative public routes in both
default color schemes. It also asserts landmarks, level-one headings, skip-link
behavior, responsive overflow, current-page navigation, and reduced motion.
Serious or critical axe violations block the browser-test job.

Automated checks do not replace judgment about reading order, wording, focus
order, contrast in newly introduced states, or whether alternative text conveys
the intended meaning. Record any failure as a linked release-blocking issue
rather than checking off an unverified item.
