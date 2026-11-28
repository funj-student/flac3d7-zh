# FLAC3D 7.0 简体中文语言补丁

面向采矿、岩土和土木工程学习者的独立社区语言包。**v0.1.0-alpha** 在 Windows x64、FLAC3D 7.00.126 上验证。它复用软件自带的 Qt 5.14.2、PySide2 5.11.0 和 Python 3.6.1。

Chinese Localization Patch for FLAC3D 7.0

在原生菜单切换简体中文与 English，保留快捷键并记住语言选择。**已实测的适用版本为 Windows x64 上的 FLAC3D 7.00.126。**

**[软件下载与版本记录](https://github.com/funj-student/flac3d7-zh/releases)** · [已知问题](KNOWN_ISSUES.md) · [配套中文文档项目](https://github.com/funj-student/itasca-docs-cn)

当前为私有预发布草稿，有草稿访问权限的协作者可下载 Windows x64 ZIP。频繁开关“选项”可能使界面刷新变慢；大比例缩放下，对话框边缘可能超出工作区。

![FLAC3D 7.00.126 实测，中文主菜单和 Project 窗格](docs/images/menu.png)

## 安装和切换

1. 保存工作并退出目标 FLAC3D。解压 Windows 发布包，双击 `dist/Install.exe`。安装程序通过开始菜单查找软件，也允许选择图形程序。需对目标内置 Python 目录有写权限。
2. 用原快捷方式启动 FLAC3D。与参考布局一致，顶部依次为文件、编辑、工具、布局、文档、窗格、Python、帮助，下方保留 Project。
3. 打开 **» → Language / 语言**，选 **English** 或 **简体中文**。若菜单栏空间充足，可直接打开 Language / 语言。切换立即生效，选择保存在当前 Windows 用户的 `%LOCALAPPDATA%\FLAC3D7-Language\language.ini`。新增控件在下一轮界面刷新时处理。

| 工具 | 用途 |
| --- | --- |
| Install.exe | 安装或更新；先验证新版本目录，再切换启动文件 |
| Restore-English.exe | 为下次启动设置英文，保留语言菜单 |
| Uninstall.exe | 移除补丁启动入口及可识别的原样载荷；保留语言偏好，提示人工检查改动过的文件 |

无人值守时使用 `--quiet --host` 并传入目标 EXE 或安装目录。PowerShell 下用 `Start-Process -Wait -PassThru` 检查 ExitCode，0 表示成功。诊断时可用 `--inspect --quiet` 获取安装检查结果。

## 覆盖与质量

609 条上下文译项包括 87 条菜单、507 条控件文字与提示，以及 15 条选项页名称。求解命令、FISH、Python API、工程项和用户输入沿用英文原文。审核表可离线筛选、搜索和打印。[中英文对照表](review/translations.html) · [测试与性能](TESTING.md) · [已知问题](KNOWN_ISSUES.md)

## 从源码构建

Windows x64、开发用 Python 3.9+、PowerShell 7 和 .NET Framework 4.7.2+。在源码根目录执行以下命令。构建首次运行会下载并校验指定版本的 Roslyn，离线时可传入 `-Compiler` 指向已验证的 4.8.0 csc.exe。

```powershell
python tools/review_table.py
./tools/build.ps1
python tests/installer.py --fixture --output "$env:TEMP/flac7-installer-result.json"
python tools/release.py
```

常规构建使用仓库中的 QM。更新 TS 后，从本机 FLAC3D 随附 PySide2 目录选择 `lrelease.exe`，运行 `./tools/build.ps1 -LRelease $LRelease`。编译后使用相同工具链和输入可比较输出 SHA-256。公开 CI 可以验证构建、对照表和安装器事务；真实宿主试验另见测试说明。

## 许可

贡献者开发的代码采用 MIT。第三方权利和公开分发待办见 [第三方清单](THIRD-PARTY.md)。[MIT 许可证](LICENSE) · [贡献指南](CONTRIBUTING.md) · [变更记录](CHANGELOG.md) · [安全报告](SECURITY.md)
