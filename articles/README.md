# 文章目录

每篇文章放在 `articles/<slug>/`。

```
articles/<slug>/
  source.md           # 源稿
  assets/             # 本地图片；cover.png 可由 generate_cover.py 按文章内容生成
  preview.html        # 本地预览
  platforms/<slug>.docx  # 由 source.md 导出，图片已嵌入
  publish/            # 官方 API 结果
```

先按 `.cursor/skills/tech-article/writing.md` 写源稿，再执行：

```bash
python .cursor/skills/tech-article/scripts/generate_cover.py articles/<slug>
python .cursor/skills/tech-article/scripts/validate.py articles/<slug>
python .cursor/skills/tech-article/scripts/preview.py articles/<slug>
python .cursor/skills/tech-article/scripts/export_platforms.py articles/<slug>
```

对外分发只保留 `source.md` 和 `platforms/<slug>.docx`。
