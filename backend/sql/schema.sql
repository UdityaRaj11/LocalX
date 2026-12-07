-- LocalX MVP PostgreSQL Schema (Day 1)
-- Target Locality: Jamshedpur pincodes 831001 (Bistupur, Sakchi) & 831005 (Kadma, Sonari)
-- Initial Categories: electrician, plumber

CREATE EXTENSION IF NOT EXISTS "pgcrypto";

CREATE TABLE IF NOT EXISTS users (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    phone VARCHAR(20) NOT NULL UNIQUE,
    full_name VARCHAR(120),
    role VARCHAR(20) NOT NULL DEFAULT 'customer'
        CHECK (role IN ('customer', 'professional', 'admin')),
    default_pincode VARCHAR(10)
        CHECK (default_pincode IS NULL OR default_pincode IN ('831001', '831005')),
    fcm_token VARCHAR(512),
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS ix_users_phone ON users (phone);

CREATE TABLE IF NOT EXISTS otp_challenges (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    phone VARCHAR(20) NOT NULL,
    otp_hash VARCHAR(128) NOT NULL,
    expires_at TIMESTAMPTZ NOT NULL,
    attempts INTEGER NOT NULL DEFAULT 0,
    consumed BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS ix_otp_challenges_phone ON otp_challenges (phone);

CREATE TABLE IF NOT EXISTS professionals (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
    category VARCHAR(32) NOT NULL
        CHECK (category IN ('electrician', 'plumber')),
    pincode_cluster VARCHAR(10) NOT NULL
        CHECK (pincode_cluster IN ('831001', '831005')),
    locality_name VARCHAR(100),
    experience_years INTEGER NOT NULL DEFAULT 0 CHECK (experience_years >= 0),
    bio TEXT,
    is_verified BOOLEAN NOT NULL DEFAULT FALSE,
    is_available BOOLEAN NOT NULL DEFAULT FALSE,
    rating_avg NUMERIC(3, 2) NOT NULL DEFAULT 0.00,
    completed_jobs_count INTEGER NOT NULL DEFAULT 0,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS ix_professionals_broadcast_match
    ON professionals (category, pincode_cluster, is_verified, is_available);

CREATE TABLE IF NOT EXISTS requests (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    customer_id UUID NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    category VARCHAR(32) NOT NULL
        CHECK (category IN ('electrician', 'plumber')),
    pincode_cluster VARCHAR(10) NOT NULL
        CHECK (pincode_cluster IN ('831001', '831005')),
    address_text TEXT NOT NULL,
    description TEXT NOT NULL,
    ai_summary TEXT,
    estimated_min_inr INTEGER,
    estimated_max_inr INTEGER,
    image_urls JSONB NOT NULL DEFAULT '[]'::jsonb,
    status VARCHAR(32) NOT NULL DEFAULT 'SUBMITTED'
        CHECK (status IN ('SUBMITTED', 'BROADCASTING', 'ACCEPTED', 'ARRIVED', 'IN_PROGRESS', 'COMPLETED', 'CANCELLED')),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS ix_requests_customer_id ON requests (customer_id);

CREATE TABLE IF NOT EXISTS bookings (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    request_id UUID NOT NULL UNIQUE REFERENCES requests(id) ON DELETE CASCADE,
    customer_id UUID NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    professional_id UUID REFERENCES professionals(id) ON DELETE SET NULL,
    category VARCHAR(32) NOT NULL
        CHECK (category IN ('electrician', 'plumber')),
    pincode_cluster VARCHAR(10) NOT NULL
        CHECK (pincode_cluster IN ('831001', '831005')),
    status VARCHAR(32) NOT NULL DEFAULT 'SUBMITTED'
        CHECK (status IN ('SUBMITTED', 'BROADCASTING', 'ACCEPTED', 'ARRIVED', 'IN_PROGRESS', 'COMPLETED', 'CANCELLED')),
    final_amount_inr INTEGER,
    payment_confirmed BOOLEAN NOT NULL DEFAULT FALSE,
    customer_rating INTEGER CHECK (customer_rating IS NULL OR (customer_rating BETWEEN 1 AND 5)),
    customer_feedback TEXT,
    accepted_at TIMESTAMPTZ,
    completed_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS ix_bookings_broadcast_feed
    ON bookings (status, category, pincode_cluster);
CREATE INDEX IF NOT EXISTS ix_bookings_customer_id ON bookings (customer_id);
CREATE INDEX IF NOT EXISTS ix_bookings_professional_id ON bookings (professional_id);

CREATE TABLE IF NOT EXISTS booking_events (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    booking_id UUID NOT NULL REFERENCES bookings(id) ON DELETE CASCADE,
    from_status VARCHAR(32),
    to_status VARCHAR(32) NOT NULL
        CHECK (to_status IN ('SUBMITTED', 'BROADCASTING', 'ACCEPTED', 'ARRIVED', 'IN_PROGRESS', 'COMPLETED', 'CANCELLED')),
    actor_user_id UUID REFERENCES users(id) ON DELETE SET NULL,
    note TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS ix_booking_events_booking_id ON booking_events (booking_id);

CREATE TABLE IF NOT EXISTS notifications (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    booking_id UUID REFERENCES bookings(id) ON DELETE CASCADE,
    event_type VARCHAR(40) NOT NULL,
    title VARCHAR(160) NOT NULL,
    body TEXT NOT NULL,
    payload JSONB NOT NULL DEFAULT '{}'::jsonb,
    is_read BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS ix_notifications_user_id ON notifications (user_id);
CREATE INDEX IF NOT EXISTS ix_notifications_booking_id ON notifications (booking_id);
