-- Mini lead package table DDL for fixture verification
CREATE TABLE lead_package (
    package_id BIGINT PRIMARY KEY,
    status VARCHAR(16) NOT NULL DEFAULT 'ACTIVE',
    is_deleted TINYINT NOT NULL DEFAULT 0,
    daily_quota INT NOT NULL DEFAULT 0,
    sent_today INT NOT NULL DEFAULT 0,
    priority INT NULL,
    score DECIMAL(5,2) NOT NULL DEFAULT 0.00,
    created_at TIMESTAMP NOT NULL
);

CREATE TABLE lead_dispatch_log (
    id BIGINT PRIMARY KEY,
    package_id BIGINT NOT NULL,
    phone_hash VARCHAR(64) NOT NULL,
    dispatch_date DATE NOT NULL,
    UNIQUE KEY uk_pkg_phone_date (package_id, phone_hash, dispatch_date)
);
