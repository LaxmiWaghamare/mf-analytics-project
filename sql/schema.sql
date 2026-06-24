-- =====================================================================
-- Mutual Fund Analytics — MySQL Schema
-- Day 1 deliverable
--
-- Design: fund_master is the hub table (one row per AMFI scheme code).
-- Time-series data (NAV, AUM, expense ratio, holdings, risk metrics,
-- returns) lives in separate "history" tables, each with a UNIQUE
-- constraint on (amfi_code, date) so re-running ingestion is safe to
-- repeat (use INSERT ... ON DUPLICATE KEY UPDATE).
--
-- NOTE: Written before the actual 10 source CSVs were available, so
-- column types/lengths are best-effort. Revisit VARCHAR lengths and
-- DECIMAL precision once real data is loaded.
-- =====================================================================

CREATE DATABASE IF NOT EXISTS mf_analytics
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE mf_analytics;

-- ---------------------------------------------------------------------
-- Reference tables
-- ---------------------------------------------------------------------

CREATE TABLE amc_master (
    amc_id          INT AUTO_INCREMENT PRIMARY KEY,
    amc_name        VARCHAR(150) NOT NULL,
    founded_year    SMALLINT,
    headquarters    VARCHAR(150),
    UNIQUE KEY uq_amc_name (amc_name)
) ENGINE=InnoDB;

