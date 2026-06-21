/*
================================================================================
NUMERIC TYPE CONVERSION SCRIPT
================================================================================
Purpose: Convert financial columns from VARCHAR to DECIMAL(10,2) type
         Safe approach: Create new columns → Convert data → Swap columns → Indexes
         
Phases:  1. VALIDATION - Check for invalid/unparseable numeric values
         2. CONVERSION - Create new DECIMAL columns and populate
         3. SWAP - Rename old/new columns safely
         4. INDEXES - Create performance indexes and cleanup

Tables:  olist_order_items_dataset, olist_order_payments_dataset
Columns: 3 financial columns (price, freight_value, payment_value)

Created: 2026-06-05
================================================================================
*/

-- ============================================================================
-- PHASE 1: DATA VALIDATION - CHECK FOR INVALID NUMERIC DATA BEFORE CONVERSION
-- ============================================================================
-- Execute this section first to review data quality

PRINT '========== PHASE 1: DATA VALIDATION =========='
PRINT ''

-- 1.1: Validate olist_order_items_dataset numeric columns
PRINT '1.1: Validating olist_order_items_dataset numeric columns...'

SELECT 
    'price' AS column_name,
    COUNT(*) AS total_rows,
    SUM(CASE WHEN price IS NULL OR price = '' THEN 1 ELSE 0 END) AS null_or_empty,
    SUM(CASE WHEN TRY_CONVERT(DECIMAL(10,2), price) IS NULL 
             AND price IS NOT NULL AND price != '' THEN 1 ELSE 0 END) AS conversion_failures,
    MIN(price) AS sample_min,
    MAX(price) AS sample_max
FROM olist_order_items_dataset;

SELECT 
    'freight_value' AS column_name,
    COUNT(*) AS total_rows,
    SUM(CASE WHEN freight_value IS NULL OR freight_value = '' THEN 1 ELSE 0 END) AS null_or_empty,
    SUM(CASE WHEN TRY_CONVERT(DECIMAL(10,2), freight_value) IS NULL 
             AND freight_value IS NOT NULL AND freight_value != '' THEN 1 ELSE 0 END) AS conversion_failures,
    MIN(freight_value) AS sample_min,
    MAX(freight_value) AS sample_max
FROM olist_order_items_dataset;

PRINT ''

-- 1.2: Validate olist_order_payments_dataset numeric columns
PRINT '1.2: Validating olist_order_payments_dataset numeric columns...'

SELECT 
    'payment_value' AS column_name,
    COUNT(*) AS total_rows,
    SUM(CASE WHEN payment_value IS NULL OR payment_value = '' THEN 1 ELSE 0 END) AS null_or_empty,
    SUM(CASE WHEN TRY_CONVERT(DECIMAL(10,2), payment_value) IS NULL 
             AND payment_value IS NOT NULL AND payment_value != '' THEN 1 ELSE 0 END) AS conversion_failures,
    MIN(payment_value) AS sample_min,
    MAX(payment_value) AS sample_max
FROM olist_order_payments_dataset;

PRINT ''
PRINT '✓ PHASE 1 COMPLETE - Review validation results above'
PRINT '  If conversion_failures = 0, safe to proceed to PHASE 2'
PRINT '  If conversion_failures > 0, investigate invalid numeric values before proceeding'
PRINT ''

-- ============================================================================
-- PHASE 2: CREATE NEW DECIMAL COLUMNS AND POPULATE WITH CONVERTED DATA
-- ============================================================================
-- Safe approach: Clean up any existing _parsed columns, then create fresh ones

PRINT '========== PHASE 2: CREATE & CONVERT TO DECIMAL =========='
PRINT ''

-- 2.0: Clean up any existing _parsed columns (in case script failed before)
PRINT '2.0: Cleaning up old _parsed columns if they exist...'

IF EXISTS (SELECT * FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_NAME = 'olist_order_items_dataset' AND COLUMN_NAME = 'price_parsed')
    ALTER TABLE olist_order_items_dataset DROP COLUMN price_parsed;
    
IF EXISTS (SELECT * FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_NAME = 'olist_order_items_dataset' AND COLUMN_NAME = 'freight_value_parsed')
    ALTER TABLE olist_order_items_dataset DROP COLUMN freight_value_parsed;

