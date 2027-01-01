# 技术文档模板

用于编写 `articles/<slug>/source.md`。每个结论都应对应版本、命令或已观察到的结果。

## Front matter

```yaml
---
title: 在 Windows 上用官方 API 把技术稿写入公众号草稿箱
slug: wechat-draft-official-api
summary: 用 AppID、IP 白名单和 draft/add，把 Markdown 技术稿转成公众号草稿。
tags: [wechat, python, api]
audience: 需要把教程同步到公众号的开发者
environment: Windows 11, Python 3.12
author: 作者名
cover: assets/cover.png
platforms: [wechat, cnblogs, juejin]
---
```

## 正文结构

```markdown
# 标题与 front matter 的 title 保持一致

一句话说明读者做完能得到什么。

## 适用环境

- OS:
- Runtime:
- 依赖版本:

## 问题现象

描述失败表现、报错原文或当前限制。没有实测就写「待验证」。

## 步骤

### 1. 准备

给出完整命令，不要省略关键参数。

### 2. 执行

```bash
python scripts/example.py --confirm
```

说明成功时应该看到什么。

### 3. 核对

给出检查命令或后台路径。

## 踩坑

- 现象:
- 原因:
- 处理:

## 结论

复述适用边界，以及下一步该做什么。
```

## 审校清单

- 标题说清问题或结果，而不是空泛主题
- 环境版本明确
- 每条命令都能复制执行
- 代码块已闭合，并且带有语言标记
- 本地图片相对于 `articles/<slug>/` 存在
- 封面可用 `generate_cover.py` 按标题、摘要和标签生成
- 没有编造的终端输出
- 不含密钥、Cookie 和 Token
- 摘要不超过 120 字
- 若目标包含公众号，标题不超过 32 字

## 文风

- 段落宜短，步骤用编号
- 先给结论或可执行命令，再补背景
- 产品名和参数保持原样
- 排错笔记分开写现象、原因和处理
