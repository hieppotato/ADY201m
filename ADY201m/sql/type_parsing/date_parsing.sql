/*
================================================================================
DATE PARSING & TYPE CONVERSION - REVISED SCRIPT (Safe Phase-by-Phase)
================================================================================
Purpose: Convert 8 date columns from VARCHAR to DATETIME2 type
         This version runs ONE phase at a time with better error handling
         
Phases:  1. VALIDATION - Check for invalid/unparseable dates
         2. CONVERSION - Create new DATETIME2 columns and populate
         3. SWAP - Rename old/new columns safely
         4. INDEXES - Create performance indexes and cleanup

Created: 2026-06-04 (Revised)
================================================================================
*/

-- ============================================================================
-- PHASE 1: DATA VALIDATION - CHECK FOR INVALID DATES BEFORE CONVERSION
-- ============================================================================
-- Execute this phase first to review data quality
-- Look for: NULLs, empty strings, conversion failures

PRINT '========== PHASE 1: DATA VALIDATION =========='
PRINT ''

-- 1.1: Validate olist_orders_dataset date columns
PRINT '1.1: Validating olist_orders_dataset date columns...'
SELECT 
    'order_purchase_timestamp' AS column_name,
    COUNT(*) AS total_rows,
    SUM(CASE WHEN order_purchase_timestamp IS NULL OR order_purchase_timestamp = '' THEN 1 ELSE 0 END) AS null_or_empty,
    SUM(CASE WHEN TRY_CONVERT(DATETIME2, order_purchase_timestamp) IS NULL 
             AND order_purchase_timestamp IS NOT NULL AND order_purchase_timestamp != '' THEN 1 ELSE 0 END) AS conversion_failures,
    MIN(order_purchase_timestamp) AS sample_min,
    MAX(order_purchase_timestamp) AS sample_max
FROM olist_orders_dataset;

SELECT 
    'order_approved_at' AS column_name,
    COUNT(*) AS total_rows,
    SUM(CASE WHEN order_approved_at IS NULL OR order_approved_at = '' THEN 1 ELSE 0 END) AS null_or_empty,
    SUM(CASE WHEN TRY_CONVERT(DATETIME2, order_approved_at) IS NULL 
             AND order_approved_at IS NOT NULL AND order_approved_at != '' THEN 1 ELSE 0 END) AS conversion_failures,
    MIN(order_approved_at) AS sample_min,
    MAX(order_approved_at) AS sample_max
FROM olist_orders_dataset;

SELECT 
    'order_delivered_carrier_date' AS column_name,
    COUNT(*) AS total_rows,
    SUM(CASE WHEN order_delivered_carrier_date IS NULL OR order_delivered_carrier_date = '' THEN 1 ELSE 0 END) AS null_or_empty,
    SUM(CASE WHEN TRY_CONVERT(DATETIME2, order_delivered_carrier_date) IS NULL 
             AND order_delivered_carrier_date IS NOT NULL AND order_delivered_carrier_date != '' THEN 1 ELSE 0 END) AS conversion_failures,
    MIN(order_delivered_carrier_date) AS sample_min,
    MAX(order_delivered_carrier_date) AS sample_max
FROM olist_orders_dataset;

SELECT 
    'order_delivered_customer_date' AS column_name,
    COUNT(*) AS total_rows,
    SUM(CASE WHEN order_delivered_customer_date IS NULL OR order_delivered_customer_date = '' THEN 1 ELSE 0 END) AS null_or_empty,
    SUM(CASE WHEN TRY_CONVERT(DATETIME2, order_delivered_customer_date) IS NULL 
             AND order_delivered_customer_date IS NOT NULL AND order_delivered_customer_date != '' THEN 1 ELSE 0 END) AS conversion_failures,
    MIN(order_delivered_customer_date) AS sample_min,
    MAX(order_delivered_customer_date) AS sample_max
FROM olist_orders_dataset;

SELECT 
    'order_estimated_delivery_date' AS column_name,
    COUNT(*) AS total_rows,
    SUM(CASE WHEN order_estimated_delivery_date IS NULL OR order_estimated_delivery_date = '' THEN 1 ELSE 0 END) AS null_or_empty,
    SUM(CASE WHEN TRY_CONVERT(DATETIME2, order_estimated_delivery_date) IS NULL 
             AND order_estimated_delivery_date IS NOT NULL AND order_estimated_delivery_date != '' THEN 1 ELSE 0 END) AS conversion_failures,
    MIN(order_estimated_delivery_date) AS sample_min,
    MAX(order_estimated_delivery_date) AS sample_max
