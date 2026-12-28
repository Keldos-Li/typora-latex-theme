# 贡献指南

## 开始之前

如果您在使用中遇到问题，或希望新增某项功能，请先查阅[已有的 Issue](https://github.com/Keldos-Li/typora-latex-theme/issues)。如果还没有人提过，请[提交 Issue](https://github.com/Keldos-Li/typora-latex-theme/issues/new/choose)。

报告故障时，请注明操作系统及 Typora 版本，并附上能复现问题的 Markdown 片段。若问题出现在导出的文件中，请一并说明导出格式。

## 本地构建

构建主题和配套扩展需要 Python 3.11 或更高版本。请在仓库根目录运行以下命令。

```sh
python3 scripts/build.py
```

构建完成后，您可以在 `dist/` 目录下找到 `latex.typora-theme` 和 `latex-toolkit.typora-extension`。如果只需构建其中一个包，请在命令末尾加上 `theme` 或 `toolkit`。

```sh
python3 scripts/build.py theme    # 仅构建主题
python3 scripts/build.py toolkit  # 仅构建扩展
```

如需构建适用于 Typora 1 的主题，请参阅 Wiki 中的 [贡献指南](https://github.com/Keldos-Li/typora-latex-theme/wiki/贡献指南)。

## 作出贡献

主题源码位于 `theme/src/`，配套扩展的源码位于 `toolkit/src/`。请沿用原有的代码风格，变量名使用英文。

1. 修改排版时，请用 `resources/essay-template.md` 对照编辑器和 PDF 的效果。
2. 修改章节编号时，请使用 `tests/fixtures/` 中的测试文稿，核对正文、目录和编号大纲中的章节编号及跳转位置。
3. 增删随包文件时，请同步更新 `scripts/build.py` 的文件清单。

开发规范与验收标准见 `docs/development.md`。版本管理与商店提交规则见 `docs/releasing.md`。使用 AI 编程助手时，请先让它读取 `AGENTS.md`。

## 提交与审核

本项目的工作语言为中文和英文。Commit message 和 Pull Request 标题请用英文撰写。Commit message 的格式请参照 [Semantic Commit Messages](https://gist.github.com/joshbuchea/6f47e86d2510bce28f8e7f42ae84c716)。以下示例分别对应新增功能、修复问题和修改文档。

```text
feat: add a numbered outline to the sidebar
fix: keep headings with the following paragraph in PDF exports
docs: describe how to build the theme and toolkit separately
```

如果您的修改会导致最终排版效果发生变化，请在 Pull Request 中附上同一段内容修改前后的截图。涉及打印样式时，请一并附上导出的 PDF 以便对照。

Pull Request 通常采用 Squash Merge 合并，您将作为合并后这条提交的作者。如需保留各次提交，请提前与我们沟通。
