from sqlalchemy import select

from app.db import make_engine, make_sessionmaker, migrate
from app.jobs.scheduler import run_adapter
from app.models import SourceRun


class OkAdapter:
    name, licence, attribution, interval_minutes = "Test OK", "CC0", "test", 60

    def enabled(self, settings):
        return True

    def run(self, session, settings):
        return 3


class FailingAdapter(OkAdapter):
    name = "Test fail"

    def run(self, session, settings):
        raise RuntimeError("upstream down")


def test_run_adapter_records_success_and_failure(settings):
    migrate(settings.database_url)
    factory = make_sessionmaker(make_engine(settings.database_url))
    ok = run_adapter(OkAdapter(), factory, settings)
    bad = run_adapter(FailingAdapter(), factory, settings)
    assert (ok.rows_added, ok.error) == (3, None)
    assert bad.error == "RuntimeError: upstream down" and bad.finished_at is not None
    with factory() as s:
        assert len(s.scalars(select(SourceRun)).all()) == 2
