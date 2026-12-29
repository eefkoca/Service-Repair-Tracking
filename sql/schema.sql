-- =============================================================================
-- Author : Efe Koca (220706037)
-- SE 342 Midterm Project - Technical Service and Repair Tracking System
-- File 1 of 3: schema.sql
-- Engine : MySQL 8.0.16 or later (CHECK constraints are enforced from 8.0.16)
-- Run on : an empty server or database. Creates database `service_tracking`.
-- Order  : schema.sql -> seed.sql -> queries.sql
-- =============================================================================

DROP DATABASE IF EXISTS service_tracking;
CREATE DATABASE service_tracking
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;
USE service_tracking;

-- -----------------------------------------------------------------------------
-- CUSTOMER: person who owns a device and opens service requests (FR-01)
-- -----------------------------------------------------------------------------
CREATE TABLE customer (
  customer_id  INT UNSIGNED  NOT NULL AUTO_INCREMENT,
  full_name    VARCHAR(100)  NOT NULL,
  phone        VARCHAR(20)   NOT NULL,
  email        VARCHAR(120)  NULL,
  created_at   DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,
  CONSTRAINT pk_customer        PRIMARY KEY (customer_id),
  CONSTRAINT uq_customer_phone  UNIQUE (phone),
  CONSTRAINT uq_customer_email  UNIQUE (email)
) ENGINE = InnoDB;

-- -----------------------------------------------------------------------------
-- EMPLOYEE: service coordinators and technicians (FR-02)
-- (employee_id, role) is unique so that other tables can reference
-- "an employee WITH a given role" through a composite foreign key.
-- -----------------------------------------------------------------------------
CREATE TABLE employee (
  employee_id  INT UNSIGNED  NOT NULL AUTO_INCREMENT,
  full_name    VARCHAR(100)  NOT NULL,
  email        VARCHAR(120)  NOT NULL,
  role         VARCHAR(12)   NOT NULL,
  CONSTRAINT pk_employee          PRIMARY KEY (employee_id),
  CONSTRAINT uq_employee_email    UNIQUE (email),
  CONSTRAINT uq_employee_id_role  UNIQUE (employee_id, role),
  CONSTRAINT chk_employee_role    CHECK (role IN ('COORDINATOR', 'TECHNICIAN'))
) ENGINE = InnoDB;

-- -----------------------------------------------------------------------------
-- DEVICE: faulty device owned by a customer (FR-01)
-- -----------------------------------------------------------------------------
CREATE TABLE device (
  device_id      INT UNSIGNED  NOT NULL AUTO_INCREMENT,
  customer_id    INT UNSIGNED  NOT NULL,
  device_type    VARCHAR(30)   NOT NULL,
  brand          VARCHAR(50)   NOT NULL,
  model          VARCHAR(50)   NOT NULL,
  serial_number  VARCHAR(60)   NOT NULL,
  CONSTRAINT pk_device         PRIMARY KEY (device_id),
  CONSTRAINT uq_device_serial  UNIQUE (serial_number),
  CONSTRAINT fk_device_customer FOREIGN KEY (customer_id)
    REFERENCES customer (customer_id)
) ENGINE = InnoDB;

