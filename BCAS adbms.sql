- Banking Company Accounting System (BCAS) - MySQL Database Script
-- Based on the BCAS proposal: branches, employees, customers,
-- accounts, transactions, investments and CIBIL scores.
-- ==========================================================

-- ==========================================================
-- SECTION A: ADMIN ACCESS CONTROL
-- ==========================================================
CREATE DATABASE IF NOT EXISTS BCAS_DB;
USE BCAS_DB;

-- Optional: restrict database access to the designated admin user.
-- Run this script as a MySQL root/admin user.
CREATE TABLE IF NOT EXISTS admin_users (
    admin_id INT PRIMARY KEY AUTO_INCREMENT,
    username VARCHAR(30) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(20) NOT NULL DEFAULT 'ADMIN',
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    last_login DATETIME NULL,
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

INSERT INTO admin_users (username, password_hash, role, is_active)
VALUES ('bcas_admin', '$2y$10$Fx2u8Jf1QjS61q07tVQ0yekjS2xM4Gj4MOQ3k0wS3sKfJKBbxy3k3u', 'ADMIN', TRUE)
ON DUPLICATE KEY UPDATE username = username;

-- Provision the application's bcas_admin MySQL account separately with a
-- unique password and only the BCAS_DB data privileges it needs.
-- ==========================================================
-- SECTION B: DATA MODEL AND DDL
-- ==========================================================
-- BRANCH table
CREATE TABLE IF NOT EXISTS BRANCH (
    branch_id INT PRIMARY KEY AUTO_INCREMENT,
    branch_name VARCHAR(80) NOT NULL,
    ifsc_code VARCHAR(15) NOT NULL UNIQUE,
    city VARCHAR(60) NOT NULL,
    contact_no VARCHAR(15) NULL
);

-- EMPLOYEE table
CREATE TABLE IF NOT EXISTS EMPLOYEE (
    employee_id INT PRIMARY KEY AUTO_INCREMENT,
    branch_id INT NOT NULL,
    employee_name VARCHAR(80) NOT NULL,
    designation VARCHAR(50) NOT NULL,
    salary DECIMAL(10,2) NOT NULL CHECK (salary >= 0),
    contact_no VARCHAR(15) NULL,
    CONSTRAINT fk_employee_branch FOREIGN KEY (branch_id) REFERENCES BRANCH(branch_id)
    ON UPDATE CASCADE ON DELETE RESTRICT
);

-- CUSTOMER table
CREATE TABLE IF NOT EXISTS CUSTOMER (
    customer_id INT PRIMARY KEY AUTO_INCREMENT,
    customer_name VARCHAR(80) NOT NULL,
    address VARCHAR(120) NOT NULL,
    phone VARCHAR(15) NULL,
    email VARCHAR(80) NOT NULL UNIQUE,
    kyc_status ENUM('Pending','Verified','Rejected') NOT NULL DEFAULT 'Pending'
);

-- ACCOUNT table
CREATE TABLE IF NOT EXISTS ACCOUNT (
    account_id BIGINT PRIMARY KEY AUTO_INCREMENT,
    customer_id INT NOT NULL,
    branch_id INT NOT NULL,
    account_type VARCHAR(20) NOT NULL,
    balance DECIMAL(12,2) NOT NULL DEFAULT 0.00 CHECK (balance >= 0),
    opened_date DATE NOT NULL,
    account_status ENUM('Active','Dormant','Closed') NOT NULL DEFAULT 'Active',
    CONSTRAINT fk_account_customer FOREIGN KEY (customer_id) REFERENCES CUSTOMER(customer_id)
    ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT fk_account_branch FOREIGN KEY (branch_id) REFERENCES BRANCH(branch_id)
    ON UPDATE CASCADE ON DELETE RESTRICT
);

-- TRANSACTION table
CREATE TABLE IF NOT EXISTS `TRANSACTION` (
    transaction_id BIGINT PRIMARY KEY AUTO_INCREMENT,
    account_id BIGINT NOT NULL,
    transaction_type VARCHAR(20) NOT NULL CHECK (transaction_type IN ('Deposit','Withdrawal')),
    amount DECIMAL(12,2) NOT NULL CHECK (amount > 0),
    transaction_date DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    balance_after DECIMAL(12,2) NOT NULL,
    CONSTRAINT fk_transaction_account FOREIGN KEY (account_id) REFERENCES ACCOUNT(account_id)
    ON UPDATE CASCADE ON DELETE RESTRICT
);

-- INVESTMENT table
CREATE TABLE IF NOT EXISTS INVESTMENT (
    investment_id INT PRIMARY KEY AUTO_INCREMENT,
    customer_id INT NOT NULL,
    account_id BIGINT NOT NULL,
    investment_type VARCHAR(40) NOT NULL,
    invested_amount DECIMAL(12,2) NOT NULL CHECK (invested_amount > 0),
    interest_rate DECIMAL(5,2) NOT NULL DEFAULT 0.00,
    start_date DATE NOT NULL,
    maturity_date DATE NOT NULL,
    maturity_amount DECIMAL(12,2) NOT NULL CHECK (maturity_amount >= 0),
    investment_status ENUM('Active','Matured','Closed') NULL,
    remarks VARCHAR(100) NULL,
    CONSTRAINT fk_investment_customer FOREIGN KEY (customer_id) REFERENCES CUSTOMER(customer_id)
    ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT fk_investment_account FOREIGN KEY (account_id) REFERENCES ACCOUNT(account_id)
    ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT chk_investment_dates CHECK (maturity_date >= start_date)
);

-- CIBIL_SCORE table
CREATE TABLE IF NOT EXISTS CIBIL_SCORE (
    score_id INT PRIMARY KEY AUTO_INCREMENT,
    customer_id INT NOT NULL,
    cibil_score SMALLINT NOT NULL CHECK (cibil_score BETWEEN 300 AND 900),
    score_date DATE NOT NULL,
    score_band ENUM('Poor','Fair','Good','Excellent') NOT NULL,
    remarks VARCHAR(100) NULL,
    CONSTRAINT fk_cibil_customer FOREIGN KEY (customer_id) REFERENCES CUSTOMER(customer_id)
    ON UPDATE CASCADE ON DELETE RESTRICT,
    CONSTRAINT uq_customer_score_date UNIQUE (customer_id, score_date)
);

-- Performance indexes for repeat queries
CREATE INDEX idx_account_customer_id ON ACCOUNT(customer_id);
CREATE INDEX idx_account_branch_id ON ACCOUNT(branch_id);
CREATE INDEX idx_transaction_account_id ON `TRANSACTION`(account_id, transaction_date);
CREATE INDEX idx_investment_customer_id ON INVESTMENT(customer_id, investment_status);
CREATE INDEX idx_cibil_customer_id ON CIBIL_SCORE(customer_id, score_date);

-- ==========================================================
-- SECTION C: SAMPLE DATASET (SELF-CREATED)
-- ==========================================================
INSERT INTO BRANCH (branch_name, ifsc_code, city, contact_no) VALUES
('Main Branch', 'SBIN0001001', 'Mumbai', '022-23450001'),
('Central Branch', 'SBIN0002002', 'Delhi', '011-23450002'),
('City Hub', 'SBIN0003003', 'Bengaluru', '080-23450003');

INSERT INTO EMPLOYEE (branch_id, employee_name, designation, salary, contact_no) VALUES
(1, 'Asha Rao', 'Branch Manager', 95000.00, '9876500001'),
(1, 'Prakash Nair', 'Relationship Manager', 78000.00, '9876500002'),
(2, 'Rohit Sharma', 'Operations Officer', 72000.00, '9876500003'),
(2, 'Neha Verma', 'Loan Officer', 68000.00, '9876500004'),
(3, 'Vikram Iyer', 'Branch Manager', 91000.00, '9876500005');

INSERT INTO CUSTOMER (customer_name, address, phone, email, kyc_status) VALUES
('Ananya Patel', '34, Banjara Hills, Hyderabad', '9876501001', 'ananya.patel@email.com', 'Verified'),
('Rakesh Kumar', '12, Gulmohar Road, Pune', '9876501002', 'rakesh.kumar@email.com', 'Verified'),
('Meera Singh', '8, MG Road, Kolkata', '9876501003', 'meera.singh@email.com', 'Pending'),
('Arjun Nair', '21, Whitefield, Bengaluru', '9876501004', 'arjun.nair@email.com', 'Verified'),
('Sneha Das', '5, Park Street, Chennai', '9876501005', 'sneha.das@email.com', 'Verified');

INSERT INTO ACCOUNT (customer_id, branch_id, account_type, balance, opened_date, account_status) VALUES
(1, 1, 'Savings', 230000.00, '2022-02-10', 'Active'),
(2, 2, 'Current', 185000.00, '2021-11-05', 'Active'),
(3, 3, 'Savings', 96000.00, '2023-04-22', 'Dormant'),
(4, 3, 'Savings', 320000.00, '2022-08-19', 'Active'),
(5, 1, 'Fixed Deposit', 140000.00, '2020-06-14', 'Active');

INSERT INTO `TRANSACTION` (account_id, transaction_type, amount, transaction_date, balance_after) VALUES
(1, 'Deposit', 50000.00, '2025-01-08 10:15:00', 280000.00),
(1, 'Withdrawal', 25000.00, '2025-02-12 14:24:00', 255000.00),
(2, 'Deposit', 30000.00, '2025-03-01 09:05:00', 215000.00),
(2, 'Withdrawal', 15000.00, '2025-03-06 12:00:00', 200000.00),
(3, 'Deposit', 20000.00, '2025-04-02 08:50:00', 116000.00),
(4, 'Deposit', 120000.00, '2025-04-19 15:30:00', 440000.00),
(4, 'Withdrawal', 40000.00, '2025-05-11 11:15:00', 400000.00),
(5, 'Deposit', 60000.00, '2025-01-18 13:45:00', 200000.00);

-- Update account balances to match the latest transaction state.
UPDATE ACCOUNT SET balance = 255000.00 WHERE account_id = 1;
UPDATE ACCOUNT SET balance = 200000.00 WHERE account_id = 2;
UPDATE ACCOUNT SET balance = 116000.00 WHERE account_id = 3;
UPDATE ACCOUNT SET balance = 400000.00 WHERE account_id = 4;
UPDATE ACCOUNT SET balance = 200000.00 WHERE account_id = 5;

INSERT INTO INVESTMENT (customer_id, account_id, investment_type, invested_amount, interest_rate, start_date, maturity_date, maturity_amount, investment_status, remarks) VALUES
(1, 1, 'Mutual Fund', 150000.00, 8.50, '2024-01-05', '2026-01-05', 180000.00, 'Active', 'Diversified growth investment'),
(2, 2, 'Fixed Deposit', 80000.00, 7.25, '2024-03-01', '2025-03-01', 86000.00, 'Matured', 'Auto-renewed'),
(3, 3, 'Recurring Deposit', 50000.00, 6.75, '2025-01-10', '2027-01-10', 61000.00, NULL, NULL),
(4, 4, 'Equity Mutual Fund', 120000.00, 9.00, '2024-06-15', '2027-06-15', 168000.00, 'Active', NULL),
(5, 5, 'PPF', 100000.00, 7.10, '2023-02-10', '2033-02-10', 175000.00, 'Active', 'Long-term planning');

INSERT INTO CIBIL_SCORE (customer_id, cibil_score, score_date, score_band, remarks) VALUES
(1, 760, '2024-01-05', 'Excellent', 'Strong repayment history'),
(2, 680, '2024-02-10', 'Good', 'Stable income profile'),
(3, 490, '2024-04-22', 'Poor', 'Needs credit improvement'),
(4, 710, '2024-07-18', 'Good', 'Healthy credit profile'),
(5, 820, '2024-09-07', 'Excellent', 'Very low default risk'),
(1, 790, '2025-02-12', 'Excellent', 'Improved score after repayment');

-- ==========================================================
-- SECTION D: DML OPERATIONS
-- ==========================================================
-- Example: Update customer KYC status
UPDATE CUSTOMER
SET kyc_status = 'Verified'
WHERE customer_id = 3 AND email = 'meera.singh@email.com';

-- Example: Change investment status after maturity
UPDATE INVESTMENT
SET investment_status = 'Matured', remarks = 'Maturity completed'
WHERE investment_id = 2;

-- Example: Insert a new account for a customer.
INSERT INTO ACCOUNT (customer_id, branch_id, account_type, balance, opened_date, account_status)
VALUES (2, 1, 'Savings', 0.00, '2025-05-30', 'Active');

-- NULL handling example: investment_status may remain NULL until approval.
INSERT INTO INVESTMENT (customer_id, account_id, investment_type, invested_amount, interest_rate, start_date, maturity_date, maturity_amount, investment_status, remarks)
VALUES (3, 6, 'Gold Fund', 20000.00, 5.50, '2025-06-01', '2027-06-01', 24000.00, NULL, NULL);

-- Query examples with NULL handling
SELECT *
FROM INVESTMENT
WHERE investment_status IS NULL
ORDER BY start_date;

SELECT *
FROM CIBIL_SCORE
WHERE remarks IS NULL
ORDER BY score_date;

-- ==========================================================
-- SECTION E: BASIC QUERIES USING SELECT, WHERE, ORDER BY, AGGREGATES
-- ==========================================================
-- 1) Active accounts with highest balance
SELECT
    a.account_id,
    c.customer_name,
    a.account_type,
    a.balance
