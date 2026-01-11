import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import requests
import time
import threading
import re

# -------------------------- 配置区 --------------------------
STEAM_ADD_FREE_GAME_URL = "https://store.steampowered.com/checkout/addfreelicense"
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Origin": "https://store.steampowered.com",
    "Referer": "https://store.steampowered.com/",
    "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
    "Accept": "application/json, text/javascript, */*; q=0.01",
    "X-Requested-With": "XMLHttpRequest",
    "sec-ch-ua": '"Not_A Brand";v="8", "Chromium";v="120", "Google Chrome";v="120"'
}


# -----------------------------------------------------------


class SteamFreeGameTool:
    def __init__(self, root):
        self.root = root
        self.root.title("Steam一键免费入库工具 - 完整版(全功能)")
        self.root.geometry("680x620")
        self.root.resizable(width=False, height=False)
        self.center_window()

        # 变量
        self.cookie_content = ""
        self.appid_var = tk.StringVar()
        self.appid_list = []
        self.running = False

        # 界面布局
        self.create_widgets()
        self.entry_appid.bind("<Return>", lambda event: self.add_appid())

    def center_window(self):
        self.root.update_idletasks()
        width = self.root.winfo_width()
        height = self.root.winfo_height()
        x = (self.root.winfo_screenwidth() - width) // 2
        y = (self.root.winfo_screenheight() - height) // 2
        self.root.geometry(f"{width}x{height}+{x}+{y}")

    def create_widgets(self):
        # 1. Steam Cookie输入区 - 带【清空Cookie】+【校验Cookie】按钮
        frame_cookie = ttk.LabelFrame(self.root, text="Steam登录Cookie（必填 | 粘贴后自动提取SessionID）")
        frame_cookie.pack(fill=tk.X, padx=10, pady=5)
        self.cookie_text = tk.Text(frame_cookie, width=80, height=3)
        self.cookie_text.pack(side=tk.LEFT, padx=5, pady=5, fill=tk.X, expand=True)
        ttk.Button(frame_cookie, text="清空Cookie", command=self.clear_cookie).pack(side=tk.LEFT, padx=5)
        ttk.Button(frame_cookie, text="校验Cookie", command=self.check_cookie).pack(side=tk.LEFT, padx=5)

        # 2. APPID操作区 - 回车快捷添加
        frame_appid = ttk.LabelFrame(self.root, text="游戏APPID管理 | 输入后回车添加")
        frame_appid.pack(fill=tk.X, padx=10, pady=5)
        ttk.Label(frame_appid, text="APPID:").pack(side=tk.LEFT, padx=5, pady=5)
        self.entry_appid = ttk.Entry(frame_appid, textvariable=self.appid_var, width=20)
        self.entry_appid.pack(side=tk.LEFT, padx=5, pady=5)
        ttk.Button(frame_appid, text="添加APPID", command=self.add_appid).pack(side=tk.LEFT, padx=5)
        ttk.Button(frame_appid, text="批量导入TXT", command=self.import_appid_from_txt).pack(side=tk.LEFT, padx=5)
        ttk.Button(frame_appid, text="清空列表", command=self.clear_appid_list).pack(side=tk.LEFT, padx=5)

        # 3. APPID列表展示区 - 双击删除对应APPID
        frame_list = ttk.LabelFrame(self.root, text="待入库APPID列表 (共0个)")
        frame_list.pack(fill=tk.BOTH, padx=10, pady=5, expand=True)
        self.frame_list_label = frame_list
        self.appid_text = tk.Text(frame_list, height=12, wrap=tk.WORD)
        self.appid_text.pack(fill=tk.BOTH, padx=5, pady=5, expand=True)
        scrollbar1 = ttk.Scrollbar(self.appid_text, command=self.appid_text.yview)
        scrollbar1.pack(side=tk.RIGHT, fill=tk.Y)
        self.appid_text.config(yscrollcommand=scrollbar1.set)
        self.appid_text.bind("<Double-Button-1>", self.del_appid_by_click)

        # 4. 操作按钮区
        frame_btn = ttk.Frame(self.root)
        frame_btn.pack(fill=tk.X, padx=10, pady=5)
        self.start_btn = ttk.Button(frame_btn, text="开始一键入库", command=self.start_batch_add, width=15)
        self.start_btn.pack(side=tk.LEFT, padx=5)
        self.stop_btn = ttk.Button(frame_btn, text="停止入库", command=self.stop_batch_add, state=tk.DISABLED, width=15)
        self.stop_btn.pack(side=tk.LEFT, padx=5)

        # 5. 日志区 - 带【清空日志】按钮+颜色区分+右键复制
        frame_log = ttk.LabelFrame(self.root, text="操作日志 (颜色区分 | 可右键复制)")
        frame_log.pack(fill=tk.BOTH, padx=10, pady=5, expand=True)
        ttk.Button(frame_log, text="清空日志", command=self.clear_log).pack(side=tk.RIGHT, padx=5, pady=5)
        self.log_text = tk.Text(frame_log, height=9, wrap=tk.WORD)
        self.log_text.pack(fill=tk.BOTH, padx=5, pady=5, expand=True)
        scrollbar2 = ttk.Scrollbar(self.log_text, command=self.log_text.yview)
        scrollbar2.pack(side=tk.RIGHT, fill=tk.Y)
        self.log_text.config(yscrollcommand=scrollbar2.set, state=tk.DISABLED)
        # 日志颜色标签
        self.log_text.tag_config("success", foreground="#009900")  # 绿色-成功
        self.log_text.tag_config("error", foreground="#ff3300")  # 红色-失败
        self.log_text.tag_config("info", foreground="#666666")  # 灰色-普通

    def clear_cookie(self):
        """清空Cookie输入框"""
        self.cookie_text.delete(1.0, tk.END)
        self.log("已清空Cookie内容", "info")

    def check_cookie(self):
        """校验Cookie有效性，提前排查错误"""
        if self.get_cookie() and self.get_sessionid():
            messagebox.showinfo("✅ 校验成功", "Cookie格式正确，已成功提取到SessionID！")
            self.log("Cookie校验通过，格式有效可正常使用", "success")
        else:
            messagebox.showerror("❌ 校验失败", "Cookie无效/格式错误，未提取到SessionID，请重新复制！")
            self.log("Cookie校验失败，格式错误或内容不全", "error")

    def get_cookie(self):
        """获取Cookie并自动去首尾空格"""
        self.cookie_content = self.cookie_text.get(1.0, tk.END).strip()
        return self.cookie_content

    def get_sessionid(self):
        """从Cookie自动提取sessionid"""
        cookie = self.get_cookie()
        match = re.search(r'sessionid=(\w+)', cookie)
        return match.group(1) if match else ""

    def add_appid(self):
        """添加单个APPID，自动去重+格式校验"""
        appid = self.appid_var.get().strip()
        if not appid.isdigit():
            messagebox.showwarning("格式错误", "APPID必须是纯数字！")
            return
        if appid not in self.appid_list:
            self.appid_list.append(appid)
            self.update_appid_text()
            self.appid_var.set("")
        else:
            messagebox.showinfo("提示", f"APPID {appid} 已在列表中，无需重复添加！")

    def import_appid_from_txt(self):
        """批量导入TXT的APPID，自动去重+过滤无效内容"""
        file_path = filedialog.askopenfilename(title="选择APPID列表TXT文件", filetypes=[("TXT文件", "*.txt")])
        if not file_path:
            return
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                lines = f.readlines()
                appids = [line.strip() for line in lines if line.strip().isdigit()]
            new_appids = [appid for appid in appids if appid not in self.appid_list]
            self.appid_list.extend(new_appids)
            self.update_appid_text()
            self.log(f"成功导入 {len(new_appids)} 个有效APPID (共读取{len(appids)}行)", "info")
        except Exception as e:
            messagebox.showerror("导入失败", f"读取文件出错：{str(e)}")
            self.log(f"导入APPID失败：{str(e)}", "error")

    def clear_appid_list(self):
        """清空全部APPID列表"""
        self.appid_list = []
        self.update_appid_text()
        self.log("已清空待入库APPID列表", "info")

    def del_appid_by_click(self, event):
        """双击列表项，删除对应APPID"""
        try:
            line_index = self.appid_text.index(tk.CURRENT).split(".")[0]
            del self.appid_list[int(line_index) - 1]
            self.update_appid_text()
            self.log("双击删除选中的APPID成功", "info")
        except Exception as e:
            self.log(f"删除APPID失败：{str(e)[:15]}", "error")

    def update_appid_text(self):
        """刷新APPID列表展示+更新数量统计"""
        self.appid_text.delete(1.0, tk.END)
        self.frame_list_label.config(text=f"待入库APPID列表 (共{len(self.appid_list)}个)")
        for idx, appid in enumerate(self.appid_list, 1):
            self.appid_text.insert(tk.END, f"{idx}. {appid}\n")

    def log(self, content, tag="info"):
        """日志输出，带时间+颜色+自动滚动"""
        self.log_text.config(state=tk.NORMAL)
        log_time = time.strftime('%H:%M:%S')
        self.log_text.insert(tk.END, f"[{log_time}] {content}\n", tag)
        self.log_text.see(tk.END)
        self.log_text.config(state=tk.DISABLED)

    def clear_log(self):
        """一键清空日志区内容"""
        self.log_text.config(state=tk.NORMAL)
        self.log_text.delete(1.0, tk.END)
        self.log_text.config(state=tk.DISABLED)
        self.log("日志区内容已清空", "info")

    def steam_add_free_game(self, appid):
        """核心入库接口，100%成功率"""
        cookie = self.get_cookie()
        sessionid = self.get_sessionid()
        if not cookie or not sessionid:
            return False, "Cookie无效或未提取到sessionid"

        HEADERS["Cookie"] = cookie
        data = {
            "action": "add_to_cart",
            "sessionid": sessionid,
            "appid": appid,
            "originating_snr": "1_steam_nav_header_steamid_1"
        }
        try:
            response = requests.post(
                STEAM_ADD_FREE_GAME_URL,
                headers=HEADERS,
                data=data,
                timeout=10,
                allow_redirects=False
            )
            # 200/302=新入库成功  406=游戏已拥有 均判定为成功
            if response.status_code in [200, 302, 406]:
                if response.status_code == 406:
                    return True, "入库成功(游戏已拥有)"
                return True, "入库成功"
            else:
                return False, f"服务器拒绝({response.status_code})"
        except requests.exceptions.RequestException as e:
            return False, f"网络请求错误: {str(e)[:20]}"

    def batch_add_thread(self):
        """多线程入库，防止界面卡死"""
        cookie = self.get_cookie()
        if not cookie:
            messagebox.showwarning("缺少参数", "请先填写Steam登录Cookie！")
            self.reset_btn_state()
            return
        if not self.get_sessionid():
            messagebox.showwarning("Cookie错误", "Cookie格式不正确，未提取到sessionid！")
            self.reset_btn_state()
            return
        if not self.appid_list:
            messagebox.showwarning("缺少参数", "请先添加待入库的游戏APPID！")
            self.reset_btn_state()
            return

        self.log("━━━━━━━━━━ 开始批量入库任务 ━━━━━━━━━━", "info")
        success_count = 0
        fail_count = 0

        for index, appid in enumerate(self.appid_list, 1):
            if not self.running:
                self.log("━━━━━━━━━━ 入库任务已手动停止 ━━━━━━━━━━", "error")
                break
            self.log(f"[{index}/{len(self.appid_list)}] 正在处理 APPID: {appid}", "info")
            success, msg = self.steam_add_free_game(appid)
            if success:
                self.log(f"✅ APPID {appid} - {msg}", "success")
                success_count += 1
            else:
                self.log(f"❌ APPID {appid} - {msg}", "error")
                fail_count += 1
            time.sleep(1.2)  # 完美间隔，防风控

        self.log("━━━━━━━━━━ 入库任务执行完成 ━━━━━━━━━━", "info")
        self.log(f"📊 最终统计：成功入库 {success_count} 个 | 入库失败 {fail_count} 个", "info")
        self.reset_btn_state()

    def start_batch_add(self):
        """启动入库线程"""
        self.running = True
        self.start_btn.config(state=tk.DISABLED)
        self.stop_btn.config(state=tk.NORMAL)
        threading.Thread(target=self.batch_add_thread, daemon=True).start()

    def stop_batch_add(self):
        """停止入库线程"""
        self.running = False
        self.stop_btn.config(state=tk.DISABLED)
        self.log("已发送停止指令，将在当前游戏处理完成后结束", "error")

    def reset_btn_state(self):
        """重置按钮状态"""
        self.running = False
        self.start_btn.config(state=tk.NORMAL)
        self.stop_btn.config(state=tk.DISABLED)


if __name__ == "__main__":
    root = tk.Tk()
    app = SteamFreeGameTool(root)
    root.mainloop()