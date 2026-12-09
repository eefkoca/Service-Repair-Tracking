-- =============================================================================
-- Author : Efe Koca (220706037)
-- SE 342 Midterm Project - optional verification of NFR-01 (data integrity)
-- Run AFTER schema.sql and seed.sql with:  mysql -u root -p --force < integrity_tests.sql
-- Every statement below is INVALID on purpose and MUST be rejected with an error.
-- The final SELECT shows that no invalid row was stored.
-- =============================================================================
USE service_tracking;

-- T1 (FR-06): repair for a PENDING quote (quote 1)            -> expect ERROR 1452
INSERT INTO repair (quote_id, started_at) VALUES (1, '2026-12-09 10:00:00');

-- T2 (FR-05/FR-06): repair for a DECLINED quote (quote 8)     -> expect ERROR 1452
INSERT INTO repair (quote_id, started_at) VALUES (8, '2026-12-09 10:00:00');

-- T3 (FR-02): assign a COORDINATOR (employee 1) as technician -> expect ERROR 1452
UPDATE service_request
   SET status = 'ASSIGNED', coordinator_id = 1, technician_id = 1, assigned_at = '2026-12-09 10:00:00'
 WHERE request_id = 1;

-- T4 (FR-03): negative labour cost                            -> expect ERROR 3819
INSERT INTO quote (request_id, inspection_notes, labor_cost, parts_cost)
VALUES (4, 'Invalid test quote', -10.00, 50.00);

-- T5 (FR-03): second quote for the same request (request 5)   -> expect ERROR 1062
INSERT INTO quote (request_id, inspection_notes, labor_cost, parts_cost)
VALUES (5, 'Duplicate test quote', 100.00, 0.00);

-- T6 (FR-06): change an ACCEPTED quote that already has a repair to DECLINED
--                                                             -> expect ERROR 1451
UPDATE quote SET decision = 'DECLINED' WHERE quote_id = 4;

-- T7 (FR-07): mark a request RETURNED without a return time   -> expect ERROR 3819
UPDATE service_request SET status = 'RETURNED' WHERE request_id = 10;

-- T8 (FR-06): second repair for the same quote (quote 4)      -> expect ERROR 1062
INSERT INTO repair (quote_id, started_at) VALUES (4, '2026-12-09 10:00:00');

-- Result check: counts must equal the seed values (repairs 4, quotes 8, NEW requests 2)
SELECT (SELECT COUNT(*) FROM repair)                                   AS repairs,
       (SELECT COUNT(*) FROM quote)                                    AS quotes,
       (SELECT COUNT(*) FROM service_request WHERE status = 'NEW')     AS new_requests,
       (SELECT decision FROM quote WHERE quote_id = 4)                 AS quote4_decision,
       (SELECT status FROM service_request WHERE request_id = 10)      AS request10_status;
