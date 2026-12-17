# ModelLedger

A local-first research model catalog with a Chinese browser UI. Track model revisions, annotate experiments, compare runs, and verify file fingerprints. Python 3.12+ and SQLite, no cloud account or third-party packages required.

**中文** · [English](#english)

ModelLedger 是一款面向科研人员的本地模型与实验记录工具。回看一张结果表时，可以沿着附件找到对应的运行、输入参数和模型版本。适用于跨软件仿真、实验复盘和论文修订。界面为中文。

## v0.2.0 功能导览

| 研究任务 | 操作方式 |
| --- | --- |
| 扩展软件分类 | 在侧栏添加软件名和扩展名，再登记工程入口。自定义类型支持定位和指纹核验。 |
| 追溯模型 | 同一路径的内容变化会生成新版本。切换历史记录可核对父版本、路径及文件指纹。 |
| 对比工况 | 补录仿真、实验或分析记录，填写目的、参数和结论，勾选两条运行逐项对比。 |
| 整理结果 | 在模型页导入 Excel、CSV、截图等，粘贴本机绝对路径。按住 Ctrl 选择同一版本的多条运行。 |
| 管理论文与专利 | 导入 DOC、DOCX、WPS、PDF 或 TeX，填写系列和版次。用「添加新版」保留旧副本，搜索系列名查看各版。 |
| 核对来源 | 证据不足时勾选「待核对」。确认后编辑关联并取消标记。用「定位副本」在本机软件查看附件。 |

## 快速开始

安装 Python 3.12 或更高版本，下载并解压代码。在项目目录运行 `python app.py`，Windows 也可双击 `start.cmd`。程序在本机随机端口启动，自动打开浏览器。关闭浏览器后可用 Ctrl+C 结束服务。

1. 点击「添加模型」，选择本机文件或粘贴绝对路径。支持 JMAG、Simulink、MATLAB、SolidWorks、Origin、Python 及常见 CAD 格式。
2. 用「编辑档案」填写研究目的、标签、参数、日期和结论。用「补录运行」登记已有结果文件和说明。勾选两条运行即可对比。
3. 修改模型前自行备份。相同路径内容改变后再次添加，系统按登记顺序生成新版本。用「关联同版本路径」记录指纹相同的迁移副本。
4. 「校验版本」复查 SHA-256。「定位文件」在文件管理器中选中源文件。公共版不调用仿真软件、不执行模型脚本。JMAG 校验主文件和同名 .jfiles 目录，其他格式只校验主文件。

## 数据与隐私

首次启动为空库。默认数据库为 `~/.modelledger/library.sqlite`，可通过环境变量 `MODELLEDGER_HOME` 指定独立目录。记录含绝对路径、指纹和手动输入的研究信息，请自行保护。软件不上传文件，不保存模型副本，恢复旧版本需要自行保存原件。关闭服务后再备份数据库。

仓库使用文件白名单。请勿强制提交本地数据库、模型或结果。发布前检查 `git ls-files`。测试使用临时目录和合成内容，执行 `python -m unittest -v`。

附件保存在数据库旁的 `attachments/` 目录。升级前请停止程序并备份整个数据目录。历史模型只登记指纹，不存储模型内容。文稿、表格和截图以独立副本保存，请用本机应用查看。

## English

**ModelLedger v0.2.0** links a research result to its model revision, operating conditions and notes. It runs on your computer with a Chinese-language browser interface. No cloud account or external Python dependencies are required.

### Start a local library

Install Python 3.12 or newer, extract the source and run `python app.py` or double-click `start.cmd` on Windows. A fresh installation opens an empty library on a random loopback port. Stop the server with Ctrl+C.

### From model to manuscript

1. **Register a model.** Select a local file or add a custom software name and extensions. Registering changed content at the same path creates a revision. SHA-256 verification includes the companion directory for JMAG and the entry file alone for other formats.
2. **Compare runs.** Record simulations, experiments or analyses with a purpose, inputs and findings. Select two runs to compare their fields side by side.
3. **Keep evidence together.** Paste the absolute path to a spreadsheet, screenshot or document. Link one copy to multiple runs of the same revision. Flag uncertain links for review and correct them later.
4. **Track drafts.** Give papers and patents a series name and edition. Add each revision as a separate copy and search by series to retrieve earlier drafts. Open copies in local desktop applications.

### Storage and upgrades

Back up the complete `~/.modelledger` directory, including `library.sqlite` and `attachments/`, with the server stopped. Set `MODELLEDGER_HOME` to use a separate library. Keep independent backups of models and their dependencies. Model fingerprints cannot reconstruct files. Never commit your library or research files. Run `python -m unittest -v` to test with synthetic fixtures.

## License

MIT. See [LICENSE](LICENSE).
