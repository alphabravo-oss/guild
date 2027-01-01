# Interview transcript: cancel a reservation

*Verbatim question and answer record, written by `forge answer` as each answer arrives. The interview rule "Verbatim transcript" says how.*
*Started: 2026-03-02T09:00:00Z*

---

## A-AUTO-001 [IMPLICIT_FACT:RUNTIME] (auto-discovered runtime)
The service runs on Python 3.13 with FastAPI and PostgreSQL 17 [from survey/architecture.md]

## Q-001
**Question:** What goes wrong today that this feature should fix?
**Options presented:**
- No-shows — Members who cannot come leave the tool reserved and nobody else can borrow it.
- Support load — Members write to the desk to have a reservation removed.

## A-001 (the problem)
There is no way to cancel, so members who can't make it just don't show up, and the tool sits on the shelf while others want it. I want members to cancel it themselves over the API. The app team adds the button later.

## Q-002
**Question:** `app/services/reservations.py` knows each reservation's pickup time. Until when may a member cancel?
**Options presented:**
- Until the pickup time (Recommended) — A member can cancel their own reservation at any moment before its pickup time, and the tool is free for others at once.
- Up to a day before — A member can cancel their own reservation until 24 hours before its pickup time.

## A-002 (how late a member may cancel)
Until the pickup time (Recommended)

## Q-003
**Question:** What happens to a cancel request that comes too late?
**Options presented:**
- Refuse it — A cancel request at or after the pickup time is refused with 409, and the reservation stays as it is.
- Accept and flag it — A late cancel request is accepted, and the reservation is marked as a late cancellation.

## A-003 (late requests)
Refuse it

## Q-004
**Question:** The check could sit in the route, as the opening-hours check does, or in the reservations service. Where does it go?
**Options presented:**
- In the service — The reservations service decides whether a member may cancel.
- In the route — The route decides, as it does for opening hours.

## A-004 [ARCH_INVARIANT] (where the check lives)
Whether a member may cancel is decided in the reservations service. The route only passes the request on.

## Q-005
**Question:** These follow what the code already does. Do they hold? 1. The route is POST /reservations/{id}/cancel, and it returns the reservation with status cancelled. 2. The route answers 404 for a reservation that is not the member's own, as the read route does, and 409 once the pickup time has passed. 3. Cancelling a reservation that is already cancelled returns it unchanged. 4. The time of cancellation is kept in a new nullable column, cancelled_at, so existing rows need no change.
**Options presented:**
- Accept all — Every default in the list holds.
- Change some — Name the numbers to change.

## A-005 (block of defaults: route, status codes, column)
Accept all

## Q-006
**Question:** Should anyone be told when a reservation is cancelled?
**Options presented:**
- Not now — Nobody is notified when a reservation is cancelled, and a waiting list is later work.
- Notify the next member — The next member who wanted the tool gets an email.

## A-006 (notifications)
Not now

## Q-007
**Question:** The new column needs a migration. How does a migration reach production?
**Options presented:**
- By deploy — The deploy job runs pending migrations.
- By hand — A person runs pending migrations.

## A-007 (who runs the migration)
Our administrator runs migrations on production by hand, before the release goes out.
