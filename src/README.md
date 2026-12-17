# 打包与调试

用 Python 3.11 或更高版本，在仓库根目录运行以下命令。

```sh
python3 scripts/package-extension.py
```

生成的扩展在 `dist/typora-latex.typora-extension`。新增文件时，记得把需要随扩展分发的文件加到[打包脚本](../scripts/package-extension.py)里。

打包时直接使用仓库里的 WOFF2 文件。需要重新生成时，按 [Paper Roman](themes/latex/fonts/MANIFEST-Paper-Roman.txt) 和 [Paper Mono](themes/latex/fonts/MANIFEST-Paper-Mono.txt) 的字体清单下载同一份 Latin Modern 压缩包，运行 [prepare-paper-fonts.py](../scripts/prepare-paper-fonts.py)。

## 修改主题

如果改了 [theme.toml](themes/latex/theme.toml) 里的字体或字号却看不到变化，先检查 Typora 的「设置 → 视图」中对应的选项是否为「自动」。

[theme.css](themes/latex/theme.css) 中，编辑器的正文容器是 `.ty-document`，导出页面用的是 `.typora-export-content`。导出时可能没有 `data-os`，调整各平台的字体顺序后，记得检查 HTML 和 PDF 里实际用到的字体。

## 修改章节编号

正文和文内目录用 CSS 计数器，右侧大纲由 [outline.js](outline/outline.js) 读取全文标题后单独编号。修改编号规则时，两处要一起改。

长文滚动时，编辑器可能只加载部分标题。此时主题会暂时隐藏正文编号，以免从当前可见的章节重新计数。大纲仍按全文编号，点击条目时按块 ID 跳转。可以用两个同名小节测试，看看折叠章节或滚动后还能不能跳到正确的位置。