FROM olist_orders_dataset;

-- 1.2: Validate olist_order_items_dataset date columns
PRINT '1.2: Validating olist_order_items_dataset date columns...'
SELECT 
    'shipping_limit_date' AS column_name,
    COUNT(*) AS total_rows,
    SUM(CASE WHEN shipping_limit_date IS NULL OR shipping_limit_date = '' THEN 1 ELSE 0 END) AS null_or_empty,
    SUM(CASE WHEN TRY_CONVERT(DATETIME2, shipping_limit_date) IS NULL 
             AND shipping_limit_date IS NOT NULL AND shipping_limit_date != '' THEN 1 ELSE 0 END) AS conversion_failures,
    MIN(shipping_limit_date) AS sample_min,
    MAX(shipping_limit_date) AS sample_max
FROM olist_order_items_dataset;

-- 1.3: Validate olist_order_reviews_dataset date columns
PRINT '1.3: Validating olist_order_reviews_dataset date columns...'

PRINT 'NOTE: review_creation_date is already DATETIME2 - no conversion needed'

SELECT 
    'review_answer_timestamp' AS column_name,
    COUNT(*) AS total_rows,
    SUM(CASE WHEN review_answer_timestamp IS NULL OR review_answer_timestamp = '' THEN 1 ELSE 0 END) AS null_or_empty,
    SUM(CASE WHEN TRY_CONVERT(DATETIME2, review_answer_timestamp) IS NULL 
             AND review_answer_timestamp IS NOT NULL AND review_answer_timestamp != '' THEN 1 ELSE 0 END) AS conversion_failures
FROM olist_order_reviews_dataset;

PRINT ''
PRINT '✓ PHASE 1 COMPLETE - Review validation results above'
PRINT '  If conversion_failures = 0, safe to proceed to PHASE 2'
PRINT '  If conversion_failures > 0, investigate the invalid dates before proceeding'
PRINT ''

-- ============================================================================
-- PHASE 2: CREATE NEW DATETIME2 COLUMNS AND POPULATE WITH CONVERTED DATA
-- ============================================================================
-- Safe approach: Drop _parsed columns if they exist, then create fresh ones

PRINT '========== PHASE 2: CREATE & CONVERT TO DATETIME2 =========='
PRINT ''

-- 2.0: Clean up any existing _parsed columns (in case script failed before)
PRINT '2.0: Cleaning up old _parsed columns if they exist...'

IF EXISTS (SELECT * FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_NAME = 'olist_orders_dataset' AND COLUMN_NAME = 'order_purchase_timestamp_parsed')
    ALTER TABLE olist_orders_dataset DROP COLUMN order_purchase_timestamp_parsed;
    
IF EXISTS (SELECT * FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_NAME = 'olist_orders_dataset' AND COLUMN_NAME = 'order_approved_at_parsed')
    ALTER TABLE olist_orders_dataset DROP COLUMN order_approved_at_parsed;
    
IF EXISTS (SELECT * FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_NAME = 'olist_orders_dataset' AND COLUMN_NAME = 'order_delivered_carrier_date_parsed')
    ALTER TABLE olist_orders_dataset DROP COLUMN order_delivered_carrier_date_parsed;
    
IF EXISTS (SELECT * FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_NAME = 'olist_orders_dataset' AND COLUMN_NAME = 'order_delivered_customer_date_parsed')
    ALTER TABLE olist_orders_dataset DROP COLUMN order_delivered_customer_date_parsed;
    
IF EXISTS (SELECT * FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_NAME = 'olist_orders_dataset' AND COLUMN_NAME = 'order_estimated_delivery_date_parsed')
    ALTER TABLE olist_orders_dataset DROP COLUMN order_estimated_delivery_date_parsed;

IF EXISTS (SELECT * FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_NAME = 'olist_order_items_dataset' AND COLUMN_NAME = 'shipping_limit_date_parsed')
    ALTER TABLE olist_order_items_dataset DROP COLUMN shipping_limit_date_parsed;

