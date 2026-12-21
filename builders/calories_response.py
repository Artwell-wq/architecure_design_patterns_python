from models.const import TIME_FORMAT
from models.data import CaloriesResponse
from models.enums import Period


class CaloriesResponseBuilder:
    """Builds a CaloriesResponse step by step.

    The director (calories() in app.py) runs the steps in order. The builder only
    stores the window, the totals and the logs; it never decides which logs fall
    inside the window. Make a new builder for every request.
    """

    def __init__(self):
        self._period = None
        self._window_from = None
        self._to = None
        self._total_calories = 0
        self._count = 0
        self._logs = []

    def set_window(self, period, start, end):
        self._period = Period(period)
        self._window_from = start.strftime(TIME_FORMAT)
        self._to = end.strftime(TIME_FORMAT)
        return self

    def add_totals(self, total_calories, count):
        self._total_calories = total_calories
        self._count = count
        return self

    def add_logs(self, logs):
        self._logs = list(logs)
        return self

    def get_result(self):
        return CaloriesResponse(
            period=self._period,
            window_from=self._window_from,
            to=self._to,
            total_calories=self._total_calories,
            count=self._count,
            logs=self._logs,
        )
