-- title: Buyer concentration (HHI)
-- question: Is the awarded value spread across many buyers, or held by a few?
-- method: Sum priced awards per buyer, take each buyer's share of the priced total, and compute the Herfindahl-Hirschman index (sum of squared percentage shares, 0 to 10,000; above 1,500 counts as moderately concentrated). Buyers with no priced notice have no share.
WITH by_buyer AS (
    SELECT buyer,
           COUNT(*)              AS notices,
           COUNT(awarded_value)  AS priced_notices,
           SUM(awarded_value)    AS awarded_eur
    FROM ted_public_awards
    GROUP BY buyer
    HAVING COUNT(awarded_value) > 0
), shares AS (
    SELECT *, 100 * awarded_eur / SUM(awarded_eur) OVER () AS share_pct
    FROM by_buyer
)
SELECT RANK() OVER (ORDER BY awarded_eur DESC)                AS rank,
       buyer,
       notices,
       priced_notices,
       ROUND(awarded_eur, 0)                                  AS awarded_eur,
       ROUND(share_pct, 1)                                    AS share_pct,
       ROUND(SUM(share_pct) OVER (ORDER BY awarded_eur DESC
                                  ROWS UNBOUNDED PRECEDING), 1) AS cumulative_share_pct,
       ROUND(SUM(share_pct * share_pct) OVER (), 1)           AS buyer_hhi
FROM shares
ORDER BY rank;
