-- FDA Pharmaceutical Approval Intelligence
-- Product-Level Regulatory Analysis

-- 1. Product records by application type
SELECT
    COALESCE(NULLIF(ApplType, ''), 'Missing') AS application_type,
    COUNT(*) AS product_count
FROM pharmaceutical_products
GROUP BY ApplType
ORDER BY product_count DESC;

-- 2. Top 20 pharmaceutical sponsors
SELECT
    SponsorName,
    COUNT(*) AS product_count
FROM pharmaceutical_products
WHERE SponsorName <> ''
GROUP BY SponsorName
ORDER BY product_count DESC
LIMIT 20;

-- 3. Orange Book matching status
SELECT
    OrangeBook_match,
    COUNT(*) AS product_count
FROM pharmaceutical_products
GROUP BY OrangeBook_match
ORDER BY product_count DESC;

-- 4. RLD status by application type
SELECT
    ApplType,
    RLD,
    COUNT(*) AS product_count
FROM pharmaceutical_products
WHERE ApplType IN ('ANDA', 'NDA')
GROUP BY ApplType, RLD
ORDER BY ApplType, RLD;

-- 5. Therapeutic equivalence code distribution
SELECT
    TE_Code,
    COUNT(*) AS product_count
FROM pharmaceutical_products
WHERE TE_Code <> ''
GROUP BY TE_Code
ORDER BY product_count DESC;

-- 6. Product records by dosage form
SELECT
    Form,
    COUNT(*) AS product_count
FROM pharmaceutical_products
WHERE Form <> ''
GROUP BY Form
ORDER BY product_count DESC
LIMIT 20;

-- 7. Product records by Orange Book type
SELECT
    Type,
    COUNT(*) AS product_count
FROM pharmaceutical_products
WHERE Type <> ''
GROUP BY Type
ORDER BY product_count DESC;

-- 8. Missing Orange Book match records
SELECT
    COUNT(*) AS unmatched_product_count
FROM pharmaceutical_products
WHERE OrangeBook_match = 'left_only';
