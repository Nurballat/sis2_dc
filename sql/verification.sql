SELECT COUNT(*) AS stored_events FROM earthquakes;
SELECT COUNT(DISTINCT event_id) AS unique_events FROM earthquakes;
SELECT depth_group, COUNT(*) AS events, ROUND(AVG(magnitude), 3) AS mean_magnitude
FROM earthquakes GROUP BY depth_group ORDER BY events DESC;
SELECT event_id, date, place, magnitude, depth_km
FROM earthquakes ORDER BY magnitude DESC, event_id LIMIT 5;
SELECT event_id, COUNT(*) AS copies FROM earthquakes
GROUP BY event_id HAVING COUNT(*) > 1;
PRAGMA integrity_check;
