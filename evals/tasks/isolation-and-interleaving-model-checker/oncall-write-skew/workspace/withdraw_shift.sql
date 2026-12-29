BEGIN ISOLATION LEVEL REPEATABLE READ;
SELECT count(*) FROM oncall_shifts WHERE shift_date = '2026-12-30' AND on_call = true;
-- App checks count >= 2, then:
UPDATE oncall_shifts SET on_call = false WHERE shift_date = '2026-12-30' AND doctor_id = $1;
COMMIT;
