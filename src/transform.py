import logging
import pandas as pd

class ANPTransformer:

    def __init__(self, df):
        self.df = df.copy()

    def rename_columns(self):

        column_mapping = {
            "Regiao - Sigla": "region",
            "Estado - Sigla": "state",
            "Municipio": "city",
            "Revenda": "station_name",
            "CNPJ da Revenda": "cnpj",
            "Nome da Rua": "street",
            "Numero Rua": "street_number",
            "Complemento": "address_complement",
            "Bairro": "neighborhood",
            "Cep": "zip_code",
            "Produto": "fuel_type",
            "Data da Coleta": "collection_date",
            "Valor de Venda": "sale_price",
            "Valor de Compra": "purchase_price",
            "Unidade de Medida": "unit",
            "Bandeira": "brand"
        }

        self.df = self.df.rename(
            columns=column_mapping,
            errors="raise"
        )

    def normalize_identifiers(self):
        self.df["cnpj"] = (
            self.df["cnpj"]
            .str.replace(r"[./\-\s]", "", regex=True)
            .str.upper()
        )

        self.df["zip_code"] = (
            self.df["zip_code"]
            .str.replace("-", "", regex=False)
            .str.strip()
        )

    def convert_dates(self):
        self.df["collection_date"] = pd.to_datetime(
            self.df["collection_date"],
            format="%d/%m/%Y",
            errors="raise"
        )

    def convert_prices(self):
        for column in ["sale_price", "purchase_price"]:
            self.df[column] = pd.to_numeric(
                self.df[column].str.replace(
                    ",", ".", regex=False
                ),
                errors="raise"
            ).astype("Float64")

    def remove_duplicates(self):
        before = len(self.df)

        self.df = self.df.drop_duplicates(
            keep="first"
        ).reset_index(drop=True)

        removed = before - len(self.df)

        if removed > 0:
            logging.warning(
                "Registros duplicados removidos: %s",
                removed
            )

    def validate_data(self):

        required_columns = [
            "cnpj",
            "state",
            "city",
            "fuel_type",
            "collection_date",
            "sale_price"
        ]

        if self.df[required_columns].isna().any().any():
            raise ValueError("Campos obrigatórios possuem valores nulos.")

        if (self.df["sale_price"] <= 0).any():
            raise ValueError("Preços de venda inválidos.")

        if not self.df["cnpj"].str.fullmatch(r"[A-Z0-9]{12}[0-9]{2}").all():
            raise ValueError("CNPJs com formato inválido.")

        if self.df.duplicated().any():
            raise ValueError("Registros duplicados encontrados.")

        print("Validações de qualidade concluídas com sucesso!")

    def transform(self):
        self.rename_columns()
        self.normalize_identifiers()
        self.convert_dates()
        self.convert_prices()
        self.remove_duplicates()
        self.validate_data()

        return self.df
