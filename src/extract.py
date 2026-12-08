import requests
import pandas as pd
from pathlib import Path

class ANPExtractor:
    def __init__ (self, url, raw_path):
        self.url = url
        self.raw_path = Path(raw_path)

    def download(self):
        response = requests.get(self.url, timeout=60)
        response.raise_for_status()

        self.raw_path.parent.mkdir(parents=True, exist_ok=True)
        self.raw_path.write_bytes(response.content)
        print(f"Arquivo baixado e salvo em: {self.raw_path}")

    def read(self):
        df = pd.read_csv(self.raw_path, sep=";", encoding="utf-8", dtype="string")
        return df 