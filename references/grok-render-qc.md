# Grok 渲染质检

本地扫描是对帧文件的实测。脚本将扫描计数、分辨率、帧号、异常类型和关联镜头整理成简报。Grok 根据简报给出补渲优先级、复检步骤和判断依据。

## 扫描自己的序列

PowerShell 示例包含修复前后的两次扫描。将下面的目录换成实际目录。指定相同帧范围可以比较修复效果。

```powershell
python scripts/check_frames.py .\renders-before --first 1 --last 600 --width 1920 --height 1080 --json |
  Set-Content -Encoding utf8 before.json
python scripts/check_frames.py .\renders-after --first 1 --last 600 --width 1920 --height 1080 --json |
  Set-Content -Encoding utf8 after.json
```

默认文件名为 `shot_0001.png`。用 `--prefix` 和 `--digits` 匹配其他命名方式。发现缺帧或坏帧时仍会输出 JSON，检查脚本退出码为 1。镜头表可选，格式参考 [Chiron 镜头表](chiron-shot-map.json)。

## 生成 Grok 质检建议

离线生成提示词，再粘贴进 [Grok 网页](https://grok.com/)。

```powershell
python -X utf8 scripts/grok_render_qc.py before.json --after after.json --shots shots.json --prompt
```

已经具备 API 密钥和额度时，在当前 PowerShell 会话里配置密钥并直接请求 Grok。省略 `--after` 或 `--shots` 可按现有数据生成建议。

```powershell
$grokQcKey = Read-Host -Prompt 'Grok API key' -AsSecureString
$env:XAI_API_KEY = [System.Net.NetworkCredential]::new('', $grokQcKey).Password
python -X utf8 scripts/grok_render_qc.py before.json --after after.json --shots shots.json
```

API 调用使用 Grok Responses API，可能按量计费。提示词仅包含检查事实和提供的镜头标签；文件路径、画面内容与原始文件读取错误文本留在本地。数据能验证 PNG 结构、校验和和尺寸。光影、转场和最终音轨仍需通过播放或抽帧检查。 [Grok API 官方文档](https://docs.grok.com/developers/rest-api-reference/inference/responses)

使用公开的 [Chiron 实测演示](chiron-grok-demo.md) 可以在没有原始渲染帧的情况下复现提示词。
