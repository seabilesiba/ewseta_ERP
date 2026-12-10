# Development progress

Updated 2 December 2026.

## Done

- Module `marketing_design_studio` 19.0.1.0.0, application, LGPL-3, depending on `base`, `web`, and `mail`.
- Models for designs, templates, categories, media, brand kits, colours, canvas sizes, versions, exports, favourites, and a settings wizard.
- Security groups, access rights, and company record rules. Users edit their own drafts. Managers work across the company.
- Eleven canvas presets, fourteen categories, twenty-four original starter templates, and a demo brand kit for Northwind Communications.
- Menus, list, kanban, form, and search views, plus an OWL dashboard whose numbers come from `get_dashboard_data`.
- Full-screen Fabric editor with text, shapes, images, layers, brand kit, QR codes, keyboard shortcuts, and debounced autosave.
- PNG, JPG, transparent PNG, and PDF export. Approval workflow Draft → Pending → Approved → Published. A download does not publish.
- SVG and raster upload checks. Canvas JSON stores media ids.
- Python tests. Install and upgrade on `marketing_design_studio_dev` only.
- Quick Design: `marketing.template.field`, `mdsFieldKey` on starter heading, subheading, and body slots, creation mode, field values, and a split-screen client action. The loader adds field rows to templates that already exist.

## Outstanding

- No AI, social publishing, or animation.
- No mobile layout for the editor.
- Italic and extra weights are not shipped as separate font files.
- A concurrent-edit error tells the user to reload. There is no one-click overwrite.
- Browser checks below were done against the development database. They are not an automated UI test.

## Decisions

- Fabric 5 UMD is loaded with `loadJS`. Fabric 6 does not attach a global in Odoo's asset pipeline.
- The editor canvas stays at 96 DPI. Millimetre presets convert with `px = mm * dpi / 25.4`. Export scales by `exportDpi / 96`. PDF pages for print sizes use the physical millimetre size.
- Raster uploads are re-encoded with Pillow so WebP survives. `image_process` does not keep WebP.
- SVG checks use lxml with entity resolution and network access disabled. `defusedxml` is not installed in this environment.
- Logos and thumbnails use image fields. Library files use binary fields so SVG and WebP are stored as uploaded.
- `res.config.settings` stays limited to system administrators. Marketing administrators use `marketing.design.config`, which writes only the studio parameter keys.
- Approval reset runs when canvas content or dimensions change, and only when approval is not disabled.
- Version rows are created by the user who saved. Cleanup uses that user's unlink right.
- `sudo()` is used for `ir.config_parameter` only.

## Issues found and fixed

- Submitting a design wrote the state to Pending and then tried to subscribe managers. The user write rule allows drafts only, so the subscribe step raised AccessError. Notification now happens while the design is still a draft.
- Translation helpers outside a model method produced long "no translation language" warnings. Content checks now raise a small error code, and the model method translates it.
- A starter-template loader read a description key that the specs do not have. It now uses the body copy.
- Running every Odoo test with `--test-enable` fails on this Windows machine inside core CLI and config tests (console encoding and a missing `pywin32` folder lookup). Module tests are run with `--test-tags /marketing_design_studio`.

## Verification

- Upgrade command: `python odoo-bin -c odoo.conf -d marketing_design_studio_dev -u marketing_design_studio --test-enable --test-tags /marketing_design_studio --stop-after-init --http-port 8079`
- Result on 1 December 2026: `0 failed, 0 error(s) of 9 tests`.
- Result on 2 December 2026, design plus campaign plus event tags: 0 failed and 1 error of 15 tests. The error was in the event addon and was fixed. The design tests in that run, including Quick Design mapping, completed. The event tag was then run on its own: `0 failed, 0 error(s) of 1 tests`.
- Browser check on `http://127.0.0.1:8079` against `marketing_design_studio_dev`:
  - Dashboard shows live counts, nine quick-create sizes, 24 templates, and the 14 categories.
  - Creating a poster opens the editor at 210 × 297 mm (794 × 1123 px).
  - Adding a heading autosaves. Reopening the design shows the canvas again.
  - PNG download writes an export log and leaves the design in draft.
- A Sass `min()` around `calc()` broke the asset bundle. The dialog width is now a fixed width with a CSS max-width.
- Editor services have to be listed in the asset bundle. Odoo does not pull them in from the import statements alone.
