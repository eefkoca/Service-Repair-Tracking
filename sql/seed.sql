-- =============================================================================
-- Author : Efe Koca (220706037)
-- SE 342 Midterm Project - Technical Service and Repair Tracking System
-- File 2 of 3: seed.sql  (run after schema.sql)
-- Demo data: 8 customers, 12 devices, 2 coordinators, 3 technicians,
-- 12 service requests covering every status, 8 quotes, 4 repairs,
-- 2 alert rules (final exam).
-- =============================================================================
USE service_tracking;

-- Employees ------------------------------------------------------------------
INSERT INTO employee (employee_id, full_name, email, role) VALUES
  (1, 'Selin Aksoy',   'selin.aksoy@techservice.example',   'COORDINATOR'),
  (2, 'Burak Tekin',   'burak.tekin@techservice.example',   'COORDINATOR'),
  (3, 'Mehmet Kaya',   'mehmet.kaya@techservice.example',   'TECHNICIAN'),
  (4, 'Zeynep Arslan', 'zeynep.arslan@techservice.example', 'TECHNICIAN'),
  (5, 'Emre Polat',    'emre.polat@techservice.example',    'TECHNICIAN');

-- Customers ------------------------------------------------------------------
INSERT INTO customer (customer_id, full_name, phone, email, created_at) VALUES
  (1, 'Ali Vural',    '+90 532 100 0001', 'ali.vural@mail.example',    '2026-11-20 10:00:00'),
  (2, 'Deniz Kara',   '+90 532 100 0002', 'deniz.kara@mail.example',   '2026-11-21 11:15:00'),
  (3, 'Merve Tan',    '+90 532 100 0003', 'merve.tan@mail.example',    '2026-11-22 09:30:00'),
  (4, 'Kerem Erdem',  '+90 532 100 0004', NULL,                        '2026-11-23 14:45:00'),
  (5, 'Esra Bulut',   '+90 532 100 0005', 'esra.bulut@mail.example',   '2026-11-25 16:20:00'),
  (6, 'Hakan Sezer',  '+90 532 100 0006', 'hakan.sezer@mail.example',  '2026-11-26 12:05:00'),
  (7, 'Melis Akin',   '+90 532 100 0007', 'melis.akin@mail.example',   '2026-11-28 10:40:00'),
  (8, 'Onur Kaplan',  '+90 532 100 0008', 'onur.kaplan@mail.example',  '2026-11-29 15:10:00');

-- Devices --------------------------------------------------------------------
INSERT INTO device (device_id, customer_id, device_type, brand, model, serial_number) VALUES
  ( 1, 1, 'Laptop',     'Lenovo',  'ThinkPad E14',     'LNV-E14-0001'),
  ( 2, 2, 'Smartphone', 'Samsung', 'Galaxy S23',       'SMS-S23-0002'),
  ( 3, 3, 'Laptop',     'HP',      'Pavilion 15',      'HP-PV15-0003'),
  ( 4, 4, 'Tablet',     'Apple',   'iPad Air',         'APL-IPA-0004'),
  ( 5, 5, 'Printer',    'Canon',   'PIXMA G3410',      'CAN-G34-0005'),
  ( 6, 6, 'Laptop',     'Dell',    'Inspiron 3520',    'DEL-I35-0006'),
  ( 7, 7, 'Smartphone', 'Xiaomi',  'Redmi Note 12',    'XMI-RN12-0007'),
  ( 8, 8, 'Desktop PC', 'Asus',    'VivoPC K31',       'ASU-K31-0008'),
  ( 9, 1, 'Monitor',    'LG',      '27MP400',          'LG-27MP-0009'),
  (10, 2, 'Laptop',     'Apple',   'MacBook Air M1',   'APL-MBA-0010'),
  (11, 3, 'Smartphone', 'Apple',   'iPhone 13',        'APL-IP13-0011'),
  (12, 5, 'Laptop',     'Acer',    'Aspire 5',         'ACR-AS5-0012');

