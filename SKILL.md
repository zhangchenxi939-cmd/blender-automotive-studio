---
name: blender-automotive-studio
description: Build or refine Blender studio scenes for cars and other vehicles, produce lit stills and films, or audit rendered PNG sequences with optional Grok triage. Use for 汽车棚拍、灯组特写、车辆产品短片、渲染续算与坏帧检查, including work based on the Chiron case study.
---

# Blender 汽车棚拍

先确定输入资产、交付形式和本次要改的范围。已有棚拍工程时，从用户认可的版本继续，沿用已通过的镜头和材质。只有车模时，可以先搭一个独立的基础棚拍场景。用户要求从零建模时，先确定参考图、车身比例和目标精度，再建立车体和部件。

## 场景与镜头

1. 查看车头方向、模型尺寸、轮胎接地和对象的分组。导入的 GLB 或 OBJ 先保存成 Blender 工程，把车体、玻璃、轮胎、灯组和随模型使用的对象整理到一个 collection。避免套用固定的前向轴或焦距。
2. 让车漆反射出可读的光带。用大的面光源描出肩线，用侧光或暗区保留曲面层次，再单独处理灯组、玻璃、轮胎和地面接触阴影。前后四分之三角度都应能读清整车轮廓。
3. 先渲选定代表帧。车头近景检查透镜、日行灯和格栅能否分辨，低机位车尾检查轮拱边缘、尾灯和地面是否互相遮挡。动画先确认切点、首尾帧和完整时长，再启动正式渲染。
4. 或用 [制作与交付参考](references/production-workflow.md) 继续做镜头、分段渲染和导出。有声视频交付前核对画面、音轨和时长。可编辑工程关闭后重开一次，核对已打包或明确随附的依赖。

## 从车模快速搭棚

`create_studio.py` 在输入工程中查找指定的车模 collection，根据主体包围盒搭建地面、面光源和前后四分之三机位。它把结果保存为单独的 Blender 文件。运行前确认车头轴，并从当前场景中选择只含主体及其关联对象的 collection。

```text
blender --background --disable-autoexec input.blend --python-exit-code 1 --python scripts/create_studio.py -- --subject Vehicle --front=+Y --output studio.blend
```

车头朝负轴时使用 `--front=-Y` 等写法。输出文件的目录须已存在。使用与源文件兼容的 Blender 版本运行脚本。

如果要延续昨天的 Chiron 工程，读 [Chiron 棚拍案例](references/chiron-case-study.md)。其中有已验证的分镜时间、灯组与车尾处理和素材来源。案例是可参考的镜头结构，时长、镜头数和位置应跟随当前任务。

## 检查序列帧

对中断恢复的 PNG 序列使用 `scripts/check_frames.py`。它报告缺失帧、损坏帧和尺寸异常，可据此只补渲有问题的范围。

```text
python scripts/check_frames.py renders --first 1 --last 600 --prefix shot_ --width 1920 --height 1080
```

用户需要把检查结果整理成返工计划时，打开 [Grok 渲染质检](references/grok-render-qc.md)。先以本地扫描结果为准，再结合镜头表和复检记录生成建议。需要离线交付时，可以生成提示词，让用户在 Grok 网页端使用。已有可用 API 密钥且用户要求调用 Grok 时，可以直接走 API。以用户授权的数据为限调用外部服务。