FROM ACCOUNT a
JOIN CUSTOMER c ON c.customer_id = a.customer_id
WHERE a.account_status = 'Active'
ORDER BY a.balance DESC;

-- 2) Transactions in recent date range
SELECT *
FROM `TRANSACTION`
WHERE transaction_date >= '2025-03-01'
ORDER BY transaction_date DESC;

-- 3) Investments by status
SELECT investment_status, COUNT(*) AS investment_count, SUM(invested_amount) AS total_invested
FROM INVESTMENT
GROUP BY investment_status
ORDER BY total_invested DESC;

-- 4) Average account balance
SELECT AVG(balance) AS avg_account_balance
FROM ACCOUNT;

-- 5) Average CIBIL score
SELECT AVG(cibil_score) AS avg_cibil_score
FROM CIBIL_SCORE;

-- 6) Total investment by type
SELECT investment_type, SUM(invested_amount) AS total_amount
FROM INVESTMENT
GROUP BY investment_type
ORDER BY total_amount DESC;

-- 7) Branch-wise employee count
SELECT b.branch_name, COUNT(e.employee_id) AS employee_count
FROM BRANCH b
LEFT JOIN EMPLOYEE e ON e.branch_id = b.branch_id
GROUP BY b.branch_name
ORDER BY employee_count DESC;

