SELECT month, COUNT(*) AS volume FROM requests GROUP BY month ORDER BY month;
SELECT system, category, COUNT(*) AS volume, AVG(elapsed) AS mean_closed_hours FROM requests GROUP BY system, category;
SELECT neighborhood, COUNT(*) AS mature, AVG(unclosed) AS open_share FROM requests WHERE mature GROUP BY neighborhood;
SELECT system, AVG(parking) AS parking_share FROM requests GROUP BY system;
SELECT system, COUNT(*) AS volume, SUM(closed) AS closures, AVG(closed) AS closure_rate FROM requests GROUP BY system;
