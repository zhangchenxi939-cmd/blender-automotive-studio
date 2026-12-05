# Blender Automotive Studio

一个 Codex Skill，把已有车模变成可继续编辑的 Blender 棚拍工程。它来自一支 20 秒的 Chiron 棚拍练习，流程包括模型准备、布光、车灯特写、镜头切换、分段渲染和成片核对。

## 制作流程与方法

- [Skill 使用说明](SKILL.md)包含如何接手已有工程，以及何时从车模开始搭棚。
- [制作与交付流程](references/production-workflow.md)记录车漆反射、玻璃与灯组的检查方法，以及预览、续渲和导出验证步骤。
- [Chiron 六镜头案例](references/chiron-case-study.md)列出 20 秒成片的镜头时间、画面检查点和原始素材来源。

## 先搭一个棚拍场景

在输入 Blender 工程的当前场景里，把车辆对象整理到一个 collection。以下示例假设它叫 `Vehicle`，且车头朝 `+Y`。请用与输入工程兼容的 Blender 版本运行。

```text
blender --background --disable-autoexec input.blend --python-exit-code 1 --python scripts/create_studio.py -- --subject Vehicle --front=+Y --output studio.blend
```

脚本根据主体的尺寸建立环形背景、三盏面光和前后四分之三机位，并输出新的 Blender 工程。Chiron 原工程已在 Blender 5.3 中试跑并渲出预览，源工程的文件哈希保持一致。

## 检查渲染帧

```text
python scripts/check_frames.py renders --first 1 --last 600 --prefix shot_ --width 1920 --height 1080
```

检查脚本会报告缺帧、坏帧和尺寸异常，适合中断后只补渲出问题的帧。它在 Chiron 实际序列中找到了写入不完整的第 173 帧，并通过了修复后 600 帧的验证。

Chiron 基础车模来自 Seatla Morake，BlendKit 将原模型标为 CC0。这个项目的制作工作包含棚拍布光、材质和灯组细节、摄影剪辑与程序合成配乐。 [原模型与授权](https://www.blendkit.com/asset-gallery-detail/95aa5be6-88df-4ff8-ac43-0475dd496809/)
