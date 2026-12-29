ALTER ROLE garmin_migrator IN DATABASE garmin_pulse
    SET search_path TO core, raw, analytics, ml;

ALTER ROLE garmin_app IN DATABASE garmin_pulse
    SET search_path TO core, raw, analytics, ml;

ALTER ROLE garmin_readonly IN DATABASE garmin_pulse
    SET search_path TO analytics, core, ml;

ALTER ROLE garmin_readonly IN DATABASE garmin_pulse
    SET default_transaction_read_only TO on;