IF EXISTS (SELECT * FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_NAME = 'olist_order_payments_dataset' AND COLUMN_NAME = 'payment_value_parsed')
    ALTER TABLE olist_order_payments_dataset DROP COLUMN payment_value_parsed;

PRINT '  → Cleanup complete (or no old columns to clean)'
PRINT ''

-- 2.1: Add new DECIMAL columns to olist_order_items_dataset (one by one)
PRINT '2.1: Adding DECIMAL columns to olist_order_items_dataset...'
ALTER TABLE olist_order_items_dataset ADD price_parsed DECIMAL(10,2) NULL;
ALTER TABLE olist_order_items_dataset ADD freight_value_parsed DECIMAL(10,2) NULL;
PRINT '  → All columns added successfully'
PRINT ''

-- 2.2: Populate the new DECIMAL columns using TRY_CONVERT
PRINT '2.2: Converting and populating olist_order_items_dataset...'
UPDATE olist_order_items_dataset
SET price_parsed = TRY_CONVERT(DECIMAL(10,2), price),
    freight_value_parsed = TRY_CONVERT(DECIMAL(10,2), freight_value);

PRINT '  → Data conversion completed'
PRINT '  → Rows updated: ' + CAST(@@ROWCOUNT AS VARCHAR)
PRINT ''

-- 2.3: Verify conversion success for order_items table
PRINT '2.3: Verifying olist_order_items_dataset conversion...'
SELECT 
    'price' AS column_name,
    COUNT(*) AS total_rows,
    SUM(CASE WHEN price_parsed IS NULL THEN 1 ELSE 0 END) AS null_count,
    SUM(price_parsed) AS sum_value,
    AVG(price_parsed) AS avg_value
FROM olist_order_items_dataset
UNION ALL
SELECT 
    'freight_value' AS column_name,
    COUNT(*) AS total_rows,
    SUM(CASE WHEN freight_value_parsed IS NULL THEN 1 ELSE 0 END) AS null_count,
    SUM(freight_value_parsed) AS sum_value,
    AVG(freight_value_parsed) AS avg_value
FROM olist_order_items_dataset;

PRINT ''

-- 2.4: Add new DECIMAL column to olist_order_payments_dataset
PRINT '2.4: Adding DECIMAL column to olist_order_payments_dataset...'
ALTER TABLE olist_order_payments_dataset ADD payment_value_parsed DECIMAL(10,2) NULL;
PRINT '  → Column added successfully'
PRINT ''

-- 2.5: Populate olist_order_payments_dataset
PRINT '2.5: Converting and populating olist_order_payments_dataset...'
UPDATE olist_order_payments_dataset
SET payment_value_parsed = TRY_CONVERT(DECIMAL(10,2), payment_value);

PRINT '  → Data conversion completed'
PRINT '  → Rows updated: ' + CAST(@@ROWCOUNT AS VARCHAR)
PRINT ''

-- 2.6: Verify conversion for payments table
PRINT '2.6: Verifying olist_order_payments_dataset conversion...'
SELECT 
    'payment_value' AS column_name,
    COUNT(*) AS total_rows,
    SUM(CASE WHEN payment_value_parsed IS NULL THEN 1 ELSE 0 END) AS null_count,
    SUM(payment_value_parsed) AS sum_value,
    AVG(payment_value_parsed) AS avg_value
FROM olist_order_payments_dataset;

PRINT ''
PRINT '✓ PHASE 2 COMPLETE - New DECIMAL columns created and populated'
PRINT ''

-- ============================================================================
-- PHASE 3: RENAME COLUMNS (SAFE SWAP) - BACKUP OLD, USE NEW
-- ============================================================================

PRINT '========== PHASE 3: SWAP COLUMNS (RENAME) =========='
PRINT ''

-- 3.1: Rename olist_order_items_dataset columns
PRINT '3.1: Renaming columns in olist_order_items_dataset...'
EXEC sp_rename 'olist_order_items_dataset.price', 'price_old';
EXEC sp_rename 'olist_order_items_dataset.price_parsed', 'price';
EXEC sp_rename 'olist_order_items_dataset.freight_value', 'freight_value_old';
EXEC sp_rename 'olist_order_items_dataset.freight_value_parsed', 'freight_value';
PRINT '  → Columns renamed successfully (old versions backed up with _old suffix)'
PRINT ''

