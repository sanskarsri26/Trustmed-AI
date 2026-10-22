# Report B — Understanding Milestones 7–9

## A. Where we started

Before this task, TrustMedAI already had this working pipeline:

```text
MedlinePlus -> Document -> Chunk[] -> BM25 -> RetrievalResult[] -> evaluation
```

Ingestion fetched selected MedlinePlus pages. A `Document` stored the article text and
its source details. The chunker divided larger articles into smaller passages while
keeping headings and sentences together. Each `Chunk` carried enough information to
trace it to the original article. BM25 searched those chunks, and an evaluator checked
whether the expected document appeared near the top.

BM25 is a lexical ranking method: it rewards query words that appear in a passage,
especially words that are uncommon across the corpus. It adjusts for passage length
and limits the benefit of repeating a word many times. This is a useful reproducible
baseline, but exact vocabulary can dominate its results. A relevant passage using a
different expression may score poorly; a broad passage sharing many query words may
score highly. Stopwords are still retained by default in this baseline.

## B. What cleanup does

Mojibake is text damaged by decoding bytes with the wrong character encoding. For
example, the UTF-8 bytes for the registered trademark symbol can become the two visible
characters `Â®`. An en dash can appear as `â` or `â€“`. These are extraction artifacts,
not intentional medical wording. They can create noisy search tokens and unnecessary
input fragments for an embedding model.

The cleaner repairs only recognized artifacts using a fixed substitution map. It also
uses Unicode NFC normalization and collapses repeated whitespace. It removes narrowly
identified MedlinePlus breadcrumbs and page-URL preambles. For drug pages, a contiguous
heading-only outline is removed only when at least four menu headings appear together
near the beginning and every heading appears again later in the article. The actual
article headings and their content remain. A narrowly matched title/pronunciation
preamble before the article is presentation text and can also be removed.

It does not rewrite medical sentences. Changing a qualifier such as “may,” deleting
“do not,” changing a numerical threshold, or dropping a dose could change meaning.
Warnings, side effects, medication names, values, units, and percentages are retained.

```text
raw Document
     |
   cleaner
     |
cleaned Document
     |
   chunker
```

Cleanup happens first so both chunk boundaries and both retrieval methods see the same
cleaned wording. Cleaning after embedding would leave the vectors describing an older
version of the text.

The cleaned document keeps the same document ID, source type, title, URL, and timestamps.
Its `content_hash` now identifies the cleaned text. Metadata keeps the original hash,
cleaned hash, cleanup version, and applied rules. A chunk carries both the raw hash and
the immediate cleaned-parent hash. This is provenance: the evidence remains traceable
through every transformation. The raw JSONL is not overwritten.

## C. What an embedding is

An embedding represents text as a list of numbers, called a vector. For example:

```text
"metformin side effects" -> encoder -> [number, number, ...]
```

The numbers are learned features, not manually assigned labels such as “drug” or “lab.”
A semantic-search model learns to place related queries and passages in compatible
parts of this numerical space. A query about an unwanted reaction might therefore be
close to a passage about adverse effects even without identical wording. This behavior
is learned and imperfect; similarity does not establish medical truth.

