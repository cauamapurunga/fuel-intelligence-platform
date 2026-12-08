from unittest.mock import Mock

import pytest

from src.pipeline import Pipeline


def test_pipeline_execution_order():
    execution_order = []

    extract = Mock()
    transform = Mock()
    load = Mock()

    extract.run.side_effect = (
        lambda context: execution_order.append("extract")
    )

    transform.run.side_effect = (
        lambda context: execution_order.append("transform")
    )

    load.run.side_effect = (
        lambda context: execution_order.append("load")
    )

    pipeline = Pipeline([extract, transform, load])

    pipeline.run({})

    assert execution_order == [
        "extract",
        "transform",
        "load"
    ]


def test_pipeline_stops_on_failure():
    extract = Mock()
    transform = Mock()
    load = Mock()

    transform.run.side_effect = ValueError(
        "Transformation failed"
    )

    pipeline = Pipeline([extract, transform, load])

    with pytest.raises(ValueError, match="Transformation failed"):
        pipeline.run({})

    extract.run.assert_called_once()
    transform.run.assert_called_once()
    load.run.assert_not_called()


def test_pipeline_returns_context():
    task = Mock()
    context = {"loaded_records": 10000}

    pipeline = Pipeline([task])

    result = pipeline.run(context)

    assert result is context
    task.run.assert_called_once_with(context)
