import { samples, sampleFollowup, type Sample } from "../data/samples";

const diabetes: Sample = {
  ...samples[2],
  title: "Understanding type 2 diabetes",
  question: "What is type 2 diabetes?",
  answer:
    "Type 2 diabetes is a condition in which **blood glucose (blood sugar) is too high**. The body may not make enough insulin or may not use it well, leaving more glucose in the blood. [S1]\n\nThis explains the condition in general. It cannot determine whether you have diabetes; a healthcare professional can assess your situation.",
  evidence: [
    {
      ...samples[2].evidence[0],
      chunk_id: "sample-diabetes-introduction-01",
      section_title: "What is type 2 diabetes?",
      text: "Type 2 diabetes is a disease in which your blood glucose, or blood sugar, levels are too high. Glucose is your main source of energy. It comes from the foods you eat. A hormone called insulin helps the glucose get into your cells to give them energy. If you have diabetes, your body doesn't make enough insulin or doesn't use insulin well. The glucose then stays in your blood and not enough goes into your cells.",
    },
  ],
};

export const consumerSamples = [diabetes, samples[1], samples[0]];

export function resolveConsumerSample(question: string, previous?: string) {
  const normalize = (value: string) =>
    value.trim().toLowerCase().replace(/[?!.]/g, "");
  const match = consumerSamples.find(
    (sample) => normalize(sample.question) === normalize(question),
  );
  if (match) return { answer: match.answer, evidence: match.evidence };
  if (previous === diabetes.question && question === diabetes.followup) {
    return {
      answer:
        "This information cannot establish a personal diagnosis. A healthcare professional can assess your symptoms, history and test results.",
      evidence: [],
    };
  }
  return sampleFollowup(question, previous);
}
