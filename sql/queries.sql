-- 1. Number of stations by line
SELECT
    line_name,
    COUNT(*) AS stations_count
FROM station_metrics
GROUP BY line_name
ORDER BY stations_count DESC;

-- 2. Potential transfer stations: same station name appears on several lines
SELECT
    name,
    COUNT(DISTINCT line_name) AS lines_count,
    GROUP_CONCAT(DISTINCT line_name) AS lines
FROM station_metrics
GROUP BY name
HAVING COUNT(DISTINCT line_name) > 1
ORDER BY lines_count DESC, name;

-- 3. Top stations by network importance
SELECT
    name,
    line_name,
    ROUND(betweenness, 5) AS betweenness,
    ROUND(distance_to_center_km, 2) AS distance_to_center_km,
    degree
FROM station_metrics
ORDER BY betweenness DESC
LIMIT 15;

-- 4. Lines with the highest share of transfer stations
SELECT
    line_name,
    stations_count,
    transfer_stations,
    ROUND(transfer_share, 3) AS transfer_share
FROM line_metrics
ORDER BY transfer_share DESC;

-- 5. Farthest stations from the city center approximation
SELECT
    name,
    line_name,
    ROUND(distance_to_center_km, 2) AS distance_to_center_km
FROM station_metrics
ORDER BY distance_to_center_km DESC
LIMIT 20;
