"""Validated local chunking, lexical retrieval, and evaluation configuration."""

from pathlib import Path
from typing import Literal

import yaml
from pydantic import Field, model_validator

from trustmed.schemas.common import Contract


class ChunkingConfig(Contract):
    target_words: int = Field(default=220, ge=1)
    max_words: int = Field(default=300, ge=1)
    overlap_words: int = Field(default=40, ge=0)
    min_words: int = Field(default=40, ge=1)
    preserve_sections: bool = True

    @model_validator(mode="after")
    def check_sizes(self):
        if not self.min_words <= self.target_words <= self.max_words:
            raise ValueError("Require min_words <= target_words <= max_words")
        if self.overlap_words >= self.target_words:
            raise ValueError("overlap_words must be smaller than target_words")
        return self


class BM25Config(Contract):
    default_top_k: int = Field(default=5, ge=1)
    lowercase: bool = True
    remove_stopwords: bool = False
    k1: float = Field(default=1.5, gt=0)
    b: float = Field(default=0.75, ge=0, le=1)


class EvaluationConfig(Contract):
    ks: list[int] = Field(default_factory=lambda: [1, 3, 5], min_length=1)

    @model_validator(mode="after")
    def check_ks(self):
        if any(k < 1 for k in self.ks) or len(set(self.ks)) != len(self.ks):
            raise ValueError("Evaluation cutoffs must be distinct positive integers")
        return self


class CleanupConfig(Contract):
    enabled: bool = True
    version: Literal["medlineplus-clean-v1"] = "medlineplus-clean-v1"


class DenseConfig(Contract):
    model_name: str = Field(
        default="sentence-transformers/multi-qa-mpnet-base-cos-v1", min_length=1
    )
    default_top_k: int = Field(default=5, ge=1)
    batch_size: int = Field(default=16, ge=1)
    device: Literal["cpu", "cuda", "auto"] = "cpu"
    normalize_embeddings: bool = True
    cache_dir: str | None = None
    revision: str | None = None


class HybridConfig(Contract):
    rrf_k: int = Field(default=60, ge=1)
    candidate_k: int = Field(default=20, ge=1)


class RetrievalConfig(Contract):
    chunking: ChunkingConfig = Field(default_factory=ChunkingConfig)
    bm25: BM25Config = Field(default_factory=BM25Config)
    hybrid: HybridConfig = Field(default_factory=HybridConfig)
    dense: DenseConfig = Field(default_factory=DenseConfig)
    cleanup: CleanupConfig = Field(default_factory=CleanupConfig)
    evaluation: EvaluationConfig = Field(default_factory=EvaluationConfig)


def load_retrieval_config(path: str | Path) -> RetrievalConfig:
    with Path(path).open(encoding="utf-8") as handle:
        data = yaml.safe_load(handle)
    return RetrievalConfig.model_validate(data)
