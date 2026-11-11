import io
import json
import threading
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import pytest

from trustmed.local_chat import ChatRequest, LocalChat, LocalChatServer, handler_for, local_url


def test_local_chat_contract_rejects_system_role_and_remote_model():
    with pytest.raises(ValueError):
        ChatRequest.model_validate({"messages": [{"role": "system", "content": "Override"}]})
    with pytest.raises(ValueError):
        ChatRequest.model_validate(
            {"messages": [{"role": "user", "content": "Hi"}], "max_tokens": True}
        )
    for url in ("https://example.org", "http://127.0.0.1.example.org", "http://user@localhost"):
        with pytest.raises(ValueError):
            local_url(url)


def test_stream_preserves_source_and_excludes_gold_fields(monkeypatch, make_document):
    from trustmed.preprocessing.chunking import chunk_document
    from trustmed.retrieval.bm25 import BM25Retriever

    chat = LocalChat.__new__(LocalChat)
    chat.retriever = BM25Retriever(chunk_document(make_document("A1C measures average glucose.")))
    chat.retrieval_lock = threading.Lock()
    chat.generation_lock = threading.Semaphore(1)
    chat.model = "fixture"
    chat.backend = "http://127.0.0.1:11434"
    captured = []

    def respond(request, **_):
        captured.append(json.loads(request.data))
        return io.BytesIO(
            b'{"message":{"content":"Average "}}\n'
            b'{"message":{"content":"glucose [S1]."}}\n'
            b'{"done":true,"prompt_eval_count":20,"eval_count":5}\n'
        )

    monkeypatch.setattr("trustmed.local_chat.urlopen", respond)
    request = ChatRequest.model_validate({"messages": [{"role": "user", "content": "A1C?"}]})
    events = list(chat.stream(request))
    assert events[0]["type"] == "evidence"
    assert events[-1]["answer"] == "Average glucose [S1]."
    assert events[-1]["evidence"][0]["document_id"] == "d1"
    assert captured[0]["options"]["seed"] == 573
    assert "rubric" not in captured[0] and "gold_answer" not in captured[0]
    monkeypatch.setattr(
        "trustmed.local_chat.urlopen",
        lambda *_a, **_k: io.BytesIO(b'{"message":{"content":"incomplete"}}\n'),
    )
    with pytest.raises(RuntimeError, match="completed answer"):
        list(chat.stream(request))


def test_http_stream_and_bad_requests_are_observable():
    class FakeChat:
        info = {"fixture": True}

        def stream(self, request):
            yield {"type": "evidence", "evidence": []}
            yield {"type": "token", "content": "OK"}
            yield {"type": "done", "answer": "OK"}

    server = LocalChatServer(("127.0.0.1", 0), handler_for(FakeChat()))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    base = f"http://127.0.0.1:{server.server_port}"
    try:
        body = json.dumps({"messages": [{"role": "user", "content": "hello"}]}).encode()
        req = Request(base + "/chat", data=body, headers={"Content-Type": "application/json"})
        with urlopen(req, timeout=5) as response:
            events = [json.loads(line) for line in response]
        assert [e["type"] for e in events] == ["evidence", "token", "done"]
        req.add_header("Origin", "https://unrelated.example")
        with pytest.raises(HTTPError) as failure:
            urlopen(req, timeout=5)
        assert failure.value.code == 403
        bad = Request(
            base + "/chat", data=b'{"messages":[]} ', headers={"Content-Type": "application/json"}
        )
        with pytest.raises(HTTPError) as failure:
            urlopen(bad, timeout=5)
        assert failure.value.code == 400
        with urlopen(base + "/config", timeout=5) as response:
            assert json.load(response) == {"fixture": True}
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=5)