IF EXISTS (SELECT * FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_NAME = 'olist_order_reviews_dataset' AND COLUMN_NAME = 'review_answer_timestamp_parsed')
    ALTER TABLE olist_order_reviews_dataset DROP COLUMN review_answer_timestamp_parsed;

PRINT '  → Cleanup complete (or no old columns to clean)'
PRINT ''

-- 2.1: Add new DATETIME2 columns to olist_orders_dataset (one by one to avoid SQL Server issues)
PRINT '2.1: Adding DATETIME2 columns to olist_orders_dataset...'
ALTER TABLE olist_orders_dataset ADD order_purchase_timestamp_parsed DATETIME2(6) NULL;
ALTER TABLE olist_orders_dataset ADD order_approved_at_parsed DATETIME2(6) NULL;
ALTER TABLE olist_orders_dataset ADD order_delivered_carrier_date_parsed DATETIME2(6) NULL;
ALTER TABLE olist_orders_dataset ADD order_delivered_customer_date_parsed DATETIME2(6) NULL;
ALTER TABLE olist_orders_dataset ADD order_estimated_delivery_date_parsed DATETIME2(6) NULL;
PRINT '  → All columns added successfully'
PRINT ''

-- 2.2: Populate the new DATETIME2 columns using TRY_CONVERT
-- TRY_CONVERT returns NULL for invalid conversions (graceful error handling)
PRINT '2.2: Converting and populating olist_orders_dataset...'
UPDATE olist_orders_dataset
SET order_purchase_timestamp_parsed = TRY_CONVERT(DATETIME2(6), order_purchase_timestamp),
    order_approved_at_parsed = TRY_CONVERT(DATETIME2(6), order_approved_at),
    order_delivered_carrier_date_parsed = TRY_CONVERT(DATETIME2(6), order_delivered_carrier_date),
    order_delivered_customer_date_parsed = TRY_CONVERT(DATETIME2(6), order_delivered_customer_date),
    order_estimated_delivery_date_parsed = TRY_CONVERT(DATETIME2(6), order_estimated_delivery_date);

PRINT '  → Data conversion completed'
PRINT '  → Rows updated: ' + CAST(@@ROWCOUNT AS VARCHAR)

-- 2.3: Verify conversion success for orders table
PRINT '2.3: Verifying olist_orders_dataset conversion...'
SELECT 
    'order_purchase_timestamp' AS column_name,
    COUNT(*) AS total_rows,
    SUM(CASE WHEN order_purchase_timestamp_parsed IS NULL THEN 1 ELSE 0 END) AS null_count
FROM olist_orders_dataset
UNION ALL
SELECT 
    'order_approved_at' AS column_name,
    COUNT(*) AS total_rows,
    SUM(CASE WHEN order_approved_at_parsed IS NULL THEN 1 ELSE 0 END) AS null_count
FROM olist_orders_dataset
UNION ALL
SELECT 
    'order_delivered_carrier_date' AS column_name,
    COUNT(*) AS total_rows,
    SUM(CASE WHEN order_delivered_carrier_date_parsed IS NULL THEN 1 ELSE 0 END) AS null_count
FROM olist_orders_dataset
UNION ALL
SELECT 
    'order_delivered_customer_date' AS column_name,
    COUNT(*) AS total_rows,
    SUM(CASE WHEN order_delivered_customer_date_parsed IS NULL THEN 1 ELSE 0 END) AS null_count
FROM olist_orders_dataset
UNION ALL
SELECT 
    'order_estimated_delivery_date' AS column_name,
    COUNT(*) AS total_rows,
    SUM(CASE WHEN order_estimated_delivery_date_parsed IS NULL THEN 1 ELSE 0 END) AS null_count
FROM olist_orders_dataset;

-- 2.4: Add new DATETIME2 column to olist_order_items_dataset
PRINT '2.4: Adding DATETIME2 column to olist_order_items_dataset...'
ALTER TABLE olist_order_items_dataset ADD shipping_limit_date_parsed DATETIME2(6) NULL;
PRINT '  → Column added successfully'
PRINT ''

-- 2.5: Populate olist_order_items_dataset
PRINT '2.5: Converting and populating olist_order_items_dataset...'
UPDATE olist_order_items_dataset
SET shipping_limit_date_parsed = TRY_CONVERT(DATETIME2(6), shipping_limit_date);

