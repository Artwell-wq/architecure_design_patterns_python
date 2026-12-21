import json
import urllib.parse
import urllib.request
from dataclasses import asdict
from datetime import datetime, timedelta

from flask import Flask, jsonify, request

from builders.calories_response import CaloriesResponseBuilder
from decorators.request_log import request_log
from factories.records import (
    burned_calories,
    create_activity_logged,
    create_activity_record,
    create_activity_records,
    create_activity_request,
    create_activity_response,
    create_calories_log,
    create_error,
    create_log_records,
    create_log_request,
    create_log_response,
    create_log_row,
    create_macros_query,
    create_notice_records,
    create_period_request,
    create_request_stats_response,
    create_targets_response,
    create_user_profile_response,
    create_user_records,
    create_user_request,
    create_weekly_goal_reached,
)
from models.const import (
    ACTIVITY_FOR_API,
    LIFESTYLE_ACTIVITY,
    MIN_CAL_PER_WEEK,
    TIME_FORMAT,
    WEEKLY_GOAL,
)
from models.enums import ActivityLevel, Gender, Period
from singleton.requests import Requests

app = Flask(__name__)


def _error(message, status):
    return jsonify(asdict(create_error(message))), status


def _read_json(path, default):
    try:
        with open(path, "r") as source:
            return json.loads(source.read())
    except Exception as err:
        print("could not read", path, err)
        return default


def _write_json(path, rows):
    with open(path, "w") as out:
        out.write(json.dumps([asdict(row) for row in rows], indent=2))


def _whole(number):
    """1.0 becomes 1, so JSON shows the same value the user typed."""
    return int(number) if number == int(number) else number


def _per_hour(activities, name):
    for record in activities:
        if record.name == name:
            return record.calories_per_60_min
    return None


def _window_start(period, now):
    if period == Period.DAY:
        return now - timedelta(days=1)
    if period == Period.WEEK:
        return now - timedelta(days=7)
    if period == Period.MONTH:
        return now - timedelta(days=30)
    return None


def _logs_in_window(logs, activities, start, now):
    """Pairs of (log row, calories) inside the window, unknown activities skipped."""
    matched = []
    for row in logs:
        when = datetime.strptime(row.logged_at, TIME_FORMAT)
        if when < start or when > now:
            continue
        per_hour = _per_hour(activities, row.type)
        if per_hour is None:
            print("skipping unknown activity", row.type)
            continue
        matched.append((row, burned_calories(per_hour, row.minutes)))
    return matched


@app.route("/log", methods=["POST"])
@request_log
def log_activity():
    return _log_activity()


def _log_activity():
    print("got a log request")
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return _error("body must be a json object", 400)

    incoming = create_log_request(body)
    if incoming.type is None or incoming.minutes is None:
        return _error("type and minutes are required", 400)

    try:
        minutes = float(incoming.minutes)
    except (TypeError, ValueError):
        return _error("minutes must be a number", 400)

    if minutes <= 0:
        return _error("minutes must be greater than 0", 400)

    activities = create_activity_records(_read_json("data/activities.json", []))
    per_hour = _per_hour(activities, incoming.type)
    if per_hour is None:
        return _error("unknown activity", 400)

    now = datetime.now()
    row = create_log_row(incoming.type, _whole(minutes), now.strftime(TIME_FORMAT))
    calories = burned_calories(per_hour, row.minutes)

    logs = create_log_records(_read_json("data/logs.json", []))
    logs.append(row)
    _write_json("data/logs.json", logs)
    print("saved", row, "burned", calories)

    week = _logs_in_window(logs, activities, now - timedelta(days=7), datetime.now())
    week_total = sum(burned for _, burned in week)

    notices = create_notice_records(_read_json("data/notices.json", []))
    notices.append(create_activity_logged(row, calories))
    if week_total >= WEEKLY_GOAL:
        notices.append(create_weekly_goal_reached(week_total, row.logged_at))
        print("weekly goal reached", week_total)
    _write_json("data/notices.json", notices)

    return jsonify(asdict(create_log_response(row, calories, week_total))), 201


@app.route("/log/undo", methods=["POST"])
@request_log
def undo_log():
    print("undo last log")
    logs = create_log_records(_read_json("data/logs.json", []))
    if len(logs) == 0:
        return _error("nothing to undo", 400)

    removed = logs.pop()
    _write_json("data/logs.json", logs)
    print("undid", removed)
    return jsonify(asdict(removed)), 200


@app.route("/notices", methods=["GET"])
@request_log
def list_notices():
    print("got a notices request")
    notices = create_notice_records(_read_json("data/notices.json", []))
    return jsonify([asdict(notice) for notice in notices])


@app.route("/stats", methods=["GET"])
@request_log
def stats():
    print("got a stats request")
    response = create_request_stats_response(Requests.get_instance())
    return jsonify(asdict(response))


@app.route("/activities", methods=["GET"])
@request_log
def list_activities():
    print("got an activities list request")
    activities = create_activity_records(_read_json("data/activities.json", []))
    return jsonify([asdict(create_activity_response(row)) for row in activities])


@app.route("/activities", methods=["POST"])
@request_log
def add_activity():
    return _add_activity()


