BEGIN;

CREATE SCHEMA baseline;

ALTER DATABASE booking_lab
SET search_path TO baseline, public;


ALTER DATABASE booking_lab
SET timezone TO 'Asia/Ashgabat';


ALTER DATABASE booking_lab
SET default_transaction_isolation TO 'read committed';

COMMIT;