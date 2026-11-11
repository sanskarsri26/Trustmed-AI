"""Start the loopback-only local RAG baseline API backed by Ollama."""

import argparse
from pathlib import Path

from trustmed.local_chat import LocalChatServer, build_chat, handler_for


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--model", default="qwen2.5:1.5b")
    parser.add_argument("--backend", default="http://127.0.0.1:11434")
    parser.add_argument("--retriever", choices=("bm25", "hybrid"), default="hybrid")
    parser.add_argument("--chunks", type=Path, default=Path("data/chunks/expanded_chunks.jsonl"))
    parser.add_argument("--config", type=Path, default=Path("configs/retrieval.yaml"))
    args = parser.parse_args()
    chat = build_chat(
        args.chunks, args.config, args.retriever, model=args.model, backend=args.backend
    )
    server = LocalChatServer(("127.0.0.1", args.port), handler_for(chat))
    print(f"Local chatbot ready at http://127.0.0.1:{args.port}; model={args.model}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
