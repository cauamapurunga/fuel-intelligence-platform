import argparse


def build_parser():
    parser = argparse.ArgumentParser(
        description="Pipeline de preços de combustíveis da ANP"
    )

    parser.add_argument("--year", type=int)
    parser.add_argument("--month", type=int, choices=range(1, 13))
    parser.add_argument("--start-year", type=int)
    parser.add_argument("--end-year", type=int)
    parser.add_argument("--dry-run", action="store_true")

    return parser


def select_files(args, parser, discovery):
    single = args.year is not None or args.month is not None
    historical = (
        args.start_year is not None
        or args.end_year is not None
    )

    if single and historical:
        parser.error("Escolha um mês ou um intervalo de anos.")

    if single:
        if args.year is None or args.month is None:
            parser.error("Informe o ano e o mês juntos.")

        if not 1 <= args.year <= 9999:
            parser.error("Ano inválido.")

        return [discovery.find(args.year, args.month)]

    if historical:
        if args.start_year is None or args.end_year is None:
            parser.error("Informe os anos inicial e final.")

        if not 1 <= args.start_year <= args.end_year <= 9999:
            parser.error("Intervalo de anos inválido.")

        return discovery.between(
            args.start_year, args.end_year
        )

    return [discovery.latest()]


def report_files(files, args):
    print(f"\nArquivos selecionados: {len(files)}")

    for file in files:
        print(f"  {file['year']}-{file['month']:02d}")

    if args.start_year is not None:
        available = {
            (f["year"], f["month"]) for f in files
        }

        missing = [
            f"{year}-{month:02d}"
            for year in range(args.start_year, args.end_year + 1)
            for month in range(1, 13)
            if (year, month) not in available
        ]

        if missing:
            print("Meses não encontrados:", ", ".join(missing))
