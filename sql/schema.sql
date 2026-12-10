CREATE TABLE IF NOT EXISTS earthquakes (
    event_id TEXT PRIMARY KEY,
    time_utc TEXT NOT NULL,
    place TEXT NOT NULL,
    magnitude REAL NOT NULL CHECK (magnitude BETWEEN 4.5 AND 10),
    depth_km REAL NOT NULL CHECK (depth_km BETWEEN -10 AND 800),
    latitude REAL NOT NULL CHECK (latitude BETWEEN -90 AND 90),
    longitude REAL NOT NULL CHECK (longitude BETWEEN -180 AND 180),
    mag_type TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('reviewed', 'automatic')),
    date TEXT NOT NULL,
    day INTEGER NOT NULL CHECK (day BETWEEN 1 AND 31),
    depth_group TEXT NOT NULL CHECK (depth_group IN ('Shallow', 'Intermediate', 'Deep')),
    magnitude_group TEXT NOT NULL CHECK (magnitude_group IN ('4.5-4.9', '5.0-5.9', '6.0+')),
    is_strong INTEGER NOT NULL CHECK (is_strong IN (0, 1))
);
