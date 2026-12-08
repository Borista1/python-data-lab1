CREATE TABLE IF NOT EXISTS continents (
    continent TEXT PRIMARY KEY
);
CREATE TABLE IF NOT EXISTS countries (
    iso2 TEXT PRIMARY KEY,
    iso3 TEXT,
    country TEXT,
    continent TEXT REFERENCES continents(continent),
    area BIGINT,
    country_population BIGINT,
    catalog_cities INTEGER
);
CREATE TABLE IF NOT EXISTS places (
    id BIGINT PRIMARY KEY,
    name TEXT NOT NULL,
    lat DOUBLE PRECISION NOT NULL,
    lng DOUBLE PRECISION NOT NULL,
    feature_class TEXT,
    feature_code TEXT,
    iso2 TEXT REFERENCES countries(iso2),
    population BIGINT,
    dem INTEGER,
    timezone TEXT,
    modified DATE
);
