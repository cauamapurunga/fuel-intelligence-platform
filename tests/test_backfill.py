from unittest.mock import Mock, patch

import pytest

from main import main
from src.cli import build_parser, select_files
from src.discovery import ANPDiscovery


@pytest.fixture
def monthly_files():
    return [
        {"year": 2026, "month": 11},
        {"year": 2026, "month": 1},
        {"year": 2025, "month": 12},
        {"year": 2023, "month": 1}
    ]


def test_discovery_latest(monthly_files):
    discovery = ANPDiscovery()

    with patch.object(
        discovery, "discover", return_value=monthly_files
    ):
        assert discovery.latest() == monthly_files[0]


def test_discovery_find(monthly_files):
    discovery = ANPDiscovery()

    with patch.object(
        discovery, "discover", return_value=monthly_files
    ):
        assert discovery.find(2026, 1) == monthly_files[1]


def test_backfill_chronological(monthly_files):
    discovery = ANPDiscovery()

    with patch.object(
        discovery, "discover", return_value=monthly_files
    ):
        result = discovery.between(2023, 2026)

    assert result == list(reversed(monthly_files))


def test_backfill_single_year(monthly_files):
    discovery = ANPDiscovery()

    with patch.object(
        discovery, "discover", return_value=monthly_files
    ):
        result = discovery.between(2026, 2026)

    assert result == list(reversed(monthly_files[:2]))


def test_backfill_empty(monthly_files):
    discovery = ANPDiscovery()

    with patch.object(
        discovery, "discover", return_value=monthly_files
    ):
        with pytest.raises(ValueError):
            discovery.between(2020, 2021)


@pytest.mark.parametrize("arguments", [
    ["--year", "2026"],
    ["--start-year", "2026"],
    ["--start-year", "2026", "--end-year", "2023"],
    ["--year", "2026", "--month", "13"]
])
def test_invalid_arguments(arguments):
    parser = build_parser()
    discovery = Mock()

    with pytest.raises(SystemExit):
        args = parser.parse_args(arguments)
        select_files(args, parser, discovery)

    assert not discovery.mock_calls


def test_dry_run(monthly_files):
    with patch("main.ANPDiscovery") as discovery, patch(
        "main.run_file"
    ) as run_file:

        discovery.return_value.between.return_value = monthly_files

        main([
            "--start-year", "2023",
            "--end-year", "2026",
            "--dry-run"
        ])

    run_file.assert_not_called()
