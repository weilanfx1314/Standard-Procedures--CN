# Standard Procedures 简体中文汉化工具

支持 1.0.9 与 1.0.10 的简体中文汉化工具。

## 使用方法

1. 完全退出游戏。
2. 双击 `SP汉化工具v1.0.10.exe`（见 Releases）。
3. 点“自动识别 Steam 库”；找不到就点“浏览”选择游戏目录（含 `Standard_Procedures.exe`）。
4. 点“安装汉化”。
5. 需要恢复时点“还原”。

## 工作方式

- 不修改 `Standard_Procedures.pck`，只在游戏目录写入 `override.cfg` 与 `zh_patch/`。
- 原有的 `override.cfg` 会备份为 `override.cfg.bak`，还原时恢复。

## 已知问题

- 部分 1.0.10 游戏目录在安装后启动可能报 `Error decompressing GDScript tokenizer buffer`，
  出现时请点“还原”并使用原版启动，或反馈给作者。
- 本仓库不包含游戏本体文件。

## 文件说明

- `zh110_installer.py`：安装器源码。
- `steam_detect.py`：Steam 库自动识别（1.0.9 版本用）。
- `icon/app.ico`：程序图标。
