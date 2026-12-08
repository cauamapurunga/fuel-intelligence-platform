from src.utils import calculate_checksum


def test_calculate_checksum(tmp_path):
    file = tmp_path / "test.csv"
    file.write_bytes(b"abc")

    result = calculate_checksum(file)

    assert result == (
        "ba7816bf8f01cfea414140de5dae2223"
        "b00361a396177a9cb410ff61f20015ad"
    )


def test_checksum_changes(tmp_path):
    file = tmp_path / "test.csv"

    file.write_bytes(b"original")
    original_checksum = calculate_checksum(file)

    file.write_bytes(b"modified")
    modified_checksum = calculate_checksum(file)

    assert original_checksum != modified_checksum
