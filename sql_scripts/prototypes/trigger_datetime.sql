BEGIN;

CREATE TEMP TABLE resource_temp (
    id bigint PRIMARY KEY,
    created_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP,
    update_at timestamptz NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TEMP TABLE resource_subtype (
    id int REFERENCES resource_temp (id),
    title text NOT NULL
);

CREATE OR REPLACE FUNCTION pg_temp.update_time_on_resource_subtype_change()
RETURNS trigger
LANGUAGE plpgsql
AS $$ 
BEGIN
    UPDATE pg_temp.resource_temp
    SET update_at = clock_timestamp()
    WHERE id = NEW.id;
RETURN NEW;
END;
$$;


CREATE TRIGGER resource_subtype_changed
AFTER UPDATE ON resource_subtype
FOR EACH ROW
WHEN (OLD.* IS DISTINCT FROM NEW.*)
EXECUTE FUNCTION pg_temp.update_time_on_resource_subtype_change();

-- TEST --
INSERT INTO resource_temp (id) VALUES (1);

INSERT INTO resource_subtype (id, title)
VALUES (1, 'Original title');

SELECT update_at AS before_change
FROM resource_temp
WHERE id = 1;

UPDATE resource_subtype
SET title = 'Changed title'
WHERE id = 1;

SELECT update_at AS after_change
FROM resource_temp
WHERE id = 1;
--END TEST --



ROLLBACK;