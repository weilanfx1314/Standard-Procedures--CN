# -*- coding: utf-8 -*-
"""Standard Procedures 1.0.10 简体中文汉化工具（独立版，不改 pck）。

原理：
  1. 把汉化脚本与资源（zh_patch.gd、词典、句式、字体）复制到游戏目录的 zh_patch/ 下，
     以 res:// 方式被 Godot 加载。
  2. 在游戏目录写入 override.cfg，注册 autoload ZhPatch。
  3. 已有 override.cfg 时先备份为 override.cfg.bak，还原时恢复。
不修改 Standard_Procedures.pck，因此不会影响游戏本体与版本切换。

注意：pck 内资源路径必须是 res://zh_patch/...。这里把文件放进 pck 的同一方式不可行，
所以本工具把 zh_patch 目录放在游戏目录内，并通过 override.cfg 指向 res://zh_patch.gd。
"""
import os
import re
import shutil
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext

APPID = 3585490
PCK = "Standard_Procedures.pck"
EXE = "Standard_Procedures.exe"
OVERRIDE = "override.cfg"
BACKUP = "override.cfg.bak"
OVERRIDE_TEXT = '[autoload]\nZhPatch="*res://zh_patch.gd"\n'
FILES = ["zh_patch.gd", "zh_patch/zh_translations.json",
         "zh_patch/zh_patterns.json", "zh_patch/zh_font.otf"]


def resource_dir():
    if getattr(sys, "frozen", False):
        return getattr(sys, "_MEIPASS", os.path.dirname(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


PAYLOAD = os.path.join(resource_dir(), "payload")


# ---------------------------------------------------------------- Steam 自动识别
def steam_root():
    try:
        import winreg
    except ImportError:
        return None
    for hive, sub in ((winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam"),
                      (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Valve\Steam")):
        try:
            with winreg.OpenKey(hive, sub) as k:
                v, _ = winreg.QueryValueEx(k, "SteamPath")
                if v and os.path.isdir(v):
                    return os.path.normpath(v)
        except OSError:
            pass
    return None


def steam_library_dirs(root):
    dirs = []
    main = os.path.join(root, "steamapps")
    if os.path.isdir(main):
        dirs.append(main)
    vdf = os.path.join(main, "libraryfolders.vdf")
    if os.path.isfile(vdf):
        text = open(vdf, encoding="utf-8", errors="replace").read()
        for p in re.findall(r'"path"\s+"([^"]+)"', text):
            sa = os.path.join(p.replace("\\\\", "\\"), "steamapps")
            if os.path.isdir(sa) and sa not in dirs:
                dirs.append(sa)
    return dirs


def find_steam_game():
    root = steam_root()
    if not root:
        return None, "未检测到 Steam"
    for sa in steam_library_dirs(root):
        mf = os.path.join(sa, "appmanifest_%d.acf" % APPID)
        if os.path.isfile(mf):
            text = open(mf, encoding="utf-8", errors="replace").read()
            m = re.search(r'"installdir"\s+"([^"]+)"', text)
            if m:
                game = os.path.join(sa, "common", m.group(1))
                if os.path.isfile(os.path.join(game, PCK)):
                    return game, "Steam 库：%s" % sa
    return None, "Steam 库中未找到该游戏"


# ---------------------------------------------------------------- 安装 / 还原
def is_game_dir(d):
    return os.path.isfile(os.path.join(d, PCK)) and os.path.isfile(os.path.join(d, EXE))


def install(game_dir, log):
    if not is_game_dir(game_dir):
        raise RuntimeError("不是游戏目录（缺少 %s 或 %s）" % (PCK, EXE))
    ov = os.path.join(game_dir, OVERRIDE)
    bak = os.path.join(game_dir, BACKUP)
    if os.path.exists(ov) and not os.path.exists(bak):
        shutil.copy2(ov, bak)
        log("已备份原 override.cfg -> %s" % BACKUP)
    for rel in FILES:
        src = os.path.join(PAYLOAD, rel.replace("/", os.sep))
        dst = os.path.join(game_dir, rel.replace("/", os.sep))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(src, dst)
    with open(ov, "w", encoding="utf-8", newline="\n") as f:
        f.write(OVERRIDE_TEXT)
    log("汉化安装完成：已写入 zh_patch/ 与 override.cfg。启动游戏即可看到中文。")


def restore(game_dir, log):
    ov = os.path.join(game_dir, OVERRIDE)
    bak = os.path.join(game_dir, BACKUP)
    if os.path.exists(bak):
        shutil.copy2(bak, ov)
        os.remove(bak)
        log("已恢复原 override.cfg。")
    elif os.path.exists(ov):
        os.remove(ov)
        log("已移除汉化 override.cfg。")
    zh = os.path.join(game_dir, "zh_patch")
    if os.path.isdir(zh):
        shutil.rmtree(zh)
        log("已删除 zh_patch/ 目录。")
    zgd = os.path.join(game_dir, "zh_patch.gd")
    if os.path.exists(zgd):
        os.remove(zgd)
    log("还原完成。")


# ---------------------------------------------------------------- 界面
class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Standard Procedures 1.0.10 简体中文汉化工具")
        self.geometry("680x460")
        self.resizable(False, False)
        top = tk.Frame(self)
        top.pack(fill="x", padx=12, pady=10)
        tk.Label(top, text="游戏目录：").grid(row=0, column=0, sticky="w")
        self.path_var = tk.StringVar()
        tk.Entry(top, textvariable=self.path_var, width=60).grid(row=0, column=1, padx=4)
        tk.Button(top, text="浏览…", command=self.browse).grid(row=0, column=2)
        btns = tk.Frame(self)
        btns.pack(fill="x", padx=12)
        tk.Button(btns, text="自动识别 Steam 库", width=18, command=self.auto_detect).pack(side="left", padx=4)
        tk.Button(btns, text="安装汉化", width=14, command=self.do_install).pack(side="left", padx=4)
        tk.Button(btns, text="还原", width=14, command=self.do_restore).pack(side="left", padx=4)
        self.log_box = scrolledtext.ScrolledText(self, height=18, font=("Microsoft YaHei UI", 10))
        self.log_box.pack(fill="both", expand=True, padx=12, pady=10)
        self.log("就绪。请先完全退出游戏，再选择游戏目录。")
        self.after(200, self.auto_detect)

    def log(self, msg):
        self.log_box.insert("end", msg + "\n")
        self.log_box.see("end")

    def browse(self):
        d = filedialog.askdirectory(title="选择游戏目录（含 Standard_Procedures.pck）")
        if d:
            self.path_var.set(d)
            self.log("已选择：%s" % d)

    def auto_detect(self):
        game, info = find_steam_game()
        if game:
            self.path_var.set(game)
            self.log("自动识别成功：%s" % info)
        else:
            self.log("自动识别未找到：%s。请点“浏览”选择。" % info)

    def _run(self, fn):
        d = self.path_var.get().strip().strip('"')
        if not d:
            messagebox.showwarning("提示", "请先选择游戏目录。")
            return
        try:
            fn(d, self.log)
            messagebox.showinfo("完成", "操作完成。")
        except Exception as e:
            self.log("失败：%s" % e)
            messagebox.showerror("失败", str(e))

    def do_install(self):
        self._run(install)

    def do_restore(self):
        self._run(restore)


if __name__ == "__main__":
    App().mainloop()
