import logging

from src.cli import build_parser, select_files, report_files
from src.pipeline import Pipeline
from src.tasks import ExtractTask, TransformTask, LoadTask
from src.logger import setup_logger
from src.discovery import ANPDiscovery


def run_file(context):
    pipeline = Pipeline([
        ExtractTask(),
        TransformTask(),
        LoadTask()
    ])

    result = pipeline.run(context.copy())

    print(f"Registros extraídos: {len(result['df_raw'])}")
    print(f"Registros transformados: {len(result['df_transformed'])}")

    return result["loaded_records"]


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)

    files = select_files(args, parser, ANPDiscovery())
    report_files(files, args)

    if args.dry_run:
        print("Simulação concluída. Nenhum CSV foi baixado.")
        return

    setup_logger()

    total = 0

    for index, file in enumerate(files, start=1):
        period = f"{file['year']}-{file['month']:02d}"

        logging.info(
            "[%s/%s] Processando %s",
            index, len(files), period
        )

        total += run_file(file)

    print("\nPipeline finalizado com sucesso!")
    print(f"Períodos processados: {len(files)}")
    print(f"Registros processados: {total}")


if __name__ == "__main__":
    main()
