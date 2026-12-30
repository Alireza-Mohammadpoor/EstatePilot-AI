-- Read-only report of rows whose owner is not the customer's assigned agent.
-- Such rows are either legitimate delegation by a manager or were created through the old authorization
-- gap. Review them by hand. This script changes nothing.
BEGIN TRANSACTION READ ONLY;

WITH linked AS (
    SELECT 'leads' AS entity, id, client_id, assigned_agent_id AS owner_id, created_at FROM leads
    UNION ALL SELECT 'viewings', id, client_id, agent_id, created_at FROM viewings
    UNION ALL SELECT 'deals', id, client_id, agent_id, created_at FROM deals
    UNION ALL SELECT 'offers', id, client_id, created_by_id, created_at FROM offers
    UNION ALL
    SELECT 'tasks', t.id, c.client_id, t.assignee_id, t.created_at FROM tasks t
      LEFT JOIN leads l ON l.id = t.lead_id LEFT JOIN deals d ON d.id = t.deal_id
      CROSS JOIN LATERAL (VALUES (t.client_id), (l.client_id), (d.client_id)) AS c(client_id)
    UNION ALL
    SELECT 'activities', a.id, c.client_id, a.user_id, a.created_at FROM activities a
      LEFT JOIN leads l ON l.id = a.lead_id LEFT JOIN deals d ON d.id = a.deal_id
      CROSS JOIN LATERAL (VALUES (a.client_id), (l.client_id), (d.client_id)) AS c(client_id)
    UNION ALL
    SELECT 'properties.owner_client_id', id, owner_client_id, assigned_agent_id, created_at FROM properties
)
SELECT DISTINCT x.entity, x.id, x.client_id, u.email AS record_owner, a.email AS customer_agent, x.created_at
FROM linked x
JOIN clients c ON c.id = x.client_id
JOIN users u ON u.id = x.owner_id
LEFT JOIN users a ON a.id = c.assigned_agent_id
WHERE c.assigned_agent_id IS DISTINCT FROM x.owner_id
ORDER BY x.created_at DESC;

ROLLBACK;
