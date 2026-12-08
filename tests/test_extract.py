from unittest.mock import patch

import pytest
import requests

from src.extract import ANPExtractor


def test_download(tmp_path):
    raw_path = tmp_path / "data" / "test.csv"
    url = "https://example.com/test.csv"
    content = b"produto;preco\nGASOLINA;6,50\n"

    with patch("src.extract.requests.get") as mock_get:
        mock_get.return_value.content = content

        extractor = ANPExtractor(url, raw_path)
        extractor.download()

    assert raw_path.exists()
    assert raw_path.read_bytes() == content


def test_download_failure(tmp_path):
    raw_path = tmp_path / "test.csv"
    url = "https://example.com/test.csv"

    with patch("src.extract.requests.get") as mock_get:
        mock_get.return_value.raise_for_status.side_effect = (
            requests.HTTPError("404 Not Found")
        )

        extractor = ANPExtractor(url, raw_path)

        with pytest.raises(requests.HTTPError):
            extractor.download()

    assert not raw_path.exists()
