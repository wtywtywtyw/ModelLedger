# ModelLedger

A local-first research model catalog with a Chinese browser UI. Track model revisions, annotate experiments, compare runs, and verify file fingerprints. Python 3.12+ and SQLite, no cloud account or third-party packages required.

## 快速开始

安装 Python 3.12 或更高版本，下载并解压代码。在项目目录运行 `python app.py`，Windows 也可双击 `start.cmd`。程序在本机随机端口启动，自动打开浏览器。关闭浏览器后可用 Ctrl+C 结束服务。

1. 点击「添加模型」，选择本机文件或粘贴绝对路径。支持 JMAG、Simulink、MATLAB、SolidWorks、Origin、Python 及常见 CAD 格式。
2. 用「编辑档案」填写研究目的、标签、参数、日期和结论。用「补录运行」登记已有结果文件和说明。勾选两条运行即可对比。
3. 修改模型前自行备份。相同路径内容改变后再次添加，系统按登记顺序生成新版本。用「关联同版本路径」记录指纹相同的迁移副本。
4. 「校验版本」复查 SHA-256。「定位文件」在文件管理器中选中源文件。公共版不调用仿真软件、不执行模型脚本。JMAG 校验主文件和同名 .jfiles 目录，其他格式只校验主文件。

## 数据与隐私

首次启动为空库。默认数据库为 `~/.modelledger/library.sqlite`，可通过环境变量 `MODELLEDGER_HOME` 指定独立目录。记录含绝对路径、指纹和手动输入的研究信息，请自行保护。软件不上传文件，不保存模型副本，恢复旧版本需要自行保存原件。关闭服务后再备份数据库。

仓库使用文件白名单。请勿强制提交本地数据库、模型或结果。发布前检查 `git ls-files`。测试使用临时目录和合成内容，执行 `python -m unittest -v`。

## License

MIT. See [LICENSE](LICENSE).
