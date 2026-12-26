# Adaptive OCR Corrector Lite 1.0.0

[English](README.md) · [下载文件](https://github.com/ErrorCodeEverywhere/adaptive-ocr-lite/releases/tag/v1.0.0) · [版本记录](CHANGELOG.md) · [许可条款](LICENSE)

把小字截图放大后交给常用的 OCR，或直接粘贴识别结果，逐项检查错字。第一次打开时，可以用内置示例试试，不需要准备图片或安装 OCR 引擎。

**安装与启动** · [Windows](#windows) · [Linux](#linux) · [macOS](#macos) · [已安装，直接打开](#以后怎么打开)

## 直接使用自动推荐

选择你已经在用的 OCR，把「小字增强」留在 **自动推荐**，然后打开图片。Windows OCR 和 RapidOCR 可直接点 **识别并对照**。PaddleOCR、Tesseract.js 和其他 OCR 只用于选择图片处理方式，请点 **导出 PNG**，再交给原来的工具识别。Lite 不会安装或切换引擎。

- 自动推荐只看目标引擎和图片宽高。Tesseract.js 从 4× 轻锐化开始，其他目标从 3× 标准开始。放大后超出尺寸限制时，本图会临时改用较小倍率，必要时保留原图。PaddleOCR 的自动档还会把增强图长边控制在 4,000 像素内。
- 下拉菜单上方会显示本图实际使用的模式。可随时手选其他模式，或选回自动推荐。桌面版正常退出时分别保存每个目标的偏好。换图后会重新计算，临时降档不会覆盖偏好。更改设置后请再次点 **识别并对照** 才能更新读数。
- 0.3.0 保存的模式只沿用到上次选中的引擎。若希望该引擎也自动选择，请选一次 **自动推荐**。命令行和 Python 库不读取桌面偏好。

> 下方图表记录的是 0.3.0 的单模式对比。每行最高分是事后统计的结果。自动推荐只处理一次增强图，无法保证总是选中最高分。

## 同一个 OCR，用 Lite 前后能多认出多少文字？

**蓝色是原生 OCR 直接识别的结果，绿色是先用 Lite 增强、再交给同一个 OCR 识别的最佳结果。** 例如，截图缩至 75% 时，Windows OCR 的命中率从 18.02% 提高到 68.60%，增加了 50.58 个百分点。

![同一引擎原生识别与 Lite 最佳模式的命中率，每组 172 项。原尺寸下 Windows OCR 从 73.84% 到 86.05%，RapidOCR 从 93.02% 到 95.35%，PaddleOCR 从 95.35% 到 96.51%，Tesseract.js 从 43.60% 到 81.40%。缩至 75% 后依次为 18.02% 到 68.60%、91.86% 到 93.60%、90.12% 到 92.44%、17.44% 到 74.42%。](docs/results/comparison-zh.svg)

我们在 15 张软件截图中预先选定 172 个英文词或短语，按整图识别结果中能完整找到的比例计分。每行用同一个引擎和同一尺寸的输入图。右侧列出这批图上表现最好的模式，并列时全部列出。可以手动指定其中任何一种模式。

<details>
<summary>展开对比原生 OCR 和 Lite 的全部四种增强模式</summary>

**100% 是截图发布时的原尺寸，75% 是把宽和高都缩至原来的 75%**。例如，一张 816 × 484 像素的截图缩小后是 612 × 363 像素。图中的 2×、3× 和 4× 都从该行的输入尺寸开始放大。

![原尺寸和缩至 75% 的截图上，四种 OCR 在未增强、两倍放大、三倍标准、四倍轻锐化和四倍锐化下的整图文字命中率。每格 172 项，绿色标出每行最高值。最后一列显示该行最高命中率比未增强时高多少个百分点。](docs/results/sizes-zh.svg)

</details>

### 小字截图怎么选增强模式？

- **Windows OCR** 可以先试 **3× 放大 · 标准**。截图缩至 75% 时，命中数从 31 项增至 118 项。
- **Tesseract.js** 识别缩小的截图时，可以试 **4× 放大 · 轻锐化**。同一批 75% 尺寸的截图，未增强命中 30 项，三倍标准命中 120 项，四倍轻锐化命中 128 项。
- **RapidOCR 和 PaddleOCR** 可以先读原图。原尺寸下，未增强就分别命中 160 和 164 项。如果截图缩至 75% 后出现漏字，这组测试中 RapidOCR 用 **4× 放大 + 锐化** 命中最多（161 项），PaddleOCR 则用 **2× 放大** 命中最多（159 项）。

Lite 能直接调用 Windows OCR 和已安装的 RapidOCR。使用 PaddleOCR 或 Tesseract.js 时，先在 Lite 中点击 **导出 PNG**，再把图片交给原来的 OCR。图中只比较图像增强，文字纠错可通过[内置示例](#第一次打开后怎么用)单独体验。

<details>
<summary>查看默认 3× 模式找回和丢失的项数，以及各款软件的实测结果</summary>

![同一组 172 项目标，未增强到三倍标准。原尺寸下 Windows OCR 127 到 148、RapidOCR 160 到 164、PaddleOCR 164 到 166、Tesseract.js 75 到 139。缩至 75% 后依次为 31 到 118、158 到 160、155 到 158、30 到 120。](docs/results/readers-zh.svg)

**复制编号前请对照原图。** 在原尺寸截图上，Windows OCR 将 pgAdmin 的 `Username` 读成 `Serna m e`，放大后读对了。但在 Audacity 里，原本读对的 `MIDI Devices` 放大后变成了 `MIDl Devices`，最后一个大写 `I` 变成了小写 `l`。

下表按软件和输入尺寸列出 **未增强 → Lite 三倍标准** 的命中数，越高越好。「目标数」是该行每个引擎测试的英文词或短语总数。点击链接可查看截图来源。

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

- **计分方法。** 沿用 Lite 之前测试中预先选定的 172 项英文文字。每项只要完整出现在对应截图的识别结果里，就记一次命中。文字统一为 Unicode NFC，忽略空白，区分大小写和标点。其他位置的同名文字或跨行拼接也可能命中，因此命中率不能衡量逐字准确率或字段定位是否正确。
- **输入和设置。** 使用 Lanczos 重采样生成缩小图。每个引擎的识别设置保持不变，两种尺寸分别计分。倍率指 Lite 对图片内容的放大倍数。OCR 引擎还可能调整尺寸。例如，PaddleOCR 将一张经 4× 放大后宽 4,328 像素的图片缩到了 4,000 像素以内。
- **识别引擎。** Windows OCR（en-US）、RapidOCR 3.10.1（PP-OCRv6 small）、PaddleOCR 3.8.0（PP-OCRv5 移动版检测模型和英文移动版识别模型）、Tesseract.js 6.0.1（英文，单个文本块，PSM 6）。不同图片、语言和模型的结果可能不同。

</details>

## 安装并打开图形界面

**从 0.3.0 升级**请先关闭 Lite。若上次使用了下方的安装步骤，只需在相应系统的终端重新运行安装包命令，再打开应用。原来的词库会保留。

只看自己电脑对应的部分。首次安装需要联网，不用安装 Git、下载源码或编写程序。下面的命令会在你的个人文件夹里创建独立的 `ocr-lite-env` 文件夹，从 GitHub 下载 1.0.0、校验安装包并安装所需组件。

建议使用仍受维护的 Python 版本。**一次复制一行**，粘贴后按回车，等它执行完再输入下一行。每个命令框右上角都有复制按钮。下载命令即使显示成几行，也要完整复制。使用时先不要关闭终端。如果看到报错，请先看[常见问题](#常见问题)。

### Windows

1. 点击 **开始**，搜索 **PowerShell**，正常打开即可。请确认窗口标题是 PowerShell。无需管理员权限。
2. 输入 `python --version`，按回车。如果显示 Python 3.9 或更高版本，可以继续。若提示找不到命令或跳到下载页，请从 [Python 官网 Windows 下载页](https://www.python.org/downloads/windows/) 安装 Python。如果装的是 Python Install Manager，且还没有 Python，请在新开的 PowerShell 里执行 `py install 3.12`。如果用传统安装程序，请保留 Tcl/Tk 组件，看到 **Add Python to PATH** 请勾选。装好后重新打开 PowerShell，再检查版本。
3. 依次执行下面三行。安装时会一并装好 Windows OCR 接口。

**创建安装目录**

```powershell
python -m venv "$HOME\ocr-lite-env"
```

**安装 Lite**

```powershell
& "$HOME\ocr-lite-env\Scripts\python.exe" -m pip install "adaptive-ocr-lite[desktop,windows] @ https://github.com/ErrorCodeEverywhere/adaptive-ocr-lite/releases/download/v1.0.0/adaptive_ocr_lite-1.0.0-py3-none-any.whl#sha256=2a413ba8638c95d9d7108922d2f6f13bf6575347213085998da4f77ba3ba5a34"
```

**打开图形界面**

```powershell
& "$HOME\ocr-lite-env\Scripts\python.exe" -m adaptive_ocr_lite gui
```

后两行开头的 `&` 也要复制。看到 **Adaptive OCR Corrector Lite** 窗口后，就可以[试用示例](#第一次打开后怎么用)。

### Linux

请在有图形桌面的电脑上打开 **终端**。Ubuntu 一般可以按 **Ctrl+Alt+T** 打开。

1. 先安装 Python、独立环境工具和图形组件。**Ubuntu 或 Debian** 用户依次运行下面两行。如果提示输入密码，输入时屏幕不显示字符是正常的，输完按回车即可。

   ```sh
   sudo apt update
   sudo apt install python3 python3-venv python3-tk
   ```

   **Fedora** 用户改用 `sudo dnf install python3 python3-pip python3-tkinter`。其他发行版请通过系统软件包管理器安装 Python 3、venv、pip 和 Tk。
2. 输入 `python3 --version`，确认是 Python 3.9 或更高版本。接下来用普通用户运行以下三行，不要加 `sudo`。

**创建安装目录**

```sh
python3 -m venv "$HOME/ocr-lite-env"
```

**安装 Lite**

```sh
"$HOME/ocr-lite-env/bin/python" -m pip install "adaptive-ocr-lite[desktop] @ https://github.com/ErrorCodeEverywhere/adaptive-ocr-lite/releases/download/v1.0.0/adaptive_ocr_lite-1.0.0-py3-none-any.whl#sha256=2a413ba8638c95d9d7108922d2f6f13bf6575347213085998da4f77ba3ba5a34"
```

**打开图形界面**

```sh
"$HOME/ocr-lite-env/bin/python" -m adaptive_ocr_lite gui
```

如果界面提示没有 Windows 语言包，仍可[试用示例](#第一次打开后怎么用)、校对文字和导出图片。没有图形桌面的服务器请使用[命令行](#命令行)。

### macOS

1. 如果已有 Python 3.9 或更高版本且包含 Tk，可跳过这一步。否则从 [Python 官网 macOS 下载页](https://www.python.org/downloads/macos/) 下载 **macOS 64-bit universal2 installer**，双击安装包并按提示完成安装。装好后打开 **访达 → 应用程序 → Python 3.x**（文件夹名随版本变化），双击 **Install Certificates.command**。
2. 按 **Command+空格**，搜索 **终端** 并按回车。运行 `python3 --version` 检查版本。如果系统提示安装开发者工具，建议先完成上面的 Python 官网安装步骤，再重新打开终端。
3. 依次执行下面三行，最后一行会打开图形界面。

**创建安装目录**

```sh
python3 -m venv "$HOME/ocr-lite-env"
```

**安装 Lite**

```sh
"$HOME/ocr-lite-env/bin/python" -m pip install "adaptive-ocr-lite[desktop] @ https://github.com/ErrorCodeEverywhere/adaptive-ocr-lite/releases/download/v1.0.0/adaptive_ocr_lite-1.0.0-py3-none-any.whl#sha256=2a413ba8638c95d9d7108922d2f6f13bf6575347213085998da4f77ba3ba5a34"
```

**打开图形界面**

```sh
"$HOME/ocr-lite-env/bin/python" -m adaptive_ocr_lite gui
```

如需检查图形界面，运行 `python3 -m tkinter`。看到测试窗口后关闭它，再启动 Lite。可在 [GitHub Actions](https://github.com/ErrorCodeEverywhere/adaptive-ocr-lite/actions/workflows/verify.yml) 查看 macOS 的自动化测试记录。

## 以后怎么打开

**只需安装一次。** 请保留个人文件夹里的 `ocr-lite-env` 目录，不用每次重新下载，也不需要先切换到某个文件夹。

- 在 **Windows** 上，按 **Win+R** 打开“运行”，粘贴下面整行并按回车。这个启动入口由 Python 安装时生成，无需另找 EXE 下载。

  ```text
  "%USERPROFILE%\ocr-lite-env\Scripts\adaptive-ocr-lite-gui.exe"
  ```

  如果窗口没有出现，打开 PowerShell，重新执行 Windows 安装步骤的最后一行，就能看到报错。
- 在 **Linux 或 macOS** 上，打开终端，只需执行这一行。

  ```sh
  "$HOME/ocr-lite-env/bin/python" -m adaptive_ocr_lite gui
  ```

## 第一次打开后怎么用

1. 点击右侧「文字校对」面板的 **试用示例**。如果显示英文，点右上角 **简体中文**。
2. 勾选 `docurnent → document`，点击 **应用勾选项**，看看第一句有没有变化。再点 **撤销**，就能恢复原文。这一步不需要语言包或识别模型。
3. 要处理自己的文字，点 **粘贴文字** 或 **导入**。要给现有 OCR 准备图片，点 **打开图片**，选择目标 OCR 和 **自动推荐**，再点 **导出 PNG**，把保存的图片交给常用的 OCR。

**直接从图片识别文字需要 OCR 引擎。** 在 Windows 上选择 **Windows OCR** 和图片中文字对应的语言，点击 **识别并对照**，在编辑区上方切换 **原图读数** 和 **增强读数**。两份草稿分别保留，退出前请分别另存。Linux 和 macOS 可以使用[已有的 RapidOCR](#限制与隐私) 直接识别。安装图形界面不会自动安装 RapidOCR 或下载模型。

## 常见问题

| 遇到的情况 | 解决办法 |
|---|---|
| 窗口里显示 `>>>` | 这是 Python 交互窗口。输入 `exit()` 并回车，再打开 PowerShell 或终端。 |
| Windows 找不到 `python` | 试试 `py --version`。如果能显示合适版本，只将安装命令的第一行换成 `py -m venv "$HOME\ocr-lite-env"`。 |
| 提示缺少 `tkinter`、`_tkinter` 或 `ensurepip` | 先按上面对应系统的步骤补装 Python、Tk 或 venv。用 `python -m tkinter`（Windows）或 `python3 -m tkinter`（Linux、macOS）检查，弹出小测试窗口即说明 Tk 可用。关掉小窗口，再执行三行安装命令。 |
| 提示 `No module named adaptive_ocr_lite`、启动路径不存在或缺少依赖 | 重新执行本系统安装步骤，特别是包含方括号的完整下载命令。以后请使用上面写明的完整路径，不用单独激活环境。 |
| 下载失败 | 检查能否打开 [GitHub 发布页](https://github.com/ErrorCodeEverywhere/adaptive-ocr-lite/releases/tag/v1.0.0) 和 [PyPI 依赖源](https://pypi.org/)。Mac 用户请检查证书安装步骤。如果提示哈希不符，请停止安装，核对发布页的校验清单。 |
| **识别并对照** 是灰色的 | 先打开一张图片。Windows OCR 需要系统已安装对应的 OCR 语言包。其他系统可选择 **RapidOCR → 设置** 配置已有环境，也可以使用 **导出 PNG** 和 **粘贴文字**。 |

Windows 直接识别受[微软桌面应用包身份要求](https://learn.microsoft.com/en-us/uwp/api/windows.media.ocr)影响。能打开图形界面不代表每台电脑都支持 Windows OCR。

## 其他操作

- 可拖入图片或粘贴截图。**放大查看** 只改变预览，不改变送给 OCR 的图片。Windows 还可直接复制处理后的图片。放大有时也会让原本正确的字出错，编号、单位、负号和小数点请对照原图。
- 可导入 UTF-8 TXT、PaddleOCR JSON、RapidOCR JSON、Umi-OCR JSON 或 Tesseract 逐词 TSV。结构化导入只提取文字，忽略坐标和置信度。
- 选中错词，点 **记住纠错**，输入正确写法并保存词库。个人词条优先，星号标记个人建议。删除词条需在 **管理词库** 中删除并保存，撤销文字不会删除词条。
- 从旧桌面程序迁移词库时，可手动导入 TSV。个人词库和偏好以明文保存在 Windows 的本地应用数据目录 `AdaptiveOCRLitePy`、macOS 的 `~/Library/Application Support/AdaptiveOCRLite`，或 Linux 的 `XDG_CONFIG_HOME`（默认 `~/.config`）下的 `adaptive-ocr-lite`。请勿存入敏感信息。

## Python 库与命令行

普通桌面用户可以跳过以下部分。开发者可在独立的 Python 环境中，从包含 `pyproject.toml` 的源码目录选择一条命令安装。基础文字校对和导入只需 Python 标准库。

| 用途 | 安装命令 |
|---|---|
| 仅文字校对和导入 | `python -m pip install .` |
| 图像增强 | `python -m pip install ".[image]"` |
| 图形界面 | `python -m pip install ".[desktop]"` |
| 图形界面及 Windows OCR | `python -m pip install ".[desktop,windows]"` |

如果使用本地 wheel，可把点号换成文件路径，例如 `python -m pip install "./adaptive_ocr_lite-1.0.0-py3-none-any.whl[image]"`。

### Python 示例

```python
from adaptive_ocr_lite import Words, apply, enhance, save_png

view = enhance("input.png", mode="auto", engine="tesseract")
save_png(view, "prepared.png")

terms = Words()
terms.add("docurnent", "document")
text = "Review this docurnent."
suggestions = terms.find(text)
for item in suggestions:
    print(item.start, item.source, item.target)
# Apply only after checking the proposed change.
if suggestions and suggestions[0].source == "docurnent":
    print(apply(text, [suggestions[0]]))
```

`Words()` 仅在内存中工作。`Words("my-terms.tsv")` 加载已有词库，找不到文件时从空词库开始。明确调用 `save()` 后才写入。用 `forget(source)` 撤回，用 `import_tsv(path)` 合并。建议位置按 Python 字符索引计算。建议只适用于生成时的同一段文字。

```python
from adaptive_ocr_lite import load_image, enhance, read_images, read_text

image = load_image("input.png")
before, after = read_images([image, enhance(image)], engine="windows", language="en-US")
# For pre-existing exports, no OCR model is required.
text = read_text("existing.json")
```

也可以将 `enhance` 返回的 RGB Pillow 图像直接传给已有 OCR。RapidOCR 可用 `read_images([image], engine="rapidocr", python=interpreter)`，其中 interpreter 为受信任的绝对路径。

### 命令行

命令行的 `--mode` 默认是 `auto`，可用 `--mode standard` 固定三倍放大。`prepare --engine` 只指定目标，可选 `windows`、`rapidocr`、`paddleocr`、`tesseract`、`other`。`read` 仅支持前两者，`--compare` 的 `mode` 显示实际档位。手动指定的倍率超限时，命令行和库会明确报错。

以下示例假定你已在当前 Python 环境安装 Lite。如果使用前面的桌面安装方式，请将每行开头的 `python` 换成 PowerShell 的 `& "$HOME\ocr-lite-env\Scripts\python.exe"` 或终端的 `"$HOME/ocr-lite-env/bin/python"`。

```sh
python -m adaptive_ocr_lite --help
python -m adaptive_ocr_lite prepare input.png output.png --engine tesseract --mode auto
python -m adaptive_ocr_lite languages
python -m adaptive_ocr_lite read input.png --engine windows --language en-US --compare
python -m adaptive_ocr_lite read input.png --engine rapidocr --python /opt/ocr/bin/python --compare
python -m adaptive_ocr_lite review data.json
python -m adaptive_ocr_lite remember docurnent document --dictionary my-terms.tsv
python -m adaptive_ocr_lite review input.txt --dictionary my-terms.tsv
python -m adaptive_ocr_lite forget docurnent --dictionary my-terms.tsv
```

`review` 不传文件时从标准输入读取 UTF-8，支持 `--format txt|json|tsv`。默认输出原文与建议 JSON，显式添加 `--apply` 才接受全部当前建议。输出到新文件可用 `-o`，已有输出文件不会被覆盖。修改已有词条需显式使用 `--replace`。CLI 不读取桌面词库，除非指定路径。

## 限制与隐私

- 倍率 `original` 原图、`large` 两倍、`standard` 三倍、`sharp` 四倍锐化、`light` 四倍轻锐化。增强图带白边。单图最多 1,600 万像素、文件 64 MB。库和 CLI 对超限倍率报错。读入静态图或第一帧。预处理无法恢复所有模糊笔画。
- OCR 输出文件上限 4 MB。个人词库为 UTF-8 TSV，每行「原词 + 一个制表符 + 正确写法」，最多 1,000 条。每词最多 48 个 UTF-16 单元，允许字母、汉字、组合符号和内部空格。英文区分大小写。连续汉字间的空格会被容忍。最多显示 200 条建议。对代码和标识符的保护可能漏检。
- RapidOCR 3.x 需要用户已有的可信 Python 环境。一般只需指定解释器。若安装目录分离，可在设置或 CLI 的 `--module` 指定包内 rapidocr/__init__.py。其 models 目录中名称含 det、cls、rec 的 ONNX 文件应各有一个。每组最多两张图，共用一次进程和模型加载，超时 90 秒。Lite 不自动安装或下载模型。第三方进程会收到图像，不能将其当作网络沙箱。只用可信环境。系统剪贴板可能保留操作记录。

## 维护范围

Lite 1.0 是稳定版。现有功能已冻结，后续维护聚焦于兼容性和严重问题修复。

## 授权范围

Lite 自有代码和文档按 [MIT + NO CLAUDE 1.0](LICENSE) 提供，含主体排除与下游传递条款。第三方依赖与外部模型保留其各自的许可。使用和再分发前请阅读全文。
