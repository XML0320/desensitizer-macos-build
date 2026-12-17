# 文档脱敏工具（Desensitizer）

本地运行的办公文档脱敏与还原工具，采用可逆假名化：同一原词始终映射为固定代号（如 `公司A → gs0001`），映射关系加密保存，可一键还原。全部处理在本机完成，不联网、不上传。

- 支持格式：Word(`.docx`)、Excel(`.xlsx/.xlsm`)、PowerPoint(`.pptx`)、文本型 PDF
- 覆盖正文、表格（含首行）、页眉页脚、备注、图表标题等文本
- 多规则表管理、自定义命名后缀、日志与映射表目录可配置
- 产物按批次归档：每次处理/打包自动建 `版本号_年月日时分秒` 子文件夹
- 视觉风格：macOS 风格（全平台统一），盾牌锁形图标
- 跨平台：Windows 生成 `.exe`，macOS 生成 `.app`

## 目录结构

```
Desensitizer/
├── main.py                 程序入口
├── build.py                跨平台版本化打包（自动递增版本号，保留历史版本）
├── build.bat               Windows 一键打包
├── build_mac.sh            macOS 一键打包
├── requirements.txt        依赖清单
├── 使用说明.txt            面向最终用户的操作说明
├── 脱敏规则表模板.xlsx      规则表模板
├── core/                   核心逻辑
│   ├── rules.py            规则表读取与模板生成
│   ├── vault.py            PBKDF2 + Fernet 加密映射表
│   ├── backup.py           PDF 原件加密备份（.map.bak），保障无损还原
│   ├── processors.py       四类文档处理器
│   ├── engine.py           脱敏/还原调度、多表合并、命名规则、产物归档
│   ├── store.py            本地配置与任务历史（JSON）
│   └── paths.py            程序目录、资源定位（跨平台）
├── ui/                     图形界面（PySide6）
│   ├── app.py              四页导航主界面
│   ├── style.py            macOS 风格 QSS（按平台选字体栈）
│   └── widgets.py          拖拽区、顶部横幅等自定义控件
├── resources/icons/        盾牌锁形图标（PNG / ICO / ICNS）
└── tools/make_icon.py       图标生成脚本（Pillow，跨平台）
```

## 源码运行

需要 Python 3.10+（推荐 3.11/3.12）。

```bash
# 1. 创建虚拟环境
python -m venv .venv

# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

# 2. 安装依赖
pip install -r requirements.txt

# 3. 运行
python main.py
```

## 打包

### Windows（生成 .exe）

双击 `build.bat`，或在命令行执行：

```bash
python build.py
```

产物归档在 `产物/vX.Y_YYYYMMDD_HHMMSS/` 文件夹，内含：
- `文档脱敏工具_vX.Y.exe`（Windows）/ `文档脱敏工具_vX.Y.app`（macOS）
- `源码_文档脱敏工具_vX.Y.zip`（随版本打包的完整源码）

每次打包版本号自动递增，独立文件夹存放，旧版本全部保留不覆盖。

### macOS（生成 .app）

在终端执行：

```bash
bash build_mac.sh
```

该脚本会创建虚拟环境、安装依赖、生成图标并调用 `build.py`。产物归档在 `产物/vX.Y_YYYYMMDD_HHMMSS/` 文件夹，含 `.app` 与源码包。

> 说明：PyInstaller 不支持跨平台编译，`.exe` 须在 Windows 上生成，`.app` 须在 macOS 上生成。源码本身跨平台，可在两个系统直接运行。

## 产物归档

两类产物均按「版本号_年月日时分秒」自动建独立文件夹：

1. **运行输出**：每次脱敏/还原任务，在用户指定的输出目录下生成
   `vX.Y_YYYYMMDD_HHMMSS/`，本次输出文档集中存放；脱敏与还原各建新目录，互不覆盖。
   映射表（`.map`）与日志仍按系统设置中的固定目录存放，不随输出文档归档。
   任务列表的「输出目录」列与完成弹窗均显示本次实际归档路径。
2. **打包产物**：`产物/vX.Y_YYYYMMDD_HHMMSS/` 内存放该版本的程序（exe/app）与源码包。

`build.py` 递归扫描根目录及归档目录探测历史版本，归档后版本号仍能正确递增。

## 图标

`resources/icons/` 下为实心盾牌+锁形图标：

- `icon.png` / `icon_16~1024.png`：窗口图标、预览
- `icon.ico`：Windows 可执行图标
- `icon.icns`：macOS 应用图标

如需修改图标样式，编辑 `tools/make_icon.py` 后执行 `python tools/make_icon.py` 重新生成。

## 安全说明

- 密码丢失将无法还原；请将密码与 `.map`、`.map.bak` 分开、异地保管。
- `.map` 与 `.map.bak` 含敏感信息（已加密），严禁外发。
- PDF 采用遮盖重绘删除原文，无损还原依赖 `.map.bak` 原件备份，不可删除。
- 扫描版（图片型）PDF 不支持，需先 OCR 转为文本型。

## 技术栈

Python / PySide6 / python-docx / openpyxl / python-pptx / PyMuPDF / cryptography / Pillow / PyInstaller。
映射表与备份采用 PBKDF2-HMAC-SHA256（20 万次迭代）派生密钥 + Fernet 对称加密；密钥仅由用户密码生成，不落盘、不联网。
