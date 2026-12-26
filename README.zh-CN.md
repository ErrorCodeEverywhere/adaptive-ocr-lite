# Adaptive OCR Corrector Lite 0.3.0

[English](README.md) · [许可条款](LICENSE)

用同一个处理核心准备截图、读取本地 OCR 结果、校对文字。可以单用前处理或后处理。内置规则只提供建议，默认不会改字。请对照原件检查编号、单位、正负号和小数点。

### Windows 桌面（预览）

当前建议从本地 wheel 安装。若另行获得 Windows 便携包，解压时保留同级的 `_internal` 目录，双击 **Adaptive OCR Corrector Lite.exe**。这是 Windows x64 本地测试包，未签名。内含 Python 运行环境，Windows OCR 需要系统已有语言包。机器的 Windows 版本、应用包身份和设备策略会影响可用性。若无 Windows OCR，可继续导入文本或导出增强图。

1. 拖入图片、选择打开图片（Ctrl+O），或粘贴图片。新用户默认三倍。四倍轻锐化与强锐化是手选项，超限时桌面会尝试较低倍率。放大查看只改变预览。
2. 选择本地引擎和语言，点击识别对照（Ctrl+Enter）。增强模式会读两次，切换原图和增强结果时各自保留本次编辑。退出前分别另存（Ctrl+S）。原图模式只读一次。
3. 也能复制增强图片（Windows）或保存 PNG，交给自己的识别器。任意 OCR 返回的文字可直接粘贴。导入或拖入 UTF-8 TXT、PaddleOCR JSON、RapidOCR JSON、Umi-OCR JSON 或 Tesseract 逐词 TSV。结构化导入只提取文字，不保留坐标或置信度。
4. 勾选建议再应用，可以撤销、复制和另存。选中错词后记住纠错，保存词库。以后相同词会提示，无需训练。个人词条优先，星号标记个人建议。删词需在管理词库中删除并保存，撤销文档不会删除个人词条。
5. 原版用户先在旧版导出词库，再在新版导入 TSV。新版不自动读取旧设置或执行旧配置中的 Python。Windows 设置和词库保存在当前用户 LocalAppData 下的 AdaptiveOCRLitePy 目录。macOS 使用 ~/Library/Application Support/AdaptiveOCRLite，Linux 使用 XDG_CONFIG_HOME 或 ~/.config 下的 adaptive-ocr-lite。词库和偏好以明文保存，勿存敏感内容。

### Python 用户

基础库和命令行要求 Python 3.9+。基础文本功能不依赖第三方包，不加载 Tk、图像库或 OCR 引擎。建议在独立虚拟环境中使用仍受维护的 Python 版本。从本地 wheel 所在目录选择一条安装命令。可选依赖如未预装，pip 需要访问软件源或本地依赖目录。

```sh
python -m pip install ./adaptive_ocr_lite-0.3.0-py3-none-any.whl
python -m pip install "./adaptive_ocr_lite-0.3.0-py3-none-any.whl[image]"
python -m pip install "./adaptive_ocr_lite-0.3.0-py3-none-any.whl[desktop,windows]"
```

- 无桌面服务器建议只选基础包或 image。图像功能需要 NumPy 和 Pillow。
- Windows 直接识别使用 windows 组件。其他平台可以用现有的 RapidOCR，或只做前后处理。桌面需要支持 Tk 8.6 的 Python 与图形会话，拖放使用 tkinterdnd2。没有图形环境请用 CLI。
- 在项目源码目录也可用 `python -m pip install ".[image]"`。桌面入口为 `adaptive-ocr-lite-gui` 或 `python -m adaptive_ocr_lite gui`。

### Library

```python
from adaptive_ocr_lite import Words, apply, enhance, save_png

view = enhance("input.png", mode="standard")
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

### CLI

Windows 便携包可将下列 `python -m adaptive_ocr_lite` 换成同目录的 `.\adaptive-ocr-lite.exe`。安装库后也可以直接运行 `adaptive-ocr-lite`。

```sh
python -m adaptive_ocr_lite --help
python -m adaptive_ocr_lite prepare input.png output.png --mode standard
python -m adaptive_ocr_lite languages
python -m adaptive_ocr_lite read input.png --engine windows --language en-US --compare
python -m adaptive_ocr_lite read input.png --engine rapidocr --python /opt/ocr/bin/python --compare
python -m adaptive_ocr_lite review data.json
python -m adaptive_ocr_lite remember docurnent document --dictionary my-terms.tsv
python -m adaptive_ocr_lite review input.txt --dictionary my-terms.tsv
python -m adaptive_ocr_lite forget docurnent --dictionary my-terms.tsv
```

`review` 不传文件时从标准输入读取 UTF-8，支持 `--format txt|json|tsv`。默认输出原文与建议 JSON，显式添加 `--apply` 才接受全部当前建议。输出到新文件可用 `-o`，已有输出文件不会被覆盖。修改已有词条需显式使用 `--replace`。CLI 不读取桌面词库，除非指定路径。

### 限制与隐私

- 倍率 `original` 原图、`large` 两倍、`standard` 三倍、`sharp` 四倍锐化、`light` 四倍轻锐化。增强图带白边。单图最多 1,600 万像素、文件 64 MB。库和 CLI 对超限倍率报错。读入静态图或第一帧。预处理无法恢复所有模糊笔画。
- OCR 输出文件上限 4 MB。个人词库为 UTF-8 TSV，每行「原词 + 一个制表符 + 正确写法」，最多 1,000 条。每词最多 48 个 UTF-16 单元，允许字母、汉字、组合符号和内部空格。英文区分大小写。连续汉字间的空格会被容忍。最多显示 200 条建议。对代码和标识符的保护可能漏检。
- RapidOCR 3.x 需要用户已有的可信 Python 环境。一般只需指定解释器。若安装目录分离，可在设置或 CLI 的 `--module` 指定包内 rapidocr/__init__.py。其 models 目录中名称含 det、cls、rec 的 ONNX 文件应各有一个。每组最多两张图，共用一次进程和模型加载，超时 90 秒。Lite 不自动安装或下载模型。第三方进程会收到图像，不能将其当作网络沙箱。只用可信环境。系统剪贴板可能保留操作记录。


### 授权范围

Lite 自有代码和文档按 [MIT + NO CLAUDE 1.0](LICENSE) 提供，含主体排除与下游传递条款。第三方依赖与外部模型保留其各自的许可。使用和再分发前请阅读全文。
