"""Importable sample jobs for live RQ Windows worker test (S3)."""


def sample_add(a: int, b: int) -> int:
    return a + b


def sample_fail() -> None:
    raise RuntimeError("expected_fwp_job_failure")

