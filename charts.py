import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import database as db

def show_stats_chart(parent_frame):
    # Lấy dữ liệu thực tế từ DB
    jobs = db.get_all_jobs()
    stats = {"Pending": 0, "Processing": 0, "Finished": 0, "Failed": 0}
    for j in jobs:
        status = j[3]
        if status in stats: stats[status] += 1

    # Vẽ biểu đồ
    fig, ax = plt.subplots(figsize=(4, 3), dpi=100)
    fig.patch.set_facecolor('#2a2d2e') # Màu nền tối khớp với app
    ax.pie(stats.values(), labels=stats.keys(), autopct='%1.1f%%', startangle=140, textprops={'color':"w"})
    ax.set_title("Job Status Distribution", color="white")

    canvas = FigureCanvasTkAgg(fig, master=parent_frame)
    canvas.draw()
    canvas.get_tk_widget().pack(pady=20)