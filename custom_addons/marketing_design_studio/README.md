# Marketing Design Studio

Marketing Design Studio is an Odoo 19 application for posters, banners, flyers, and social graphics. Marketing users design on a Fabric.js canvas, keep a company brand kit and media library, and export PNG, JPG, or PDF files. Managers can require approval before a design is downloaded.

The module lives in `custom_addons/marketing_design_studio`. It does not change Odoo core or other custom modules.

## Install

Use a development database. The database name in `odoo.conf` is left unchanged.

From the repository root:

```text
python odoo-bin -c odoo.conf -d marketing_design_studio_dev -i marketing_design_studio --http-port 8079
```

To run this module's tests:

```text
python odoo-bin -c odoo.conf -d marketing_design_studio_dev -i marketing_design_studio --test-enable --test-tags /marketing_design_studio --stop-after-init --http-port 8079
```

`--test-tags /marketing_design_studio` limits the run to this module. A full `--test-enable` pass also runs Odoo core tests, and several of those fail on this Windows setup for reasons outside this app.

Upgrade after code changes:

```text
python odoo-bin -c odoo.conf -d marketing_design_studio_dev -u marketing_design_studio --stop-after-init --http-port 8079
```

Sign in as the administrator of `marketing_design_studio_dev`. The Marketing Design Studio app is on the home menu.

## Dependencies

- Odoo 19 modules: `base`, `web`, `mail`
- PostgreSQL
- Python packages already used by Odoo: Pillow and lxml
- Vendored in the module, loaded in the browser only:
  - Fabric.js 5.3 UMD (MIT). The file is the 5.3.1 CDN package; its internal version string is 5.3.0. Fabric 6 is ESM-only and is not used.
  - jsPDF 2.5.2 (MIT)
  - qrcode-generator 1.4.4 by Kazuhiko Arase (MIT)
- Fonts, SIL Open Font License, regular and bold, from Fontsource: Inter, Roboto, Montserrat, Poppins, Source Sans 3, Playfair Display, Lora, Merriweather

## Configuration

Marketing administrators open Configuration → Settings. That screen writes these system parameters:

| Parameter | Values | Default |
| --- | --- | --- |
| Approval workflow | disabled, optional, required | optional |
| Block download until approved | on or off | off |
| Maximum upload size | megabytes | 15 |
| Default export resolution | DPI | 300 |
| Versions kept per design | count | 30 |

The same fields are on the standard Odoo Settings form for system administrators. Marketing administrators do not receive access to the rest of Odoo settings. The studio settings wizard is the screen they use, and it updates only these parameters.

When approval is required, or when it is optional and blocking is turned on, download is refused until the design is approved or published. Downloading a file does not publish the design.

## Security groups

The privilege sits under the Marketing category. Each group implies the one below it.

- Marketing User: own draft designs, published templates, company media and brand kits, submit for approval.
- Marketing Manager: company designs, templates, brand kit, media, and approvals.
- Marketing Administrator: categories, canvas sizes, and studio settings, for the companies the user can access.

Record rules keep designs, media, brand kits, versions, and exports inside the user's companies. A user reads and edits their own drafts. A manager sees the company's records. Changing an approved or published design, while approval is not disabled, returns it to draft and clears the approval.

## Using the studio

1. Open Dashboard. The counts, categories, and recent cards come from the database.
2. Start a design from a size card, or open Create Design and pick a preset or a custom size. Quick Design is the form path: pick a category and template, fill the fields, and the preview updates the named canvas objects.
3. In the editor, add text, shapes, images, a background, a QR code, or brand-kit items. The canvas saves about 1.5 seconds after a change. Save writes a version. Open in editor continues a Quick Design in the Fabric workspace.
4. Download opens a dialog for PNG, JPG, transparent PNG, or PDF. Print sizes use millimetres on the PDF page. The editor works at 96 DPI and scales the export to the chosen resolution.
5. Submit sends a draft to Pending. A manager approves it or returns it to draft with a comment. Publish is a separate step.

Brand-locked objects in a template cannot be removed or restyled by a marketing user. A manager can change them. Images are stored in the media library. The canvas JSON keeps a media id, not the file itself. SVG uploads are rejected when they contain scripts, event handlers, `foreignObject`, animation, or external references.

Choosing a template copies it into a new design and opens the editor. A manager can save the current design as a template.

## Architecture

- `marketing.design` stores the canvas JSON, revision, creation mode, field values, state, and thumbnail. Versions and export logs are separate records.
- `marketing.template.field` describes a form input and the `mdsFieldKey` of the Fabric object it fills. Values stay in JSON. There is no database column per field.
- Regenerating a Quick Design after a manual canvas edit asks for confirmation. The stored field values stay either way. Brand-locked objects are still checked on save.
- The editor, dashboard, and create screen are OWL client actions.
- Fabric, jsPDF, and the QR library are loaded with `loadJS` so they stay outside the asset bundle.
- `/marketing_design_studio/media/<id>` serves a media file after an access check.

## Testing

Python tests cover size conversion and orientation, SVG rejection, allowed PNG uploads, save and revision conflicts, brand locks, approval transitions, the rule that download does not publish, company isolation, and Quick Design field mapping.

On 2 December 2026 the design, campaign, and event suites were run together on `marketing_design_studio_dev`. Quick Design mapping, unknown field keys, brand-lock survival, and the revision warning are part of that run.

## Limitations

- No AI writing or image generation.
- No publishing to social networks.
- No animation or page transitions.
- The editor is a desktop workspace. The dashboard and kanban remain usable on a tablet.
- The canvas uses Fabric 5, not Fabric 6.
- Italic font files are not bundled. Italic is a style flag on the regular face.
- Social marks in the editor are original letter icons, not vendor logos.
- Holiday templates use colour blocks and original copy. They do not reproduce official flags or third-party artwork.
- Review the pinned Fabric.js 5.3 and jsPDF 2.5.2 builds again before any production deploy. They stay pinned until there is a verified reason to change them.
- Quick Design fits text in the browser. The server checks required values, length, email, phone, and URL shape, and rejects unknown keys. It does not run template expressions.
