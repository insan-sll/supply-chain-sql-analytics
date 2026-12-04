-- title: Largest awards (Pareto)
-- question: How few contracts make up most of the awarded value?
-- method: Rank priced notices by awarded value and add the cumulative share; the rows up to 80 % are the Pareto head. Notices without a published value are left out of the ranking, not filled in.
WITH priced AS (
    SELECT notice_number, publication_date, buyer, title, cpv_division, awarded_value, url
    FROM ted_public_awards
    WHERE awarded_value IS NOT NULL
), ranked AS (
    SELECT *,
           ROW_NUMBER() OVER (ORDER BY awarded_value DESC, notice_number)                AS rank,
           100 * SUM(awarded_value) OVER (ORDER BY awarded_value DESC, notice_number
                                          ROWS UNBOUNDED PRECEDING)
               / SUM(awarded_value) OVER ()                                              AS cumulative_pct
    FROM priced
)
SELECT rank,
       notice_number,
       publication_date,
       buyer,
       title,
       cpv_division,
       ROUND(awarded_value, 0)        AS awarded_eur,
       ROUND(cumulative_pct, 1)       AS cumulative_share_pct,
       cumulative_pct - 100 * awarded_value / SUM(awarded_value) OVER () < 80 AS pareto_head,
       url
FROM ranked
ORDER BY rank;
