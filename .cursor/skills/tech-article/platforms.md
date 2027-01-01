# 平台规则

发布或导入前先读本文。有官方写接口的平台，限制以官方文档为准。

对外分发只保留两份稿：

- `articles/<slug>/source.md`：通用 Markdown 源稿
- `articles/<slug>/platforms/<slug>.docx`：嵌入本地图片的 Word 稿，供支持导入的编辑器使用

不要再为每个平台单独生成 Markdown。

## 能力一览

- 微信公众号：官方 API。个人或未认证账号只写草稿。正文用 HTML。标题不超过 32 字，作者不超过 16 字，摘要不超过 120 字，正文少于 2 万字符且小于 1MB。正文图片必须来自 `media/uploadimg`，封面必须是永久素材 `media_id`。写入草稿时由脚本从 `source.md` 生成 HTML。
- 博客园：官方 OpenAPI，直接提交 `source.md` 正文，PAT 认证。默认 `IsPublished=false`，可查询审核状态。
- 语雀：官方 OpenAPI，直接提交 `source.md` 正文。需要 Token 和知识库 namespace。创建文档后要追加到知识库目录。
- 知乎：默认可粘贴 `source.md` 或导入 docx。已获授权时走官方 ZhihuSync，且必须预览并由用户确认。禁止逆向。
- 掘金、CSDN、思否、开源中国：个人创作者没有官方写接口。优先导入 docx，也可粘贴 `source.md`。思否标签必须是站内已有标签。开源中国旧 OpenAPI 视为未核实，不要调用。
- 小红书：手动发布。`write_notes` 仍为内测。需要短笔记时，从 `source.md` 压缩为问题、结论和步骤，不另存平台 Markdown。

## 使用规则

### 公众号

- 发布脚本从 `source.md` 生成带内联样式的 HTML
- 正文不要保留外链图片
- 个人号在草稿创建后停止

### 博客园和语雀

- 直接使用 `source.md` 的正文
- 保留标题、摘要、标签和分类
- 平台有对应字段时，标记 AI 辅助创作。博客园字段为 `IsAigc`

### 知乎、掘金、CSDN、思否、开源中国

- Markdown 编辑器粘贴 `source.md`
- 支持 Word 导入时，优先导入 `platforms/<slug>.docx`，避免本地图片丢失
- 用户确认且官方授权存在之前，不得自动发布知乎

### 小红书

- 从 `source.md` 压缩为：问题、结论、3 到 6 个步骤、封面文案
- 配图从 `assets/` 选取
- 平台要求时，提醒用户按实际创作方式声明 AI 辅助
- 不自动代发

## 确认门禁

远程写入必须同时满足：

1. `validate.py` 无错误
2. 本地预览已生成
3. 用户明确确认平台，以及结果是草稿还是公开文章

缺少确认时，只允许预览或导出 docx。
