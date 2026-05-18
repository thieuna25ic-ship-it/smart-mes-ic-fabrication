import customtkinter as ctk
from tkinter import ttk, messagebox
import database as db
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

# Cấu hình giao diện chuẩn công nghiệp
ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

class FabApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        db.init_db()
        self.title("SMART MES - IC FABRICATION CONTROL CENTER")
        self.geometry("1280x850")

        self.protocol("WM_DELETE_WINDOW", self.on_closing)

        # Layout chính
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # --- SIDEBAR CONTROL PANEL ---
        self.sidebar = ctk.CTkFrame(self, width=280, corner_radius=0)
        self.sidebar.grid(row=0, column=0, sticky="nsew")
        
        ctk.CTkLabel(self.sidebar, text="MES CONTROL", font=("Roboto", 24, "bold"), text_color="#3498db").pack(pady=30)
        
        # Form nhập liệu
        self.wafer_entry = ctk.CTkEntry(self.sidebar, placeholder_text="Enter Wafer ID...", height=35)
        self.wafer_entry.pack(pady=10, padx=20, fill="x")

        self.step_cb = ctk.CTkComboBox(self.sidebar, values=["Lithography", "Etching", "Doping", "CMP", "Cleaning"], height=35)
        self.step_cb.pack(pady=10, padx=20, fill="x")

        self.status_cb = ctk.CTkComboBox(self.sidebar, values=["Pending", "Processing", "Finished", "Failed"], height=35)
        self.status_cb.pack(pady=10, padx=20, fill="x")

        # Buttons
        ctk.CTkButton(self.sidebar, text="➕ REGISTER WAFER", command=self.add_job_event, fg_color="#2980b9", hover_color="#3498db", font=("Roboto", 12, "bold")).pack(pady=15, padx=20, fill="x")
        ctk.CTkButton(self.sidebar, text="🔄 UPDATE STATUS", command=self.update_job_event, fg_color="#27ae60", hover_color="#2ecc71").pack(pady=5, padx=20, fill="x")
        ctk.CTkButton(self.sidebar, text="🗑️ TERMINATE JOB", command=self.delete_job_event, fg_color="#c0392b", hover_color="#e74c3c").pack(pady=5, padx=20, fill="x")
        
        ctk.CTkLabel(self.sidebar, text="REPORTS", font=("Roboto", 12, "bold"), text_color="gray").pack(pady=(30, 5))
        ctk.CTkButton(self.sidebar, text="📊 EXPORT PRODUCTION LOG", command=self.export_to_excel, fg_color="#d35400").pack(pady=5, padx=20, fill="x")

        # --- MAIN DISPLAY AREA ---
        self.main_frame = ctk.CTkFrame(self, fg_color="transparent")
        self.main_frame.grid(row=0, column=1, padx=20, pady=20, sticky="nsew")

        self.tabview = ctk.CTkTabview(self.main_frame)
        self.tabview.pack(expand=True, fill="both")
        self.tabview.add("Factory Live View")
        self.tabview.add("Deep Analytics")

        self.setup_tracking_tab()
        self.setup_dashboard_tab()

        # Khởi động hệ thống
        self.load_data()
        self.auto_refresh()

    def setup_tracking_tab(self):
        # Thanh tìm kiếm
        search_frame = ctk.CTkFrame(self.tabview.tab("Factory Live View"), fg_color="transparent")
        search_frame.pack(fill="x", padx=10, pady=10)
        
        self.search_entry = ctk.CTkEntry(search_frame, placeholder_text="🔍 Filter by Wafer ID or Step...", width=500)
        self.search_entry.pack(side="left", padx=5)
        self.search_entry.bind("<KeyRelease>", self.search_event)

        # Cấu hình Treeview (Bảng dữ liệu)
        style = ttk.Style()
        style.theme_use("default")
        style.configure("Treeview", background="#1e1e1e", foreground="white", fieldbackground="#1e1e1e", rowheight=40, font=('Segoe UI', 10))
        style.configure("Treeview.Heading", background="#2c3e50", foreground="white", font=('Segoe UI', 11, 'bold'))
        style.map("Treeview", background=[('selected', '#3498db')])
        
        self.tree = ttk.Treeview(self.tabview.tab("Factory Live View"), columns=("ID", "Wafer", "StepProgress", "Status"), show='headings')
        self.tree.heading("ID", text="LOT ID")
        self.tree.heading("Wafer", text="WAFER SERIAL")
        self.tree.heading("StepProgress", text="PRODUCTION PROGRESS")
        self.tree.heading("Status", text="CURRENT STATE")
        
        self.tree.column("ID", width=50, anchor="center")
        self.tree.column("StepProgress", width=400) # Cột này sẽ chứa thanh tiến trình

        self.tree.tag_configure('finished', foreground='#2ecc71')
        self.tree.tag_configure('failed', foreground='#e74c3c')
        self.tree.tag_configure('processing', foreground='#f1c40f')
        self.tree.pack(expand=True, fill="both", padx=10, pady=5)

    def setup_dashboard_tab(self):
        # KPI Top Row
        self.kpi_frame = ctk.CTkFrame(self.tabview.tab("Deep Analytics"), fg_color="transparent")
        self.kpi_frame.pack(fill="x", padx=10, pady=10)

        self.card_total = self.create_kpi_card(self.kpi_frame, "TOTAL UNITS", "0", "#2c3e50")
        self.card_yield = self.create_kpi_card(self.kpi_frame, "YIELD RATE", "0%", "#27ae60")
        self.card_bottleneck = self.create_kpi_card(self.kpi_frame, "BOTTLENECK STATUS", "SMOOTH", "#2c3e50")

        # Main Analytics Grid
        self.content_frame = ctk.CTkFrame(self.tabview.tab("Deep Analytics"), fg_color="transparent")
        self.content_frame.pack(expand=True, fill="both", padx=10, pady=10)
        self.content_frame.grid_columnconfigure(0, weight=3)
        self.content_frame.grid_columnconfigure(1, weight=2)

        # Biểu đồ cột (Trái)
        self.chart_container = ctk.CTkFrame(self.content_frame)
        self.chart_container.grid(row=0, column=0, sticky="nsew", padx=5)

        # Nhật ký thời gian thực (Phải)
        self.log_container = ctk.CTkFrame(self.content_frame)
        self.log_container.grid(row=0, column=1, sticky="nsew", padx=5)
        ctk.CTkLabel(self.log_container, text="FACTORY EVENT LOGS", font=("Roboto", 14, "bold")).pack(pady=10)
        self.log_text = ctk.CTkTextbox(self.log_container, font=("Consolas", 11), text_color="#2ecc71")
        self.log_text.pack(expand=True, fill="both", padx=10, pady=10)

    def create_kpi_card(self, master, title, value, color):
        card = ctk.CTkFrame(master, fg_color=color, width=220, height=110)
        card.pack(side="left", expand=True, padx=10, fill="both")
        ctk.CTkLabel(card, text=title, font=("Roboto", 13), text_color="#bdc3c7").pack(pady=(15, 0))
        lbl_value = ctk.CTkLabel(card, text=value, font=("Roboto", 26, "bold"), text_color="white")
        lbl_value.pack(pady=(0, 15))
        return lbl_value

    def auto_refresh(self):
        self.refresh_dashboard()
        self.after(30000, self.auto_refresh)

    def refresh_dashboard(self):
        try:
            jobs = db.get_all_jobs()
            total = len(jobs)
            finished = sum(1 for j in jobs if j[3] == "Finished")
            yield_rate = (finished / total * 100) if total > 0 else 0

            # 1. Cập nhật KPI & Phát hiện nút thắt
            self.card_total.configure(text=str(total))
            self.card_yield.configure(text=f"{yield_rate:.1f}%")
            
            # Logic Nút thắt cổ chai
            bn_data = db.get_bottleneck_data() # Cần thêm hàm này vào database.py
            if bn_data and bn_data[1] >= 2:
                self.card_bottleneck.configure(text=f"⚠️ {bn_data[0].upper()}", text_color="#e67e22")
            else:
                self.card_bottleneck.configure(text="✅ SMOOTH FLOW", text_color="#2ecc71")

            # 2. Vẽ biểu đồ phân bổ sản xuất (Bar Chart)
            for widget in self.chart_container.winfo_children(): widget.destroy()
            if jobs:
                plt.close('all')
                step_counts = {"Lithography": 0, "Etching": 0, "Doping": 0, "CMP": 0, "Cleaning": 0}
                for j in jobs:
                    if j[2] in step_counts: step_counts[j[2]] += 1
                
                fig, ax = plt.subplots(figsize=(5, 4), dpi=90)
                fig.patch.set_facecolor('#2b2b2b')
                ax.set_facecolor('#2b2b2b')
                ax.bar(step_counts.keys(), step_counts.values(), color='#3498db', edgecolor="white")
                ax.set_title("WAFERS BY STATION", color="white", fontdict={'weight':'bold'})
                ax.tick_params(colors='white', labelsize=8)
                plt.xticks(rotation=15)
                
                canvas = FigureCanvasTkAgg(fig, master=self.chart_container)
                canvas.draw()
                canvas.get_tk_widget().pack(expand=True, fill="both")

            # 3. Cập nhật Live Logs
            self.update_live_logs()
        except Exception as e: print(f"Analytic Error: {e}")

    def update_live_logs(self):
        self.log_text.delete("1.0", "end")
        logs = db.get_recent_logs(20)
        for log in logs:
            time = log[1].split(" ")[1] if " " in log[1] else log[1]
            icon = "🔴" if "Failed" in log[0] or "Deleted" in log[0] else "⚡"
            self.log_text.insert("end", f"{icon} [{time}] {log[0]}\n")
        self.log_text.see("end")

    def load_data(self):
        for item in self.tree.get_children(): self.tree.delete(item)
        # Bản đồ tiến trình visual
        progress_bar = {
            "Lithography": "▓░░░░░░░░░ 10%", "Etching": "▓▓▓░░░░░░░ 30%",
            "Doping": "▓▓▓▓▓░░░░░ 50%", "CMP": "▓▓▓▓▓▓▓░░░ 75%", "Cleaning": "▓▓▓▓▓▓▓▓▓▓ 100%"
        }
        for row in db.get_all_jobs():
            tag = row[3].lower() if row[3].lower() in ['finished', 'failed', 'processing'] else ''
            visual_step = f"{row[2]:<12} {progress_bar.get(row[2], '░░░░░░░░░░ 0%')}"
            self.tree.insert("", "end", values=(row[0], row[1], visual_step, row[3]), tags=(tag,))

    # --- EVENT HANDLERS ---
    def add_job_event(self):
        wafer = self.wafer_entry.get()
        if wafer:
            db.add_job(wafer, self.step_cb.get(), self.status_cb.get(), "Normal")
            self.load_data(); self.refresh_dashboard(); self.wafer_entry.delete(0, 'end')

    def update_job_event(self):
        sel = self.tree.selection()
        if sel:
            db.update_status(self.tree.item(sel[0])['values'][0], self.status_cb.get())
            self.load_data(); self.refresh_dashboard()

    def delete_job_event(self):
        sel = self.tree.selection()
        if sel and messagebox.askyesno("Confirm", "Are you sure to terminate this Lot?"):
            db.delete_job(self.tree.item(sel[0])['values'][0])
            self.load_data(); self.refresh_dashboard()

    def search_event(self, event):
        q = self.search_entry.get().lower()
        for item in self.tree.get_children(): self.tree.delete(item)
        for row in db.get_all_jobs():
            if q in str(row[1]).lower() or q in str(row[2]).lower():
                tag = row[3].lower() if row[3].lower() in ['finished', 'failed', 'processing'] else ''
                visual_step = f"{row[2]:<12} [Visual Progress Placeholder]"
                self.tree.insert("", "end", values=(row[0], row[1], visual_step, row[3]), tags=(tag,))

    def export_to_excel(self):
        try:
            df = pd.DataFrame(db.get_all_jobs(), columns=["ID", "SERIAL", "STEP", "STATUS", "PRIORITY", "TIMESTAMP"])
            df.to_excel("FACTORY_STATUS_REPORT.xlsx", index=False)
            messagebox.showinfo("Success", "Production Report Generated Successfully!")
        except Exception as e: messagebox.showerror("Error", str(e))

    def on_closing(self):
        plt.close('all'); self.destroy(); self.quit()

if __name__ == "__main__":
    app = FabApp()
    app.mainloop()