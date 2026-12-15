-- Run only during a controlled rollback to the pre-002 app, with writes paused.
-- Supply receipt_years and device_years as integer psql variables.
BEGIN;
CREATE FUNCTION happi.close_legacy_receipts() RETURNS trigger
LANGUAGE plpgsql SECURITY INVOKER SET search_path = pg_catalog AS $$
DECLARE
    closed timestamp := statement_timestamp() AT TIME ZONE 'UTC';
BEGIN
    UPDATE happi.consent_receipts
       SET user_id = NULL, closed_at = closed,
           expires = closed + make_interval(years => TG_ARGV[0]::integer),
           device_expires = closed + make_interval(years => TG_ARGV[1]::integer)
     WHERE user_id = OLD.id;
    RETURN OLD;
END;
$$;
CREATE TRIGGER close_legacy_receipts BEFORE DELETE ON happi.users
FOR EACH ROW EXECUTE FUNCTION happi.close_legacy_receipts(:'receipt_years', :'device_years');
COMMIT;
