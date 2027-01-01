---
name: tech-article
description: 撰写可复现的技术文档，并在用户确认后通过官方 API 发布到公众号草稿箱、博客园和语雀。适用于写教程、排错笔记、技术文章，以及导出带本地图片的 docx 供知乎、掘金、CSDN 等平台导入。当用户提到写文章、技术文档、公众号、博客园、多平台发布时使用。
---

# 技术文档写作与分发

先写一份经过核对的 Markdown 源稿，再导出 docx 并分发。发布是独立步骤，用户明确确认前不得对外写入。

## 硬性规则

- 源稿固定为 `articles/<slug>/source.md`。对外分发只保留这份源稿，以及由它生成的 `platforms/<slug>.docx`。
- 不得编造命令输出、版本号、报错原文或性能数据。未实测的步骤标记为「待验证」。
- 用户明确说出「确认发布」或「确认写入草稿」之前，不得发布、创建远程草稿或上传素材。
- 只使用官方 API：公众号草稿接口、博客园 OpenAPI、语雀 OpenAPI。知乎仅在用户已获授权时，走官方 ZhihuSync / zhihu-sync Skill。
- 禁止 Cookie、逆向接口、Playwright/Selenium 代登录、绕过验证码或浏览器代发。
- 个人或未认证公众号只能写草稿。对这些账号禁止调用 `freepublish/submit`。
- 凭证放在 `~/.tech-article/credentials.json` 或环境变量中，不得写入仓库、文章或聊天记录。
- 请求超时或写入结果未知时，禁止自动重试。先说明结果不确定，并请用户到平台后台核对。

## 工作流

复制并跟踪：

```
Task Progress:
- [ ] 收集选题
- [ ] 写 source.md
- [ ] 生成封面
- [ ] 校验并预览
- [ ] 导出 docx
- [ ] 等待确认
- [ ] 发布或导出
- [ ] 记录结果
```

### 1. 收集选题

只补问缺失信息：

- 题目、读者、要解决的问题
- 操作系统、语言和工具版本
- 仓库路径、笔记、日志或用户已经跑过的命令
- 目标平台

如果用户只要草稿，本地预览后即可停止。

### 2. 写 source.md

按 [writing.md](writing.md) 创建 `articles/<slug>/source.md`，并带上 YAML front matter。

必填字段：

```yaml
---
title: 用一句话说清要解决的问题
slug: kebab-case-slug
summary: 120 字以内摘要
tags: [tag-a, tag-b]
audience: 目标读者
environment: 已验证的系统与版本
author: 作者名
cover: assets/cover.png
platforms: [wechat, cnblogs, yuque, zhihu, juejin, csdn, segmentfault, oschina, xiaohongshu]
---
```

写入公众号草稿前必须提供 `cover`。正文必须包含环境、可复现步骤、完整命令和失败现象。

### 3. 生成封面

按标题、摘要和标签生成 `articles/<slug>/assets/cover.png`。封面已存在时默认保留原图。

```bash
python .cursor/skills/tech-article/scripts/generate_cover.py articles/<slug>
```

需要重做封面时加上 `--force`。`preview.py` 在封面缺失时也会自动生成。

### 4. 校验并预览

在仓库根目录执行：

```bash
python .cursor/skills/tech-article/scripts/validate.py articles/<slug>
python .cursor/skills/tech-article/scripts/preview.py articles/<slug>
```

先修完全部错误，再导出或发布。把 `articles/<slug>/preview.html` 给用户核对。

### 5. 导出 docx

先读 [platforms.md](platforms.md)。Markdown 平台直接使用 `source.md`。需要导入图文时，导出嵌入本地图片的 docx：

```bash
python .cursor/skills/tech-article/scripts/export_platforms.py articles/<slug>
```

产物只有 `articles/<slug>/platforms/<slug>.docx`。生成 docx 需要本机已安装 pandoc。公众号写入草稿时，由发布脚本从 `source.md` 生成 HTML，不另存平台 Markdown。

### 6. 确认后再发布或导出

先向用户展示：

- 标题、摘要和目标平台
- 本地预览路径
- 这次动作是写远程草稿，还是公开发布

得到明确确认后再继续。

官方写入：

```bash
python .cursor/skills/tech-article/scripts/publish_wechat.py articles/<slug> --confirm
python .cursor/skills/tech-article/scripts/publish_cnblogs.py articles/<slug> --confirm
python .cursor/skills/tech-article/scripts/publish_cnblogs.py articles/<slug> --confirm --publish
python .cursor/skills/tech-article/scripts/publish_yuque.py articles/<slug> --confirm
```

默认策略：

- 公众号：只创建草稿，并提醒用户到后台检查后手动发布
- 博客园：默认存草稿，除非用户明确要求发布
- 语雀：写入已配置的知识库，公开性来自凭证或 `--public`
- 掘金、CSDN、思否、开源中国、小红书：使用 `source.md` 或导入 `platforms/<slug>.docx`
- 知乎：使用 `source.md` 或导入 docx；若已安装且获授权官方 `zhihu-sync` Skill，按其流程执行，并且仍要等待确认

写入成功后，把平台响应保存到 `articles/<slug>/publish/`，并回报草稿 ID 或文章 URL。

## 凭证

把 `.cursor/skills/tech-article/credentials.example.json` 复制到 `~/.tech-article/credentials.json`。

可用环境变量覆盖：

- `WECHAT_APPID`、`WECHAT_SECRET`
- `CNBLOGS_PAT`
- `YUQUE_TOKEN`、`YUQUE_NAMESPACE`

公众号还需要把本机公网 IP 加入 API 白名单。调用微信接口时不要走会改变出口 IP 的代理。

## 延伸阅读

- 写作模板与审校清单：[writing.md](writing.md)
- 平台限制与发布方式：[platforms.md](platforms.md)
