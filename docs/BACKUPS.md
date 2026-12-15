# Backups (Litestream)

The SQLite database (`/data/earth.db` on the `eo-data` volume) is streamed continuously to an
S3-compatible bucket by [Litestream](https://github.com/benbjohnson/litestream) 0.5.19. Every committed
change reaches the bucket within about a second. A full snapshot is taken daily and kept 7 days, so any
point in the last 7 days can be restored.

Not backed up: the imagery cache (`/data/imagery`). Thumbnails are re-rendered from Copernicus on the next
request, which uses processing quota again (capped by `IMAGERY_DAILY_LIMIT`).

## Turn it on

1. Create a bucket at any S3-compatible provider (AWS S3, Backblaze B2, Cloudflare R2, Hetzner Object
   Storage, Scaleway, MinIO, ...) and an access key that can only read and write that bucket.
   Use a private bucket. The database holds no personal data today, but keep it private anyway.
2. Add to the server `.env` (never commit it):
   ```
   LITESTREAM_REPLICA_URL=s3://<bucket>/earth-observatory/earth.db?endpoint=<https://s3.provider.example>&region=<region>
   LITESTREAM_ACCESS_KEY_ID=...
   LITESTREAM_SECRET_ACCESS_KEY=...
   ```
   On AWS S3 itself, leave out `endpoint` (`s3://<bucket>/earth-observatory/earth.db?region=eu-central-1`).
3. Start the stack with the `backup` profile:
   ```
   docker compose --profile prod --profile backup up -d
   ```
   - `restore` runs once before `api`. If `/data/earth.db` is missing and the bucket has a backup, it
     restores it. Otherwise it does nothing and exits.
   - `litestream` replicates `/data/earth.db` to the bucket for as long as the stack runs.
4. Check it: `docker compose --profile backup logs litestream` should show `snapshot complete` and no
   errors. The bucket should contain an `earth-observatory/earth.db/` prefix with `.ltx` files.

Without `--profile backup` nothing changes: `api` and `worker` start as before and nothing is backed up.

## Restore

### New server or lost volume (latest state)

Set the same three `LITESTREAM_*` values in `.env` and start the stack as above. With an empty
`eo-data` volume, `restore` brings the database back before `api` starts, and `api` then runs any newer
migrations. Nothing else to do.

### Roll back to an earlier point in time

```
docker compose --profile backup stop api worker litestream
# restore a copy next to the live database (the live file is not touched):
docker compose --profile backup run --rm restore restore -timestamp 2026-12-15T10:00:00Z -o /data/earth.db.restored /data/earth.db
# check the copy, then swap it in (the -wal and -shm files belong to the old database):
docker compose --profile backup run --rm --entrypoint sh restore -c \
  'cd /data && mv earth.db earth.db.old && rm -f earth.db-wal earth.db-shm && mv earth.db.restored earth.db'
docker compose --profile prod --profile backup up -d
```

Keep `earth.db.old` until you're sure, then delete it. `-dry-run` instead of `-o ...` shows the restore
plan without writing anything. Timestamps are UTC.

## How it is tested

`scripts/check-backup-restore.sh` runs the real compose stack with `--profile backup`, but with a local
Docker volume as the replica (`file:///backup/...`) instead of a bucket. It writes a marker row, deletes
the data volume, starts the stack again and checks that `restore` brought back the marker row and the same
record counts, that SQLite's integrity check passes, and that `restore` leaves an existing database alone.
CI runs it on every PR (job `backup-restore`). Run it locally with Docker:

```
scripts/check-backup-restore.sh
```

It does not test a real bucket. After turning backups on, do one real restore drill: restore with
`-o /data/earth.db.restored` as above and compare record counts.
