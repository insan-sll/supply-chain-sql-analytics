-- title: Awarded value by CPV division
-- question: Where does public money for industrial goods go: electrical equipment, transport equipment or machinery?
-- method: Count every notice per CPV division, but sum and average only notices that publish an awarded value. Unpriced notices are counted, never estimated.
SELECT cpv_division,
       CASE cpv_division
         WHEN '31' THEN 'Electrical machinery and equipment'
         WHEN '34' THEN 'Transport equipment'
         WHEN '42' THEN 'Industrial machinery'
       END                                                                    AS division,
       COUNT(*)                                                               AS notices,
       COUNT(awarded_value)                                                   AS priced_notices,
       COUNT(*) - COUNT(awarded_value)                                        AS unpriced_notices,
       ROUND(SUM(awarded_value), 0)                                           AS awarded_eur,
       ROUND(100 * SUM(awarded_value) / SUM(SUM(awarded_value)) OVER (), 1)   AS share_of_value_pct,
       ROUND(MEDIAN(awarded_value), 0)                                        AS median_award_eur
FROM ted_public_awards
GROUP BY cpv_division
ORDER BY awarded_eur DESC NULLS LAST;