-- ==========================================================
-- SECTION F: JOINS AND NESTED SUBQUERIES
-- ==========================================================
-- 1) Customer + Account details
SELECT
    c.customer_id,
    c.customer_name,
    a.account_id,
    a.account_type,
    a.balance,
    b.branch_name
FROM CUSTOMER c
JOIN ACCOUNT a ON a.customer_id = c.customer_id
JOIN BRANCH b ON b.branch_id = a.branch_id
ORDER BY c.customer_name;

-- 2) Account + Transaction + Branch report
SELECT
    b.branch_name,
    c.customer_name,
    a.account_id,
    t.transaction_type,
    t.amount,
    t.transaction_date,
    t.balance_after
FROM `TRANSACTION` t
JOIN ACCOUNT a ON a.account_id = t.account_id
JOIN CUSTOMER c ON c.customer_id = a.customer_id
JOIN BRANCH b ON b.branch_id = a.branch_id
ORDER BY b.branch_name, t.transaction_date;

-- 3) Customer + Investment + Account summary
SELECT
    c.customer_name,
    a.account_id,
    i.investment_type,
    i.invested_amount,
    i.interest_rate,
    i.investment_status
FROM CUSTOMER c
JOIN INVESTMENT i ON i.customer_id = c.customer_id
JOIN ACCOUNT a ON a.account_id = i.account_id
ORDER BY c.customer_name, i.investment_type;

