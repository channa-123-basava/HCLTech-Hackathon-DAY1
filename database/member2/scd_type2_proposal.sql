-- ============================================================================
-- Slowly Changing Dimension Type 1 & Type 2 Examples on Dim_Customer
-- Database: Retail_Sales_DWH
-- ============================================================================

USE Retail_Sales_DWH;

-- ----------------------------------------------------------------------------
-- SCD TYPE 1 EXAMPLE (Overwrite non-historical attribute in place)
-- Use case: Correcting a customer's email address on the active row without
-- creating a new historical version.
-- ----------------------------------------------------------------------------
-- START TRANSACTION;
-- UPDATE Dim_Customer
-- SET email = 'divya31.updated@example.com'
-- WHERE customer_id = 'C0031'
--   AND is_current = 1;
-- COMMIT;

-- ----------------------------------------------------------------------------
-- SCD TYPE 2 STORED PROCEDURE (Preserve full historical location/name changes)
-- When a tracked attribute (customer_name, city, state) changes:
--   1. Expire the current active row (is_current = 0, effective_end_date = change_date - 1 day)
--   2. Insert a new current row (effective_start_date = change_date, effective_end_date = '9999-12-31', is_current = 1)
-- Historical Fact_Sales rows remain linked to the prior customer_key surrogate PK.
-- ----------------------------------------------------------------------------
DELIMITER $$

DROP PROCEDURE IF EXISTS sp_upsert_customer_scd2 $$

CREATE PROCEDURE sp_upsert_customer_scd2 (
    IN p_customer_id       VARCHAR(20),
    IN p_customer_name     VARCHAR(150),
    IN p_email             VARCHAR(255),
    IN p_city              VARCHAR(100),
    IN p_state             VARCHAR(100),
    IN p_registration_date DATE,
    IN p_effective_date    DATE
)
BEGIN
    DECLARE v_existing_key   INT DEFAULT NULL;
    DECLARE v_existing_name  VARCHAR(150);
    DECLARE v_existing_email VARCHAR(255);
    DECLARE v_existing_city  VARCHAR(100);
    DECLARE v_existing_state VARCHAR(100);
    DECLARE v_existing_start DATE;

    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        ROLLBACK;
        RESIGNAL;
    END;

    START TRANSACTION;

    SELECT
        customer_key,
        customer_name,
        email,
        city,
        state,
        effective_start_date
    INTO
        v_existing_key,
        v_existing_name,
        v_existing_email,
        v_existing_city,
        v_existing_state,
        v_existing_start
    FROM Dim_Customer
    WHERE customer_id = p_customer_id
      AND is_current = 1
    LIMIT 1
    FOR UPDATE;

    IF v_existing_key IS NULL THEN
        -- Brand-new customer: insert initial Type 2 row
        INSERT INTO Dim_Customer (
            customer_id,
            customer_name,
            email,
            city,
            state,
            registration_date,
            effective_start_date,
            effective_end_date,
            is_current
        )
        VALUES (
            p_customer_id,
            p_customer_name,
            p_email,
            p_city,
            p_state,
            p_registration_date,
            COALESCE(p_effective_date, p_registration_date),
            DATE('9999-12-31'),
            1
        );
    ELSEIF (
        v_existing_name <> p_customer_name
        OR v_existing_city <> p_city
        OR v_existing_state <> p_state
    ) THEN
        -- Tracked Type 2 attribute changed: close prior row and insert new active version
        IF p_effective_date <= v_existing_start THEN
            SIGNAL SQLSTATE '45000'
                SET MESSAGE_TEXT = 'effective_date must be later than current effective_start_date for SCD Type 2 version.';
        END IF;

        UPDATE Dim_Customer
        SET effective_end_date = DATE_SUB(p_effective_date, INTERVAL 1 DAY),
            is_current = 0
        WHERE customer_key = v_existing_key;

        INSERT INTO Dim_Customer (
            customer_id,
            customer_name,
            email,
            city,
            state,
            registration_date,
            effective_start_date,
            effective_end_date,
            is_current
        )
        VALUES (
            p_customer_id,
            p_customer_name,
            p_email,
            p_city,
            p_state,
            p_registration_date,
            p_effective_date,
            DATE('9999-12-31'),
            1
        );
    ELSEIF NOT (v_existing_email <=> p_email) THEN
        -- Non-tracked email changed only: apply SCD Type 1 in-place update
        UPDATE Dim_Customer
        SET email = p_email
        WHERE customer_key = v_existing_key;
    END IF;

    COMMIT;
END $$

DELIMITER ;

-- Verification query to inspect historical and current versions for a customer
-- SELECT customer_key, customer_id, customer_name, city, state,
--        effective_start_date, effective_end_date, is_current
-- FROM Dim_Customer
-- WHERE customer_id = 'C0001'
-- ORDER BY effective_start_date;
