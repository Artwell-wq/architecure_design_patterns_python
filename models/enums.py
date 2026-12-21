from enum import Enum


class ActivityLevel(str, Enum):
    """Lifestyle vocabulary, from least to most active."""

    NOT_ACTIVE = "not active"
    LITTLE_ACTIVITY = "little activity"
    MODERATE = "moderate"
    ACTIVE = "active"
    VERY_ACTIVE = "very active"


class Gender(str, Enum):
    MALE = "male"
    FEMALE = "female"


class Period(str, Enum):
    """The window a calories or targets call asks for."""

    DAY = "day"
    WEEK = "week"
    MONTH = "month"
