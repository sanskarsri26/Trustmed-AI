"""Replaceable query/document encoder boundary; no vector storage or remote inference."""

from typing import Protocol

import numpy as np

from trustmed.latency import timed
from trustmed.retrieval.config import DenseConfig


class RetrievalEncoder(Protocol):
    def encode_document(self, texts: list[str], **kwargs) -> np.ndarray: ...
    def encode_query(self, texts: list[str], **kwargs) -> np.ndarray: ...


class SentenceTransformerEncoder:
    """Load one public model lazily. Its weights are downloaded, inference stays local."""

    @timed("encoder.load")
    def __init__(self, config: DenseConfig):
        import torch
        from sentence_transformers import SentenceTransformer

        device = config.device
        if device == "auto":
            device = "cuda" if torch.cuda.is_available() else "cpu"
        if device == "cuda" and not torch.cuda.is_available():
            raise ValueError("CUDA was requested but is unavailable; use device: cpu")
        self.model = SentenceTransformer(
            config.model_name,
            device=device,
            cache_folder=config.cache_dir,
            revision=config.revision,
            trust_remote_code=False,
        )
        self.model.eval()
        transformer = self.model[0]
        model_config = getattr(getattr(transformer, "auto_model", None), "config", None)
        dimension = (
            getattr(self.model, "get_embedding_dimension", None)
            or self.model.get_sentence_embedding_dimension
        )
        self.info = {
            "model_name": config.model_name,
            "resolved_revision": getattr(model_config, "_commit_hash", None) or config.revision,
            "device": str(self.model.device),
            "max_seq_length": self.model.max_seq_length,
            "embedding_dimension": dimension(),
        }

    def encode_document(self, texts: list[str], **kwargs) -> np.ndarray:
        return self.model.encode_document(texts, **kwargs)

    def encode_query(self, texts: list[str], **kwargs) -> np.ndarray:
        return self.model.encode_query(texts, **kwargs)