CREATE TABLE benchmark_index (
    index_id        INT AUTO_INCREMENT PRIMARY KEY,
    index_name      VARCHAR(100) NOT NULL,
    UNIQUE KEY uq_index_name (index_name)
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- Hub table
-- ---------------------------------------------------------------------

CREATE TABLE fund_master (
    amfi_code               INT PRIMARY KEY,                 -- AMFI scheme code, e.g. 119551
    scheme_name             VARCHAR(255) NOT NULL,
    amc_id                  INT,
    benchmark_index_id      INT,
    category                VARCHAR(50),                     -- Equity, Debt, Hybrid, ...
    sub_category             VARCHAR(50),                     -- Large Cap, Liquid, ...
    scheme_type             VARCHAR(30),                      -- Open-ended, Close-ended
    plan_type               ENUM('Direct', 'Regular'),
    option_type             VARCHAR(30),                      -- Growth, Dividend, IDCW
    risk_grade              VARCHAR(30),
    isin_growth             VARCHAR(20),
    isin_div_reinvestment   VARCHAR(20),
    launch_date             DATE,
    created_at              TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at              TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,

    CONSTRAINT fk_fund_amc
        FOREIGN KEY (amc_id) REFERENCES amc_master(amc_id)
        ON UPDATE CASCADE ON DELETE SET NULL,
    CONSTRAINT fk_fund_benchmark
        FOREIGN KEY (benchmark_index_id) REFERENCES benchmark_index(index_id)
        ON UPDATE CASCADE ON DELETE SET NULL,

    INDEX idx_fund_category (category, sub_category),
    INDEX idx_fund_amc (amc_id)
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- Time-series tables
-- ---------------------------------------------------------------------

CREATE TABLE nav_history (
    id              BIGINT AUTO_INCREMENT PRIMARY KEY,
    amfi_code       INT NOT NULL,
    nav_date        DATE NOT NULL,
    nav_value       DECIMAL(12,4) NOT NULL,

    CONSTRAINT fk_nav_fund
        FOREIGN KEY (amfi_code) REFERENCES fund_master(amfi_code)
        ON UPDATE CASCADE ON DELETE CASCADE,

    UNIQUE KEY uq_nav_code_date (amfi_code, nav_date),
    INDEX idx_nav_date (nav_date)
) ENGINE=InnoDB;

CREATE TABLE benchmark_history (
    id              BIGINT AUTO_INCREMENT PRIMARY KEY,
    index_id        INT NOT NULL,
    index_date      DATE NOT NULL,
    index_value     DECIMAL(12,4) NOT NULL,

    CONSTRAINT fk_benchhist_index
        FOREIGN KEY (index_id) REFERENCES benchmark_index(index_id)
        ON UPDATE CASCADE ON DELETE CASCADE,

    UNIQUE KEY uq_bench_index_date (index_id, index_date)
) ENGINE=InnoDB;

CREATE TABLE aum_history (
    id              BIGINT AUTO_INCREMENT PRIMARY KEY,
    amfi_code       INT NOT NULL,
    aum_date        DATE NOT NULL,
    aum_crore       DECIMAL(14,2) NOT NULL,                 -- AUM in INR crores

    CONSTRAINT fk_aum_fund
        FOREIGN KEY (amfi_code) REFERENCES fund_master(amfi_code)
        ON UPDATE CASCADE ON DELETE CASCADE,

    UNIQUE KEY uq_aum_code_date (amfi_code, aum_date)
) ENGINE=InnoDB;

CREATE TABLE expense_ratio_history (
    id                  BIGINT AUTO_INCREMENT PRIMARY KEY,
    amfi_code           INT NOT NULL,
    ratio_date           DATE NOT NULL,
    expense_ratio_pct   DECIMAL(5,2) NOT NULL,

    CONSTRAINT fk_expense_fund
        FOREIGN KEY (amfi_code) REFERENCES fund_master(amfi_code)
        ON UPDATE CASCADE ON DELETE CASCADE,

    UNIQUE KEY uq_expense_code_date (amfi_code, ratio_date)
) ENGINE=InnoDB;

CREATE TABLE portfolio_holdings (
    id              BIGINT AUTO_INCREMENT PRIMARY KEY,
    amfi_code       INT NOT NULL,
    holding_date    DATE NOT NULL,
    stock_name      VARCHAR(150) NOT NULL,
    sector          VARCHAR(100),
    weight_pct      DECIMAL(5,2),

    CONSTRAINT fk_holdings_fund
        FOREIGN KEY (amfi_code) REFERENCES fund_master(amfi_code)
        ON UPDATE CASCADE ON DELETE CASCADE,

    INDEX idx_holdings_code_date (amfi_code, holding_date),
    INDEX idx_holdings_sector (sector)
) ENGINE=InnoDB;

-- ---------------------------------------------------------------------
-- Derived / calculated tables (populated by your analysis scripts,
-- not loaded directly from raw CSVs)
-- ---------------------------------------------------------------------

CREATE TABLE risk_metrics (
    id                  BIGINT AUTO_INCREMENT PRIMARY KEY,
    amfi_code           INT NOT NULL,
    calc_date           DATE NOT NULL,
    std_dev             DECIMAL(8,4),
    sharpe_ratio        DECIMAL(8,4),
    beta                DECIMAL(8,4),
    alpha               DECIMAL(8,4),
    max_drawdown_pct    DECIMAL(6,2),

    CONSTRAINT fk_risk_fund
        FOREIGN KEY (amfi_code) REFERENCES fund_master(amfi_code)
        ON UPDATE CASCADE ON DELETE CASCADE,

    UNIQUE KEY uq_risk_code_date (amfi_code, calc_date)
) ENGINE=InnoDB;

CREATE TABLE returns_summary (
    id              BIGINT AUTO_INCREMENT PRIMARY KEY,
    amfi_code       INT NOT NULL,
    as_of_date      DATE NOT NULL,
    return_1m       DECIMAL(6,2),
    return_3m       DECIMAL(6,2),
    return_6m       DECIMAL(6,2),
    return_1y       DECIMAL(6,2),
    return_3y       DECIMAL(6,2),
    return_5y       DECIMAL(6,2),

    CONSTRAINT fk_returns_fund
        FOREIGN KEY (amfi_code) REFERENCES fund_master(amfi_code)
        ON UPDATE CASCADE ON DELETE CASCADE,

    UNIQUE KEY uq_returns_code_date (amfi_code, as_of_date)
) ENGINE=InnoDB;
