# 权利与发布范围

MIT 许可适用于贡献者拥有权利的补丁实现、安装器、构建与测试工具。FLAC3D 和 Itasca 的名称在此用于标示适配对象。本项目是独立的社区项目。

| 项目 | 本包的处理 | 核查依据 |
| --- | --- | --- |
| FLAC3D 7.0 | 用户自行安装和取得相应许可。两个 ZIP 均排除宿主 EXE、DLL、帮助文件、厂商示例、授权文件和模型数据。 | [Itasca 7.0 软件许可](https://docs.itascacg.com/flac3d700/common/docproject/source/manual/program_guide/setup/license.html) |
| 英文界面文字与中文译文 | TS/QM 和审核表以宿主原文识别控件；其中含完整提示语及少量 HTML。MIT 声明只覆盖贡献者有权许可的部分。发布审查尚未取得针对这套词库公开分发的权利确认。 | 同上，尤其是知识产权归属与软件复制、修改、转让条款 |
| Qt 5、PySide2、Shiboken、Qt 自带译库 | 从用户已有的宿主运行时加载。自有 zh_CN.qm 来自项目 TS；发布包排除 qt_zh_CN.qm 和 Qt/PySide 二进制。若后续捆绑这些组件，需要逐组件核对许可、版权通知、源码及重新链接等适用要求。 | 本机 PySide2 5.11.0 元数据标为 LGPL；[该版本发布者元数据](https://pypi.org/project/PySide2/5.11.0/) · [Qt 开源许可义务](https://www.qt.io/licensing/open-source-lgpl-obligations) |
| CPython、NumPy、.NET Framework | 测试和运行使用环境提供的组件。发布包仅含项目的三件托管可执行文件，无解释器、数值库或 .NET 运行时。 | CPython 随附 LICENSE、Windows .NET Framework 安装 |
| Roslyn、Qt lrelease | 开发期使用。Roslyn 固定为 4.8.0 并核对下载摘要。发布包不含编译器、NuGet 包或 Qt 工具。 | [微软编译器包](https://www.nuget.org/packages/Microsoft.Net.Compilers.Toolset/4.8.0) |

**公开发布前的待办**：由维护者记录英文界面原文及其译文可以公开分发的依据，尤其是较长提示语。现有 EULA 没有给出本项目词库的明确授权；本次核查也没有认定分发必然被禁止。仅免费提供、采用 MIT 或排除厂商二进制，并不能独立解决这项问题。
