"""Shared validation, formatting, and time-slot helper utilities."""

from __future__ import annotations

import re
import uuid
from datetime import date, datetime, time, timedelta

EMAIL_REGEX = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")
PHONE_REGEX = re.compile(r"^[0-9+\-\s()]{7,20}$")
TIME_REGEX = re.compile(r"^([01]\d|2[0-3]):([0-5]\d)$")


def is_valid_email(email: str) -> bool:
    return bool(email and EMAIL_REGEX.match(email.strip()))


def is_valid_phone(phone: str) -> bool:
    return bool(phone and PHONE_REGEX.match(phone.strip()))


def is_valid_time_str(value: str) -> bool:
    return bool(value and TIME_REGEX.match(value.strip()))


def parse_time_str(value: str) -> time:
    if not is_valid_time_str(value):
        raise ValueError(f"Invalid time format '{value}'. Expected HH:MM (24-hour).")
    hour, minute = map(int, value.strip().split(":"))
    return time(hour=hour, minute=minute)


def time_to_minutes(value: str) -> int:
    t = parse_time_str(value)
    return t.hour * 60 + t.minute


def minutes_to_time_str(minutes: int) -> str:
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def format_time_12h(value: str) -> str:
    """Convert '14:30' to '02:30 PM' for friendly UI display."""
    t = parse_time_str(value)
    return t.strftime("%I:%M %p")


def format_date_friendly(d: date) -> str:
    return d.strftime("%b %d, %Y")


def combine_date_time(d: date, time_str: str) -> datetime:
    return datetime.combine(d, parse_time_str(time_str))


def generate_appointment_code(appt_date: date) -> str:
    """Generate a unique human-readable appointment confirmation code."""
    suffix = uuid.uuid4().hex[:6].upper()
    return f"APT-{appt_date.strftime('%y%m%d')}-{suffix}"


def generate_time_slots(start_time: str, end_time: str, duration_minutes: int) -> list[str]:
    """Generate ordered HH:MM start times within [start_time, end_time)."""
    if duration_minutes <= 0:
        raise ValueError("Slot duration must be positive.")
    start_m = time_to_minutes(start_time)
    end_m = time_to_minutes(end_time)
    if end_m <= start_m:
        return []
    slots: list[str] = []
    cur = start_m
    while cur + duration_minutes <= end_m:
        slots.append(minutes_to_time_str(cur))
        cur += duration_minutes
    return slots


def is_time_overlapping(slot_time: str, slot_duration: int, block_start: str, block_end: str) -> bool:
    """Return True if [slot_time, slot_time + slot_duration) overlaps [block_start, block_end)."""
    s_start = time_to_minutes(slot_time)
    s_end = s_start + slot_duration
    b_start = time_to_minutes(block_start)
    b_end = time_to_minutes(block_end)
    return s_start < b_end and b_start < s_end


def local_now() -> datetime:
    """Return current local naive datetime for booking cutoff comparisons."""
    return datetime.now()


def is_slot_in_past(appt_date: date, appt_time: str, reference_now: datetime | None = None) -> bool:
    ref = reference_now or local_now()
    slot_dt = combine_date_time(appt_date, appt_time)
    return slot_dt <= ref


def is_within_cutoff(
    appt_date: date,
    appt_time: str,
    cutoff_minutes: int,
    reference_now: datetime | None = None,
) -> bool:
    """Return True if current time is still allowed before appointment cutoff."""
    ref = reference_now or local_now()
    slot_dt = combine_date_time(appt_date, appt_time)
    deadline = slot_dt - timedelta(minutes=max(0, cutoff_minutes))
    return ref <= deadline