-- -----------------------------------------------------------------------------
-- SERVICE_REQUEST: one repair case for one device (FR-01, FR-02, FR-05, FR-07)
-- Status model: NEW -> ASSIGNED -> QUOTED -> IN_REPAIR -> REPAIRED -> RETURNED
--                                    \-> CLOSED_NO_REPAIR (quote declined)
-- Open statuses  : NEW, ASSIGNED, QUOTED, IN_REPAIR, REPAIRED
-- Closed statuses: RETURNED, CLOSED_NO_REPAIR
-- coordinator_role / technician_role are fixed by CHECK and, together with the
-- composite foreign keys, guarantee that only a COORDINATOR can assign and only
-- a TECHNICIAN can be assigned (review finding TR-02).
-- -----------------------------------------------------------------------------
CREATE TABLE service_request (
  request_id           INT UNSIGNED  NOT NULL AUTO_INCREMENT,
  device_id            INT UNSIGNED  NOT NULL,
  problem_description  VARCHAR(500)  NOT NULL,
  status               VARCHAR(16)   NOT NULL DEFAULT 'NEW',
  coordinator_id       INT UNSIGNED  NULL,
  coordinator_role     VARCHAR(12)   NOT NULL DEFAULT 'COORDINATOR',
  technician_id        INT UNSIGNED  NULL,
  technician_role      VARCHAR(12)   NOT NULL DEFAULT 'TECHNICIAN',
  opened_at            DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,
  assigned_at          DATETIME      NULL,
  closed_at            DATETIME      NULL,
  CONSTRAINT pk_service_request PRIMARY KEY (request_id),
  CONSTRAINT fk_request_device FOREIGN KEY (device_id)
    REFERENCES device (device_id),
  CONSTRAINT fk_request_coordinator FOREIGN KEY (coordinator_id, coordinator_role)
    REFERENCES employee (employee_id, role),
  CONSTRAINT fk_request_technician FOREIGN KEY (technician_id, technician_role)
    REFERENCES employee (employee_id, role),
  CONSTRAINT chk_request_status CHECK (status IN
    ('NEW', 'ASSIGNED', 'QUOTED', 'IN_REPAIR', 'REPAIRED', 'RETURNED', 'CLOSED_NO_REPAIR')),
  CONSTRAINT chk_request_problem  CHECK (CHAR_LENGTH(TRIM(problem_description)) > 0),
  CONSTRAINT chk_coordinator_role CHECK (coordinator_role = 'COORDINATOR'),
  CONSTRAINT chk_technician_role  CHECK (technician_role = 'TECHNICIAN'),
  -- NEW requests have no assignment; every other status has a technician,
  -- the assigning coordinator and the assignment time.
  CONSTRAINT chk_request_assignment CHECK (
       (status = 'NEW' AND technician_id IS NULL AND coordinator_id IS NULL AND assigned_at IS NULL)
    OR (status <> 'NEW' AND technician_id IS NOT NULL AND coordinator_id IS NOT NULL AND assigned_at IS NOT NULL)),
  -- closed_at is filled exactly when the request is closed.
  CONSTRAINT chk_request_closed CHECK (
    (status IN ('RETURNED', 'CLOSED_NO_REPAIR')) = (closed_at IS NOT NULL)),
  CONSTRAINT chk_request_assigned_time CHECK (assigned_at IS NULL OR assigned_at >= opened_at),
  CONSTRAINT chk_request_closed_time   CHECK (closed_at IS NULL OR closed_at >= opened_at),
  INDEX idx_request_technician_status (technician_id, status, opened_at)   -- query 1 (NFR-02)
) ENGINE = InnoDB;

-- -----------------------------------------------------------------------------
-- QUOTE: technician's inspection result and price, customer decision (FR-03, FR-04)
-- One quote per request (uq_quote_request). (quote_id, decision) is unique so that
-- REPAIR can reference "this quote AND it is ACCEPTED".
-- -----------------------------------------------------------------------------
CREATE TABLE quote (
  quote_id          INT UNSIGNED   NOT NULL AUTO_INCREMENT,
  request_id        INT UNSIGNED   NOT NULL,
  inspection_notes  VARCHAR(500)   NOT NULL,
  labor_cost        DECIMAL(10,2)  NOT NULL,
  parts_cost        DECIMAL(10,2)  NOT NULL,
  total_amount      DECIMAL(10,2)  GENERATED ALWAYS AS (labor_cost + parts_cost) STORED,
  decision          VARCHAR(8)     NOT NULL DEFAULT 'PENDING',
  quoted_at         DATETIME       NOT NULL DEFAULT CURRENT_TIMESTAMP,
  decided_at        DATETIME       NULL,
  CONSTRAINT pk_quote              PRIMARY KEY (quote_id),
  CONSTRAINT uq_quote_request      UNIQUE (request_id),
  CONSTRAINT uq_quote_id_decision  UNIQUE (quote_id, decision),
  CONSTRAINT fk_quote_request FOREIGN KEY (request_id)
    REFERENCES service_request (request_id),
  CONSTRAINT chk_quote_labor     CHECK (labor_cost >= 0),
  CONSTRAINT chk_quote_parts     CHECK (parts_cost >= 0),
  CONSTRAINT chk_quote_decision  CHECK (decision IN ('PENDING', 'ACCEPTED', 'DECLINED')),
  -- A decision time exists exactly when the customer has decided.
  CONSTRAINT chk_quote_decided   CHECK ((decision = 'PENDING') = (decided_at IS NULL)),
  CONSTRAINT chk_quote_time      CHECK (decided_at IS NULL OR decided_at >= quoted_at),
  INDEX idx_quote_decision (decision, quoted_at)                            -- query 2 (NFR-02)
) ENGINE = InnoDB;

