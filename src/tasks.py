from src.task import Task
from src.decorators import monitor_task
from src.extract import ANPExtractor
from src.transform import ANPTransformer
from src.load import ANPLoader
from src.utils import calculate_checksum


class ExtractTask(Task):

    @monitor_task
    def run(self, context: dict):

        extractor = ANPExtractor(
            context["url"],
            context["raw_path"]
        )

        extractor.download()

        context["checksum"] = calculate_checksum(
            context["raw_path"]
        )

        context["df_raw"] = extractor.read()


class TransformTask(Task):

    @monitor_task
    def run(self, context: dict):

        transformer = ANPTransformer(context["df_raw"])

        context["df_transformed"] = transformer.transform()


class LoadTask(Task):

    @monitor_task
    def run(self, context: dict):

        loader = ANPLoader(
            context["df_transformed"],
            context["year"],
            context["month"],
            context["checksum"]
        )

        context["loaded_records"] = loader.load()
