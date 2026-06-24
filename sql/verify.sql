-- =====================================================================
-- Quick verification script — run after schema.sql + load_nav_json.py
-- Usage: mysql -u root mf_analytics < sql/verify.sql
-- =====================================================================

USE mf_analytics;

SELECT '--- Tables present ---' AS section;
SHOW TABLES;

SELECT '--- Foreign keys ---' AS section;
SELECT TABLE_NAME, COLUMN_NAME, CONSTRAINT_NAME, REFERENCED_TABLE_NAME, REFERENCED_COLUMN_NAME
FROM information_schema.KEY_COLUMN_USAGE
WHERE REFERENCED_TABLE_NAME IS NOT NULL AND TABLE_SCHEMA = 'mf_analytics'
ORDER BY TABLE_NAME;

SELECT '--- Loaded schemes summary ---' AS section;
SELECT fm.amfi_code, fm.scheme_name, fm.category, fm.sub_category, am.amc_name,
       COUNT(nh.id) AS nav_rows, MIN(nh.nav_date) AS earliest, MAX(nh.nav_date) AS latest
FROM fund_master fm
JOIN amc_master am ON am.amc_id = fm.amc_id
LEFT JOIN nav_history nh ON nh.amfi_code = fm.amfi_code
GROUP BY fm.amfi_code, fm.scheme_name, fm.category, fm.sub_category, am.amc_name
ORDER BY fm.amfi_code;

SELECT '--- Any scheme in fund_master with zero NAV rows? (should be none) ---' AS section;
SELECT fm.amfi_code, fm.scheme_name
FROM fund_master fm
LEFT JOIN nav_history nh ON nh.amfi_code = fm.amfi_code
WHERE nh.id IS NULL;