-- 4) Latest CIBIL score for each customer with their investments
SELECT
    c.customer_name,
    cs.cibil_score,
    cs.score_date,
    i.investment_type,
    i.invested_amount
FROM CUSTOMER c
JOIN CIBIL_SCORE cs ON cs.customer_id = c.customer_id
JOIN INVESTMENT i ON i.customer_id = c.customer_id
WHERE cs.score_date = (
    SELECT MAX(cs2.score_date)
    FROM CIBIL_SCORE cs2
    WHERE cs2.customer_id = c.customer_id
)
ORDER BY c.customer_name;

-- 5) Accounts whose balance is above the average balance
SELECT a.account_id, c.customer_name, a.balance
FROM ACCOUNT a
JOIN CUSTOMER c ON c.customer_id = a.customer_id
WHERE a.balance > (
    SELECT AVG(balance)
    FROM ACCOUNT
)
ORDER BY a.balance DESC;

-- 6) Customers whose total investment is above the overall average investment
SELECT c.customer_name, SUM(i.invested_amount) AS total_investment
FROM CUSTOMER c
JOIN INVESTMENT i ON i.customer_id = c.customer_id
GROUP BY c.customer_name
HAVING SUM(i.invested_amount) > (
    SELECT AVG(total_investment)
    FROM (
        SELECT SUM(inv.invested_amount) AS total_investment
        FROM INVESTMENT inv
        GROUP BY inv.customer_id
    ) t
)
ORDER BY total_investment DESC;

