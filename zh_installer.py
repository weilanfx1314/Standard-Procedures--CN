# -*- coding: utf-8 -*-
"""Standard Procedures 1.0.9 简体中文汉化工具（图形界面，双击即用）。

功能：
  1. 自动识别：读取 Steam 注册表与各库 libraryfolders.vdf，查找游戏 appmanifest / 安装目录。
  2. 自定义路径：找不到或想用别的副本时，手动选择游戏目录（含 Standard_Procedures.pck）。
  3. 安装：备份原版 pck 为 Standard_Procedures.pck.orig，然后写入汉化版。
  4. 还原：一键恢复 .orig 备份。

只依赖 Python 标准库（tkinter / winreg），不修改游戏以外的任何文件。
"""
import os
import re
import shutil
import struct
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext

APPID = 3585490
GAME_NAME = "Standard Procedures"
PCK = "Standard_Procedures.pck"
EXE = "Standard_Procedures.exe"
BACKUP = PCK + ".orig"
VERSION_HINT = "1.0.9"


def resource_dir():
    if getattr(sys, "frozen", False):
        return getattr(sys, "_MEIPASS", os.path.dirname(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


PATCH_PCK = os.path.join(resource_dir(), "payload", PCK)


# ---------------------------------------------------------------- Steam 自动识别
def steam_root_from_registry():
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


def library_steamapps_dirs(steam_root):
    dirs = []
    if not steam_root:
        return dirs
    main = os.path.join(steam_root, "steamapps")
    if os.path.isdir(main):
        dirs.append(main)
    vdf = os.path.join(main, "libraryfolders.vdf")
    if os.path.isfile(vdf):
        text = open(vdf, encoding="utf-8", errors="replace").read()
        for p in re.findall(r'"path"\s+"([^"]+)"', text):
            p = p.replace("\\\\", "\\")
            sa = os.path.join(p, "steamapps")
            if os.path.isdir(sa) and sa not in dirs:
                dirs.append(sa)
    return dirs


def parse_acf_value(text, key):
    m = re.search(r'"%s"\s+"([^"]*)"' % re.escape(key), text)
    return m.group(1) if m else None


def find_steam_game():
    """返回 (游戏目录, 说明) 或 (None, 原因)。"""
    root = steam_root_from_registry()
    if not root:
        return None, "未检测到 Steam 安装（注册表无 SteamPath）"
    for sa in library_steamapps_dirs(root):
        mf = os.path.join(sa, "appmanifest_%d.acf" % APPID)
        if os.path.isfile(mf):
            text = open(mf, encoding="utf-8", errors="replace").read()
            inst = parse_acf_value(text, "installdir")
            if inst:
                game = os.path.join(sa, "common", inst)
                if os.path.isfile(os.path.join(game, PCK)):
                    return game, "Steam 库：%s" % sa
    return None, "Steam 库中未找到该游戏（AppID %d）" % APPID


# ---------------------------------------------------------------- 校验
def is_gdpc(path):
    with open(path, "rb") as f:
        return f.read(4) == b"GDPC"


def looks_like_game_dir(path):
    return os.path.isfile(os.path.join(path, PCK)) and os.path.isfile(os.path.join(path, EXE))


def pck_is_zh(path):
    """检测 pck 是否已经含有汉化加载器。"""
    with open(path, "rb") as f:
        data = f.read()
    return b"ZhPatch" in data and b"zh_patch" in data


# ---------------------------------------------------------------- 安装 / 还原
def install(game_dir, log):
    target = os.path.join(game_dir, PCK)
    backup = os.path.join(game_dir, BACKUP)
    if not os.path.isfile(PATCH_PCK):
        raise RuntimeError("汉化补丁文件缺失：%s" % PATCH_PCK)
    if not is_gdpc(PATCH_PCK) or not pck_is_zh(PATCH_PCK):
        raise RuntimeError("汉化补丁文件校验失败")
    if not looks_like_game_dir(game_dir):
        raise RuntimeError("该目录不是游戏目录（缺少 %s 或 %s）" % (PCK, EXE))
    if pck_is_zh(target):
        log("检测到该目录的 pck 已经是汉化版，将直接覆盖为最新汉化版本。")
    if not os.path.exists(backup):
        if pck_is_zh(target):
            log("注意：原版备份不存在，且当前 pck 已是汉化版，无法保留原版备份。")
        else:
            log("备份原版 -> %s" % backup)
            shutil.copy2(target, backup)
    tmp = target + ".tmp"
    shutil.copy2(PATCH_PCK, tmp)
    os.replace(tmp, target)
    log("汉化完成。启动游戏即可看到中文界面。")


def restore(game_dir, log):
    target = os.path.join(game_dir, PCK)
    backup = os.path.join(game_dir, BACKUP)
    if not os.path.isfile(backup):
        raise RuntimeError("没有原版备份（%s），无法还原。" % backup)
    shutil.copy2(backup, target)
    log("已还原为原版。")


# ---------------------------------------------------------------- 界面
class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Standard Procedures 简体中文汉化工具")
        self.geometry("680x460")
        self.resizable(False, False)
        self.game_dir = None

        top = tk.Frame(self)
        top.pack(fill="x", padx=12, pady=10)
        tk.Label(top, text="游戏目录：", anchor="w").grid(row=0, column=0, sticky="w")
        self.path_var = tk.StringVar()
        tk.Entry(top, textvariable=self.path_var, width=60).grid(row=0, column=1, padx=4)
        tk.Button(top, text="浏览…", command=self.browse).grid(row=0, column=2)

        btns = tk.Frame(self)
        btns.pack(fill="x", padx=12)
        tk.Button(btns, text="自动识别 Steam 库", command=self.auto_detect, width=18).pack(side="left", padx=4)
        tk.Button(btns, text="安装汉化", command=self.do_install, width=14).pack(side="left", padx=4)
        tk.Button(btns, text="还原原版", command=self.do_restore, width=14).pack(side="left", padx=4)

        self.log_box = scrolledtext.ScrolledText(self, height=18, font=("Microsoft YaHei UI", 10))
        self.log_box.pack(fill="both", expand=True, padx=12, pady=10)
        self.log("就绪。先点“自动识别 Steam 库”，找不到就用“浏览”手动选择游戏目录。")

        self.after(200, self.auto_detect)

    def log(self, msg):
        self.log_box.insert("end", msg + "\n")
        self.log_box.see("end")

    def browse(self):
        d = filedialog.askdirectory(title="选择游戏目录（包含 Standard_Procedures.pck）")
        if d:
            self.set_dir(d)

    def set_dir(self, d):
        self.path_var.set(d)
        self.game_dir = d
        self.log("已选择目录：%s" % d)

    def auto_detect(self):
        game, info = find_steam_game()
        if game:
            self.set_dir(game)
            self.log("自动识别成功：%s" % info)
        else:
            self.log("自动识别未找到：%s" % info)
            self.log("请点“浏览”手动选择游戏目录。")

    def current_dir(self):
        d = self.path_var.get().strip().strip('"')
        if not d:
            messagebox.showwarning("提示", "请先选择游戏目录。")
            return None
        return d

    def do_install(self):
        d = self.current_dir()
        if not d:
            return
        try:
            install(d, self.log)
            messagebox.showinfo("完成", "汉化安装完成。")
        except Exception as e:
            self.log("失败：%s" % e)
            messagebox.showerror("失败", str(e))

    def do_restore(self):
        d = self.current_dir()
        if not d:
            return
        try:
            restore(d, self.log)
            messagebox.showinfo("完成", "已还原原版。")
        except Exception as e:
            self.log("失败：%s" % e)
            messagebox.showerror("失败", str(e))


if __name__ == "__main__":
    App().mainloop()
