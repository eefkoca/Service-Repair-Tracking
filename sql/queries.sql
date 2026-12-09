-- =============================================================================
-- Author : Efe Koca (220706037)
-- SE 342 Midterm Project - Technical Service and Repair Tracking System
-- File 3 of 3: queries.sql  (run after schema.sql and seed.sql)
-- Open statuses (see README): NEW, ASSIGNED, QUOTED, IN_REPAIR, REPAIRED
-- Closed statuses           : RETURNED, CLOSED_NO_REPAIR
-- =============================================================================
USE service_tracking;

-- -----------------------------------------------------------------------------
-- Query 1 (FR-08a): open service requests assigned to a selected technician.
-- Change @technician_id to select another technician (3 = Mehmet Kaya).
-- -----------------------------------------------------------------------------
SET @technician_id = 3;

SELECT sr.request_id,
       e.full_name                     AS technician,
       c.full_name                     AS customer,
       CONCAT(d.brand, ' ', d.model)   AS device,
       sr.status,
       sr.opened_at,
       sr.assigned_at
FROM service_request AS sr
JOIN employee AS e ON e.employee_id = sr.technician_id
JOIN device   AS d ON d.device_id   = sr.device_id
JOIN customer AS c ON c.customer_id = d.customer_id
WHERE sr.technician_id = @technician_id
  AND sr.status IN ('NEW', 'ASSIGNED', 'QUOTED', 'IN_REPAIR', 'REPAIRED')
ORDER BY sr.opened_at;

-- -----------------------------------------------------------------------------
-- Query 2 (FR-08b): quotes awaiting a customer decision, oldest first.
-- -----------------------------------------------------------------------------
SELECT q.quote_id,
       sr.request_id,
       c.full_name                         AS customer,
       c.phone                             AS customer_phone,
       CONCAT(d.brand, ' ', d.model)       AS device,
       e.full_name                         AS technician,
       q.total_amount,
       q.quoted_at,
       DATEDIFF(CURRENT_DATE, q.quoted_at) AS days_waiting
FROM quote AS q
JOIN service_request AS sr ON sr.request_id  = q.request_id
JOIN device          AS d  ON d.device_id    = sr.device_id
JOIN customer        AS c  ON c.customer_id  = d.customer_id
JOIN employee        AS e  ON e.employee_id  = sr.technician_id
WHERE q.decision = 'PENDING'
ORDER BY q.quoted_at;
