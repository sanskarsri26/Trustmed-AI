import { Children, isValidElement, type ReactNode } from "react";
import { renderToStaticMarkup } from "react-dom/server";
import { describe, expect, it, vi } from "vitest";
import type { Evidence } from "../lib/api";
import ConsumerAnswer from "./ConsumerAnswer";

const source: Evidence = {
  citation: "S1",
  chunk_id: "sample-a1c-01",
  document_id: "sample-medlineplus-a1c",
  title: "A1C test",
  url: "https://medlineplus.gov/a1c.html",
  text: "An example source passage.",
};

function markup(text: string, evidence = [source], sourcePrefix = "turn-one") {
  return renderToStaticMarkup(
    <ConsumerAnswer
      text={text}
      evidence={evidence}
      sourcePrefix={sourcePrefix}
      onSourceSelect={() => {}}
    />,
  );
}

describe("ConsumerAnswer", () => {
  it("links anecdotal and authoritative citations to their individual passages", () => {
    const html = markup("A clinical statement [E1].\n\nAn anecdote [P1].", [
      { ...source, citation: "E1" },
      { ...source, citation: "P1", chunk_id: "anecdote" },
    ]);
    expect(html).toContain('href="#turn-one-E1"');
    expect(html).toContain('href="#turn-one-P1"');
  });

  it("links returned citations to the matching source section and leaves unknown references unavailable", () => {
    const html = markup("One statement [S1]. Another [S2]. Unknown [S9].", [
      source,
      { ...source, citation: "S2", chunk_id: "second-passage" },
    ]);

    expect(html).toContain('href="#turn-one-S1"');
    expect(html).toContain('href="#turn-one-S2"');
    expect(html).toContain('aria-label="Read source S1"');
    expect(html.match(/<a /g)).toHaveLength(2);
    expect(html).not.toContain('href="#turn-one-S9"');
    expect(html).toContain("[S9] (source unavailable)");
  });

  it("keeps identical citation identifiers scoped to their own answer", () => {
    const first = markup("First answer [S1].", [source], "turn-one");
    const second = markup("Second answer [S1].", [source], "turn-two");

    expect(first).toContain('href="#turn-one-S1"');
    expect(first).not.toContain("#turn-two-S1");
    expect(second).toContain('href="#turn-two-S1"');
    expect(second).not.toContain("#turn-one-S1");
  });

  it("does not turn raw HTML or unsupported Markdown links into executable content", () => {
    const html = markup(
      '<img src=x onerror="alert(1)"><script>alert(2)</script> [visit](javascript:alert(3)) [S1]',
    );

    expect(html).not.toContain("<img");
    expect(html).not.toContain("<script");
    expect(html).not.toContain('href="javascript:');
    expect(html).toContain("&lt;img");
    expect(html).toContain("&lt;script&gt;");
    expect(html.match(/<a /g)).toHaveLength(1);
  });

  it("keeps citations visible when the backend returns no evidence", () => {
    const html = markup("A statement [S1].", []);

    expect(html).toContain("[S1] (source unavailable)");
    expect(html).not.toContain("<a ");
  });

  it("renders paragraphs and basic lists while preserving links inside emphasized text", () => {
    const html = markup(
      "An **important statement [S1]**.\r\n\r\n- First point [S1]\r\n- **Second point**",
    );

    expect(html).toContain("<p>An <strong>important statement ");
    expect(html).toContain("<ul><li>First point ");
    expect(html).toContain("<li><strong>Second point</strong></li>");
    expect(html.match(/href="#turn-one-S1"/g)).toHaveLength(2);
  });

  it("selects the requested source without triggering native document scrolling", () => {
    const onSourceSelect = vi.fn();
    const preventDefault = vi.fn();
    const tree = ConsumerAnswer({
      text: "A statement [S1].",
      evidence: [source],
      sourcePrefix: "turn-one",
      onSourceSelect,
    });
    type ActivationEvent = { preventDefault: () => void };
    let activate: ((event: ActivationEvent) => void) | undefined;
    function visit(node: ReactNode) {
      Children.forEach(node, (child) => {
        if (
          !isValidElement<{
            children?: ReactNode;
            onClick?: (event: ActivationEvent) => void;
          }>(child)
        )
          return;
        if (child.type === "a") activate = child.props.onClick;
        visit(child.props.children);
      });
    }
    visit(tree);

    expect(activate).toBeTypeOf("function");
    activate!({ preventDefault });
    expect(preventDefault).toHaveBeenCalledExactlyOnceWith();
    expect(onSourceSelect).toHaveBeenCalledExactlyOnceWith("S1");
  });
});
