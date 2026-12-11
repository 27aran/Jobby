import type { ReactNode } from "react";

/** Minimal renderer for the posting text from the job API: ### headings, "- " lists, **bold**, paragraphs. */
function inline(text: string): ReactNode[] {
  return text.split(/(\*\*[^*]+\*\*)/g).map((part, i) =>
    part.startsWith("**") && part.endsWith("**") ? <strong key={i}>{part.slice(2, -2)}</strong> : part,
  );
}

export function PostingText({ text }: { text: string }) {
  const blocks: ReactNode[] = [];
  let list: string[] = [];
  let para: string[] = [];

  const flushList = () => {
    if (list.length) {
      blocks.push(<ul key={blocks.length}>{list.map((item, i) => <li key={i}>{inline(item)}</li>)}</ul>);
      list = [];
    }
  };
  const flushPara = () => {
    if (para.length) {
      blocks.push(<p key={blocks.length}>{inline(para.join(" "))}</p>);
      para = [];
    }
  };

  for (const raw of text.split("\n")) {
    const line = raw.trim();
    if (!line) {
      flushList();
      flushPara();
    } else if (/^#{1,6}\s/.test(line)) {
      flushList();
      flushPara();
      blocks.push(<h4 key={blocks.length}>{inline(line.replace(/^#{1,6}\s/, "").replace(/\*\*/g, ""))}</h4>);
    } else if (/^[-*•]\s/.test(line)) {
      flushPara();
      list.push(line.replace(/^[-*•]\s/, ""));
    } else {
      flushList();
      para.push(line);
    }
  }
  flushList();
  flushPara();
  return <div className="posting">{blocks}</div>;
}
