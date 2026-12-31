# Adaptive OCR Corrector Lite

**放大截图里的小字，看看识别结果有什么变化。** Lite 可以用 Windows OCR 或 RapidOCR 对比增强前后的识别结果，也能导出 PNG 给其他引擎。粘贴已有文字，还可以用个人词库校对。

**1.0.0** · 稳定版 · 功能已冻结 · 桌面版需 Python 3.9+ 和 Tk · [English](README.md)

**安装桌面版**　[Windows](#windows) · [macOS](#macos) · [Linux](#linux) · [Python wheel][wheel] · [源码 tar.gz][source] · [校验值][hashes] · [全部文件][release]

[试用内置示例](#试用内置示例) · [Python 与命令行](#python-库与命令行) · [版本记录](CHANGELOG.md) · [许可](LICENSE)

> 单张截图和短文本用 Lite。批处理、项目词库或自带 Python 的 Windows 安装包，请看 [完整版](https://github.com/ErrorCodeEverywhere/adaptive-ocr-corrector/blob/main/README.zh-CN.md)。 [版本对照](#怎么选版本)

## 实测效果

图表记录的是 **Lite 0.3.0** 的实测结果。[1.0.0](CHANGELOG.md#100) 默认使用自动推荐。测试在 15 张软件截图中预选了 172 个英文词和短语，分别在原尺寸和宽高缩至 75% 时计算命中率（识别出的目标数 ÷ 172）。

![同一引擎原生识别与 Lite 最佳模式的命中率，每组 172 项。原尺寸下 Windows OCR 从 73.84% 到 86.05%，RapidOCR 从 93.02% 到 95.35%，PaddleOCR 从 95.35% 到 96.51%，Tesseract.js 从 43.60% 到 81.40%。缩至 75% 后依次为 18.02% 到 68.60%、91.86% 到 93.60%、90.12% 到 92.44%、17.44% 到 74.42%。](docs/results/comparison-zh.svg)

*说明：* 上图比较的是各引擎原生识别（蓝色）与这批测试中的最佳单模式（绿色）。**自动推荐**会根据目标引擎和图片宽高为每张图选择单一档位（Tesseract.js 默认从 `4× 轻锐化` 起步，其他目标从 `3× 标准` 起步；大图自动降档，PaddleOCR 限制长边不超过 4,000 像素），具体效果仍随截图内容变化。编号、符号、单位与小数点建议对照原图核对。

- **Windows OCR（75% 尺寸）：** `18.02% → 68.60%`（提升 50.58 个百分点，**3× 标准**将命中数从 31 项提高到 118 项）。
- **Tesseract.js（75% 尺寸）：** `17.44% → 74.42%`（提升 56.98 个百分点，**4× 轻锐化**将命中数从 30 项提高到 128 项）。
- **RapidOCR 与 PaddleOCR：** 原尺寸下已分别命中 160 和 164 项；在 75% 缩放图上，**4× 锐化**（RapidOCR，161 项）和 **2× 放大**（PaddleOCR，159 项）可找回部分漏字。

<details>
<summary>展开查看全部四种模式对比与 15 张软件截图明细</summary>

**100%** 为原尺寸截图；**75%** 为经 Lanczos 重采样缩小至原宽高 75% 的副本。

![原尺寸和缩至 75% 的截图上，四种 OCR 在未增强、两倍放大、三倍标准、四倍轻锐化和四倍锐化下的整图文字命中率。每格 172 项，绿色标出每行最高值。最后一列显示该行最高命中率比未增强时高多少个百分点。](docs/results/sizes-zh.svg)

![同一组 172 项目标，未增强到三倍标准。原尺寸下 Windows OCR 127 到 148、RapidOCR 160 到 164、PaddleOCR 164 到 166、Tesseract.js 75 到 139。缩至 75% 后依次为 31 到 118、158 到 160、155 到 158、30 到 120。](docs/results/readers-zh.svg)

下表为 **未增强 → Lite 3× 标准** 的命中数。放大偶尔也可能引入个别误读（例如 pgAdmin 中 `Username` 从 `Serna m e` 被修正，但 Audacity 中原本正确的 `MIDI Devices` 放大后变为 `MIDl Devices`）。

| 软件与截图来源 | 输入尺寸 | 目标数 | Windows OCR | RapidOCR | PaddleOCR | Tesseract.js |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Audacity · [质量](https://manual.audacityteam.org/man/quality_preferences.html)、[界面](https://manual.audacityteam.org/man/interface_preferences.html)、[导入与导出](https://manual.audacityteam.org/man/import_export_preferences.html) | 100% | 35 | 31 → 32 | 33 → 33 | 35 → 35 | 11 → 27 |
| Audacity | 75% | 35 | 1 → 28 | 32 → 33 | 30 → 32 | 3 → 30 |
| pgAdmin · [用户](https://www.pgadmin.org/docs/pgadmin4/9.19/user_management.html)、[首选项](https://www.pgadmin.org/docs/pgadmin4/9.19/preferences.html)、[备份](https://www.pgadmin.org/docs/pgadmin4/9.19/backup_dialog.html) | 100% | 46 | 39 → 44 | 41 → 41 | 41 → 41 | 25 → 40 |
| pgAdmin | 75% | 46 | 25 → 43 | 41 → 41 | 41 → 41 | 18 → 38 |
| [Git 图形界面](https://git-scm.com/book/en/v2/Appendix-A:-Git-in-Other-Environments-Graphical-Interfaces) | 100% | 40 | 14 → 24 | 38 → 39 | 38 → 39 | 11 → 28 |
| Git | 75% | 40 | 0 → 7 | 35 → 35 | 36 → 35 | 3 → 17 |
| [Wireshark 主窗口](https://www.wireshark.org/docs/wsug_html_chunked/ChUseMainWindowSection.html) | 100% | 12 | 9 → 10 | 12 → 12 | 12 → 12 | 3 → 9 |
| Wireshark | 75% | 12 | 0 → 7 | 12 → 12 | 12 → 12 | 0 → 8 |
| WinSCP · [首选项](https://winscp.net/eng/docs/ui_preferences)、[面板](https://winscp.net/eng/docs/ui_pref_panels)、[编辑器](https://winscp.net/eng/docs/ui_pref_editor) | 100% | 39 | 34 → 38 | 36 → 39 | 38 → 39 | 25 → 35 |
| WinSCP | 75% | 39 | 5 → 33 | 38 → 39 | 36 → 38 | 6 → 27 |

- **计分与引擎口径：** 统一 Unicode NFC、忽略空白、区分大小写和标点，衡量整图短语召回而非逐字坐标。测试环境：Windows OCR（`en-US`）、RapidOCR 3.10.1（`PP-OCRv6 small`）、PaddleOCR 3.8.0（`PP-OCRv5` 移动版检测 + 英文移动版识别）、Tesseract.js 6.0.1（英文，PSM 6）。

</details>

## 怎么选版本

| 你想做什么 | 建议版本 | 怎么开始 |
|---|---|---|
| Windows 上不想另装 Python | [完整版 1.1.0](https://github.com/ErrorCodeEverywhere/adaptive-ocr-corrector/blob/main/README.zh-CN.md) | 下载 x64 便携安装包，自带 Python。 |
| 处理多栏文档或批量核对编号 | [完整版 1.1.0](https://github.com/ErrorCodeEverywhere/adaptive-ocr-corrector/blob/main/README.zh-CN.md) | 按区域重读，分项目维护词库，保存批次进度。 |
| 比较截图读数或校对短文本 | [Lite 1.0.0](#安装图形界面) | 对照增强前后的读数，或用个人词库改错。 |
| 在 Mac 或 Linux 上用图形界面 | [Lite 1.0.0](#安装图形界面) | 按系统运行安装命令，需 Python 3.9+ 和 Tk。 |

**两版都能**导出增强图片、校对已有文字，也都提供 Python 接口。要从图片中读出文字，还需配合兼容的 OCR 引擎。

**如何看图表**　Lite 统计截图中命中的词和短语，完整版统计整页字符得分。样本和指标不同，不能直接比较两版的百分比。

## 工作方式

1. **选择目标 OCR**，默认保持 **自动推荐**。
2. **直接对照（Windows OCR / RapidOCR）：** 打开截图点击 **识别并对照**，在编辑区切换对比原图与增强后的读数。
3. **导出协作（PaddleOCR / Tesseract.js / 其他 OCR）：** 点击 **导出 PNG**，再交给常用 OCR 工具识别。
4. **校对与个人词库：** 粘贴或导入识别结果，勾选应用建议前不改原文，并可将高频误识保存到本地词库。

## 安装图形界面

Lite 1.0.0 通过 Python 安装，不提供独立 EXE。先安装 Python 3.9+ 和 Tk，再选择 [Windows](#windows)、[macOS](#macos) 或 [Linux](#linux)。下方命令会在个人目录创建独立的 `ocr-lite-env` 环境，下载并校验 wheel，安装所需组件并启动图形界面。

手动下载可选 [wheel][wheel] 或[源码压缩包][source]。请对照 [SHA-256 清单][hashes] 核验。仅安装 wheel 时，桌面功能还需要额外依赖。

*（从 `0.3.0` 升级：先关闭 Lite，重新执行对应平台的安装命令即可，个人词库会自动保留；如需为此前保存的引擎启用自动推荐，手动选一次 **自动推荐** 即可。）*

### Windows

打开普通 **PowerShell** 窗口（确认 `python --version` 为 3.9+；若未安装，请到 [Python 官网](https://www.python.org/downloads/windows/) 安装并保留 Tcl/Tk 与 **Add Python to PATH**），依次执行：

```powershell
python -m venv "$HOME\ocr-lite-env"
& "$HOME\ocr-lite-env\Scripts\python.exe" -m pip install "adaptive-ocr-lite[desktop,windows] @ https://github.com/ErrorCodeEverywhere/adaptive-ocr-lite/releases/download/v1.0.0/adaptive_ocr_lite-1.0.0-py3-none-any.whl#sha256=2a413ba8638c95d9d7108922d2f6f13bf6575347213085998da4f77ba3ba5a34"
& "$HOME\ocr-lite-env\Scripts\python.exe" -m adaptive_ocr_lite gui
```

### Linux

先安装 Python 3.9+、venv 和 Tk（Ubuntu/Debian：`sudo apt update && sudo apt install python3 python3-venv python3-tk`；Fedora：`sudo dnf install python3 python3-pip python3-tkinter`），然后用普通用户运行：

```sh
python3 -m venv "$HOME/ocr-lite-env"
"$HOME/ocr-lite-env/bin/python" -m pip install "adaptive-ocr-lite[desktop] @ https://github.com/ErrorCodeEverywhere/adaptive-ocr-lite/releases/download/v1.0.0/adaptive_ocr_lite-1.0.0-py3-none-any.whl#sha256=2a413ba8638c95d9d7108922d2f6f13bf6575347213085998da4f77ba3ba5a34"
"$HOME/ocr-lite-env/bin/python" -m adaptive_ocr_lite gui
```

### macOS

从 [Python 官网](https://www.python.org/downloads/macos/) 安装含 Tk 的 Python 3.9+（全新安装后在 `应用程序/Python 3.x` 中双击 **Install Certificates.command**），然后在 **终端** 中执行：

```sh
python3 -m venv "$HOME/ocr-lite-env"
"$HOME/ocr-lite-env/bin/python" -m pip install "adaptive-ocr-lite[desktop] @ https://github.com/ErrorCodeEverywhere/adaptive-ocr-lite/releases/download/v1.0.0/adaptive_ocr_lite-1.0.0-py3-none-any.whl#sha256=2a413ba8638c95d9d7108922d2f6f13bf6575347213085998da4f77ba3ba5a34"
"$HOME/ocr-lite-env/bin/python" -m adaptive_ocr_lite gui
```

### 以后再次打开

只需安装一次，保留 `ocr-lite-env` 目录即可随时启动：

- **Windows（按 `Win+R`）：** `"%USERPROFILE%\ocr-lite-env\Scripts\adaptive-ocr-lite-gui.exe"`
- **Linux / macOS（终端）：** `"$HOME/ocr-lite-env/bin/python" -m adaptive_ocr_lite gui`

### 试用内置示例

1. 打开窗口后点击右侧「文字校对」面板的 **试用示例**（若为英文界面，可点右上角切换 **简体中文**）。
2. 勾选 `docurnent → document`，点击 **应用勾选项**，再点 **撤销** 体验无损编辑——这一步不需要任何 OCR 引擎或语言包。
3. 处理自己的内容时，可使用 **粘贴文字 / 导入**，或点 **打开图片** → **识别并对照**（Windows OCR / RapidOCR）或 **导出 PNG**（其他 OCR）。

<details>
<summary>常见问题排查</summary>

| 遇到的情况 | 解决办法 |
|---|---|
| 提示符显示 `>>>` | 当前在 Python 交互环境，输入 `exit()` 回车后改用 PowerShell 或终端。 |
| Windows 找不到 `python` | 试试 `py --version`，可用则把安装第一行替换为 `py -m venv "$HOME\ocr-lite-env"`。 |
| 缺少 `tkinter` 或 `ensurepip` | 按上方对应系统补装 Python/Tk，运行 `python -m tkinter`（或 `python3 -m tkinter`）确认能弹出测试窗口后重新安装。 |
| 缺少模块或启动入口 | 重新运行对应系统的完整 `pip install` 命令（包含 `[desktop]` 或 `[desktop,windows]`）。 |
| 下载或哈希校验失败 | 检查 [GitHub 发布页](https://github.com/ErrorCodeEverywhere/adaptive-ocr-lite/releases/tag/v1.0.0) 与 [PyPI](https://pypi.org/) 连接（macOS 检查证书）；若哈希不符请停止安装并核对校验清单。 |
| **识别并对照** 为灰色 | 请先打开图片。直接识别依赖已安装的 Windows OCR 语言包（受[微软桌面包身份要求](https://learn.microsoft.com/en-us/uwp/api/windows.media.ocr)约束）或已配置的本地 RapidOCR 环境。 |

</details>

## Python 库与命令行

从源码目录（含 `pyproject.toml`）可按需安装组件，其中纯文字校对与导入仅依赖 Python 标准库：

| 用途 | 安装命令 |
|---|---|
| 仅文字校对与导入 | `python -m pip install .` |
| 图像增强 | `python -m pip install ".[image]"` |
| 图形界面 | `python -m pip install ".[desktop]"` |
| 图形界面及 Windows OCR | `python -m pip install ".[desktop,windows]"` |

### Python 示例

```python
from adaptive_ocr_lite import Words, apply, enhance, save_png

# 1. 为现有 OCR 准备增强图
prepared = enhance("input.png", mode="auto", engine="tesseract")
save_png(prepared, "prepared.png")

# 2. 非破坏性文字校对
text = "Review this docurnent."
terms = Words()  # 也可传入 Words("my-terms.tsv") 加载个人词库
terms.add("docurnent", "document")
suggestions = terms.find(text)
if suggestions and suggestions[0].source == "docurnent":
    print(apply(text, [suggestions[0]]))
```

### 命令行速查

```sh
python -m adaptive_ocr_lite prepare input.png output.png --engine tesseract --mode auto
python -m adaptive_ocr_lite read input.png --engine windows --language en-US --compare
python -m adaptive_ocr_lite review data.json                 # 支持 TXT、PaddleOCR/RapidOCR/Umi-OCR JSON、Tesseract TSV 及标准输入
python -m adaptive_ocr_lite remember docurnent document --dictionary my-terms.tsv
python -m adaptive_ocr_lite review input.txt --dictionary my-terms.tsv
python -m adaptive_ocr_lite forget docurnent --dictionary my-terms.tsv
python -m adaptive_ocr_lite languages
python -m adaptive_ocr_lite gui
```

<details>
<summary>增强模式、RapidOCR 接入、个人词库格式与输入限制</summary>

- **模式与目标：** 支持 `auto`（默认）、`original`、`large`（2×）、`standard`（3×）、`light`（4× 轻锐化）、`sharp`（4× 锐化）。`prepare --engine` 可选 `windows`、`rapidocr`、`paddleocr`、`tesseract`、`other`；`read` 仅支持前两者。
- **RapidOCR 3.x 接入：** 在界面 **设置** 或 CLI 使用 `--engine rapidocr --python <绝对路径>`（目录分离时加 `--module <rapidocr/__init__.py>`）。其 `models` 目录中 `det`、`cls`、`rec` 的 ONNX 模型需各有一个。第三方进程无沙箱，仅选择受信任的环境。
- **个人词库与隐私：** 双列 UTF-8 TSV（`原词<Tab>正确写法`），英文区分大小写，桌面端偏好与词库以明文保存在本地配置目录（Windows `AdaptiveOCRLitePy`、macOS `~/Library/Application Support/AdaptiveOCRLite`、Linux `$XDG_CONFIG_HOME/adaptive-ocr-lite`），请勿存入敏感信息。
- **输入上限：** 单图 1,600 万像素 / 64 MB，文本导入 4 MB，个人词库 1,000 条（每词 ≤ 48 UTF-16 单元），单次最多 200 条建议。结构化导入只提取文字，忽略坐标与置信度；CLI `review --apply` 会接受全部建议，`-o` 输出到新文件。

</details>

## 测试、维护与许可

- **测试验证：** 本地运行 `python -m unittest discover -s tests -v`，跨平台运行记录见 [GitHub Actions](https://github.com/ErrorCodeEverywhere/adaptive-ocr-lite/actions/workflows/verify.yml)。
- **维护状态：** `1.0` 为稳定版本，功能集已冻结，后续仅聚焦兼容性与严重缺陷修复。
- **许可条款：** 本项目自有代码与文档按 [MIT + NO CLAUDE 1.0](LICENSE)（`LicenseRef-MITNC-1.0`）源码可用许可提供，包含主体排除与下游传递条款；第三方依赖和外部 OCR 模型保留各自许可。实现、测试与文档编写均使用了 AI 工具辅助。

[release]: https://github.com/ErrorCodeEverywhere/adaptive-ocr-lite/releases/tag/v1.0.0
[wheel]: https://github.com/ErrorCodeEverywhere/adaptive-ocr-lite/releases/download/v1.0.0/adaptive_ocr_lite-1.0.0-py3-none-any.whl
[source]: https://github.com/ErrorCodeEverywhere/adaptive-ocr-lite/releases/download/v1.0.0/adaptive_ocr_lite-1.0.0.tar.gz
[hashes]: https://github.com/ErrorCodeEverywhere/adaptive-ocr-lite/releases/download/v1.0.0/SHA256SUMS.txt
