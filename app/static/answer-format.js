// Subconjunto de Markdown. El texto se escapa antes de añadir etiquetas propias.
export function formatAnswer(text) {
  const escape = value => value.replace(/&/g, "&amp;").replace(/</g, "&lt;")
    .replace(/>/g, "&gt;").replace(/"/g, "&quot;").replace(/'/g, "&#39;");
  const inline = value => escape(value).replace(/\*\*([^*\n]+)\*\*/g, "<strong>$1</strong>");
  const output = [];
  let paragraph = [], list = null;
  function flush() {
    if (paragraph.length) output.push(`<p>${paragraph.join("<br>")}</p>`);
    paragraph = [];
  }
  function closeList() {
    if (list) output.push(`</${list}>`);
    list = null;
  }
  for (const line of text.replace(/\r\n?/g, "\n").split("\n")) {
    const match = line.match(/^\s*(?:([-*])\s+|\d+[.)]\s+)(.*)$/);
    if (match) {
      flush();
      const type = match[1] ? "ul" : "ol";
      if (list !== type) { closeList(); output.push(`<${type}>`); list = type; }
      output.push(`<li>${inline(match[2])}</li>`);
    } else if (!line.trim()) {
      flush(); closeList();
    } else {
      closeList(); paragraph.push(inline(line));
    }
  }
  flush(); closeList();
  return output.join("");
}
