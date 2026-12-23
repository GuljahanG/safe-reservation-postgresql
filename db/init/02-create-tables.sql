BEGIN;

-- Create teachers table
CREATE TABLE baseline.teachers (
    id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    full_name VARCHAR(150) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Create students table
CREATE TABLE baseline.students (
    id INTEGER GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    full_name VARCHAR(150) NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Enable GiST equality comparisons for integer teacher IDs
CREATE EXTENSION IF NOT EXISTS btree_gist;
-- Create bookings table with overlap protection
CREATE TABLE baseline.bookings (
    id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,

    teacher_id INTEGER NOT NULL,
    student_id INTEGER NOT NULL,

    starts_at TIMESTAMPTZ NOT NULL,
    ends_at TIMESTAMPTZ NOT NULL,

    -- Automatically generate the lesson time range
    lesson_time TSTZRANGE GENERATED ALWAYS AS (
        tstzrange(starts_at, ends_at, '[)')
    ) STORED NOT NULL,

    status VARCHAR(20) NOT NULL DEFAULT 'active',

    created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_bookings_teacher
        FOREIGN KEY (teacher_id)
        REFERENCES baseline.teachers(id),

    CONSTRAINT fk_bookings_student
        FOREIGN KEY (student_id)
        REFERENCES baseline.students(id),

    CONSTRAINT chk_booking_time
        CHECK (ends_at > starts_at),

    CONSTRAINT chk_booking_status
        CHECK (status IN ('active', 'cancelled')),

    -- Prevent overlapping active bookings
    CONSTRAINT no_teacher_overlap
        EXCLUDE USING gist (
            teacher_id WITH =,
            lesson_time WITH &&
        )
        WHERE (status = 'active')
);

-- Prevent identical starting times for active bookings
CREATE UNIQUE INDEX uq_active_teacher_start
    ON baseline.bookings (teacher_id, starts_at)
    WHERE status = 'active';
    
-- CREATE TABLE baseline.bookings (
--     id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,

--     teacher_id INTEGER NOT NULL,
--     student_id INTEGER NOT NULL,

--     starts_at TIMESTAMPTZ NOT NULL,
--     ends_at TIMESTAMPTZ NOT NULL,

--     status VARCHAR(20) NOT NULL DEFAULT 'active',

--     created_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
--     updated_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

--     CONSTRAINT fk_bookings_teacher
--         FOREIGN KEY (teacher_id)
--         REFERENCES baseline.teachers(id),

--     CONSTRAINT fk_bookings_student
--         FOREIGN KEY (student_id)
--         REFERENCES baseline.students(id),

--     CONSTRAINT chk_booking_time
--         CHECK (ends_at > starts_at),

--     CONSTRAINT chk_booking_status
--         CHECK (status IN ('active', 'cancelled'))
-- );

COMMIT;