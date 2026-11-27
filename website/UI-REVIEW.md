# Evidence Windows: UI review

**Audited:** 28 November 2026. **Baseline:** UI-SPEC.md and the current UI skill's six-pillar rubric. Desktop was observed in hosted Chrome; root separately exercised the real 390px layout at 100% and 200% text. Root also observed the true 768px tablet layout, with document width 768 and no overflow; its full-page screenshot was read in the final review. Screenshot artifacts stay in ignored website/qa/screenshots; they are not committed as source.

## Pillar scores

| Pillar | Score | Specific finding |
|---|---:|---|
| Copywriting | 3/4 | template.html and app.js state the negative result, label truncated claims and source windows, distinguish support from truth, and provide an explicit empty-state reset. The results section still requires reading BA/Brier definitions. |
| Visuals | 3/4 | The hosted opening has one wide sans headline and a quiet red-pencil document scene; real-data figures have exact table alternatives. At 200% the figures yield to the text/table path, which is functional but less expressive. |
| Color | 3/4 | style.css uses a neutral ink/chalk system and a restrained red accent. Measured label/mark contrasts pass; SVG overlap backgrounds still require manual review rather than an automated all-clear. |
| Typography | 3/4 | Franklin, two main weights, and explicit font-scale reflow provide a clear hierarchy. The as-built 15/17/44/52px sizes depart from the initial 13/16/24/40/64 contract and make the type system less compact. |
| Spacing | 4/4 | Main padding/gaps follow the declared 8/16/24/32/48/64 scale. Nonshrinking list items, minmax columns, reserved SVG dimensions and a reflowing modal header preserve the inspected bounds. |
| Experience design | 3/4 | Three policies, source/split/search, the four-case review queue, empty recovery, theme and editor restoration were exercised. Actual VoiceOver speech, clipboard contents, print output and every formatting-tool submenu were not observed. |

**Overall: 19/24.** No remaining observed task-blocking defect. These are qualitative review judgments, not an accessibility certification.

## Resolved findings

- Replaced the nested complementary claim selector with a named section, retained native list semantics and prevented row shrinking.
- Labelled claim excerpts explicitly and displayed the original dataset/ID plus a pinned benchmark-source link. Full summaries and articles remain outside the public bundle.
- Made Reset filters clear search, restore both sources and the held-out test partition, show all 96 claims, and return focus to search. The empty state now has an actual recovery action.
- Fixed a literal heading break that joined words in the accessibility tree.
- Sized the native source dialog to the viewport and wrapped header button groups; root observed Back inside the 390px viewport at 200% text.
- Fixed inactive source-editor tab text that axe measured at 3.59 contrast; selected states are now exposed with aria-pressed. Named the window-score group instead of labelling an untyped div.
- Repaired utility icon shrinkage caused by global button padding. At a true 390px viewport, the toolbar fits between x156 and x374, its three action SVGs measure 18×18px (drag handle 12×12), and all 14 visible editing-bar SVGs measure 18×18. Cancel restores the page and the temporary viewport was reset.
- Removed duplicate injected Copy controls, kept copy-failure feedback, restored application state after editor cancel/save, and retained keyboard-visible focus.

## Automated and manual accessibility evidence

Real Chrome ran axe-core 4.10.3 against the entire test document without explicit exclusions, using WCAG 2 A/AA, 2.1 AA, 2.2 AA and best-practice tags. The ignored audit fixture differs from the build only by a local axe loader, settled transitions and a DOM-readable result report.

| State | Violations | Passed checks | Manual-review items |
|---|---:|---:|---|
| Light theme | 0 | 50 | 21 SVG color-background checks |
| Dark theme | 0 | 50 | 21 SVG color-background checks |
| Source dialog | 0 | 21 | 0 |

The 21 SVG items are background/overlap cases, not hidden violations declared passed. Token-level contrast calculations give 6.20 for muted text on chalk, 5.70 for accent on chalk, 5.41 for supported marks on chalk, 7.53 for diagram labels on the warm scene, 8.31 for dark-theme secondary text and 8.28 for its accent. Graph labels have table equivalents and supported/unsupported points differ by shape as well as color. Decorative axis rules do not carry the only copy of a value.

Root's interaction observations cover all three policy buttons; the four changed test cases; source/split counts including 32 XSum development and 48 XSum test claims; empty reset to 96 and focus return; theme; Content/Styles/Apply unchanged/Cancel followed by a working policy choice. The actual 390px document stayed 390px wide at normal and 200% text. This is accessibility-tree, keyboard/control and visual evidence; no actual VoiceOver speech claim is made.

## Performance and hosted proof

The public workbench and repository were observed after successful Pages deployment. The PageSpeed report captured the deployed 1f85276 build on 28 November 2026 at 03:26 IST; later changes repair the hidden editor and accessibility semantics. It is a single lab run, with no field-user data.

| Lab profile | Performance | Accessibility | Best practices | SEO | LCP | TBT | CLS |
|---|---:|---:|---:|---:|---:|---:|---:|
| Mobile, slow 4G | 97 | 100 | 100 | 100 | 1.6s | 0ms | 0 |
| Desktop | 100 | 100 | 100 | 100 | 0.4s | 0ms | 0.004 |

Mobile Speed Index was 4.1s; desktop was 0.6s. The report's remaining cache-lifetime insight concerns 31KiB under GitHub Pages' response-header policy. No claim that a lab score guarantees deployed accessibility or field performance is made.

[Public PageSpeed report](https://pagespeed.web.dev/analysis/https-harsh23kashyap-github-io-minicheck-evidence-windows/24utxdxfkvhli7k7228if1?form_factor=mobile)

## Remaining priorities

1. Consolidate the documented type scale during a future visual revision; do not alter research outcomes to fit a page.
2. Keep the metric definitions and exact tables close to the figures; compact labels should not turn BA or support scores into a probability-of-truth claim.
3. Add a directly observed assistive-speech, clipboard and print pass if those capabilities become acceptance requirements. Their current absence is recorded, not presented as a pass.

## Applied skills and cleanup

Read the current UI direction/spec/motion and six-pillar audit guidance, standalone Unslop, Clean Slop and Humanizer. The requested UI Skills CLI was used through npx ui-skills@0.2.4 with its routing and the narrow ibelick/fixing-accessibility and ibelick/fixing-motion-performance guides. Motion is finite, transform-only WAAPI with replay/pause, offscreen pausing and reduced-motion support; there is no continuous scroll/layout/blur loop.

Writing/code cleanup preserved the negative outcome, gated-source amendment, uncertainty, source attribution and Codex-assistance disclosure. No invented improvement, simulated inference, random spacing or artificial typos were added. Original licensed source snapshots were retained as references, with their attribution and license.

Standalone Unslop credit: Damir Sokolovsky (@heydamir), https://github.com/heydamir/unslop, CC BY 4.0, source commit 620163eedb3529d9cd23a3994ed8d287d06f760d.

Files reviewed: template.html, style.css, app.js, editor.html, build.py, cases.json, UI-SPEC.md, the saved results and protocol. Screenshot/axe fixtures stay ignored.

A follow-up editor repair gives the app stylesheet the stable ID `ui-page-styles`. All style snapshots, source edits and downloaded style extraction now address that ID, so extension-injected style tags cannot be selected accidentally. A real Chrome test opened Source → Styles, applied a temporary body outline, observed the computed 3px outline on the app, and cancelled the edit; cancellation restored the original styling. The downloaded HTML also retains the stylesheet ID. The utility padding and nonshrinking SVG repairs remain in place.
