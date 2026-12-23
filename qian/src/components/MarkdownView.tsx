import Markdown from "react-markdown";
import { Prism as SyntaxHighlighter } from "react-syntax-highlighter";
import { oneDark } from "react-syntax-highlighter/dist/esm/styles/prism";
import remarkGfm from "remark-gfm";

export default function MarkdownView({ content }: { content: string }) {
  return (
    <div className="max-w-none text-[15px] leading-7 text-gray-800">
      <Markdown
        remarkPlugins={[remarkGfm]}
        components={{
          code(props) {
            const { children, className } = props;
            const match = /language-(\w+)/.exec(className || "");
            return match ? (
              <SyntaxHighlighter PreTag="div" language={match[1]} style={oneDark}>
                {String(children).replace(/\n$/, "")}
              </SyntaxHighlighter>
            ) : (
              <code className="rounded bg-gray-100 px-1 py-0.5 text-sm text-pink-600">
                {children}
              </code>
            );
          },
          pre({ children }) {
            return <div className="my-2 overflow-x-auto">{children}</div>;
          },
          table({ children }) {
            return (
              <table className="my-2 border-collapse border border-gray-300">
                {children}
              </table>
            );
          },
          th({ children }) {
            return (
              <th className="border border-gray-300 bg-gray-50 px-2 py-1">
                {children}
              </th>
            );
          },
          td({ children }) {
            return (
              <td className="border border-gray-300 px-2 py-1">{children}</td>
            );
          },
        }}
      >
        {content}
      </Markdown>
    </div>
  );
}