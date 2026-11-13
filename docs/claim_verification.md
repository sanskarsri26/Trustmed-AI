# Claim verification and final output

```text
Generated claim → Evidence ID → PostgreSQL chunk → PostgreSQL document → Source URL
                        ↓
            Provenance and quantity checks
                        ↓
             Qwen passage support judgment
```

The canonical check compares the cited passage with PostgreSQL. Graph citations must also match the stored claim ID, predicate, subject, object, supporting chunk, and character offsets. The existing graph retriever verifies the Neo4j edge against the PostgreSQL claim before producing graph evidence.

The verifier sees one claim and one cited passage at a time. The default Voyager provider uses the same catalog-validated Qwen model for generation and verification. A direct supporting passage can establish support. An explicit comparable contradiction takes precedence. Partial support, missing evidence, and unsupported claims are recorded separately. Numeric and language-strength checks screen out some mismatches before model review. Semantic comparison remains model-assisted, and the contradiction search is limited to cited passages.

Voyager runs at most two independent passage judgments concurrently by default. Canonical PostgreSQL checks stay on the calling thread. Graph supporting-sentence checks run after the passage judgments, with the same concurrency limit. Results retain draft claim and citation order. Custom verifiers and the legacy Sol provider stay sequential unless the caller explicitly sets `finalize(..., verification_workers=2)`.

At most one repair receives the failed claims and verification feedback. The repaired draft goes through the same verification and scoring. Any unresolved claims remain in the audit and are withheld from the rendered answer. The answer is assembled from verified claim text and application-owned citation markers. Model-authored free text, URLs, and limitation strings are excluded from rendered text.

Within that answer, an unchanged claim and complete evidence payload can reuse its judgment during repair. Provenance checks reuse only identical complete passages. The caches are discarded after finalization; unavailable verifier results and database exceptions are retried on the next pass. No score weights, support thresholds, or publication checks change with concurrency.

`verification_metadata.phase_seconds` separates generation, verification, local score calculation, and patient-experience processing. `model_judgments` and `canonical_checks` count actual callback calls; `cached_judgments` and `cached_passages` count stored unique results. These timings cover finalization, excluding the earlier retrieval stages. Provider request audits retain the individual model request timings, including parallel calls.

When the draft marks a single requested relationship as unestablished, the application publishes a fixed evidence-gap message. For single-effect questions recognized by the publication check, a verified claim must also mention both the requested subject and the requested outcome. If no such claim survives, the application publishes the same evidence-gap message. Withheld claims remain visible in the verification and scoring audit.

Prompt rules, model review, and deterministic output checks screen for personalized diagnosis, medication instructions and misuse of the score. These checks are limited to this research pipeline and can miss unfamiliar wording.
