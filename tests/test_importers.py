"""One test for each importer: the fake chat goes in, and the same messages come out."""

import json
import sqlite3
from datetime import UTC, datetime
from pathlib import Path

import pytest
import trunkgen

from tintrunk import pipeline
from tintrunk.errors import TinTrunkError
from tintrunk.export import Export
from tintrunk.importers import IMPORTERS, Message


def read(tmp_path: Path, name: str, files: dict[str, bytes]) -> tuple[str, list[Message]]:
    path = tmp_path / name
    path.write_bytes(trunkgen.zipped(files))
    with Export(path) as export:
        found = [i for i in IMPORTERS if i.detect(export)]
        assert len(found) == 1, "exactly one importer must know the export"
        return found[0].name, list(found[0].read(export))


def texts(messages: list[Message]) -> list[tuple[str, str]]:
    return [(m.sender, m.body) for m in messages]


EXPECTED = [(sender, text) for _, sender, text in trunkgen.CHAT]


def test_whatsapp_android(tmp_path: Path) -> None:
    name, got = read(tmp_path, "x.zip", trunkgen.whatsapp("Asha", trunkgen.CHAT))
    assert (name, got[0].chat, texts(got)) == ("whatsapp", "Asha", EXPECTED)
    assert got[0].sent_at == trunkgen.START.replace(tzinfo=None)


def test_whatsapp_iphone(tmp_path: Path) -> None:
    files = trunkgen.whatsapp_iphone(trunkgen.CHAT)
    name, got = read(tmp_path, "WhatsApp Chat - Family (1).zip", files)
    assert (name, got[0].chat, texts(got)) == ("whatsapp", "Family", EXPECTED)


def test_whatsapp_attachment(tmp_path: Path) -> None:
    lines = [(trunkgen.START, "Asha", "IMG-1.jpg (file attached)")]
    assert read(tmp_path, "x.zip", trunkgen.whatsapp("A", lines))[1][0].attachment == "IMG-1.jpg"


@pytest.mark.parametrize("line", ["14.03.25, 21:05 - Asha: SECRET", "03/14/25, 21:05 - A: SECRET"])
def test_whatsapp_unknown_date(tmp_path: Path, line: str) -> None:
    with pytest.raises(TinTrunkError, match="line 1: ") as error:
        read(tmp_path, "x.zip", {"WhatsApp Chat with A.txt": line.encode()})
    assert "SECRET" not in str(error.value)


def test_instagram(tmp_path: Path) -> None:
    name, got = read(tmp_path, "x.zip", trunkgen.instagram("Asha 🌻", trunkgen.CHAT))
    assert (name, got[0].chat, texts(got[::-1])) == ("instagram", "Asha 🌻", EXPECTED)
    assert got[-1].sent_at == trunkgen.START.astimezone(UTC)


def test_google_chat(tmp_path: Path) -> None:
    name, got = read(tmp_path, "takeout.zip", trunkgen.google_chat("Ravi", trunkgen.CHAT))
    assert (name, got[0].chat, texts(got)) == ("google_chat", "Ravi", EXPECTED)
    assert got[0].sent_at == trunkgen.START.replace(tzinfo=UTC)


def test_google_chat_space_and_attachments(tmp_path: Path) -> None:
    folder = "Takeout/Google Chat/Groups/Space samplespace"
    info = {"name": "Weekend Plan", "members": [{"name": "Asha"}, {"name": "Meera"}]}
    messages = {
        "messages": [
            {
                "creator": {"name": "Meera", "email": "meera@example.com"},
                "created_date": "Thursday, 13 June 2024 at 14:05:00 UTC",
                "attached_files": [{"export_name": "File sample.png"}],
                "message_id": "one",
            },
            {
                "creator": {"name": "Asha", "email": "asha@example.com"},
                "created_date": "Thursday, June 13, 2024 at 2:06:00\u202fPM UTC",
                "text": "yeh wala theek hai",
                "attached_files": [{"export_name": "File sample.png"}],
                "message_id": "two",
            },
        ]
    }
    other = {"messages": [{"creator": {"name": "Nobody"}, "text": "not chat"}]}
    files = {
        f"{folder}/group_info.json": json.dumps(info).encode(),
        f"{folder}/messages.json": json.dumps(messages).encode(),
        f"{folder}/File sample.png": b"not really a png",
        "Takeout/Other/messages.json": json.dumps(other).encode(),
    }
    name, got = read(tmp_path, "takeout.zip", files)
    assert name == "google_chat"
    assert [(m.chat, m.sender, m.body) for m in got] == [
        ("Weekend Plan", "Meera", "[attachment] File sample.png"),
        ("Weekend Plan", "Asha", "yeh wala theek hai"),
    ]
    assert got[0].sent_at == datetime(2024, 6, 13, 14, 5, tzinfo=UTC)
    assert [m.attachment for m in got] == [f"{folder}/File sample.png"] * 2


def test_google_chat_without_group_info(tmp_path: Path) -> None:
    folder = "Takeout/Google Chat/Groups/DM sampledm"
    messages = {
        "messages": [
            {
                "creator": {"name": "Asha"},
                "created_date": "Thursday, June 13, 2024 at 2:05:00 PM UTC",
                "text": "namaste",
                "message_id": "one",
            }
        ]
    }
    files = {f"{folder}/messages.json": json.dumps(messages).encode()}
    name, got = read(tmp_path, "takeout.zip", files)
    assert (name, [(m.chat, m.sender, m.body) for m in got]) == (
        "google_chat",
        [("Google Chat", "Asha", "namaste")],
    )


def test_google_chat_unknown_date(tmp_path: Path) -> None:
    folder = "Takeout/Google Chat/Groups/DM sampledm"
    messages = {
        "messages": [
            {"creator": {"name": "Asha"}, "created_date": "not a date", "text": "SECRET"}
        ]
    }
    files = {f"{folder}/messages.json": json.dumps(messages).encode()}
    with pytest.raises(TinTrunkError, match="message 1") as error:
        read(tmp_path, "takeout.zip", files)
    assert f"{folder}/messages.json" in str(error.value)
    assert "SECRET" not in str(error.value)


def test_google_chat_second_import_adds_nothing(con: sqlite3.Connection, tmp_path: Path) -> None:
    path = tmp_path / "takeout.zip"
    path.write_bytes(trunkgen.zipped(trunkgen.google_chat("Ravi", trunkgen.CHAT)))
    assert pipeline.add(con, path).added == len(trunkgen.CHAT)
    assert pipeline.add(con, path).added == 0
