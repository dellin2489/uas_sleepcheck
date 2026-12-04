-- =========================================
-- 1. USERS
-- =========================================

CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    nama VARCHAR NOT NULL,
    gender VARCHAR NOT NULL,
    age INTEGER NOT NULL,
    occupation VARCHAR,
    height_cm FLOAT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS ix_users_id
ON users (id);


-- =========================================
-- 2. SLEEP PERIODS
-- =========================================

CREATE TABLE IF NOT EXISTS sleep_periods (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id),
    start_date DATE,
    end_date DATE,
    status VARCHAR(20) NOT NULL DEFAULT 'in_progress',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS ix_sleep_periods_user_id
ON sleep_periods (user_id);


-- =========================================
-- 3. DAILY SLEEP RECORDS
-- =========================================

CREATE TABLE IF NOT EXISTS daily_sleep_records (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id),
    period_id INTEGER REFERENCES sleep_periods(id),
    record_date DATE NOT NULL,
    weight_kg FLOAT NOT NULL,
    bmi FLOAT NOT NULL,
    bmi_category VARCHAR NOT NULL,
    sleep_duration FLOAT NOT NULL,
    physical_activity INTEGER NOT NULL,
    stress_level INTEGER NOT NULL,
    heart_rate INTEGER NOT NULL,
    daily_steps INTEGER NOT NULL,
    systolic INTEGER NOT NULL,
    diastolic INTEGER NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS ix_daily_sleep_records_user_id
ON daily_sleep_records (user_id);

CREATE INDEX IF NOT EXISTS ix_daily_sleep_records_period_id
ON daily_sleep_records (period_id);


-- =========================================
-- 4. PREDICTIONS
-- =========================================

CREATE TABLE IF NOT EXISTS predictions (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id),
    period_id INTEGER UNIQUE REFERENCES sleep_periods(id),
    start_date DATE NOT NULL,
    end_date DATE NOT NULL,
    knn_label VARCHAR(50) NOT NULL,
    knn_proba JSONB NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS ix_predictions_user_id
ON predictions (user_id);

CREATE INDEX IF NOT EXISTS ix_predictions_period_id
ON predictions (period_id);


-- =========================================
-- 5. BROWSER IDENTITIES
-- =========================================

CREATE TABLE IF NOT EXISTS browser_identities (
    id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(id),
    token_hash VARCHAR(64) NOT NULL UNIQUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS ix_browser_identities_user_id
ON browser_identities (user_id);

CREATE INDEX IF NOT EXISTS ix_browser_identities_token_hash
ON browser_identities (token_hash);
