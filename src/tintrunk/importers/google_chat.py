"""Google Chat importer for Google Takeout archives.

Takeout keeps each conversation in its own folder under
``Google Chat/Groups``, with a ``messages.json`` and a
``group_info.json`` in it, and describes the account holder under
``Google Chat/Users``. The same archive usually holds other Google
products too, so only the Google Chat folders are read.

Written from public descriptions of the format, not from a new export (26 December 2026).
"""

from __future__ import annotations

import re
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import PurePosixPath
from typing import Any

from ..export import Export
from .base import Importer, Message

# Takeout writes the day and month in words, in the order the account
# language uses, and stamps the time in UTC.
_DATE_FORMATS = (
    "%A, %B %d, %Y at %I:%M:%S %p",
    "%A, %B %d, %Y at %I:%M %p",
    "%A, %d %B %Y at %H:%M:%S",
    "%A, %d %B %Y at %H:%M",
    "%A, %B %d, %Y at %H:%M:%S",
    "%A, %B %d, %Y at %H:%M",
)
_SPACE = re.compile(r"\s+")
_CONTROL = re.compile(r"[\x00-\x1f\x7f]")


def _parts(name: str) -> list[str]:
    return [part for part in PurePosixPath(name).parts if part not in ("/", ".")]


def _under(parts: list[str], folder: str) -> bool:
    """True for ``Google Chat/<folder>/<conversation>/messages.json``."""
    lowered = [part.lower() for part in parts]
    return any(
        lowered[index : index + 2] == ["google chat", folder] and index + 4 == len(parts)
        for index in range(len(parts) - 1)
    )


def _conversations(export: Export) -> list[str]:
    names = export.names()
    google = [
        name
        for name in names
        if _parts(name)[-1].lower() == "messages.json" and _under(_parts(name), "groups")
    ]
    if google:
        return google
    # The Google Chat folder itself, or one conversation folder, also
    # works: there the group info sits beside the messages.
    known = set(names)
    found = []
    for name in names:
        parts = _parts(name)
        if parts[-1].lower() != "messages.json":
            continue
        sibling = str(PurePosixPath(name).with_name("group_info.json"))
        if sibling in known or (len(parts) >= 3 and parts[-3].lower() == "groups"):
            found.append(name)
    return found


def _owner(export: Export) -> set[str]:
    """Names and addresses that belong to the account holder."""
    mine: set[str] = set()
    for name in export.names():
        parts = _parts(name)
        if parts[-1].lower() != "user_info.json" or not _under(parts, "users"):
            continue
        data = export.json(name)
        user = data.get("user") if isinstance(data, dict) else None
        if isinstance(user, dict):
            for key in ("name", "email"):
                value = user.get(key)
                if isinstance(value, str) and value.strip():
                    mine.add(value.strip().lower())
    return mine


def _chat_name(info: object, folder: str, owner: set[str]) -> str:
    if isinstance(info, dict):
        name = info.get("name")
        if isinstance(name, str) and name.strip():
            return name.strip()
        members = info.get("members")
        if isinstance(members, list):
            others = []
            for member in members:
                if not isinstance(member, dict):
                    continue
                label = member.get("name") or member.get("email")
                if not isinstance(label, str) or not label.strip():
                    continue
                known = {str(member.get(key, "")).strip().lower() for key in ("name", "email")}
                if not known & owner:
                    others.append(label.strip())
            if others:
                return ", ".join(others)
    cleaned = re.sub(r"^(DM|Space|Group)\s+", "", folder, flags=re.IGNORECASE)
    if cleaned != folder and re.fullmatch(r"[A-Za-z0-9_-]{8,}", cleaned):
        return "Google Chat"
    return cleaned or "Google Chat"


def _sent_at(value: object) -> datetime | None:
    if not isinstance(value, str):
        return None
    text = _SPACE.sub(" ", value).strip()
    text = re.sub(r"\s+(UTC|GMT)$", "", text, flags=re.IGNORECASE)
    for shape in _DATE_FORMATS:
        try:
            return datetime.strptime(text, shape).replace(tzinfo=UTC)
        except ValueError:
            continue
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None
    return parsed if parsed.tzinfo else parsed.replace(tzinfo=UTC)


def _body(item: dict[str, Any]) -> tuple[str, str | None]:
    text = item.get("text")
    body = text.strip() if isinstance(text, str) else ""
    attachment = None
    files = item.get("attached_files")
    if isinstance(files, list):
        for entry in files:
            if not isinstance(entry, dict):
                continue
            label = entry.get("export_name") or entry.get("original_name")
            if isinstance(label, str) and label.strip():
                attachment = _CONTROL.sub("", PurePosixPath(label.strip()).name)
                break
    if attachment and not body:
        body = f"[attachment] {attachment}"
    return body, attachment


class GoogleChat(Importer):
    name = "google_chat"

    def detect(self, export: Export) -> bool:
        return bool(_conversations(export))

    def read(self, export: Export) -> Iterator[Message]:
        owner = _owner(export)
        known = set(export.names())
        seen: set[tuple[str, str]] = set()
        for name in _conversations(export):
            info_name = str(PurePosixPath(name).with_name("group_info.json"))
            info = export.json(info_name) if info_name in known else None
            chat = _chat_name(info, _parts(name)[-2], owner)
            data = export.json(name)
            if not isinstance(data, dict) or not isinstance(data.get("messages"), list):
                export.skipped["conversations that could not be read"] += 1
                continue
            seen = set()
            for position, item in enumerate(data["messages"], start=1):
                if not isinstance(item, dict):
                    export.skipped["messages that could not be read"] += 1
                    continue
                creator = item.get("creator")
                sender = ""
                if isinstance(creator, dict):
                    label = creator.get("name") or creator.get("email")
                    sender = label.strip() if isinstance(label, str) else ""
                sent_at = _sent_at(item.get("created_date"))
                body, attachment = _body(item)
                if sent_at is None:
                    raise export.error(
                        f"message {position} has a date that cannot be read"
                    )
                if not sender or not body:
                    export.skipped["messages that could not be read"] += 1
                    continue
                source_id = item.get("message_id")
                folder = _parts(name)[-2]
                source_id = (
                    f"{folder}/{source_id}" if isinstance(source_id, str) and source_id else None
                )
                if source_id is not None:
                    if (chat, source_id) in seen:
                        continue
                    seen.add((chat, source_id))
                yield Message(
                    chat=chat,
                    sender=sender,
                    sent_at=sent_at,
                    body=body,
                    source_id=source_id,
                    attachment=(
                        str(PurePosixPath(name).with_name(attachment)) if attachment else None
                    ),
                )
