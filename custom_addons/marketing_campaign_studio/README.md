# Marketing Campaign Studio

Marketing Campaign Studio adds form-based HTML email on top of Odoo 19 Email Marketing. It reuses the Marketing Design Studio groups, brand kit, and media library. Installing it renames the app menu to Marketing Studio and groups the existing design menus under Graphic Design.

The module lives in `custom_addons/marketing_campaign_studio`, version 19.0.1.0.0, LGPL-3. It does not change Odoo core.

## Install

Use `marketing_design_studio_dev` only. From the repository root, after Marketing Design Studio is installed:

```text
python odoo-bin -c odoo.conf -d marketing_design_studio_dev -i marketing_campaign_studio --http-port 8079
```

That also installs Email Marketing and its dependencies (`html_builder`, `utm`, `link_tracker`, and the rest listed by `mass_mailing`). Tests:

```text
python odoo-bin -c odoo.conf -d marketing_design_studio_dev -u marketing_design_studio,marketing_campaign_studio --test-enable --test-tags /marketing_design_studio,/marketing_campaign_studio --stop-after-init --http-port 8079
```

`--test-tags` keeps the Windows core suite out of the run. Tests do not send mail. Queuing a mailing only moves `mailing.mailing` to `in_queue`.

## What it does

- Communication types and 15 original table-based HTML templates: corporate newsletter, industrial conference, stakeholder engagement, training workshop, webinar, save the date, AGM, employee newsletter, company announcement, recruitment, product promotion, awareness, public holiday, event reminder, and thank you.
- A quick email builder: type, template, and fields on the left; a sandboxed desktop or mobile preview on the right. Newsletter articles can be added, removed, and reordered.
- `marketing.communication` is the draft. Approving or publishing writes `body_arch` and `body_html` on the linked `mailing.mailing`.
- Design placeholders such as `{{title}}` are replaced with escaped HTML before the mailing is stored, so QWeb does not evaluate them. `{{ object.name }}` is left for Odoo recipient personalisation.
- Send and schedule go through `action_put_in_queue` and `action_launch`. A linked communication must be approved or published. Test sends are limited to marketing managers and do not change the content state.
- Approved images are copied to `marketing.communication.public.asset` and served at `/marketing/asset/<token>`. The authenticated media route is not used in outgoing HTML.
- View in browser is `/marketing/communication/<token>` for a published snapshot. Drafts and rejected records are not served.
- The visual editor is Odoo Email Marketing. Copying that HTML back onto the communication returns the content to draft when approval is not disabled. A queued mailing is not rewritten. A version row stores the HTML at send time.
- The campaign dashboard counts communications, mailing states, and `mailing.trace` rows. Open counts depend on image loading and are not a complete delivery measure.

Events and RSVP are the optional module `marketing_campaign_studio_event`. They are not required for the email builder.

## Security

The same Marketing User, Manager, and Administrator groups are used. Record rules follow company and ownership. Public controllers use `sudo` only after the token matches a published communication or a public asset that is not revoked.

Approval uses `marketing_campaign_studio.approval_mode` when it is set, and otherwise the design studio approval mode. The app stores the blacklist and opt-out data Odoo already keeps. It does not claim POPIA compliance.

## Limitations

- No AI writing and no social publishing.
- The builder is a desktop layout.
- Outlook needs the table layout used by the templates. Web fonts are not used; the stack is Arial and Helvetica.
- Review the pinned Fabric.js 5.3 and jsPDF 2.5.2 builds before a production deploy. This module does not change those pins.
