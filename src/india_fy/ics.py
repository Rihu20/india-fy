"""Export due dates to an iCalendar (.ics) file (RFC 5545) without extra dependencies."""

from __future__ import annotations

import hashlib
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import List, Optional, Sequence, Union

from .calendar import DueDate


def _escape(text: str) -> str:
    return (text.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,")
            .replace("\r\n", "\\n").replace("\n", "\\n"))


def _fold(line: str) -> List[str]:
    """Fold lines longer than 75 octets (RFC 5545 3.1)."""
    out, current = [], ""
    for ch in line:
        if len((current + ch).encode("utf-8")) > (75 if not out else 74):
            out.append(current)
            current = ch
        else:
            current += ch
    out.append(current)
    return [out[0]] + [" " + part for part in out[1:]]


def to_ics(events: Sequence[DueDate], calendar_name: str = "India compliance calendar",
           alarm_days_before: Optional[int] = 2, now: Optional[datetime] = None) -> str:
    """Return the .ics text. Each due date becomes an all-day event."""
    stamp = (now or datetime.now(timezone.utc)).strftime("%Y%m%dT%H%M%SZ")
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//india-fy//Compliance Calendar//EN",
             "CALSCALE:GREGORIAN", "METHOD:PUBLISH", f"X-WR-CALNAME:{_escape(calendar_name)}"]
    for ev in events:
        uid = hashlib.sha1(f"{ev.id}|{ev.period}|{ev.original_due_date}".encode()).hexdigest()
        desc = f"Period: {ev.period}"
        if ev.notes:
            desc += f"\n{ev.notes}"
        if ev.shifted:
            desc += f"\nStatutory date {ev.original_due_date:%d-%m-%Y} falls on a holiday/weekend; shown on next working day."
        if ev.source:
            desc += f"\nSource: {ev.source}"
        desc += "\nVerify due dates with official notifications; extensions are common."
        lines += [
            "BEGIN:VEVENT",
            f"UID:{uid}@india-fy",
            f"DTSTAMP:{stamp}",
            f"DTSTART;VALUE=DATE:{ev.due_date:%Y%m%d}",
            f"DTEND;VALUE=DATE:{ev.due_date + timedelta(days=1):%Y%m%d}",
            f"SUMMARY:{_escape(f'{ev.name} - {ev.period}')}",
            f"DESCRIPTION:{_escape(desc)}",
            f"CATEGORIES:{_escape(ev.category)}",
            "TRANSP:TRANSPARENT",
        ]
        if alarm_days_before:
            lines += ["BEGIN:VALARM", "ACTION:DISPLAY", f"DESCRIPTION:{_escape(ev.name)} due",
                      f"TRIGGER:-P{int(alarm_days_before)}D", "END:VALARM"]
        lines.append("END:VEVENT")
    lines.append("END:VCALENDAR")
    folded = [part for line in lines for part in _fold(line)]
    return "\r\n".join(folded) + "\r\n"


def write_ics(path: Union[str, Path], events: Sequence[DueDate], **kwargs) -> Path:  # type: ignore[no-untyped-def]
    out = Path(path)
    out.write_bytes(to_ics(events, **kwargs).encode("utf-8"))
    return out
