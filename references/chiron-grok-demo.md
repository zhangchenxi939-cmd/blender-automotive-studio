# Chiron 第 173 帧修复前后实测

这段 20 秒棚拍以每秒 30 帧输出，共 600 张 1920×1080 的 PNG。我们用同一版本的检查脚本重新读取中断后留下的原始序列和最终用于合成的修复版。

| 扫描项 | 修复前 | 修复后 |
| --- | --- | --- |
| 扫描范围 | 1–600 | 1–600 |
| 通过帧数 | 599 | 600 |
| 缺失帧数 | 0 | 0 |
| 损坏帧 | 173，PNG 写入不完整 | 0 |

第 173 帧的文件存在。读取 PNG 时，脚本发现数据在预期长度之前结束，报告代码为 `truncated_png`。对照镜头表，它属于 **车头灯组**（第 166–300 帧）。从成片开头计时，该帧的起点为 `(173 − 1) / 30 ≈ 5.733` 秒。

当时应补渲第 173 帧，把修复结果放回正确位置，然后复检第 1–600 帧。修复版已全部通过结构和尺寸检查。要确认镜头交接与灯光连续性，播放第 172–174 帧。以上结论来自本地文件扫描和镜头表。

## 复现

在仓库根目录运行下面的命令，只需 Python 标准库。它使用随仓库提供的两份实测报告，生成可供 Grok 评阅的质检提示词。

```text
python -X utf8 scripts/grok_render_qc.py references/chiron-frame-audit-before.json --after references/chiron-frame-audit-after.json --shots references/chiron-shot-map.json --prompt
```

配置 `XAI_API_KEY` 并移除 `--prompt` 可向 Grok API 请求模型建议。公开样例记录本地实测数据；本次演示没有生成线上 Grok 回答。 [API 调用与重新扫描方法](grok-render-qc.md)

[修复前原始报告](chiron-frame-audit-before.json) · [修复后原始报告](chiron-frame-audit-after.json) · [六镜头帧表](chiron-shot-map.json)
