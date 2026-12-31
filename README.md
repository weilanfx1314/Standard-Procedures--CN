# Standard Procedures 1.0.9 简体中文汉化工具

为《Standard Procedures》1.0.9 版本提供简体中文界面的汉化补丁安装工具。

## 功能

- **自动识别 Steam 库**：读取 Steam 注册表与各库 `libraryfolders.vdf`，找到游戏后自动填写路径。
- **自定义路径**：找不到或想用别的副本时，点“浏览”手动选择包含 `Standard_Procedures.pck` 的目录。
- **安装汉化**：安装前自动备份原版 `Standard_Procedures.pck` 为 `Standard_Procedures.pck.orig`。
- **还原原版**：一键恢复备份。

## 使用方法

1. 前往 [Releases](../../releases) 下载 `SP汉化工具.exe`。
2. 双击运行。
3. 工具会尝试自动识别 Steam 中的游戏；找不到就点“浏览”选择游戏目录。
4. 点“安装汉化”，完成后启动游戏即可。
5. 需要恢复时点“还原原版”。

## 注意

- 安装前请**完全退出游戏**，否则可能提示“另一程序正在使用此文件”。
- Windows SmartScreen 可能拦截未签名程序，需点击“仍要运行”。
- 本仓库**不包含游戏本体或汉化后的 pck 文件**，汉化资源随发布版 exe 一起提供。

## 从源码构建

```
pip install pyinstaller
pyinstaller --onefile --windowed --name "SP汉化工具" --icon icon/app.ico --add-data "payload/Standard_Procedures.pck;payload" zh_installer.py
```

构建前需把汉化后的 `Standard_Procedures.pck` 放到 `payload/` 目录。

## 文件说明

- `zh_installer.py`：图形界面安装器主程序。
- `steam_detect.py`：Steam 库自动识别（命令行可单独运行诊断）。
- `icon/app.ico`：程序图标。

## 免责声明

本项目与游戏开发商无关，仅供个人学习与本地使用。请遵守游戏的使用条款，并尊重原作者的版权。
