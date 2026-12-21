"""Concrete creator for every record the handlers use.

A handler calls one create_* function and then uses the object it returns.
Handlers never call a dataclass constructor or fill fields themselves.
"""

from models.const import CAL_PER_HOUR, WEEKLY_GOAL
from models.data import (
    ActivityLogged,
    ActivityRecord,
    ActivityRequest,
    ActivityResponse,
    CaloriesLog,
    ErrorResponse,
    LogRequest,
    LogResponse,
    LogRow,
    MacrosQuery,
    PeriodRequest,
    RequestStatsResponse,
    TargetsResponse,
    UserProfileResponse,
    UserRecord,
    UserRequest,
    WeeklyGoalReached,
)
from models.enums import Gender


def burned_calories(calories_per_60_min, minutes):
    """Calories are worked out when needed, never stored on a LogRow."""
    return int(round(calories_per_60_min * float(minutes) / 60))


# Requests


def create_log_request(body):
    return LogRequest(type=body.get("type"), minutes=body.get("minutes"))


def create_activity_request(body):
    return ActivityRequest(
        name=body.get("name"),
        calories_per_60_min=body.get(CAL_PER_HOUR),
    )


def create_period_request(args):
    return PeriodRequest(period=args.get("period"))


def create_user_request(args):
    return UserRequest(
        age=args.get("age"),
        gender=args.get("gender"),
        weight_kg=args.get("weight_kg"),
        height_cm=args.get("height_cm"),
        goal=args.get("goal"),
    )


# File records


def create_log_row(activity_type, minutes, logged_at):
    return LogRow(
        type=activity_type,
        minutes=minutes,
        logged_at=logged_at,
    )


def create_log_records(rows):
    return [
        create_log_row(row["type"], row["minutes"], row["logged_at"]) for row in rows
    ]


def create_activity_record(name, calories_per_60_min):
    return ActivityRecord(name=name, calories_per_60_min=calories_per_60_min)


def create_activity_records(rows):
    return [create_activity_record(row["name"], row[CAL_PER_HOUR]) for row in rows]


def create_activity_logged(log_row, calories):
    return ActivityLogged(
        type=log_row.type,
        minutes=log_row.minutes,
        calories=calories,
        at=log_row.logged_at,
    )


def create_weekly_goal_reached(calories, at):
    return WeeklyGoalReached(calories=calories, goal=WEEKLY_GOAL, at=at)


def create_notice_records(rows):
    """A stored weekly_goal_reached row keeps its own goal; others are activity."""
    notices = []
    for row in rows:
        if row.get("event") == "weekly_goal_reached":
            notices.append(
                WeeklyGoalReached(
                    calories=row["calories"], goal=row["goal"], at=row["at"]
                )
            )
        else:
            notices.append(
                ActivityLogged(
                    type=row["type"],
                    minutes=row["minutes"],
                    calories=row["calories"],
                    at=row["at"],
                )
            )
    return notices


def create_user_records(profile):
    """data/user.json holds one profile object; it becomes a one-item list."""
    return [
        UserRecord(
            age=profile["age"],
            gender=Gender(profile["gender"]),
            weight_kg=profile["weight_kg"],
            height_cm=profile["height_cm"],
            goal=profile["goal"],
        )
    ]


# Responses


def create_log_response(log_row, calories, weekly_calories):
    return LogResponse(
        type=log_row.type,
        minutes=log_row.minutes,
        calories=calories,
        logged_at=log_row.logged_at,
        weekly_calories=weekly_calories,
        weekly_goal=WEEKLY_GOAL,
        goal_reached=weekly_calories >= WEEKLY_GOAL,
    )


def create_activity_response(record):
    return ActivityResponse(
        name=record.name, calories_per_60_min=record.calories_per_60_min
    )


def create_calories_log(log_row, calories):
    return CaloriesLog(
        type=log_row.type,
        minutes=log_row.minutes,
        logged_at=log_row.logged_at,
        calories=calories,
    )


def create_user_profile_response(age, gender, weight_kg, height_cm, goal):
    return UserProfileResponse(
        age=age,
        gender=gender.value,
        weight_kg=weight_kg,
        height_cm=height_cm,
        goal=goal,
    )


def create_targets_response(
    period, calories_burned, weekly_calories, level, activity, payload
):
    return TargetsResponse(
        period=period.value,
        calories_burned=calories_burned,
        weekly_calories=weekly_calories,
        activity_level=level.value,
        activity=activity,
        daily_targets=payload.get("daily_targets"),
        bmr=payload.get("bmr"),
        tdee=payload.get("tdee"),
    )


def create_request_stats_response(requests):
    """Copies the counter from the class 2 Requests singleton."""
    return RequestStatsResponse(
        count=requests.count,
        last_path=requests.last_path,
        last_seconds=requests.last_seconds,
    )


def create_error(message):
    return ErrorResponse(error=message)


def create_macros_query(user, activity):
    return MacrosQuery(
        age=user.age,
        gender=user.gender.value,
        weight_kg=user.weight_kg,
        height_cm=user.height_cm,
        activity=activity,
        goal=user.goal,
    )
