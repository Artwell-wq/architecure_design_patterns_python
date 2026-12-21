"""Dataclasses the handlers read, return, and store.

Request models are what a route reads. Response models are what a route returns
and their names end in Response. File records are rows loaded from a JSON file.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Optional, Union

from models.enums import Gender, Period

Number = Union[int, float]


# Request models


@dataclass
class LogRequest:
    type: Any
    minutes: Any


@dataclass
class ActivityRequest:
    name: Any
    calories_per_60_min: Any


@dataclass
class PeriodRequest:
    period: Optional[str]


@dataclass
class UserRequest:
    age: Optional[str]
    gender: Optional[str]
    weight_kg: Optional[str]
    height_cm: Optional[str]
    goal: Optional[str]


# File records


@dataclass
class ActivityRecord:
    name: str
    calories_per_60_min: Number


@dataclass
class LogRow:
    type: str
    minutes: Number
    logged_at: str


@dataclass
class ActivityLogged:
    type: str
    minutes: Number
    calories: int
    at: str
    event: str = "activity_logged"


@dataclass
class WeeklyGoalReached:
    calories: int
    goal: int
    at: str
    event: str = "weekly_goal_reached"


@dataclass
class UserRecord:
    age: Number
    gender: Gender
    weight_kg: Number
    height_cm: Number
    goal: str


# Response models


@dataclass
class LogResponse:
    type: str
    minutes: Number
    calories: int
    logged_at: str
    weekly_calories: int
    weekly_goal: int
    goal_reached: bool


@dataclass
class ActivityResponse:
    name: str
    calories_per_60_min: Number


@dataclass
class CaloriesLog:
    """One line inside CaloriesResponse."""

    type: str
    minutes: Number
    logged_at: str
    calories: int


@dataclass
class CaloriesResponse:
    period: Period
    window_from: str
    to: str
    total_calories: int
    count: int
    logs: list[CaloriesLog] = field(default_factory=list)

    def to_dict(self):
        # "from" is a Python keyword, so the field is window_from.
        return {
            "period": self.period.value,
            "from": self.window_from,
            "to": self.to,
            "total_calories": self.total_calories,
            "count": self.count,
            "logs": [asdict(log) for log in self.logs],
        }


@dataclass
class UserProfileResponse:
    age: Number
    gender: str
    weight_kg: Number
    height_cm: Number
    goal: str


@dataclass
class TargetsResponse:
    period: str
    calories_burned: int
    weekly_calories: int
    activity_level: str
    activity: str
    daily_targets: Optional[dict]
    bmr: Optional[Number]
    tdee: Optional[Number]


@dataclass
class RequestStatsResponse:
    count: int
    last_path: Optional[str]
    last_seconds: Optional[float]


@dataclass
class ErrorResponse:
    error: str


@dataclass
class MacrosQuery:
    """The query sent to the macros API."""

    age: Number
    gender: str
    weight_kg: Number
    height_cm: Number
    activity: str
    goal: str