-- -----------------------------------------------------------------------------
-- REPAIR: repair work for an ACCEPTED quote (FR-06, FR-07)
-- quote_decision is fixed to 'ACCEPTED' by CHECK and is part of the foreign key,
-- so a repair can only point to a quote whose decision is ACCEPTED. The foreign
-- key uses the default RESTRICT behaviour, so that quote's decision can no longer
-- change once a repair exists (review finding TR-01).
-- -----------------------------------------------------------------------------
CREATE TABLE repair (
  repair_id       INT UNSIGNED  NOT NULL AUTO_INCREMENT,
  quote_id        INT UNSIGNED  NOT NULL,
  quote_decision  VARCHAR(8)    NOT NULL DEFAULT 'ACCEPTED',
  started_at      DATETIME      NOT NULL,
  completed_at    DATETIME      NULL,
  work_notes      VARCHAR(500)  NULL,
  CONSTRAINT pk_repair        PRIMARY KEY (repair_id),
  CONSTRAINT uq_repair_quote  UNIQUE (quote_id),
  CONSTRAINT fk_repair_accepted_quote FOREIGN KEY (quote_id, quote_decision)
    REFERENCES quote (quote_id, decision),   -- default action = RESTRICT / NO ACTION
  CONSTRAINT chk_repair_accepted  CHECK (quote_decision = 'ACCEPTED'),
  CONSTRAINT chk_repair_time      CHECK (completed_at IS NULL OR completed_at >= started_at)
) ENGINE = InnoDB;

-- -----------------------------------------------------------------------------
-- ALERT_RULE (final exam, new module - Option 3 rule-based alerts, FR-09..FR-11)
-- One row per rule. threshold_days is the limit in calendar days; alerts are
-- computed from the current QUOTE / REPAIR data, they are not stored.
-- -----------------------------------------------------------------------------
CREATE TABLE alert_rule (
  rule_code       VARCHAR(30)       NOT NULL,
  description     VARCHAR(200)      NOT NULL,
  threshold_days  TINYINT UNSIGNED  NOT NULL,
  is_active       BOOLEAN           NOT NULL DEFAULT TRUE,
  updated_at      DATETIME          NULL,
  updated_by      INT UNSIGNED      NULL,
  CONSTRAINT pk_alert_rule            PRIMARY KEY (rule_code),
  CONSTRAINT chk_alert_rule_code      CHECK (rule_code IN ('QUOTE_PENDING_TOO_LONG', 'REPAIR_TOO_LONG')),
  CONSTRAINT chk_alert_threshold      CHECK (threshold_days BETWEEN 1 AND 30),
  CONSTRAINT fk_alert_rule_updated_by FOREIGN KEY (updated_by) REFERENCES employee (employee_id)
) ENGINE = InnoDB;

-- -----------------------------------------------------------------------------
-- Final exam - fix of defect TSRT-47 (static review finding TR-02, test TC-11).
-- A BEFORE UPDATE trigger allows only the transitions of the status model and
-- checks the related QUOTE / REPAIR rows, so the status can no longer
-- contradict them. Valid transitions:
--   NEW -> ASSIGNED -> QUOTED -> IN_REPAIR -> REPAIRED -> RETURNED
--   QUOTED -> CLOSED_NO_REPAIR
-- Rows inserted by seed.sql are not affected (INSERT, not UPDATE).
-- -----------------------------------------------------------------------------
DELIMITER $$
CREATE TRIGGER trg_request_status_guard
BEFORE UPDATE ON service_request
FOR EACH ROW
BEGIN
  IF NEW.status <> OLD.status THEN
    IF NOT ((OLD.status = 'NEW'       AND NEW.status = 'ASSIGNED')
         OR (OLD.status = 'ASSIGNED'  AND NEW.status = 'QUOTED')
         OR (OLD.status = 'QUOTED'    AND NEW.status IN ('IN_REPAIR', 'CLOSED_NO_REPAIR'))
         OR (OLD.status = 'IN_REPAIR' AND NEW.status = 'REPAIRED')
         OR (OLD.status = 'REPAIRED'  AND NEW.status = 'RETURNED')) THEN
      SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Invalid status transition (status model, TSRT-47)';
    END IF;
    IF NEW.status = 'QUOTED'
       AND NOT EXISTS (SELECT 1 FROM quote WHERE request_id = NEW.request_id) THEN
      SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'QUOTED requires a quote (TSRT-47)';
    END IF;
    IF NEW.status = 'IN_REPAIR'
       AND NOT EXISTS (SELECT 1 FROM quote q JOIN repair r ON r.quote_id = q.quote_id
                        WHERE q.request_id = NEW.request_id AND q.decision = 'ACCEPTED') THEN
      SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'IN_REPAIR requires a repair of an ACCEPTED quote (TSRT-47)';
    END IF;
    IF NEW.status = 'CLOSED_NO_REPAIR'
       AND NOT EXISTS (SELECT 1 FROM quote WHERE request_id = NEW.request_id AND decision = 'DECLINED') THEN
      SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'CLOSED_NO_REPAIR requires a DECLINED quote (TSRT-47)';
    END IF;
    IF NEW.status = 'REPAIRED'
       AND NOT EXISTS (SELECT 1 FROM quote q JOIN repair r ON r.quote_id = q.quote_id
                        WHERE q.request_id = NEW.request_id AND r.completed_at IS NOT NULL) THEN
      SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'REPAIRED requires a completed repair (TSRT-47)';
    END IF;
  END IF;
END$$
DELIMITER ;
