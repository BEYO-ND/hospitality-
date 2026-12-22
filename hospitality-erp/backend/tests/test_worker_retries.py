"""Every Celery task retries a bounded number of times and fails loudly."""
import logging

import pytest

from app.settings import get_settings
from app.worker import (
    ResilientTask,
    celery_app,
    dispatch_all_tenants,
    dispatch_outbox_for_tenant,
    heartbeat,
    monitor_outbox,
    monitor_system,
)

TASKS = (dispatch_outbox_for_tenant, dispatch_all_tenants, monitor_outbox, monitor_system, heartbeat)


@pytest.mark.parametrize("task", TASKS)
def test_tasks_share_the_retry_policy(task) -> None:
    assert isinstance(task, ResilientTask)
    assert task.max_retries == 5
    assert task.autoretry_for == (Exception,)
    assert task.retry_backoff == 30
    assert task.retry_backoff_max == 600
    assert task.retry_jitter is True
    assert task.acks_late is True
    # The autoretry wrapper is really installed on the task.
    assert hasattr(task, "_orig_run")


def test_app_configures_late_acks_backend_and_monitor_schedule() -> None:
    assert celery_app.conf.task_acks_late is True
    assert celery_app.conf.task_reject_on_worker_lost is True
    assert celery_app.conf.worker_prefetch_multiplier == 1
    assert celery_app.conf.result_backend == get_settings().redis_url
    assert "monitor-outbox" in celery_app.conf.beat_schedule
    assert "monitor-system" in celery_app.conf.beat_schedule
    assert "worker-heartbeat" in celery_app.conf.beat_schedule


def test_permanent_failure_is_logged(caplog) -> None:
    caplog.set_level(logging.ERROR)
    dispatch_outbox_for_tenant.on_failure(RuntimeError("boom"), "task-1", (), {}, None)
    assert "failed permanently after 0 retries" in caplog.text
    assert "RuntimeError" in caplog.text