def _add_activity():
    print("got an add activity request")
    body = request.get_json(silent=True)
    if not isinstance(body, dict):
        return _error("body must be a json object", 400)

    incoming = create_activity_request(body)
    if incoming.name is None or incoming.calories_per_60_min is None:
        return _error("name and calories_per_60_min are required", 400)

    if not isinstance(incoming.name, str) or incoming.name.strip() == "":
        return _error("name must be a non-empty string", 400)

    try:
        per_hour = float(incoming.calories_per_60_min)
    except (TypeError, ValueError):
        return _error("calories_per_60_min must be a number", 400)

    if per_hour <= 0:
        return _error("calories_per_60_min must be greater than 0", 400)

    name = incoming.name.strip()
    activities = create_activity_records(_read_json("data/activities.json", []))
    if _per_hour(activities, name) is not None:
        return _error("activity already exists", 400)

    record = create_activity_record(name, _whole(per_hour))
    activities.append(record)
    _write_json("data/activities.json", activities)

    print("saved activity", record)
    return jsonify(asdict(create_activity_response(record))), 201


@app.route("/calories", methods=["GET"])
@request_log
def calories():
    return _calories()


def _calories():
    print("got a calories request", request.args)
    incoming = create_period_request(request.args)
    now = datetime.now()
    start = _window_start(incoming.period, now)
    if start is None:
        return _error("period must be day, week or month", 400)

    logs = create_log_records(_read_json("data/logs.json", []))
    activities = create_activity_records(_read_json("data/activities.json", []))
    matched = _logs_in_window(logs, activities, start, now)
    total = sum(burned for _, burned in matched)

    # calories() is the director: it runs the builder steps in order.
    builder = CaloriesResponseBuilder()
    builder.set_window(incoming.period, start, now)
    builder.add_totals(total, len(matched))
    builder.add_logs([create_calories_log(row, cal) for row, cal in matched])
    return jsonify(builder.get_result().to_dict())


@app.route("/user", methods=["POST"])
@request_log
def save_user():
    return _save_user()


def _save_user():
    print("got a save user request", request.args)
    incoming = create_user_request(request.args)

    if None in (
        incoming.age,
        incoming.gender,
        incoming.weight_kg,
        incoming.height_cm,
        incoming.goal,
    ):
        return _error("age, gender, weight_kg, height_cm and goal are required", 400)

    try:
        age = float(incoming.age)
        weight_kg = float(incoming.weight_kg)
        height_cm = float(incoming.height_cm)
    except (TypeError, ValueError):
        return _error("age, weight_kg and height_cm must be numbers", 400)

    if age <= 0 or weight_kg <= 0 or height_cm <= 0:
        return _error("age, weight_kg and height_cm must be greater than 0", 400)

    try:
        gender = Gender(incoming.gender.strip().lower())
    except ValueError:
        return _error("gender must be male or female", 400)

    goal = incoming.goal.strip().lower()
    if goal not in ("lose", "maintain", "gain"):
        return _error("goal must be lose, maintain or gain", 400)

    saved = create_user_profile_response(
        _whole(age), gender, _whole(weight_kg), _whole(height_cm), goal
    )

    # data/user.json stays one profile object on disk.
    with open("data/user.json", "w") as out:
        out.write(json.dumps(asdict(saved), indent=2))

    print("saved user", saved)
    return jsonify(asdict(saved)), 200


@app.route("/targets", methods=["GET"])
@request_log
def daily_targets():
    return _daily_targets()


def _daily_targets():
    print("got a targets request", request.args)
    incoming = create_period_request(request.args)
    now = datetime.now()
    start = _window_start(incoming.period, now)
    if start is None:
        return _error("period must be day, week or month", 400)
    period = Period(incoming.period)

    profile = _read_json("data/user.json", None)
    if not isinstance(profile, dict):
        return _error("user is not saved", 400)

    required = ("age", "gender", "weight_kg", "height_cm", "goal")
    if any(key not in profile for key in required):
        return _error("saved user is missing details", 400)

    try:
        user_records = create_user_records(profile)
    except ValueError:
        return _error("saved user gender is not supported", 400)
    user = user_records[0]

    logs = create_log_records(_read_json("data/logs.json", []))
    activities = create_activity_records(_read_json("data/activities.json", []))
    total = sum(burned for _, burned in _logs_in_window(logs, activities, start, now))

    if period == Period.DAY:
        weekly_calories = total * 7
    elif period == Period.WEEK:
        weekly_calories = total
    else:
        weekly_calories = int(round(total * 7 / 30))

    level = ActivityLevel.NOT_ACTIVE
    for candidate in ActivityLevel:
        band = LIFESTYLE_ACTIVITY[candidate][user.gender]
        if weekly_calories >= band[MIN_CAL_PER_WEEK]:
            level = candidate

    api_activity = ACTIVITY_FOR_API[level]
    query = urllib.parse.urlencode(asdict(create_macros_query(user, api_activity)))
    url = "https://calorieapiadmin.com/api/v1/public/calc/macros?" + query
    print("calling", url)

    try:
        outgoing = urllib.request.Request(
            url, headers={"User-Agent": "calorie-lab/1.0"}
        )
        remote = urllib.request.urlopen(outgoing, timeout=10)
        payload = json.loads(remote.read().decode())
        remote.close()
    except Exception as err:
        print("macros api failed", err)
        return _error("could not load daily targets", 502)

    response = create_targets_response(
        period, total, weekly_calories, level, api_activity, payload
    )
    return jsonify(asdict(response))


if __name__ == "__main__":
    app.run(debug=True, port=5000)
