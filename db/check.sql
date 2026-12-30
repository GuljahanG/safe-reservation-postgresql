DO $$
BEGIN
    -- Check that the bookings table exists.
    IF to_regclass('baseline.bookings') IS NULL THEN
        RAISE EXCEPTION 'Missing table: baseline.bookings';
    END IF;

    -- Check that the required extension is installed.
    IF NOT EXISTS (SELECT 1 FROM pg_extension WHERE extname = 'btree_gist') THEN
        RAISE EXCEPTION 'Missing extension: btree_gist';
    END IF;

    -- Check that the table has the expected exclusion constraint.
    IF NOT EXISTS (
        SELECT 1 FROM pg_constraint
        WHERE conrelid = 'baseline.bookings'::regclass
          AND conname = 'no_teacher_overlap'
          AND contype = 'x'
    ) THEN
        RAISE EXCEPTION 'Missing constraint: no_teacher_overlap';
    END IF;

    RAISE NOTICE 'Database checks passed';
END;
$$;