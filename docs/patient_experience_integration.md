# Patient experiences in the answer

```text
E passages → Clinical Qwen draft → Claim verification → TrustScore → Clinical answer
P passages → Experience Qwen draft → Passage fidelity check → Anecdotal section
```

The same Voyager model receives separate calls for clinical and anecdotal evidence. The grounding request keeps both lists. Clinical claims require authoritative E citations. Experience observations require P citations, are checked against one cited passage, and appear under “Patient experiences (anecdotal)” with a disclaimer. No experience claims enter the clinical knowledge graph, claim score, or contradiction penalty. The experience draft remains separate from the existing clinical draft to preserve compatibility.

If experience retrieval or generation fails, the clinical answer still runs. If clinical evidence is absent, the clinical answer reports insufficient evidence. An anecdotal section may still appear under its own heading. Metadata records the retrieval decision, evidence and source counts, observation count and grounding result.

Personal accounts can illustrate day-to-day situations. They cannot establish a diagnosis, treatment effect, safety, or a typical outcome. Keeping the two evidence lanes separate lets the reader see which statements come from clinical sources and which describe an individual account.

The live Voyager smoke used two synthetic documents and two chunks. For the day-to-day diabetes question, it published an E-cited clinical answer and a P1-cited observation about keeping glucose notes by a breakfast plate. The observation was verified against its synthetic passage. The run used the existing Voyager Qwen model and authoritative fused retrieval.
