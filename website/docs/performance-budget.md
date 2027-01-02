# Lighthouse performance budget

Lighthouse CI protects the generated site's public-page baseline. Run
`npm run lighthouse:ci` after changes that can affect rendering, assets,
metadata, or client behavior. The command builds the production site, collects
three reports per route from Astro's preview server, and evaluates the median
result. The typed runner derives Astro's optional deployment base from
`src/config/site.ts`, ensuring project-path assets and routes are measured at
their production-relative locations.

## Enforced routes

- `/` represents the landing-page layout and card content.
- `/docs/` represents a content collection and repeated cards.
- `/docs/getting-started/` represents rendered Markdown,
  typography, tags, and article pagination.

The about and custom 404 pages reuse the same public layout with smaller or
equivalent resource profiles and remain covered by browser and accessibility
tests.

## Category thresholds

| Category       | Minimum |
| -------------- | ------: |
| Performance    |      90 |
| Accessibility  |     100 |
| Best practices |      95 |
| SEO            |      95 |

Accessibility remains at 100 because FGE-063 separately enforces serious and
critical axe findings. The other thresholds allow ordinary Lighthouse runtime
variance while still failing a meaningful regression.

## Transfer budgets

| Resource       | Maximum bytes | Rationale                                   |
| -------------- | ------------: | ------------------------------------------- |
| Script         |             0 | The public site ships no client JavaScript. |
| Homepage total |       190,000 | Includes the static preview of the demo.    |
| Docs total     |       150,000 | Retains the original limit for both routes. |

On 2027-01-01, Lighthouse 13.9.0 measured 177,881 bytes for the homepage,
98,011 bytes for the listing, and 147,027 bytes for Getting Started. Each
route ran three times in local Chromium. Script transfer was zero bytes.

The homepage loads the 32,860-byte poster by default. The 237,826-byte video
uses `preload="none"` to defer loading until playback. This keeps the workflow
visible without starting an animation or downloading it during the initial
page load. The homepage budget includes about 7% headroom.

Do not raise a threshold or exclude a route merely to make CI pass. If a
product requirement deliberately changes the budget, record the new three-run
measurements, explain the user benefit and cost, and review the change in its
pull request.

## Dependency note

`@lhci/cli` 0.18.0 pins Lighthouse 13.9.0. The website keeps that
upstream-tested dependency graph instead of overriding Lighthouse or its
transitive dependencies independently. Upgrade the top-level Lighthouse CI
package when a release supports a newer Lighthouse runtime, then repeat the
three-run collection and assertion compatibility checks.

Any development-tooling advisory exceptions are recorded with expiry dates in
`audit-ci.jsonc`. Review or remove them before expiry rather than extending them
automatically.