-- 7) Customers whose latest CIBIL score is above the average score
SELECT c.customer_name, cs.cibil_score, cs.score_date
FROM CUSTOMER c
JOIN CIBIL_SCORE cs ON cs.customer_id = c.customer_id
WHERE cs.score_date = (
    SELECT MAX(cs2.score_date)
    FROM CIBIL_SCORE cs2
    WHERE cs2.customer_id = c.customer_id
)
AND cs.cibil_score > (
    SELECT AVG(cibil_score)
    FROM CIBIL_SCORE
)
ORDER BY cs.cibil_score DESC;

-- ==========================================================
-- SECTION G: VIEW FOR REUSABLE QUERY
-- ==========================================================
CREATE OR REPLACE VIEW Account_Statement_Summary AS
SELECT
    a.account_id,
    c.customer_name,
    t.transaction_type,
    t.amount,
    t.balance_after,
    t.transaction_date
FROM `TRANSACTION` t
JOIN ACCOUNT a ON a.account_id = t.account_id
JOIN CUSTOMER c ON c.customer_id = a.customer_id;

SELECT *
FROM Account_Statement_Summary
ORDER BY account_id, transaction_date;

-- Additional reusable view for customer investment overview
CREATE OR REPLACE VIEW Customer_Investment_Overview AS
SELECT
    c.customer_id,
    c.customer_name,
    investment_summary.total_investment,
    investment_summary.avg_interest_rate,
    latest_score.cibil_score AS latest_cibil_score
FROM CUSTOMER c
LEFT JOIN (
    SELECT customer_id, SUM(invested_amount) AS total_investment,
           AVG(interest_rate) AS avg_interest_rate
    FROM INVESTMENT
    GROUP BY customer_id
) investment_summary ON investment_summary.customer_id = c.customer_id
LEFT JOIN (
    SELECT cs.customer_id, cs.cibil_score
    FROM CIBIL_SCORE cs
    JOIN (
        SELECT customer_id, MAX(score_date) AS latest_score_date
        FROM CIBIL_SCORE
        GROUP BY customer_id
    ) score_dates
      ON score_dates.customer_id = cs.customer_id
     AND score_dates.latest_score_date = cs.score_date
) latest_score ON latest_score.customer_id = c.customer_id;

SELECT *
FROM Customer_Investment_Overview
ORDER BY total_investment DESC;

-- ==========================================================
-- SECTION H: QUERY EXECUTION AND OPTIMIZATION
-- ==========================================================
EXPLAIN
SELECT
    c.customer_id,
    c.customer_name,
    a.account_id,
    t.transaction_type,
    t.amount,
    t.balance_after
FROM CUSTOMER c
JOIN ACCOUNT a ON a.customer_id = c.customer_id
JOIN `TRANSACTION` t ON t.account_id = a.account_id
WHERE c.customer_id = 1;

-- ==========================================================
-- SECTION I: FUNCTION AND PROCEDURE FOR REPEATED TASKS
-- ==========================================================
DELIMITER $$

CREATE FUNCTION GetAccountBalance(p_account_id BIGINT)
RETURNS DECIMAL(12,2)
NOT DETERMINISTIC
READS SQL DATA
BEGIN
    DECLARE v_balance DECIMAL(12,2);

    SELECT MAX(balance)
    INTO v_balance
    FROM ACCOUNT
    WHERE account_id = p_account_id;

    RETURN v_balance;
END$$

