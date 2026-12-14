// 详情页有独立的文档，无法继承编辑器的 data-os 和字体变量。
const platform = window.navigator?.platform || "";
if (platform.startsWith("Win")) document.documentElement.dataset.os = "win";
if (platform.startsWith("Linux")) document.documentElement.dataset.os = "linux";

const view = window.typora.view;
const list = document.getElementById("headings");
const empty = document.getElementById("empty");

function stripInlineMarkdown(text) {
  const tokens = [];
  const stash = value => `\u0000${tokens.push(value) - 1}\u0000`;

  // Protect inline code spans before unescaping or stripping emphasis/links.
  let out = "";
  for (let i = 0; i < text.length; ) {
    if (text[i] === "`") {
      let ticks = 0;
      while (text[i + ticks] === "`") ticks++;
      let j = i + ticks;
      let found = -1;
      while (j < text.length) {
        if (text[j] === "`") {
          let run = 0;
          while (text[j + run] === "`") run++;
          if (run === ticks) {
            found = j;
            break;
          }
          j += run;
        } else {
          j++;
        }
      }
      if (found !== -1) {
        out += stash(text.slice(i + ticks, found).trim());
        i = found + ticks;
        continue;
      }
      out += text.slice(i, i + ticks);
      i += ticks;
      continue;
    }
    out += text[i++];
  }

  out = out
    .replace(/\\([\\`*_{}[\]()#+\-.!~<>|])/g, (_, ch) => stash(ch))
    .replace(/!\[([^\]\r\n]*)\]\([^)\r\n]*\)/g, "$1")
    .replace(/!\[([^\]\r\n]*)\]\[[^\]\r\n]*\]/g, "$1")
    .replace(/\[([^\]\r\n]*)\]\([^)\r\n]*\)/g, "$1")
    .replace(/\[([^\]\r\n]*)\]\[[^\]\r\n]*\]/g, "$1")
    .replace(/<((?:https?:\/\/|mailto:)[^>\s]+)>/gi, "$1")
    .replace(/<\/?[A-Za-z][A-Za-z0-9-]*(?:\s[^<>]*)?>/g, "")
    .replace(/\*\*([^*\r\n]+)\*\*/g, "$1")
    .replace(/__([^_\r\n]+)__/g, "$1")
    .replace(/~~([^~\r\n]+)~~/g, "$1")
    .replace(/==([^=\r\n]+)==/g, "$1")
    .replace(/\*([^*\r\n]+)\*/g, "$1")
    .replace(/(?<![\p{L}\p{N}_])_([^_\r\n]+)_(?![\p{L}\p{N}_])/gu, "$1")
    .replace(/\u0000(\d+)\u0000/g, (_, index) => tokens[Number(index)] ?? "");

  return out.replace(/\s+/g, " ").trim();
}

function headingTitle(source) {
  const text = (source ?? "").trim();
  const raw = /^#{1,6}(?:\s|$)/.test(text)
    ? text.replace(/^#{1,6}(?=\s|$)/, "").replace(/\s+#+$/, "")
    : text.replace(/\r?\n(?:=+|-+)\s*$/, "");
  return stripInlineMarkdown(raw);
}

function numberedHeadings(blocks) {
  const counters = [0, 0, 0, 0, 0];
  const headings = [];
  for (const block of blocks) {
    if (block.type !== "heading" || (block.depth ?? 0) !== 0) continue;
    const level = Number(block.attrs?.level ?? block.level);
    if (!Number.isInteger(level) || level < 1 || level > 6) continue;
    counters.fill(0, level - 1);
    let number = "";
    if (level > 1) {
      counters[level - 2]++;
      number = counters.slice(0, level - 1).join(".");
    }
    const title = headingTitle(block.text) || "无标题";
    let displayNumber = number;
    if (number) {
      const escaped = number.replaceAll(".", "\\.");
      if (new RegExp(`^${escaped}\\.?(?:\\s+|$)`).test(title)) {
        displayNumber = "";
      }
    }
    headings.push({ id: block.id, level, number: displayNumber, title });
  }
  return headings;
}

let previousHeadings;
view.onDocument(({ blocks, switched }) => {
  const headings = numberedHeadings(blocks);
  // 正文编辑不会改变大纲时，保留列表和键盘焦点。
  if (!switched && headings.length === previousHeadings?.length &&
      headings.every((h, i) => h.id === previousHeadings[i].id &&
        h.level === previousHeadings[i].level && h.number === previousHeadings[i].number &&
        h.title === previousHeadings[i].title)) return;

  const focusedId = document.activeElement?.dataset.blockId;
  const fragment = document.createDocumentFragment();
  let restoreFocus;
  for (const { id, level, number, title } of headings) {
    const item = document.createElement("li");
    const button = document.createElement("button");
    button.type = "button";
    button.dataset.blockId = id;
    button.style.setProperty("--depth", level - 1);
    if (number) {
      const label = document.createElement("span");
      label.className = "number";
      label.textContent = number;
      button.append(label);
    }
    const caption = document.createElement("span");
    caption.className = "title";
    caption.textContent = title;
    button.title = number ? `${number} ${title}` : title;
    button.append(caption);
    item.append(button);
    fragment.append(item);
    if (id === focusedId) restoreFocus = button;
  }
  list.replaceChildren(fragment);
  empty.hidden = headings.length !== 0;
  previousHeadings = headings;
  if (switched) window.scrollTo(0, 0);
  else restoreFocus?.focus({ preventScroll: true });
});

list.addEventListener("click", event => {
  const button = event.target.closest("button[data-block-id]");
  if (button) view.reveal({ blockId: button.dataset.blockId, from: 0, to: 0 });
});