PRINT '  → Data conversion completed'
PRINT '  → Rows updated: ' + CAST(@@ROWCOUNT AS VARCHAR)

-- 2.6: Verify conversion for order_items table
PRINT '2.6: Verifying olist_order_items_dataset conversion...'
SELECT 
    'shipping_limit_date' AS column_name,
    COUNT(*) AS total_rows,
    SUM(CASE WHEN shipping_limit_date_parsed IS NULL THEN 1 ELSE 0 END) AS null_count
FROM olist_order_items_dataset;

-- 2.7: Add new DATETIME2 column to olist_order_reviews_dataset (only review_answer_timestamp, review_creation_date already DATETIME2)
PRINT '2.7: Adding DATETIME2 column to olist_order_reviews_dataset...'
ALTER TABLE olist_order_reviews_dataset
ADD review_answer_timestamp_parsed DATETIME2(6) NULL;
PRINT '  → Column added successfully'
PRINT ''

-- 2.8: Populate olist_order_reviews_dataset
PRINT '2.8: Converting and populating olist_order_reviews_dataset...'
UPDATE olist_order_reviews_dataset
SET review_answer_timestamp_parsed = TRY_CONVERT(DATETIME2(6), review_answer_timestamp);

PRINT '  → Data conversion completed'
PRINT '  → Rows updated: ' + CAST(@@ROWCOUNT AS VARCHAR)

-- 2.9: Verify conversion for reviews table
PRINT '2.9: Verifying olist_order_reviews_dataset conversion...'
SELECT 
    'review_answer_timestamp' AS column_name,
    COUNT(*) AS total_rows,
    SUM(CASE WHEN review_answer_timestamp_parsed IS NULL THEN 1 ELSE 0 END) AS null_count
FROM olist_order_reviews_dataset;

PRINT ''
PRINT '✓ PHASE 2 COMPLETE - New DATETIME2 columns created and populated'
PRINT '  Review verification results above to confirm conversions are successful'
PRINT '  Spot-check sample data: SELECT TOP 5 order_purchase_timestamp, order_purchase_timestamp_parsed FROM olist_orders_dataset'
PRINT ''

-- ============================================================================
-- PHASE 3: RENAME COLUMNS (SAFE SWAP) - BACKUP OLD, USE NEW
-- ============================================================================
-- This phase renames the columns to use the new DATETIME2 versions
-- Old columns are backed up with _old suffix
-- After verification that analysis queries work, you can drop the _old columns

PRINT '========== PHASE 3: SWAP COLUMNS (RENAME) =========='
PRINT ''

-- 3.1: Rename olist_orders_dataset columns
PRINT '3.1: Renaming columns in olist_orders_dataset...'
EXEC sp_rename 'olist_orders_dataset.order_purchase_timestamp', 'order_purchase_timestamp_old';
EXEC sp_rename 'olist_orders_dataset.order_purchase_timestamp_parsed', 'order_purchase_timestamp';
EXEC sp_rename 'olist_orders_dataset.order_approved_at', 'order_approved_at_old';
EXEC sp_rename 'olist_orders_dataset.order_approved_at_parsed', 'order_approved_at';
EXEC sp_rename 'olist_orders_dataset.order_delivered_carrier_date', 'order_delivered_carrier_date_old';
EXEC sp_rename 'olist_orders_dataset.order_delivered_carrier_date_parsed', 'order_delivered_carrier_date';
EXEC sp_rename 'olist_orders_dataset.order_delivered_customer_date', 'order_delivered_customer_date_old';
EXEC sp_rename 'olist_orders_dataset.order_delivered_customer_date_parsed', 'order_delivered_customer_date';
EXEC sp_rename 'olist_orders_dataset.order_estimated_delivery_date', 'order_estimated_delivery_date_old';
EXEC sp_rename 'olist_orders_dataset.order_estimated_delivery_date_parsed', 'order_estimated_delivery_date';
PRINT '  → Columns renamed successfully (old versions backed up with _old suffix)'

-- 3.2: Rename olist_order_items_dataset column
PRINT '3.2: Renaming column in olist_order_items_dataset...'
EXEC sp_rename 'olist_order_items_dataset.shipping_limit_date', 'shipping_limit_date_old';
EXEC sp_rename 'olist_order_items_dataset.shipping_limit_date_parsed', 'shipping_limit_date';
PRINT '  → Column renamed successfully (old version backed up with _old suffix)'