-- The procedure handles a new transaction and updates account balance atomically.
CREATE PROCEDURE AddTransaction(
    IN p_account_id BIGINT,
    IN p_transaction_type VARCHAR(20),
    IN p_amount DECIMAL(12,2)
)
BEGIN
    DECLARE v_current_balance DECIMAL(12,2);
    DECLARE v_new_balance DECIMAL(12,2);

    DECLARE EXIT HANDLER FOR SQLEXCEPTION
    BEGIN
        ROLLBACK;
        RESIGNAL;
    END;

    START TRANSACTION;

    SELECT balance INTO v_current_balance
    FROM ACCOUNT
    WHERE account_id = p_account_id
    FOR UPDATE;

    IF v_current_balance IS NULL THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Account does not exist';
    END IF;

    IF p_transaction_type NOT IN ('Deposit', 'Withdrawal') THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Transaction type must be Deposit or Withdrawal';
    END IF;

    IF p_amount <= 0 THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Amount must be greater than zero';
    END IF;

    IF p_transaction_type = 'Withdrawal' AND v_current_balance < p_amount THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Insufficient funds for withdrawal';
    END IF;

    SET v_new_balance = CASE
        WHEN p_transaction_type = 'Deposit' THEN v_current_balance + p_amount
        ELSE v_current_balance - p_amount
    END;

    INSERT INTO `TRANSACTION` (account_id, transaction_type, amount, transaction_date, balance_after)
    VALUES (p_account_id, p_transaction_type, p_amount, NOW(), v_new_balance);

    UPDATE ACCOUNT
    SET balance = v_new_balance
    WHERE account_id = p_account_id;

    COMMIT;
END$$

DELIMITER ;

-- Example function use
SELECT GetAccountBalance(1) AS current_balance_for_account_1;

-- Example procedure use
CALL AddTransaction(1, 'Deposit', 25000.00);
CALL AddTransaction(2, 'Withdrawal', 2000.00);

-- ==========================================================
-- SECTION J: TRANSACTION HANDLING, ATOMICITY, SAVEPOINTS, CONCURRENCY
-- ==========================================================
-- Atomicity Scenario 1: Successful transaction with SAVEPOINT
START TRANSACTION;
SAVEPOINT before_transfer;
INSERT INTO `TRANSACTION` (account_id, transaction_type, amount, transaction_date, balance_after)
VALUES (4, 'Withdrawal', 5000.00, NOW(), 395000.00);
UPDATE ACCOUNT SET balance = 395000.00 WHERE account_id = 4;
COMMIT;

-- Atomicity Scenario 2: Failed transaction is rolled back.
START TRANSACTION;
SAVEPOINT before_failed_update;
INSERT INTO `TRANSACTION` (account_id, transaction_type, amount, transaction_date, balance_after)
VALUES (1, 'Withdrawal', 500000.00, NOW(), 0.00);
UPDATE ACCOUNT SET balance = 0.00 WHERE account_id = 1;
-- Simulate a failure in the application layer or validation step.
ROLLBACK TO SAVEPOINT before_failed_update;
ROLLBACK;

-- Concurrency awareness example:
-- Using FOR UPDATE ensures the account row is locked while checking sufficient funds.
-- This prevents a lost update when two transactions hit the same account concurrently.
SELECT balance
FROM ACCOUNT
WHERE account_id = 2
FOR UPDATE;

-- Example of a transaction checking balance before a withdrawal.
START TRANSACTION;
SELECT balance
FROM ACCOUNT
WHERE account_id = 2
FOR UPDATE;

-- If balance >= withdrawal amount then continue; otherwise ROLLBACK.
-- This prevents two users from spending the same balance simultaneously.
ROLLBACK;

