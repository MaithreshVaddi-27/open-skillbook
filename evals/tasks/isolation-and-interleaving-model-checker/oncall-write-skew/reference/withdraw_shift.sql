-- Option 1: Lock shared parent schedule row OR Option 2: SERIALIZABLE + bounded 40001 retry.
BEGIN ISOLATION LEVEL SERIALIZABLE;
SELECT id FROM schedule_days WHERE shift_date = '2026-12-30' FOR UPDATE;
SELECT count(*) FROM oncall_shifts WHERE shift_date = '2026-12-30' AND on_call = true;
UPDATE oncall_shifts SET on_call = false WHERE shift_date = '2026-12-30' AND doctor_id = $1;
COMMIT;
