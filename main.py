import argparse

from src.pipeline import Pipeline
from src.tasks import ExtractTask, TransformTask, LoadTask
from src.logger import setup_logger
from src.discovery import ANPDiscovery


def main():

    setup_logger()

    parser = argparse.ArgumentParser()

    parser.add_argument("--year", type=int)
    parser.add_argument("--month", type=int, choices=range(1, 13))

    args = parser.parse_args()

    if (args.year is None) != (args.month is None):
        parser.error("Informe o ano e o mês juntos.")

    discovery = ANPDiscovery()

    if args.year is not None:
        context = discovery.find(args.year, args.month)
    else:
        context = discovery.latest()

    pipeline = Pipeline([
        ExtractTask(),
        TransformTask(),
        LoadTask()
    ])

    result = pipeline.run(context)

    print("\nPipeline finalizado com sucesso!")
    print(f"Registros extraídos: {len(result['df_raw'])}")
    print(f"Registros transformados: {len(result['df_transformed'])}")
    print(f"Registros no destino: {result['loaded_records']}")


if __name__ == "__main__":
    main()
