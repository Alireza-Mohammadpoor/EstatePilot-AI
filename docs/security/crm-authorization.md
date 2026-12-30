# CRM authorization and data ownership

## Findings (all reproduced by tests that fail on the previous code)

| # | Severity | Finding | Endpoints (under /api/v1) |
|---|----------|---------|---------------------------|
| 1 | Critical | Linked `client_id` was never checked: any agent could create records on a colleague's customer, or move own records onto one | POST, PATCH `/{item_id}`: `/leads`, `/viewings`, `/offers`, `/deals`, `/tasks`, `/activities` |
| 2 | High | `lead_id`, `deal_id`, `parent_offer_id` were never checked (offers against a colleague's deal or negotiation) | same as 1 |
| 3 | High | Any client could be attached as `owner_client_id` | POST `/properties`, PATCH `/properties/{id}` |
| 4 | Medium | The assigned agent could reassign a listing without `properties:read_all` | PATCH `/properties/{id}` |
| 5 | Medium | Customer profile ignored `leads`/`activities`/`tasks` `read_all` | GET `/crm/clients/{id}/profile` |
| 6 | Low | Reminders could be attached to any task | POST `/reminders` |
| 7 | Low | Unknown ids answered differently from forbidden ones; linked records could contradict each other | writes above |

Already correct before this change: direct GET/PATCH/list of another agent's records, forced self-ownership on
create, and owner fields ignored on PATCH (except properties). There are no DELETE endpoints.

## Policy

* Roles and permission strings are unchanged. `<resource>:read_all` or being the record owner gives access;
  `<resource>:write` is still required to write.
* Linking a record requires access to every linked record and to the customer behind a linked lead, deal or offer.
* Changing a link requires access to the old links and the new ones.
* Properties are shared listings: linking one needs `properties:read`.
* Missing and forbidden both answer 404. Contradictory links answer 422 (all roles).
* Leads, viewings, deals, tasks: the owner field is an assignment, so it grants access to that record only.
  A delegate can work on it but cannot create new records for the customer or change its links.
* Offers and activities: the owner field is authorship, so access also needs access to the customer.
* Profile: the customer's own agent sees the full history; others see what the resource endpoints show them.

## Behaviour changes to expect

* Agents lose access to their own offers and notes on customers not assigned to them (including unassigned ones).
* The `assistant` role can no longer link to leads or deals it cannot see, and its profile view is narrower.
* An agent who holds only a lead (customer unassigned or assigned elsewhere) cannot create viewings, offers,
  deals, tasks or notes for that customer. Assign the customer to the agent.

## Remaining risks (not changed)

* Older rows created through the gap stay in place. Leads, viewings, deals and tasks among them remain editable
  by the agent recorded as owner. Review with `backend/scripts/audit_crm_ownership.sql` (read-only).
* Reassigning a customer does not reassign their leads, deals, viewings, tasks, reminders or **conversations**;
  the previous agent keeps those until a manager moves them.
* `POST`/`PATCH /clients` answers 409 for a phone number already registered, which reveals that it exists.
* Property reads expose `owner_client_id` (the id only) and the address to all staff.
* `POST /conversations/{id}/assign` still lets an agent hand their own conversation to any user.

## Integration

No migration. No new dependency, setting or environment variable. Frontend unchanged.

1. Commit or back up the project.
2. From the project root: `git apply --check crm-authorization.patch`, then `git apply crm-authorization.patch`.
3. Run the tests against a throwaway database (they drop every table in it). PowerShell:

       docker build -t ep-test-db ./infra/postgres
       docker run -d --rm --name ep-test-db -e POSTGRES_PASSWORD=test -e POSTGRES_DB=estatepilot_test -p 127.0.0.1:55432:5432 ep-test-db
       cd backend
       pip install -c constraints.txt -r requirements-dev.txt
       $env:TEST_DATABASE_URL = "postgresql+asyncpg://postgres:test@127.0.0.1:55432/estatepilot_test"
       python -m pytest
       Remove-Item Env:TEST_DATABASE_URL
       docker stop ep-test-db

4. Restart the backend and the telegram-polling service if it runs.

## Rollback

`git apply -R crm-authorization.patch`, then restart. No data or schema changes to undo.
Rolling back reopens the findings above.
