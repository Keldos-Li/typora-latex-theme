// 详情页有独立的文档，无法继承编辑器的 data-os 和字体变量。
const platform = window.navigator?.platform || "";
if (platform.startsWith("Win")) document.documentElement.dataset.os = "win";
if (platform.startsWith("Linux")) document.documentElement.dataset.os = "linux";

const view = window.typora.view;
const list = document.getElementById("headings");
const empty = document.getElementById("empty");

// Typora 的独立视图没有 Worker 的 l10n 接口，使用 WebView 的首选语言。
const messages = {
  "zh-CN": { title: "编号大纲", empty: "文档中还没有标题。", untitled: "无标题" },
  en: { title: "Numbered Outline", empty: "No headings in this document.", untitled: "Untitled" },
};
let strings;

function updateLanguage() {
  const lang = /^zh(?:-|$)/i.test(navigator.language) ? "zh-CN" : "en";
  strings = messages[lang];
  document.documentElement.lang = lang;
  document.title = strings.title;
  document.querySelector("nav").setAttribute("aria-label", strings.title);
  empty.textContent = strings.empty;
}

updateLanguage();
window.addEventListener("languagechange", () => {
  updateLanguage();
  render(false);
});

function headingTitle(source) {
  const text = source.trim();
  if (/^#{1,6}(?:\s|$)/.test(text)) {
    return text.replace(/^#{1,6}(?=\s|$)/, "").replace(/\s+#+$/, "").trim();
  }
  return text.replace(/\r?\n(?:=+|-+)\s*$/, "").trim();
}

// 旧版宿主没有提供字体标记时沿用从 H2 开始的行为。
function firstLevel(theme) {
  const font = theme?.vars?.["--typora-font"] ?? "";
  if (font.includes("latex-outline-off")) return null;
  return font.includes("latex-outline-h1") ? 1 : 2;
}

function numberedHeadings(blocks, start) {
  const counters = Array(6).fill(0);
  const headings = [];
  for (const block of blocks) {
    const level = Number(block.attrs?.level);
    if (!Number.isInteger(level) || level < 1 || level > 6) continue;
    counters.fill(0, level);
    let number = "";
    if (start !== null && level >= start) {
      counters[level - 1]++;
      number = counters.slice(start - 1, level).join(".");
    }
    headings.push({ id: block.id, level, number, title: headingTitle(block.text) || strings.untitled });
  }
  return headings;
}

let previousHeadings;
let start;
let headingBlocks = [];

view.onTheme(theme => {
  const next = firstLevel(theme);
  if (next === start) return;
  start = next;
  render(false);
});

view.onDocument(({ blocks, switched }) => {
  // 首次连接时，SDK 会先接收主题再发送文档，初始值未必触发 onTheme。
  start = firstLevel(view.theme);
  headingBlocks = blocks.filter(block => block.type === "heading" && (block.depth ?? 0) === 0);
  render(switched);
});

function render(switched) {
  const headings = numberedHeadings(headingBlocks, start);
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
}

list.addEventListener("click", event => {
  const button = event.target.closest("button[data-block-id]");
  if (button) view.reveal({ blockId: button.dataset.blockId, from: 0, to: 0 });
});
