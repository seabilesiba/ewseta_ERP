# Development progress

Updated 2 December 2026.

## Done

- Module `marketing_campaign_studio` 19.0.1.0.0, depending on `marketing_design_studio`, `mass_mailing`, `mail`, `web`, and `website`.
- Models for communication types, email templates, communications, sections, versions, and public image snapshots.
- Template fields from Marketing Design Studio are reused. An email field has `campaign_template_id` and exactly one parent.
- Safe HTML renderer, 15 templates, quick builder, live preview, and article rows.
- Link to `mailing.mailing`. Send and schedule are refused until the communication is approved or published.
- Public asset route and view-in-browser route.
- Menu rename to Marketing Studio, with graphic design, email, shared brand and media, approvals, reporting, and configuration.
- Dashboard counts from `search_count` on communications, mailings, and traces.
- Tests on `marketing_design_studio_dev` only.

## Decisions

- Design placeholders are replaced before `body_html` is stored. Recipient `object` placeholders stay for QWeb.
- The authenticated media controller is never written into outgoing HTML. Published bytes are a separate snapshot with a random token.
- One approval mode parameter is read for campaigns, falling back to the design studio parameter.
- `sudo()` on the public controllers runs only after the token, published flag, and revoked flag match.
- A new mailing gets `email_from` from the user, then the company, then `marketing@localhost`, because Email Marketing refuses a mail mailing with an empty sender.
- The email builder does not start a second drag-and-drop engine. Advanced editing uses Odoo Email Marketing.

## Browser check

On `http://127.0.0.1:8082` against `marketing_design_studio_dev`:

- Quick Design lists the starter templates, shows Heading, Subheading, and Body, and Open in editor opens the Fabric workspace at 1200 × 627 for Corporate Announcement.
- The app menu is Marketing Studio, with Graphic Design, Email Campaigns, Events and RSVP, Shared Resources, Approvals, Reporting, and Configuration.
- The email builder lists the 15 templates. Saving a company announcement fills a sandboxed iframe with the title, the introduction, and the unsubscribe link. Mobile preview is 390px wide.
- `/marketing/communication/not-a-published-token` returns 404.
- The send gate was checked in the Python test: a draft mailing raises before it is queued, and an approved one can be put in the queue without this session sending mail.

## Outstanding

- Open rates remain indicative.
- A production review of the Fabric.js and jsPDF pins is still required before go-live. Those libraries belong to the design module.

## Verification

Commands use `-d marketing_design_studio_dev` and `--test-tags` so the Windows core suite is not collected. The combined run on 2 December 2026 reported 0 failed and 1 error in 15 tests. The error was the simple RSVP duplicate path. After `simple_rsvp` was stored on the communication, `--test-tags /marketing_campaign_studio_event` reported 0 failed and 0 errors.