The selected model, `sentence-transformers/multi-qa-mpnet-base-cos-v1`, produces
768-dimensional vectors and was designed for semantic search. This is one fixed model
for the baseline, not a comparison across many models. Its
[model card](https://huggingface.co/sentence-transformers/multi-qa-mpnet-base-cos-v1)
describes its intended use and vector representation.

## D. How dense retrieval works

Each chunk gets its own vector. We never combine all articles into one embedding:

```text
Chunk text -> document encoder -> chunk vector
User query -> query encoder    -> query vector

query vector compared with every chunk vector
                     |
              cosine similarity
                     |
                ranked chunks
```

Cosine similarity compares vector directions. Imagine arrows pointing through a large
space: arrows pointing in similar directions receive a higher cosine score. Their raw
lengths should not determine the result. The retriever normalizes the vectors and
computes these comparisons directly in memory.

The result is a ranking, not an answer. Each result includes its chunk ID, cosine score,
rank, and an `EvidenceItem` containing the actual passage and source provenance. The
score is neither a probability of relevance nor a probability of medical correctness.
Dense search can return nearest neighbors even when none is useful, because a nearest
vector always exists in a nonempty corpus. No relevance threshold is calibrated here.

## E. Why query and document encoding are separate

A question is often short; its evidence passage is longer. Some retrieval models use
different instructions or processing for these two roles. The implementation therefore
uses `encode_query()` for questions and `encode_document()` for passages. This follows
[Sentence Transformers retrieval guidance](https://www.sbert.net/docs/sentence_transformer/usage/usage.html).

For the chosen model, specialized query/document prompts are not required, so the two
methods can use the same underlying encoder. Keeping separate API calls still makes
the retrieval intent explicit and supports later models without changing the retriever.
The adapter handles model loading, batching, and device selection. The retriever handles
vectors, cosine ranking, stable ties, and evidence construction.

## F. How dense retrieval differs from BM25

BM25 mainly uses lexical overlap. A query containing “albumin urine” strongly rewards a
passage containing those exact words. Dense retrieval can associate related expressions
such as “kidney assessment” and “tests of renal function,” depending on what the model
learned. This example explains a possibility, not a guaranteed result from this corpus.

Neither method is automatically better. Exact medication names and numbers can favor
lexical matching; paraphrased questions can favor semantic matching. Dense models can
also overlook a crucial number or distinction. The two raw score scales are different:
a BM25 score of 8 cannot be compared numerically with a cosine score of 0.8.

## G. The complete current pipeline

```text
MedlinePlus URL
      |
 HTTP ingestion
      |
 raw Document
      |
deterministic cleanup
      |
 cleaned Document
      |
section-aware chunking
      |
   Chunk[]
   /     \
 BM25   Dense encoder
  |          |
lexical    semantic
ranking    ranking
  |          |
RetrievalResult[]
   \       /
 same 13 development questions
             |
 Precision / Recall / MRR
             |
 per-query comparison
```

Both retrievers consume the exact same cleaned chunks. The comparison verifies that
those corpora match. It uses the same questions, relevance labels, and K values, then
records which method first finds a judged relevant document.

## H. What the metrics mean

The search CLIs display chunks. Evaluation collapses repeated chunks from the same
article title into a unique-document ranking, preserving first occurrence. Therefore
K means documents for metrics, while the displayed top three means chunks. Title
judgments are currently case- and whitespace-insensitive; section hints are not scored.

Suppose the only judged relevant article is A1C and the document ranking starts:

```text
1. Diabetes Type 2
2. A1C
3. Diabetes and kidney disease
```

Precision@1 is 0: the first result is not the judged document. Precision@3 is 1/3: one
of three slots is relevant. Precision@5 is 1/5 if no additional relevant document is
possible; missing slots still count in the denominator. These cutoffs answer “how much
of the requested result list is judged relevant?”

Recall@1 is 0 because the relevant article has not appeared. Recall@3 and Recall@5 are
1 because the single relevant article has appeared. Recall divides by the number of
judged relevant documents, not by K. The prevention question has two relevant titles,
so finding only one gives recall 1/2 for that question.

Reciprocal rank is 1 divided by the first relevant document's rank. In this example it
is 1/2. A first-place hit scores 1; no hit scores 0. MRR is the mean reciprocal rank
across all questions. Here it uses the complete returned document ranking, not a cutoff
of five chunks. Precision and recall are also averaged equally across questions.

## I. Interpreting the measured results

| Metric | BM25 | Dense |
| --- | ---: | ---: |
| Precision@1 | 0.6923 | 1.0000 |
| Precision@3 | 0.3590 | 0.3590 |
| Precision@5 | 0.2154 | 0.2154 |
| Recall@1 | 0.6538 | 0.9615 |
| Recall@3 | 1.0000 | 1.0000 |
| Recall@5 | 1.0000 | 1.0000 |
| MRR | 0.8462 | 1.0000 |

Dense retrieval performs better overall on this fixed set: its first judged relevant
document is first for all 13 questions. It wins four first-relevant-rank comparisons,
while nine tie and none favor BM25. The four improvements are the common-symptoms,
causes, A1C-measurement, and kidney-test questions. BM25 still gets nine questions'
first relevant document just as early. This winner rule does not compare every passage
or say that dense produces a better medical answer.

For “What does an A1C test measure?”, BM25 ranks Diabetes Type 2 before A1C. Dense ranks
A1C first, so the known document-targeting problem improves. For the manual kidney-test
question, BM25 places A1C first and the dedicated kidney article third. Dense retrieves
the kidney article's “Exams and Tests” passage first. The scored kidney question q011
uses slightly different wording; it also improves, from document rank 2 to 1.

The manual type 2 symptoms question ranks the symptom section first for both methods.
Adding “common” produces the fixed q001 wording, where BM25 instead ranks the broader
Diabetes article first. That sensitivity is one reason to preserve exact test questions
rather than casually changing their wording while comparing methods.

Dense Recall@1 is 0.9615 rather than 1 even though Precision@1 is perfect: one prevention
question has two relevant titles, and the first slot can contain only one. Both methods
already reach all judged relevant documents by three unique document results, so their
Precision@3, Precision@5, Recall@3, and Recall@5 are equal. The improvement is in early
ranking, not in finding previously unreachable articles. BM25 metrics are unchanged by
cleanup, although navigation removal improves the shape of the evidence corpus.

The cleaned corpus contains five documents and 35 chunks, averaging 138.14 words with
a 42–248-word range. The A1C article stays whole; Metformin has 11 chunks. Full
per-question ranks and both methods' top three passages for all four manual questions
are in [Report A](milestones_7_9_engineering.md).


These are development results from only five articles and 13 hand-specified questions.
High Recall@5 is easy when the whole corpus contains five documents. A document hit can
also receive credit when the retrieved section does not directly answer the question.
These measurements support a baseline comparison, not a conclusion about medical safety,
clinical answer quality, or performance on unseen corpora. The questions and judgments
were not rewritten after seeing retrieval results.

## J. Why this design

Deterministic cleanup makes changes repeatable and auditable. The same raw document and
configuration produce the same cleaned text. The same cleaned text produces stable
chunk IDs. No model is allowed to paraphrase the source during preprocessing.

Using identical chunks and the same fixed questions isolates retrieval differences.
Otherwise an apparent improvement might come from changing the corpus or making the
test easier. One model keeps this experiment understandable and avoids selecting a
model after seeing which gives the best development scores.

Thirty-five vectors fit easily in memory. A vector database, approximate-nearest-neighbor
index, and embedding persistence would add machinery without helping this tiny corpus.
The weight download cache is just the model's local files; it is not a saved embedding
index. The encoder boundary and CPU/CUDA configuration leave room for later HPC use.

There is no answer-generating LLM and no hybrid fusion. We first measure independent
retrievers so later combined retrieval can be compared against clear baselines. Offline
unit tests use fixed fake vectors to verify cosine math, ranking, ties, and provenance.
They do not prove the real model's semantic quality; the separate real-model run measures
that behavior on the current development data.

## K. Connection to future TrustMedAI

The current output is ranked evidence. It is the foundation for this planned direction:

```text
hybrid retrieval
      |
biomedical terminology normalization
      |
knowledge graph
      |
Drug / Clinical / Lab agents
      |
evidence aggregation
      |
TrustScore
      |
LLM generation
      |
claim verification
```

These later components are not implemented here. The ontology will remain shared and
general medical even though diabetes is the starting domain. Exactly three specialist
agents are planned: Drug, Clinical, and Lab. Patient experience will remain a distinct
evidence type, not a fourth agent. Keeping provenance in retrieval results will allow
later claims and generated text to cite their actual sources. Future TrustScore will
measure evidence strength; it must not be described as a probability that an answer is
medically correct. The precise orchestration can evolve in later milestones.

## L. Concepts to understand before moving on

1. A Document is source content plus provenance; a Chunk is a traceable passage from it.
2. Cleanup repairs extraction artifacts without changing medical meaning.
3. Hashes and transformation metadata connect cleaned evidence to the raw source.
4. BM25 ranks lexical matches; dense retrieval compares learned text vectors.
5. Query and document encoding are distinct retrieval roles, even with a shared model.
6. Cosine scores rank similarity; they do not verify claims or quantify correctness.
7. Chunk-level search output and document-level evaluation count different things.
8. Fixed questions and identical corpora make the comparison interpretable.
9. A small development set reveals failure cases but cannot establish broad performance.
10. Hybrid retrieval and later reasoning stages require separate reviewed milestones.