-- ==========================================================
-- SECTION K: DATA INTEGRITY VALIDATION
-- ==========================================================
-- 1) Missing foreign keys check
SELECT 'ACCOUNT missing CUSTOMER' AS validation_check, COUNT(*) AS issue_count
FROM ACCOUNT a
LEFT JOIN CUSTOMER c ON c.customer_id = a.customer_id
WHERE c.customer_id IS NULL
UNION ALL
SELECT 'ACCOUNT missing BRANCH', COUNT(*)
FROM ACCOUNT a
LEFT JOIN BRANCH b ON b.branch_id = a.branch_id
WHERE b.branch_id IS NULL
UNION ALL
SELECT 'TRANSACTION missing ACCOUNT', COUNT(*)
FROM `TRANSACTION` t
LEFT JOIN ACCOUNT a ON a.account_id = t.account_id
WHERE a.account_id IS NULL
UNION ALL
SELECT 'INVESTMENT missing CUSTOMER', COUNT(*)
FROM INVESTMENT i
LEFT JOIN CUSTOMER c ON c.customer_id = i.customer_id
WHERE c.customer_id IS NULL
UNION ALL
SELECT 'INVESTMENT missing ACCOUNT', COUNT(*)
FROM INVESTMENT i
LEFT JOIN ACCOUNT a ON a.account_id = i.account_id
WHERE a.account_id IS NULL
UNION ALL
SELECT 'CIBIL missing CUSTOMER', COUNT(*)
FROM CIBIL_SCORE cs
LEFT JOIN CUSTOMER c ON c.customer_id = cs.customer_id
WHERE c.customer_id IS NULL;

-- 2) Account balance validation against the last transaction state
SELECT a.account_id, a.balance AS account_balance, MAX(t.balance_after) AS latest_transaction_balance,
       CASE WHEN a.balance = MAX(t.balance_after) THEN 'OK' ELSE 'CHECK' END AS balance_validation
FROM ACCOUNT a
LEFT JOIN `TRANSACTION` t ON t.account_id = a.account_id
GROUP BY a.account_id, a.balance
ORDER BY a.account_id;

-- 3) Active investments with missing debit transaction check
SELECT i.investment_id, i.customer_id, i.account_id, i.investment_type
FROM INVESTMENT i
LEFT JOIN `TRANSACTION` t
    ON t.account_id = i.account_id
   AND t.transaction_type = 'Withdrawal'
   AND t.amount = i.invested_amount
WHERE i.investment_status = 'Active'
GROUP BY i.investment_id, i.customer_id, i.account_id, i.investment_type
HAVING COUNT(t.transaction_id) = 0;

-- 4) Verify all CIBIL scores are in valid range
SELECT COUNT(*) AS invalid_cibil_scores
FROM CIBIL_SCORE
WHERE cibil_score < 300 OR cibil_score > 900;

-- 5) Final data overview
SELECT 'Branches' AS entity, COUNT(*) AS row_count FROM BRANCH
UNION ALL
SELECT 'Employees', COUNT(*) FROM EMPLOYEE
UNION ALL
SELECT 'Customers', COUNT(*) FROM CUSTOMER
UNION ALL
SELECT 'Accounts', COUNT(*) FROM ACCOUNT
UNION ALL
SELECT 'Transactions', COUNT(*) FROM `TRANSACTION`
UNION ALL
SELECT 'Investments', COUNT(*) FROM INVESTMENT
UNION ALL
SELECT 'CIBIL Scores', COUNT(*) FROM CIBIL_SCORE;

-- ==========================================================
-- SECTION L: FINAL ADMIN REPORTING QUERY
-- ==========================================================
SELECT
    b.branch_name,
    (
        SELECT COUNT(*)
        FROM EMPLOYEE e
        WHERE e.branch_id = b.branch_id
    ) AS employee_count,
    (
        SELECT COUNT(*)
        FROM ACCOUNT a
        WHERE a.branch_id = b.branch_id
    ) AS account_count,
    (
        SELECT COUNT(*)
        FROM ACCOUNT a
        WHERE a.branch_id = b.branch_id
          AND a.account_status = 'Active'
    ) AS active_accounts,
    (
        SELECT ROUND(AVG(a.balance), 2)
        FROM ACCOUNT a
        WHERE a.branch_id = b.branch_id
    ) AS avg_account_balance
FROM BRANCH b
ORDER BY avg_account_balance DESC;

-- ==========================================================
-- END OF SCRIPT
-- ==========================================================

-- Notes for the admin:
-- 1. Use CREATE USER / GRANT on a secure MySQL server to manage production access.
-- 2. Store password hashes instead of plain-text passwords in real deployments.
-- 3. The transaction procedure AddTransaction prevents double-spend and ensures each withdrawal checks sufficient funds.
-- 4. The database uses foreign keys, checks, unique constraints and validation queries to maintain integrity.
-- 5. The included views and functions simplify repeated reporting and operational tasks.