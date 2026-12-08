import requests

from bs4 import BeautifulSoup
from urllib.parse import urljoin


class ANPDiscovery:

    URL = (
        "https://www.gov.br/anp/pt-br/"
        "centrais-de-conteudo/dados-abertos/"
        "serie-historica-de-precos-de-combustiveis"
    )

    MONTHS = {
        "janeiro": 1,
        "fevereiro": 2,
        "março": 3,
        "abril": 4,
        "maio": 5,
        "junho": 6,
        "julho": 7,
        "agosto": 8,
        "setembro": 9,
        "outubro": 10,
        "novembro": 11,
        "dezembro": 12
    }

    def discover(self):

        response = requests.get(self.URL, timeout=60)
        response.raise_for_status()

        soup = BeautifulSoup(response.text, "html.parser")

        section = next(
            (
                heading for heading in soup.find_all("h3")
                if "Etanol Hidratado + Gasolina C"
                in heading.get_text(" ", strip=True)
            ),
            None
        )

        if section is None:
            raise ValueError("Seção de combustíveis não encontrada.")

        files = []

        for element in section.find_all_next(["a", "h2", "h3"]):

            if element.name in ["h2", "h3"]:
                break

            text = element.get_text(" ", strip=True).lower()
            parts = text.split()

            if len(parts) != 3:
                continue

            month_name, _, year = parts

            if month_name not in self.MONTHS:
                continue

            if not year.isdigit() or not element.get("href"):
                continue

            month = self.MONTHS[month_name]
            year = int(year)

            files.append({
                "year": year,
                "month": month,
                "url": urljoin(response.url, element["href"]),
                "raw_path": (
                    f"data/raw/{year}/"
                    f"{month:02d}-gasolina-etanol.csv"
                )
            })

        if not files:
            raise ValueError("Nenhum arquivo encontrado na ANP.")

        return sorted(
            files,
            key=lambda file: (file["year"], file["month"]),
            reverse=True
        )

    def latest(self):
        return self.discover()[0]

    def find(self, year: int, month: int):

        for file in self.discover():

            if file["year"] == year and file["month"] == month:
                return file

        raise ValueError(
            f"Arquivo não encontrado para {year}-{month:02d}."
        )
