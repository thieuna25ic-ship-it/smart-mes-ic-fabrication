import sqlite3

def connect_db():
    """Thiết lập kết nối tới cơ sở dữ liệu"""
    return sqlite3.connect('fab_data.db')

def init_db():
    """Khởi tạo cấu trúc bảng với thời gian thực địa phương (localtime)"""
    conn = connect_db()
    cursor = conn.cursor()
    
    # Bảng lưu trữ danh sách Wafer (Jobs)
    cursor.execute('''CREATE TABLE IF NOT EXISTS jobs 
        (id INTEGER PRIMARY KEY AUTOINCREMENT, 
         wafer_id TEXT, 
         process_step TEXT, 
         status TEXT, 
         priority TEXT, 
         timestamp DATETIME DEFAULT (datetime('now', 'localtime')))''')

    # Bảng lưu trữ nhật ký hệ thống (Logs)
    cursor.execute('''CREATE TABLE IF NOT EXISTS logs 
        (id INTEGER PRIMARY KEY AUTOINCREMENT, 
         job_id INTEGER, 
         message TEXT, 
         log_time DATETIME DEFAULT (datetime('now', 'localtime')))''')

    conn.commit()
    conn.close()

def add_job(wafer_id, step, status, priority):
    """Thêm Job mới và tự động tạo log khởi tạo"""
    conn = connect_db()
    cursor = conn.cursor()
    try:
        # Chèn dữ liệu job
        cursor.execute("INSERT INTO jobs (wafer_id, process_step, status, priority) VALUES (?, ?, ?, ?)", 
                       (wafer_id, step, status, priority))
        
        job_id = cursor.lastrowid
        
        # Ghi log sự kiện
        cursor.execute("INSERT INTO logs (job_id, message) VALUES (?, ?)", 
                       (job_id, f"LOT REGISTERED: Wafer {wafer_id} started at {step}"))
        
        conn.commit()
    except sqlite3.Error as e:
        print(f"Database Error: {e}")
    finally:
        conn.close()

def update_status(job_id, new_status):
    """Cập nhật trạng thái và ghi log lịch sử"""
    conn = connect_db()
    cursor = conn.cursor()
    try:
        cursor.execute("UPDATE jobs SET status = ? WHERE id = ?", (new_status, job_id))
        
        # Ghi log chi tiết hành động
        cursor.execute("INSERT INTO logs (job_id, message) VALUES (?, ?)", 
                       (job_id, f"PROCESS UPDATE: Set to {new_status} (Lot ID: {job_id})"))
        
        conn.commit()
    except sqlite3.Error as e:
        print(f"Database Error: {e}")
    finally:
        conn.close()

def get_all_jobs():
    """Lấy danh sách toàn bộ wafer sản xuất"""
    conn = connect_db()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM jobs ORDER BY id DESC")
    rows = cursor.fetchall()
    conn.close()
    return rows

def delete_job(job_id):
    """Hủy job và lưu vết vào log"""
    conn = connect_db()
    cursor = conn.cursor()
    try:
        cursor.execute("DELETE FROM jobs WHERE id = ?", (job_id,))
        # Lưu log về việc hủy bỏ để đảm bảo tính minh bạch (Traceability)
        cursor.execute("INSERT INTO logs (job_id, message) VALUES (?, ?)", 
                       (job_id, f"TERMINATED: Job Lot {job_id} removed from line"))
        conn.commit()
    finally:
        conn.close()

def get_recent_logs(limit=20):
    """Lấy các sự kiện mới nhất cho Dashboard"""
    conn = connect_db()
    cursor = conn.cursor()
    cursor.execute("SELECT message, log_time FROM logs ORDER BY id DESC LIMIT ?", (limit,))
    rows = cursor.fetchall()
    conn.close()
    return rows

def get_bottleneck_data():
    """
    HÀM THÔNG MINH: Phân tích xem công đoạn nào đang có nhiều wafer bị ứ đọng nhất
    (Chỉ tính các wafer đang ở trạng thái 'Processing' hoặc 'Pending')
    """
    conn = connect_db()
    cursor = conn.cursor()
    try:
        cursor.execute("""
            SELECT process_step, COUNT(*) as count 
            FROM jobs 
            WHERE status IN ('Processing', 'Pending')
            GROUP BY process_step 
            ORDER BY count DESC 
            LIMIT 1
        """)
        row = cursor.fetchone()
        return row # Kết quả trả về ví dụ: ('Lithography', 5)
    except:
        return None
    finally:
        conn.close()