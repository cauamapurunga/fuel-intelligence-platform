import os
import psycopg
import pandas as pd
import logging

from datetime import date
from dotenv import load_dotenv

load_dotenv()


class ANPLoader:

    def __init__(
        self,
        df: pd.DataFrame,
        year: int,
        month: int,
        checksum: str
    ):
        self.df = df
        self.source_month = date(year, month, 1)
        self.checksum = checksum

    def connect(self):
        return psycopg.connect(
            host=os.environ["POSTGRES_HOST"],
            port=int(os.environ["POSTGRES_PORT"]),
            dbname=os.environ["POSTGRES_DB"],
            user=os.environ["POSTGRES_USER"],
            password=os.environ["POSTGRES_PASSWORD"],
            connect_timeout=10
        )

    def create_table(self, cursor):

        cursor.execute("""
            CREATE SCHEMA IF NOT EXISTS staging;
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS staging.fuel_prices (
                region TEXT,
                state TEXT NOT NULL,
                city TEXT NOT NULL,
                station_name TEXT,
                cnpj VARCHAR(14) NOT NULL,
                street TEXT,
                street_number TEXT,
                address_complement TEXT,
                neighborhood TEXT,
                zip_code VARCHAR(8),
                fuel_type TEXT NOT NULL,
                collection_date DATE NOT NULL,
                sale_price NUMERIC NOT NULL,
                purchase_price NUMERIC,
                unit TEXT,
                brand TEXT,
                source_month DATE NOT NULL
            );
        """)

        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_fuel_prices_source_month
            ON staging.fuel_prices (source_month);
        """)

    def create_control_table(self, cursor):

        cursor.execute("""
            CREATE SCHEMA IF NOT EXISTS metadata;
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS metadata.ingestion_control (
                source_month DATE PRIMARY KEY,
                checksum TEXT NOT NULL,
                record_count INTEGER NOT NULL,
                loaded_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
            );
        """)

    def is_already_loaded(self, cursor):

        cursor.execute("""
            SELECT checksum, record_count
            FROM metadata.ingestion_control
            WHERE source_month = %s;
        """, (self.source_month,))

        result = cursor.fetchone()

        return result == (self.checksum, len(self.df))

    def register_ingestion(self, cursor, record_count):

        cursor.execute("""
            INSERT INTO metadata.ingestion_control (
                source_month,
                checksum,
                record_count,
                loaded_at
            )
            VALUES (%s, %s, %s, NOW())

            ON CONFLICT (source_month)
            DO UPDATE SET
                checksum = EXCLUDED.checksum,
                record_count = EXCLUDED.record_count,
                loaded_at = NOW();
        """, (
            self.source_month,
            self.checksum,
            record_count
        ))

    def load(self):

        if self.df.empty:
            raise ValueError("DataFrame vazio.")

        columns = [
            "region",
            "state",
            "city",
            "station_name",
            "cnpj",
            "street",
            "street_number",
            "address_complement",
            "neighborhood",
            "zip_code",
            "fuel_type",
            "collection_date",
            "sale_price",
            "purchase_price",
            "unit",
            "brand"
        ]

        rows = self.df[columns].astype(object)

        rows["collection_date"] = (
            self.df["collection_date"].dt.date
        )

        rows = rows.where(pd.notna(rows), None)

        with self.connect() as conn:
            with conn.cursor() as cursor:

                self.create_table(cursor)
                self.create_control_table(cursor)

                if self.is_already_loaded(cursor):
                    logging.info(
                        "SKIPPED | Arquivo sem alterações: %s",
                        self.source_month
                    )

                    return len(self.df)

                cursor.execute("""
                    DELETE FROM staging.fuel_prices
                    WHERE source_month = %s;
                """, (self.source_month,))

                with cursor.copy("""
                    COPY staging.fuel_prices (
                        region,
                        state,
                        city,
                        station_name,
                        cnpj,
                        street,
                        street_number,
                        address_complement,
                        neighborhood,
                        zip_code,
                        fuel_type,
                        collection_date,
                        sale_price,
                        purchase_price,
                        unit,
                        brand,
                        source_month
                    ) FROM STDIN
                """) as copy:

                    for row in rows.itertuples(
                        index=False, name=None
                    ):
                        copy.write_row(
                            (*row, self.source_month)
                        )

                cursor.execute("""
                    SELECT COUNT(*)
                    FROM staging.fuel_prices
                    WHERE source_month = %s;
                """, (self.source_month,))

                loaded = cursor.fetchone()[0]

                if loaded != len(self.df):
                    raise ValueError(
                        "Divergência na quantidade de registros."
                    )
                self.register_ingestion(cursor, loaded)

        print(f"Registros carregados: {loaded}")

        return loaded
