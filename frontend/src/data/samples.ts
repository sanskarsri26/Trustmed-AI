import type { Evidence } from "../lib/api";

export type Topic = "Lab" | "Drug" | "Clinical";
export type Sample = {
  id: string;
  topic: Topic;
  title: string;
  question: string;
  answer: string;
  evidence: Evidence[];
  followup: string;
};

// Curated UI fixtures; these IDs do not identify passages in the runtime corpus.
export const samples: Sample[] = [
  {
    id: "a1c",
    topic: "Lab",
    title: "Understanding the A1C test",
    question: "What does an A1C test measure?",
    answer:
      "An A1C test shows your **average blood glucose over the past two to three months**. It gives a longer-term view than a glucose reading taken at a single moment. [S1]\n\nThis explains what the test measures. It does not interpret a personal result; a healthcare professional can consider your result in context.",
    evidence: [
      {
        citation: "S1",
        chunk_id: "sample-a1c-01",
        document_id: "sample-medlineplus-a1c",
        title: "Hemoglobin A1C (HbA1c) Test",
        url: "https://medlineplus.gov/lab-tests/hemoglobin-a1c-hba1c-test/",
        section_title: "What is it used for?",
        text: "An A1C test gives you an average level of your blood glucose level over the past two to three months.",
      },
    ],
    followup: "How is that different from a single glucose reading?",
  },
  {
    id: "metformin",
    topic: "Drug",
    title: "What metformin is used for",
    question: "What is metformin used for?",
    answer:
      "**Metformin is used to treat type 2 diabetes.** It helps control the amount of glucose in the blood. [S1]\n\nThis source explains its general use. It does not establish whether the medication or a particular dose is right for you. Discuss personal medication decisions with your prescriber.",
    evidence: [
      {
        citation: "S1",
        chunk_id: "sample-metformin-01",
        document_id: "sample-medlineplus-metformin",
        title: "Metformin",
        url: "https://medlineplus.gov/druginfo/meds/a696005.html",
        section_title: "Why is this medication prescribed?",
        text: "Metformin is used to treat type 2 diabetes",
      },
    ],
    followup: "Can this source tell me which dose to take?",
  },
  {
    id: "diabetes",
    topic: "Clinical",
    title: "Type 2 diabetes & insulin",
    question: "How is insulin resistance related to type 2 diabetes?",
    answer:
      "Type 2 diabetes often begins with **insulin resistance**: cells do not respond normally to insulin. The body needs more insulin to help glucose enter cells. Over time, it may be unable to make enough, and blood glucose rises. [S1]\n\nThis is a general explanation of the condition, rather than an assessment of your own health.",
    evidence: [
      {
        citation: "S1",
        chunk_id: "sample-diabetes-01",
        document_id: "sample-medlineplus-diabetes",
        title: "Diabetes Type 2",
        url: "https://medlineplus.gov/diabetestype2.html",
        section_title: "What causes type 2 diabetes?",
        text: "Type 2 diabetes usually starts with insulin resistance. This is a condition in which your cells don't respond normally to insulin.",
      },
    ],
    followup: "Can you diagnose diabetes from this information?",
  },
];

export function findSample(question: string) {
  const normalize = (value: string) =>
    value.toLowerCase().replace(/[?!.]/g, "").trim();
  return samples.find(
    (sample) => normalize(sample.question) === normalize(question),
  );
}

export function sampleFollowup(
  question: string,
  previous?: string,
): { answer: string; evidence: Evidence[] } | undefined {
  const sample = samples.find(
    (item) => item.question === previous && item.followup === question,
  );
  if (!sample) return;
  if (sample.id === "a1c")
    return {
      answer:
        "A single glucose reading describes the level at that moment. An A1C test reflects the average over the past two to three months. [S1]",
      evidence: sample.evidence,
    };
  return {
    answer:
      "This sample cannot determine a personal diagnosis or medication dose. The passage provides general information only. A qualified healthcare professional can assess your situation.",
    evidence: [],
  };
}

export const sampleSourceNote =
  "Curated UI example. Source pages checked November 11, 2026; these passages are separate from the backend corpus.";
