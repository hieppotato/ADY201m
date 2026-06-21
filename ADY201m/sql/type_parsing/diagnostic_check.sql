/*
================================================================================
DIAGNOSTIC: Check which columns exist in tables
================================================================================
*/

PRINT '========== CHECKING EXISTING COLUMNS =========='
PRINT ''

-- Check olist_orders_dataset columns
PRINT '1. olist_orders_dataset columns:'
SELECT COLUMN_NAME, DATA_TYPE
FROM INFORMATION_SCHEMA.COLUMNS
WHERE TABLE_NAME = 'olist_orders_dataset'
  AND COLUMN_NAME LIKE '%timestamp%' OR COLUMN_NAME LIKE '%date%'
ORDER BY COLUMN_NAME;

PRINT ''
PRINT '2. olist_order_items_dataset columns:'
SELECT COLUMN_NAME, DATA_TYPE
FROM INFORMATION_SCHEMA.COLUMNS
WHERE TABLE_NAME = 'olist_order_items_dataset'
  AND (COLUMN_NAME LIKE '%date%')
ORDER BY COLUMN_NAME;

PRINT ''
PRINT '3. olist_order_reviews_dataset columns:'
SELECT COLUMN_NAME, DATA_TYPE
FROM INFORMATION_SCHEMA.COLUMNS
WHERE TABLE_NAME = 'olist_order_reviews_dataset'
  AND (COLUMN_NAME LIKE '%date%' OR COLUMN_NAME LIKE '%timestamp%')
ORDER BY COLUMN_NAME;

PRINT ''
PRINT '========== END OF DIAGNOSTIC =========='