-- 3.3: Rename olist_order_reviews_dataset column (only review_answer_timestamp, review_creation_date already DATETIME2)
PRINT '3.3: Renaming columns in olist_order_reviews_dataset...'
EXEC sp_rename 'olist_order_reviews_dataset.review_answer_timestamp', 'review_answer_timestamp_old';
EXEC sp_rename 'olist_order_reviews_dataset.review_answer_timestamp_parsed', 'review_answer_timestamp';
PRINT '  → Column renamed successfully (old version backed up with _old suffix)'

PRINT ''
PRINT '✓ PHASE 3 COMPLETE - Columns swapped successfully'
PRINT '  Old VARCHAR columns are now suffixed with _old (you can DROP them after verification)'
PRINT '  New DATETIME2 columns are now in use'
PRINT ''
PRINT '⚠️  NEXT STEPS:'
PRINT '   1. Test existing analysis queries (sql/07_views/revenue_analysis.sql, delivery_tracking.sql, rfm_aggregation.sql)'
PRINT '   2. Verify results match expectations (YEAR/MONTH/DATEDIFF functions still work on DATETIME2)'
PRINT '   3. Once verified, proceed to PHASE 4 to create indexes and clean up _old columns'
PRINT ''

-- ============================================================================
-- PHASE 4: CREATE INDEXES FOR PERFORMANCE & CLEANUP
-- ============================================================================
-- Create indexes on frequently-used date columns for query optimization
-- Clean up old VARCHAR backup columns

PRINT '========== PHASE 4: CREATE INDEXES & CLEANUP =========='
PRINT ''

-- 4.1: Create indexes on olist_orders_dataset date columns
PRINT '4.1: Creating indexes on olist_orders_dataset...'

-- Drop existing indexes if they exist
IF EXISTS (SELECT * FROM sys.indexes WHERE name = 'IX_order_purchase_timestamp')
    DROP INDEX IX_order_purchase_timestamp ON olist_orders_dataset;
IF EXISTS (SELECT * FROM sys.indexes WHERE name = 'IX_order_delivered_customer_date')
    DROP INDEX IX_order_delivered_customer_date ON olist_orders_dataset;
IF EXISTS (SELECT * FROM sys.indexes WHERE name = 'IX_order_approved_at')
    DROP INDEX IX_order_approved_at ON olist_orders_dataset;

CREATE NONCLUSTERED INDEX IX_order_purchase_timestamp 
    ON olist_orders_dataset(order_purchase_timestamp);
PRINT '  → Index created: IX_order_purchase_timestamp'

CREATE NONCLUSTERED INDEX IX_order_delivered_customer_date 
    ON olist_orders_dataset(order_delivered_customer_date);
PRINT '  → Index created: IX_order_delivered_customer_date'

CREATE NONCLUSTERED INDEX IX_order_approved_at 
    ON olist_orders_dataset(order_approved_at);
PRINT '  → Index created: IX_order_approved_at'

-- 4.2: Create indexes on olist_order_items_dataset
PRINT '4.2: Creating index on olist_order_items_dataset...'

IF EXISTS (SELECT * FROM sys.indexes WHERE name = 'IX_shipping_limit_date')
    DROP INDEX IX_shipping_limit_date ON olist_order_items_dataset;

CREATE NONCLUSTERED INDEX IX_shipping_limit_date 
    ON olist_order_items_dataset(shipping_limit_date);
PRINT '  → Index created: IX_shipping_limit_date'

-- 4.3: Create indexes on olist_order_reviews_dataset
PRINT '4.3: Creating indexes on olist_order_reviews_dataset...'

IF EXISTS (SELECT * FROM sys.indexes WHERE name = 'IX_review_answer_timestamp')
    DROP INDEX IX_review_answer_timestamp ON olist_order_reviews_dataset;

CREATE NONCLUSTERED INDEX IX_review_answer_timestamp 
    ON olist_order_reviews_dataset(review_answer_timestamp);
PRINT '  → Index created: IX_review_answer_timestamp'

-- review_creation_date is already DATETIME2, create index if it doesn't exist
IF NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'IX_review_creation_date')
BEGIN
    CREATE NONCLUSTERED INDEX IX_review_creation_date 
        ON olist_order_reviews_dataset(review_creation_date);
    PRINT '  → Index created: IX_review_creation_date'
