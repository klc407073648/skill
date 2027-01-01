# tech-article skill

用于撰写可复现技术文档，并通过官方 API 或人工导出包分发到多个平台的 Cursor Skill。

## 目录

- `.cursor/skills/tech-article/`：Skill 说明和脚本
- `articles/<slug>/source.md`：文章源稿

## 快速开始

1. 把 `.cursor/skills/tech-article/credentials.example.json` 复制到 `~/.tech-article/credentials.json`，只填写实际要用的平台。
2. 按 `.cursor/skills/tech-article/writing.md` 的模板创建 `articles/<slug>/source.md`。
3. 生成封面，然后校验并预览：

```bash
python .cursor/skills/tech-article/scripts/generate_cover.py articles/<slug>
python .cursor/skills/tech-article/scripts/validate.py articles/<slug>
python .cursor/skills/tech-article/scripts/preview.py articles/<slug>
```

4. 需要导入图文时，导出 docx：

```bash
python .cursor/skills/tech-article/scripts/export_platforms.py articles/<slug>
```

5. 你确认之后，再创建官方草稿。个人公众号只能写入草稿箱。对外分发只保留 `source.md` 和 `platforms/<slug>.docx`。

完整流程见 `.cursor/skills/tech-article/SKILL.md`。仓库里的 `articles/sample-validate-preview/` 可作为校验样例。
