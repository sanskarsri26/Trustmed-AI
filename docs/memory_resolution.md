# Reference resolution

```text
Earlier explicit Metformin → “What are its side effects?” → Metformin side-effect search
Earlier explicit A1C      → “How often is that test used?” → HbA1c search
```

The resolver uses the most recent explicit entity set and the existing curated terminology. A newer topic supersedes the older topic. An explicit correction can retain a surface label when terminology has no canonical match. The clinical query and the experience retrieval policy both receive the resolved query. The original user text remains in the conversation transcript.

Multiple candidates, unsupported references such as “the other one,” and missing context can produce a clarification before retrieval. If storage is unavailable, independent queries still run. Resolution is deterministic and limited to supported phrasings.

For a follow-up like “Why does it cause them?”, the resolver checks the latest user message inside the existing history window for a single explicit subject and object. It records both bindings and their source message ID. Multiple objects trigger clarification. The reconstructed query drives fresh retrieval and the premise stays labeled as a user assertion. A causal answer requires an independently verified authoritative claim.
