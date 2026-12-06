WITH daily AS (
  SELECT stock_id, due, SUM(received) AS incoming, SUM(reserved) AS held
  FROM movements
  WHERE due <= :through
  GROUP BY stock_id, due
)
SELECT daily.stock_id, due, incoming, held,
       paper.opening + SUM(incoming - held) OVER (
         PARTITION BY daily.stock_id ORDER BY due
         ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
       ) AS balance
FROM daily
JOIN paper ON paper.stock_id = daily.stock_id
ORDER BY daily.stock_id, due;