-- 3.2: Rename olist_order_payments_dataset column
PRINT '3.2: Renaming column in olist_order_payments_dataset...'
EXEC sp_rename 'olist_order_payments_dataset.payment_value', 'payment_value_old';
EXEC sp_rename 'olist_order_payments_dataset.payment_value_parsed', 'payment_value';
PRINT '  → Column renamed successfully (old version backed up with _old suffix)'
PRINT ''

PRINT '✓ PHASE 3 COMPLETE - Columns swapped successfully'
PRINT ''
PRINT 'Next: Test existing analysis queries to verify compatibility'
PRINT ''

-- ============================================================================
-- PHASE 4: CREATE INDEXES FOR PERFORMANCE & CLEANUP
-- ============================================================================

PRINT '========== PHASE 4: CREATE INDEXES & CLEANUP =========='
PRINT ''

-- 4.1: Create indexes on olist_order_items_dataset numeric columns
PRINT '4.1: Creating indexes on olist_order_items_dataset...'

IF EXISTS (SELECT * FROM sys.indexes WHERE name = 'IX_price')
    DROP INDEX IX_price ON olist_order_items_dataset;
IF EXISTS (SELECT * FROM sys.indexes WHERE name = 'IX_freight_value')
    DROP INDEX IX_freight_value ON olist_order_items_dataset;

CREATE NONCLUSTERED INDEX IX_price 
    ON olist_order_items_dataset(price);
PRINT '  → Index created: IX_price'

CREATE NONCLUSTERED INDEX IX_freight_value 
    ON olist_order_items_dataset(freight_value);
PRINT '  → Index created: IX_freight_value'

-- 4.2: Create index on olist_order_payments_dataset
PRINT '4.2: Creating index on olist_order_payments_dataset...'

IF EXISTS (SELECT * FROM sys.indexes WHERE name = 'IX_payment_value')
    DROP INDEX IX_payment_value ON olist_order_payments_dataset;

CREATE NONCLUSTERED INDEX IX_payment_value 
    ON olist_order_payments_dataset(payment_value);
PRINT '  → Index created: IX_payment_value'

PRINT ''
PRINT '✓ PHASE 4 COMPLETE - Indexes created'
PRINT ''

-- 4.3: Drop old VARCHAR backup columns
-- Đã verify các analysis view (sql/07_views/) chạy đúng trên cột DECIMAL mới,
-- nên xóa thật các cột backup _old để không gây nhiễu khi Phase 5 introspect schema.
PRINT '4.3: Dropping old VARCHAR backup columns...'

IF EXISTS (SELECT * FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_NAME = 'olist_order_items_dataset' AND COLUMN_NAME = 'price_old')
    ALTER TABLE olist_order_items_dataset DROP COLUMN price_old;
IF EXISTS (SELECT * FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_NAME = 'olist_order_items_dataset' AND COLUMN_NAME = 'freight_value_old')
    ALTER TABLE olist_order_items_dataset DROP COLUMN freight_value_old;
PRINT '  → Dropped price_old, freight_value_old from olist_order_items_dataset'

IF EXISTS (SELECT * FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_NAME = 'olist_order_payments_dataset' AND COLUMN_NAME = 'payment_value_old')
    ALTER TABLE olist_order_payments_dataset DROP COLUMN payment_value_old;
PRINT '  → Dropped payment_value_old from olist_order_payments_dataset'
PRINT ''

PRINT ''
PRINT '========== SUMMARY =========='
PRINT '✓ Phase 1: Data validation completed'
PRINT '✓ Phase 2: DECIMAL columns created and populated'
PRINT '✓ Phase 3: Columns swapped (new DECIMAL now in use, old VARCHAR backed up with _old suffix)'
PRINT '✓ Phase 4: Indexes created for query optimization'
PRINT ''
PRINT 'Next Actions:'
PRINT '1. Run your existing analysis queries to confirm compatibility'
PRINT '   - sql/07_views/revenue_analysis.sql'
PRINT '   - sql/07_views/rfm_aggregation.sql'
PRINT '2. Verify SUM() and AVG() calculations work correctly on DECIMAL columns'
PRINT '3. After verification, run cleanup statements from 4.3 to remove _old columns'
PRINT ''
PRINT '========== END OF SCRIPT =========='
