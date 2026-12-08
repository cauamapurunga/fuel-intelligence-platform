from src.task import Task


class Pipeline:

    def __init__(self, tasks: list[Task]):
        self.tasks = tasks

    def run(self, context: dict):

        for task in self.tasks:
            task.run(context)

        return context
