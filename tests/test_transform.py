import pandas as pd
import pytest

from src.transform import ANPTransformer


@pytest.fixture
def raw_data():
    return pd.DataFrame({
        "Regiao - Sigla": ["NE"],
        "Estado - Sigla": ["CE"],
        "Municipio": ["FORTALEZA"],
        "Revenda": ["POSTO TESTE"],
        "CNPJ da Revenda": ["01.234.567/0001-89"],
        "Nome da Rua": ["RUA TESTE"],
        "Numero Rua": ["100"],
        "Complemento": [None],
        "Bairro": ["CENTRO"],
        "Cep": ["60000-000"],
        "Produto": ["GASOLINA"],
        "Data da Coleta": ["01/10/2026"],
        "Valor de Venda": ["6,50"],
        "Valor de Compra": [None],
        "Unidade de Medida": ["R$ / litro"],
        "Bandeira": ["SHELL"]
    }, dtype="string")


def test_transform_valid_data(raw_data):
    result = ANPTransformer(raw_data).transform()

    assert len(result) == 1
    assert result["cnpj"].iloc[0] == "01234567000189"
    assert result["zip_code"].iloc[0] == "60000000"
    assert result["sale_price"].iloc[0] == 6.50
    assert result["collection_date"].iloc[0] == pd.Timestamp("2026-10-01")
    assert pd.isna(result["purchase_price"].iloc[0])


def test_invalid_price(raw_data):
    raw_data.loc[0, "Valor de Venda"] = "-5,00"

    with pytest.raises(ValueError, match="Preços de venda inválidos"):
        ANPTransformer(raw_data).transform()


def test_invalid_cnpj(raw_data):
    raw_data.loc[0, "CNPJ da Revenda"] = "123"

    with pytest.raises(ValueError, match="CNPJs com formato inválido"):
        ANPTransformer(raw_data).transform()


def test_missing_required_field(raw_data):
    raw_data.loc[0, "Municipio"] = None

    with pytest.raises(ValueError, match="Campos obrigatórios"):
        ANPTransformer(raw_data).transform()


def test_duplicate_records(raw_data):
    duplicated = pd.concat(
        [raw_data, raw_data],
        ignore_index=True
    )

    result = ANPTransformer(duplicated).transform()

    assert len(result) == 1
    assert not result.duplicated().any()
