"""Static checks that the deploy files agree with each other (no Docker needed).

The end-to-end backup and restore check is scripts/check-backup-restore.sh (CI job `backup-restore`).
"""

import re

from app.config import REPO_DIR


def _read(rel: str) -> str:
    return (REPO_DIR / rel).read_text()


def test_litestream_backs_up_the_database_the_image_uses():
    db_url = re.search(r"DATABASE_URL=sqlite:///(\S+)", _read("docker/Dockerfile"))
    paths = re.findall(r"^\s*- path: (\S+)", _read("docker/litestream.yml"), flags=re.M)
    assert db_url and paths == [db_url.group(1)]


def test_restore_targets_the_same_database_and_runs_as_the_app_user():
    compose = _read("compose.yaml")
    db_path = re.findall(r"^\s*- path: (\S+)", _read("docker/litestream.yml"), flags=re.M)[0]
    assert f'"-if-db-not-exists", "-if-replica-exists", "{db_path}"' in compose
    uid = re.search(r"useradd --system --uid (\d+)", _read("docker/Dockerfile")).group(1)
    assert compose.count(f'user: "{uid}"') == 2  # restore and litestream


def test_litestream_services_use_one_pinned_version():
    images = set(re.findall(r"image: (litestream/litestream:\S+)", _read("compose.yaml")))
    assert len(images) == 1
    assert re.fullmatch(r"litestream/litestream:\d+\.\d+\.\d+", images.pop())


def test_backup_settings_are_names_only_in_env_example():
    env = _read(".env.example")
    for name in ("LITESTREAM_REPLICA_URL", "LITESTREAM_ACCESS_KEY_ID", "LITESTREAM_SECRET_ACCESS_KEY"):
        assert re.search(rf"^{name}=$", env, flags=re.M), name
