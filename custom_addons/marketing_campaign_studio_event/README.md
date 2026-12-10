# Marketing Campaign Studio Events

Optional addon for Marketing Campaign Studio. It depends on `marketing_campaign_studio`, `event`, and `website_event`.

A communication can point at `event.event`. Fill from event copies the title, start, end, and venue into the form values and points the RSVP link at `/event/<id>/register`. Registration and attendance counts come from `event.registration`.

When no event is linked, `/marketing/rsvp/<token>` accepts a published communication's simple form and writes `event.registration` on an event owned by that communication. A second response with the same email is not inserted again. Attendee names are not rendered on the public page. If the communication is already linked to an Odoo event, the public page sends people to the website registration form instead.

Menus for Events, Registrations, and Attendance exist only while this addon is installed.