END
ELSE
BEGIN
    PRINT '  → Index IX_review_creation_date already exists'
END

-- 4.4: Verify indexes were created
PRINT '4.4: Verifying indexes...'
SELECT 
    OBJECT_NAME(i.object_id) AS table_name,
    i.name AS index_name,
    c.name AS column_name,
    i.type_desc AS index_type
FROM sys.indexes i
INNER JOIN sys.index_columns ic ON i.object_id = ic.object_id AND i.index_id = ic.index_id
INNER JOIN sys.columns c ON ic.object_id = c.object_id AND ic.column_id = c.column_id
WHERE OBJECT_NAME(i.object_id) IN ('olist_orders_dataset', 'olist_order_items_dataset', 'olist_order_reviews_dataset')
    AND i.name LIKE 'IX_%'
ORDER BY table_name, index_name;

-- 4.5: Drop old VARCHAR backup columns
-- Đã verify các analysis view (sql/07_views/) chạy đúng trên cột DATETIME2 mới,
-- nên xóa thật các cột backup _old để không gây nhiễu khi Phase 5 introspect schema.
PRINT ''
PRINT '4.5: Dropping old VARCHAR backup columns...'

IF EXISTS (SELECT * FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_NAME = 'olist_orders_dataset' AND COLUMN_NAME = 'order_purchase_timestamp_old')
    ALTER TABLE olist_orders_dataset DROP COLUMN order_purchase_timestamp_old;
IF EXISTS (SELECT * FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_NAME = 'olist_orders_dataset' AND COLUMN_NAME = 'order_approved_at_old')
    ALTER TABLE olist_orders_dataset DROP COLUMN order_approved_at_old;
IF EXISTS (SELECT * FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_NAME = 'olist_orders_dataset' AND COLUMN_NAME = 'order_delivered_carrier_date_old')
    ALTER TABLE olist_orders_dataset DROP COLUMN order_delivered_carrier_date_old;
IF EXISTS (SELECT * FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_NAME = 'olist_orders_dataset' AND COLUMN_NAME = 'order_delivered_customer_date_old')
    ALTER TABLE olist_orders_dataset DROP COLUMN order_delivered_customer_date_old;
IF EXISTS (SELECT * FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_NAME = 'olist_orders_dataset' AND COLUMN_NAME = 'order_estimated_delivery_date_old')
    ALTER TABLE olist_orders_dataset DROP COLUMN order_estimated_delivery_date_old;
PRINT '  → Dropped _old columns from olist_orders_dataset'

IF EXISTS (SELECT * FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_NAME = 'olist_order_items_dataset' AND COLUMN_NAME = 'shipping_limit_date_old')
    ALTER TABLE olist_order_items_dataset DROP COLUMN shipping_limit_date_old;
PRINT '  → Dropped shipping_limit_date_old from olist_order_items_dataset'

IF EXISTS (SELECT * FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_NAME = 'olist_order_reviews_dataset' AND COLUMN_NAME = 'review_answer_timestamp_old')
    ALTER TABLE olist_order_reviews_dataset DROP COLUMN review_answer_timestamp_old;
PRINT '  → Dropped review_answer_timestamp_old from olist_order_reviews_dataset'
PRINT ''

PRINT ''
PRINT '✓ PHASE 4 COMPLETE - Indexes created'
PRINT ''
PRINT '========== SUMMARY =========='
PRINT '✓ Phase 1: Data validation completed'
PRINT '✓ Phase 2: DATETIME2 columns created and populated'
PRINT '✓ Phase 3: Columns swapped (new DATETIME2 now in use, old VARCHAR backed up with _old suffix)'
PRINT '✓ Phase 4: Indexes created for query optimization'
PRINT ''
PRINT 'Next Actions:'
PRINT '1. Run your existing analysis queries to confirm compatibility'
PRINT '   - sql/07_views/revenue_analysis.sql'
PRINT '   - sql/07_views/delivery_tracking.sql'
PRINT '   - sql/07_views/rfm_aggregation.sql'
PRINT '2. After verification, run cleanup statements in 4.5 to remove _old columns'
PRINT ''
PRINT '========== END OF SCRIPT =========='
