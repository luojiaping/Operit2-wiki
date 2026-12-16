---
title: 技术白皮书 PDF
module: tools
platforms: [all]
sources: 3
date: 2026-11-11
---

## 概述

- 原白皮书构建脚本已在 tools 重组中移除且无承接，本页只记录仍保留在仓库中的白皮书 PDF 与其阅读入口，删除细节见「来源」小节。
- 中文白皮书 PDF 是 `Operit2技术白皮书.pdf`，位于 docs 目录。`docs/README.md:3`
- 英文白皮书 PDF 是 `Operit2-Technical-Whitepaper.pdf`，位于 docs 目录。`docs/README.md:3`
- 中文 README 顶部给出 `docs/Operit2技术白皮书.pdf` 的阅读入口。`README-zh.md:4`
- 英文 README 顶部给出 `docs/Operit2-Technical-Whitepaper.pdf` 的阅读入口。`README.md:4`

## AI 速览

- `Operit2技术白皮书.pdf` — 中文技术白皮书，docs 索引顶部链接列出。`docs/README.md:3`
- `Operit2-Technical-Whitepaper.pdf` — 英文技术白皮书，docs 索引顶部链接列出。`docs/README.md:3`
- 项目初衷、工程架构与长期方向见 `docs/Operit2技术白皮书.pdf`。`README-zh.md:13`
- 更详细的设计取舍见 `docs/Operit2技术白皮书.pdf`。`README-zh.md:149`

## 核心机制

- docs 索引顶部并列中文与英文两个白皮书 PDF 链接。`docs/README.md:3`
- 英文 README 称项目初衷、工程架构与长期方向在 `docs/Operit2-Technical-Whitepaper.pdf` 中说明。`README.md:13`
- 英文 README 称更详细的设计取舍见 `docs/Operit2-Technical-Whitepaper.pdf`。`README.md:149`
- 中文 README 称项目初衷、工程架构与长期方向见 `docs/Operit2技术白皮书.pdf`。`README-zh.md:13`
- 中文 README 称更详细的设计取舍见 `docs/Operit2技术白皮书.pdf`。`README-zh.md:149`

## 关键符号

- `Operit2技术白皮书.pdf` — 中文版白皮书 PDF。`docs/README.md:3`
- `Operit2-Technical-Whitepaper.pdf` — 英文版白皮书 PDF。`docs/README.md:3`

## 调用链

1. 从中文 README 顶部的 `docs/Operit2技术白皮书.pdf` 入口打开中文白皮书。`README-zh.md:4`
2. 从英文 README 顶部的 `docs/Operit2-Technical-Whitepaper.pdf` 入口打开英文白皮书。`README.md:4`
3. 或从 docs 索引顶部的链接选择中文版 `Operit2技术白皮书.pdf` 与英文版 `Operit2-Technical-Whitepaper.pdf`。`docs/README.md:3`

## 来源

- seed 文件：docs/README.md（16 行，顶部白皮书链接）、README.md（265 行）与 README-zh.md（265 行）（顶部入口与正文引用）。
- 删除核验：原构建脚本 tools/docs/build_whitepaper.py 与其说明 tools/docs/README.md 已在 tools 重组提交中删除、无承接，新基线树内 tools/docs 目录不存在；两个白皮书 PDF 仍在 docs 目录下。本页原 68 条构建脚本事实随源文件删除而删减，只保留新树可锚的 PDF 入口事实。
- 相关页：构建脚本入口见 [[tools-build-scripts|构建脚本入口]]。
