import logging

from functools import wraps
from time import perf_counter


def monitor_task(func):

    @wraps(func)
    def wrapper(self, *args, **kwargs):

        task_name = self.__class__.__name__

        start = perf_counter()

        logging.info(f"{task_name} | STARTED")

        try:
            result = func(self, *args, **kwargs)

            duration = perf_counter() - start

            logging.info(
                f"{task_name} | SUCCESS | {duration:.2f}s"
            )

            return result

        except Exception:
            duration = perf_counter() - start

            logging.exception(
                f"{task_name} | FAILED | {duration:.2f}s"
            )

            raise

    return wrapper
