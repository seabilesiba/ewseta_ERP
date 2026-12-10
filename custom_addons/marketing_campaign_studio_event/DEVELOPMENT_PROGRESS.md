# Development progress

Updated 2 December 2026.

## Done

- `event_id` on `marketing.communication`, fill-from-event, registration counts, and a public RSVP page.
- Simple RSVP creates one `event.event` for the communication and writes `event.registration`.
- Menus for events, registrations, and attendance.

## Decisions

- No second registration model.
- A linked Odoo event uses the website registration page. The simple form is only for communications that do not already point at an event, including the event the form itself creates (`simple_rsvp`).
- The public page shows counts only.

## Verification

Run with the campaign module on `marketing_design_studio_dev`:

```text
python odoo-bin -c odoo.conf -d marketing_design_studio_dev -u marketing_campaign_studio_event --test-enable --test-tags /marketing_campaign_studio_event --stop-after-init --http-port 8081
```