-- Service requests (one per status at least) ----------------------------------
INSERT INTO service_request
  (request_id, device_id, problem_description, status, coordinator_id, technician_id,
   opened_at, assigned_at, closed_at) VALUES
  ( 1,  1, 'Laptop does not power on.',                     'NEW',              NULL, NULL, '2026-12-07 09:10:00', NULL,                  NULL),
  ( 2,  2, 'Cracked screen, touch not responding.',         'NEW',              NULL, NULL, '2026-12-08 14:00:00', NULL,                  NULL),
  ( 3,  3, 'Overheats and shuts down under load.',          'ASSIGNED',         1,    3,    '2026-12-06 10:00:00', '2026-12-06 11:00:00', NULL),
  ( 4,  4, 'Battery drains within two hours.',              'ASSIGNED',         2,    4,    '2026-12-07 11:30:00', '2026-12-07 13:00:00', NULL),
  ( 5,  5, 'Paper jam error on every print job.',           'QUOTED',           1,    3,    '2026-12-03 09:00:00', '2026-12-03 10:30:00', NULL),
  ( 6,  6, 'Keyboard keys not working.',                    'QUOTED',           2,    5,    '2026-12-04 15:00:00', '2026-12-04 16:00:00', NULL),
  ( 7,  7, 'Phone does not charge.',                        'QUOTED',           1,    3,    '2026-12-07 10:20:00', '2026-12-07 11:00:00', NULL),
  ( 8,  8, 'Blue screen errors at start-up.',               'IN_REPAIR',        2,    3,    '2026-12-01 09:45:00', '2026-12-01 10:15:00', NULL),
  ( 9,  9, 'Monitor flickers and shows lines.',             'IN_REPAIR',        1,    4,    '2026-12-02 13:00:00', '2026-12-02 14:00:00', NULL),
  (10, 10, 'Liquid spill, trackpad not working.',           'REPAIRED',         2,    3,    '2026-11-30 11:00:00', '2026-11-30 12:00:00', NULL),
  (11, 11, 'Rear camera out of focus.',                     'RETURNED',         1,    4,    '2026-11-27 10:00:00', '2026-11-27 11:30:00', '2026-12-02 17:00:00'),
  (12, 12, 'Hinge broken, display wobbles.',                'CLOSED_NO_REPAIR', 2,    3,    '2026-11-28 09:00:00', '2026-11-28 09:40:00', '2026-11-30 16:00:00');

-- Quotes ---------------------------------------------------------------------
INSERT INTO quote
  (quote_id, request_id, inspection_notes, labor_cost, parts_cost, decision, quoted_at, decided_at) VALUES
  (1,  5, 'Pickup roller worn; replace roller and clean feed path.',    450.00,   320.00, 'PENDING',  '2026-12-04 10:00:00', NULL),
  (2,  6, 'Keyboard ribbon cable damaged; replace keyboard module.',    600.00,  1150.00, 'PENDING',  '2026-12-05 12:30:00', NULL),
  (3,  7, 'Charging port corroded; replace port flex cable.',           400.00,   550.00, 'PENDING',  '2026-12-08 09:15:00', NULL),
  (4,  8, 'Failing SSD; replace SSD and reinstall OS.',                 750.00,  1400.00, 'ACCEPTED', '2026-12-02 11:00:00', '2026-12-02 15:30:00'),
  (5,  9, 'Panel cable loose; reseat and replace cable.',               350.00,   200.00, 'ACCEPTED', '2026-12-03 10:00:00', '2026-12-03 12:00:00'),
  (6, 10, 'Trackpad and keyboard top case damaged by liquid.',         1200.00,  4800.00, 'ACCEPTED', '2026-12-01 10:00:00', '2026-12-01 18:00:00'),
  (7, 11, 'Camera module faulty; replace rear camera.',                 500.00,  2600.00, 'ACCEPTED', '2026-11-28 12:00:00', '2026-11-28 16:00:00'),
  (8, 12, 'Hinge and bezel broken; replace hinge set and bezel.',       800.00,  1900.00, 'DECLINED', '2026-11-29 11:00:00', '2026-11-30 15:45:00');

-- Repairs (only for ACCEPTED quotes - enforced by fk_repair_accepted_quote) ---
INSERT INTO repair (repair_id, quote_id, started_at, completed_at, work_notes) VALUES
  (1, 4, '2026-12-03 09:00:00', NULL,                  'SSD ordered and installed; OS reinstall in progress.'),
  (2, 5, '2026-12-04 09:30:00', NULL,                  'Cable replaced; burn-in test running.'),
  (3, 6, '2026-12-02 09:00:00', '2026-12-05 17:00:00', 'Top case replaced; all keys and trackpad tested.'),
  (4, 7, '2026-11-29 10:00:00', '2026-12-01 14:00:00', 'Rear camera replaced; focus test passed.');

-- Alert rules (final exam, new module FR-09..FR-11) ----------------------------
INSERT INTO alert_rule (rule_code, description, threshold_days, is_active) VALUES
  ('QUOTE_PENDING_TOO_LONG', 'Quote waiting for the customer decision too long (FR-09)', 3, TRUE),
  ('REPAIR_TOO_LONG',        'Repair in progress too long (FR-10)',                      5, TRUE);
