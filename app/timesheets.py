from flask import Blueprint, request, jsonify
from datetime import datetime
from uuid import uuid4
from datetime import date, timedelta

timesheets = Blueprint("timesheets", __name__)

# Temporary local storage.
# Tomorrow we'll replace this with DynamoDB.
entries = {}


def calculate_work_minutes(start_time, end_time, break_minutes):
    start = datetime.strptime(start_time, "%H:%M")
    end = datetime.strptime(end_time, "%H:%M")

    total_minutes = int((end - start).total_seconds() / 60)

    if total_minutes <= 0 or break_minutes < 0:
        raise ValueError("Invalid working hours or break duration")

    if break_minutes >= total_minutes:
        raise ValueError("Break must be shorter than the working period")

    return total_minutes - break_minutes

@timesheets.route("/summary", methods=["GET"])
def get_summary():
    today = date.today()
    week_start = today - timedelta(days=today.weekday())

    daily_entries = [
        entry for entry in entries.values()
        if entry["work_date"] == today.isoformat()
    ]

    weekly_entries = [
        entry for entry in entries.values()
        if week_start.isoformat() <= entry["work_date"] <= today.isoformat()
    ]

    daily_minutes = sum(
        entry["total_minutes"] for entry in daily_entries
    )

    weekly_minutes = sum(
        entry["total_minutes"] for entry in weekly_entries
    )

    workdays = len({
        entry["work_date"] for entry in weekly_entries
    })

    recent_entries = sorted(
        entries.values(),
        key=lambda entry: entry["work_date"],
        reverse=True
    )[:5]

    return jsonify({
        "today_hours": round(daily_minutes / 60, 2),
        "weekly_hours": round(weekly_minutes / 60, 2),
        "workdays": workdays,
        "recent_entries": recent_entries
    }), 200

@timesheets.route("/entries", methods=["POST"])
def add_entry():
    data = request.get_json(silent=True) or {}

    required = ["work_date", "start_time", "end_time", "break_minutes"]

    if not all(field in data for field in required):
        return jsonify({"error": "All fields are required"}), 400

    try:
        datetime.strptime(data["work_date"], "%Y-%m-%d")
        break_minutes = int(data["break_minutes"])

        total_minutes = calculate_work_minutes(
            data["start_time"],
            data["end_time"],
            break_minutes
        )

        entry_id = str(uuid4())

        entry = {
            "entry_id": entry_id,
            "work_date": data["work_date"],
            "start_time": data["start_time"],
            "end_time": data["end_time"],
            "break_minutes": break_minutes,
            "total_minutes": total_minutes
        }

        entries[entry_id] = entry

        return jsonify(entry), 201

    except (ValueError, TypeError):
        return jsonify({"error": "Please provide valid times and values"}), 400


@timesheets.route("/entries", methods=["GET"])
def get_entries():
    return jsonify(list(entries.values())), 200


@timesheets.route("/entries/<entry_id>", methods=["PUT"])
def update_entry(entry_id):
    if entry_id not in entries:
        return jsonify({"error": "Entry not found"}), 404

    data = request.get_json(silent=True) or {}
    current = entries[entry_id]

    try:
        work_date = data.get("work_date", current["work_date"])
        start_time = data.get("start_time", current["start_time"])
        end_time = data.get("end_time", current["end_time"])
        break_minutes = int(data.get("break_minutes", current["break_minutes"]))

        datetime.strptime(work_date, "%Y-%m-%d")

        total_minutes = calculate_work_minutes(
            start_time,
            end_time,
            break_minutes
        )

        current.update({
            "work_date": work_date,
            "start_time": start_time,
            "end_time": end_time,
            "break_minutes": break_minutes,
            "total_minutes": total_minutes
        })

        return jsonify(current), 200

    except (ValueError, TypeError):
        return jsonify({"error": "Please provide valid times and values"}), 400


@timesheets.route("/entries/<entry_id>", methods=["DELETE"])
def delete_entry(entry_id):
    if entry_id not in entries:
        return jsonify({"error": "Entry not found"}), 404

    del entries[entry_id]

    return jsonify({"message": "Entry deleted successfully"}), 200
