# Typora LaTeX Theme 版本管理与发布指南

LaTeX Theme 和 LaTeX Toolkit 共用发行版本号，在 GitHub Releases 中一同发布，并分别通过 Typora 官方商店分发和更新。

## 1. 版本管理

适用于 Typora 1 和 Typora 2 的版本分别维护。

| 适用版本 | 源码分支 | Git Tag |
|---|---|---|
| Typora 1 | `typora-1` | `v0.3.x` |
| Typora 2 | `main` | `v1.x.y` |

项目版本号与 Typora 应用程序的版本号相互独立。

LaTeX Theme 和 LaTeX Toolkit 共用同一个 Git Tag 和 GitHub Release。发行版本号取自 Git Tag，省略前缀 `v`。构建时，应在临时构建目录中将两个 Manifest 的 `version` 字段设为该版本号。

```text
Typora LaTeX Theme v1.2.0
├── latex.typora-theme              1.2.0
└── latex-toolkit.typora-extension  1.2.0
```

日常开发无需为每次发行手动修改两个 Manifest 中的版本号。项目的发行历史以 Git Tag 和 GitHub Releases 为准。

## 2. 构建与发布

项目通过 GitHub Actions 完成自动化构建与发布。

| 工作流 | 用途 |
|---|---|
| `.github/workflows/dev-build.yml` | 构建供开发测试及 Pull Request 审查使用的安装包 |
| `.github/workflows/release.yml` | 构建发行包并创建 GitHub Release |

发布适用于 Typora 2 的版本时，应基于同一次提交构建主题和扩展，同时生成两个安装包及用于提交至 Typora 官方商店的源文件目录。即使只有一个组件发生变化，GitHub Release 仍应提供两个安装包。

构建产物及文件收录规则见 `docs/development.md` 第 4 章。

## 3. Typora 官方商店

### 3.1 分发方式

Typora 通过官方仓库 `typora/typora-extensions-and-themes` 统一管理主题和扩展。本项目通过该仓库的同一个 Fork 提交两个组件的更新。

| 组件 | 官方仓库中的目录 | 分发渠道 |
|---|---|---|
| LaTeX Theme | `themes/keldos-li.latex/` | Typora Themes |
| LaTeX Toolkit | `extensions/keldos-li.latex-toolkit/` | Typora Extensions |

`dist/store/` 下的目录结构与官方仓库一致。主题和扩展分别通过 Pull Request 提交相应目录下的源文件，由 Typora 官方完成审核、构建及分发。

仅当组件的实际分发内容发生变化时，才向相应商店提交更新。若与官方仓库已合入的版本相比，仅 Manifest 中的 `version` 字段发生变化，则保留该组件原有的商店版本。

### 3.2 版本更新示例

下表中，粗体表示本次更新的商店版本。

| 项目发行版本 | 更新内容 | 主题商店 | 扩展商店 |
|---|---|---|---|
| `v1.0.0` | 首次发布 | **1.0.0** | **1.0.0** |
| `v1.0.1` | 修复主题打印样式 | **1.0.1** | 1.0.0 |
| `v1.0.2` | 修复编号大纲 | 1.0.1 | **1.0.2** |
| `v1.1.0` | 新增主题与扩展共同支持的功能 | **1.1.0** | **1.1.0** |

以 `v1.0.2` 为例，GitHub Release 中的两个安装包均为 `1.0.2`。主题商店保留 `1.0.1`，扩展商店则从 `1.0.0` 直接更新至 `1.0.2`。
