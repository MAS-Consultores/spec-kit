-- Per-account login lockout (control 7). The counter itself lives in rate_limit_buckets
-- (key login-account:<sha256 of the email>), updated in the same transaction as these columns.
ALTER TABLE "users" ADD COLUMN "failed_login_count" INTEGER NOT NULL DEFAULT 0;
ALTER TABLE "users" ADD COLUMN "locked_until" TIMESTAMP(3);
