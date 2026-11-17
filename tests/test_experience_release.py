import sys
from unittest.mock import Mock

import pytest

from scripts import serve_voyager_chat
from trustmed.retrieval.experience_release import MINIMIZED_SCHEMA


@pytest.mark.parametrize(
    ("options", "failure"),
    [
        ([], "requires both experience artifact paths"),
        (
            ["--experience-chunks", "private.jsonl", "--experience-embeddings", "private-vectors"],
            "Hosted processing and browser display are disabled",
        ),
    ],
)
def test_minimized_release_cannot_start_hosted_server(monkeypatch, capsys, options, failure):
    monkeypatch.setattr(sys, "argv", ["server", "--experience-release", MINIMIZED_SCHEMA, *options])
    loader = Mock(return_value=(Mock(), {"schema": MINIMIZED_SCHEMA}))
    hosted = Mock()
    monkeypatch.setattr(serve_voyager_chat, "load_minimized_experiences", loader)
    monkeypatch.setattr(serve_voyager_chat, "VoyagerChat", hosted)
    with pytest.raises(SystemExit) as exc:
        serve_voyager_chat.main()
    assert exc.value.code == 2
    assert failure in capsys.readouterr().err
    hosted.assert_not_called()


def test_minimized_mismatch_does_not_fall_back(monkeypatch, capsys):
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "server",
            "--experience-release",
            MINIMIZED_SCHEMA,
            "--experience-chunks",
            "private.jsonl",
            "--experience-embeddings",
            "private-vectors",
            "--check-experience-release",
        ],
    )
    loader = Mock(side_effect=ValueError("Minimized experience snapshot differs from PostgreSQL."))
    hosted = Mock()
    monkeypatch.setattr(serve_voyager_chat, "load_minimized_experiences", loader)
    monkeypatch.setattr(serve_voyager_chat, "VoyagerChat", hosted)
    with pytest.raises(SystemExit) as exc:
        serve_voyager_chat.main()
    assert exc.value.code == 2
    assert "snapshot differs from PostgreSQL" in capsys.readouterr().err
    hosted.assert_not_called()
