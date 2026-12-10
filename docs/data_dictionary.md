# Data dictionary

One row represents one USGS earthquake event. Time is UTC. Source units are preserved.

| Field | Raw / derived | Meaning |
|---|---|---|
| event_id | Raw TEXT | USGS event identifier; SQLite primary key |
| time_utc | Raw TEXT | Event origin time converted from epoch milliseconds to ISO UTC |
| place | Raw TEXT | USGS location description; missing text becomes Unknown location |
| magnitude | Raw REAL | Reported preferred magnitude, selected at >=4.5 |
| depth_km | Raw REAL | Hypocentral depth in kilometres |
| latitude | Raw REAL | Latitude in degrees, -90 to 90 |
| longitude | Raw REAL | Longitude in degrees, -180 to 180 |
| mag_type | Raw TEXT | Magnitude method, standardized to upper case |
| status | Raw TEXT | reviewed or automatic |
| date | Derived TEXT | UTC calendar date from time_utc |
| day | Derived INTEGER | Day of January, 1-31 |
| depth_group | Derived TEXT | Shallow <70; Intermediate 70..<300; Deep >=300 km |
| magnitude_group | Derived TEXT | 4.5-4.9 means [4.5,5); 5.0-5.9 means [5,6); 6.0+ means >=6 |
| is_strong | Derived INTEGER | 1 if magnitude >=6, otherwise 0; descriptive flag |

Numerical missing values are rejected, not guessed. Missing optional place text is handled in cleaning.
Slightly negative depth is accepted down to -10 km as a catalog validity boundary, not converted to a positive value.
Raw `mag_type` categories and coordinates remain available in the original GeoJSON.
