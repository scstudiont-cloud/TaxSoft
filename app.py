import streamlit as st
import pandas as pd
import json
import os
from datetime import datetime
from io import BytesIO
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

# ================= CẤU HÌNH TRANG =================
st.set_page_config(page_title="Phần Mềm Tính Thuế & Xuất Hóa Đơn", page_icon="🧾", layout="wide")

DB_FILE = "bills_db.json"
DEFAULT_MENU = [
    {"Món hàng": "Cà phê sữa đá", "Đơn giá": 35000},
    {"Món hàng": "Trà đào cam sả", "Đơn giá": 45000},
    {"Món hàng": "Phòng hát Karaoke (1 giờ)", "Đơn giá": 350000},
    {"Món hàng": "Bia lon", "Đơn giá": 25000},
    {"Món hàng": "Rượu vang", "Đơn giá": 550000},
    {"Món hàng": "Đĩa hạt điều", "Đơn giá": 60000},
    {"Món hàng": "Nước suối", "Đơn giá": 15000},
]

# ================= HÀM LƯU / TẢI DỮ LIỆU =================
def load_bills():
    if os.path.exists(DB_FILE):
        with open(DB_FILE, "r", encoding="utf-8") as f:
            try:
                return json.load(f)
            except json.JSONDecodeError:
                return {}
    return {}

def save_bills(bills):
    with open(DB_FILE, "w", encoding="utf-8") as f:
        json.dump(bills, f, ensure_ascii=False, indent=2)

# ================= KHỞI TẠO SESSION STATE =================
if "bills" not in st.session_state:
    st.session_state.bills = load_bills()
if "menu" not in st.session_state:
    st.session_state.menu = DEFAULT_MENU.copy()
if "current_items" not in st.session_state:
    st.session_state.current_items = [
        {"Món hàng": "Cà phê sữa đá", "Số lượng": 2, "Đơn giá": 35000, "Thành tiền": 70000}
    ]
if "current_bill_id" not in st.session_state:
    st.session_state.current_bill_id = f"HD-{datetime.now().strftime('%Y%m%d-%H%M%S')}"

# ================= HÀM TẠO PDF =================
def generate_pdf(bill_info, df_items):
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=30, leftMargin=30, topMargin=30, bottomMargin=30)
    elements = []

    # Cố gắng tải font hỗ trợ tiếng Việt nếu hệ thống có sẵn (DejaVuSans / Arial)
    font_name = "Helvetica"
    for path in [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "C:\\Windows\\Fonts\\arial.ttf",
        "/Library/Fonts/Arial.ttf",
    ]:
        if os.path.exists(path):
            pdfmetrics.registerFont(TTFont("VNFont", path))
            font_name = "VNFont"
            break

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("Title", parent=styles["Heading1"], fontName=font_name, fontSize=18, alignment=1, spaceAfter=6)
    normal_style = ParagraphStyle("NormalVN", parent=styles["Normal"], fontName=font_name, fontSize=10, leading=14)
    bold_style = ParagraphStyle("BoldVN", parent=styles["Normal"], fontName=font_name, fontSize=11, leading=15)

    elements.append(Paragraph(bill_info["shop_name"].upper(), title_style))
    elements.append(Paragraph(f"Địa chỉ: {bill_info['address']} | SĐT: {bill_info['phone']}", normal_style))
    elements.append(Paragraph(f"Mã hóa đơn: {bill_info['bill_id']} | Ngày: {bill_info['date']}", normal_style))
    elements.append(Paragraph(f"Khách hàng: {bill_info['customer']}", normal_style))
    elements.append(Spacer(1, 14))

    # Bảng món hàng
    table_data = [["STT", "Món hàng", "SL", "Đơn giá (VNĐ)", "Thành tiền (VNĐ)"]]
    for idx, row in df_items.iterrows():
        table_data.append([
            str(idx + 1),
            str(row["Món hàng"]),
            str(int(row["Số lượng"])),
            f"{int(row['Đơn giá']):,}",
            f"{int(row['Thành tiền']):,}",
        ])

    t = Table(table_data, colWidths=[40, 220, 50, 110, 115])
    t.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (-1, -1), font_name),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1f2937")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
        ("ALIGN", (0, 0), (-1, 0), "CENTER"),
        ("ALIGN", (0, 1), (0, -1), "CENTER"),
        ("ALIGN", (2, 1), (-1, -1), "RIGHT"),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("FONTSIZE", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    elements.append(t)
    elements.append(Spacer(1, 14))

    # Tổng kết thuế & tiền
    summary_data = [
        ["Tạm tính:", f"{int(bill_info['subtotal']):,} VNĐ"],
        [f"Giảm giá ({bill_info['discount_pct']}%):", f"-{int(bill_info['discount_amt']):,} VNĐ"],
        [f"Thuế ({bill_info['tax_pct']}%):", f"{int(bill_info['tax_amt']):,} VNĐ"],
        ["TỔNG CỘNG:", f"{int(bill_info['total']):,} VNĐ"],
    ]
    st_table = Table(summary_data, colWidths=[380, 155])
    st_table.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (-1, -1), font_name),
        ("ALIGN", (0, 0), (0, -1), "RIGHT"),
        ("ALIGN", (1, 0), (1, -1), "RIGHT"),
        ("FONTSIZE", (0, 0), (-1, -2), 10),
        ("FONTSIZE", (0, -1), (-1, -1), 12),
        ("LINEABOVE", (0, -1), (-1, -1), 1, colors.black),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    elements.append(st_table)

    doc.build(elements)
    buffer.seek(0)
    return buffer

# ================= SIDEBAR: QUẢN LÝ BILL & DANH MỤC =================
with st.sidebar:
    st.header("📂 Quản lý Hóa đơn")
    if st.button("➕ Tạo hóa đơn mới", use_container_width=True):
        st.session_state.current_bill_id = f"HD-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
        st.session_state.current_items = []
        st.rerun()

    st.subheader("Hóa đơn đã lưu")
    saved_ids = list(st.session_state.bills.keys())
    if saved_ids:
        selected_bill = st.selectbox("Chọn bill để xem/sửa:", ["-- Chọn --"] + saved_ids)
        if selected_bill != "-- Chọn --":
            col_load, col_del = st.columns(2)
            with col_load:
                if st.button("Tải bill", use_container_width=True):
                    b = st.session_state.bills[selected_bill]
                    st.session_state.current_bill_id = selected_bill
                    st.session_state.current_items = b["items"]
                    st.rerun()
            with col_del:
                if st.button("Xóa bill", use_container_width=True):
                    del st.session_state.bills[selected_bill]
                    save_bills(st.session_state.bills)
                    st.success("Đã xóa!")
                    st.rerun()
    else:
        st.caption("Chưa có hóa đơn nào được lưu.")

    st.divider()
    st.header("🍽️ Thêm món vào menu")
    new_item_name = st.text_input("Tên món mới")
    new_item_price = st.number_input("Giá mặc định (VNĐ)", min_value=0, step=1000, value=30000)
    if st.button("Thêm vào danh sách chọn", use_container_width=True):
        if new_item_name.strip():
            st.session_state.menu.append({"Món hàng": new_item_name.strip(), "Đơn giá": new_item_price})
            st.success(f"Đã thêm '{new_item_name}'")

# ================= GIAO DIỆN CHÍNH =================
st.title("🧾 Phần Mềm Tính Thuế & Xuất Hóa Đơn")

col1, col2, col3 = st.columns(3)
with col1:
    shop_name = st.text_input("Tên quán / Doanh nghiệp", value="QUÁN CỦA TÔI")
    address = st.text_input("Địa chỉ", value="Hà Nội, Việt Nam")
with col2:
    phone = st.text_input("Số điện thoại", value="0123 456 789")
    customer = st.text_input("Tên khách hàng", value="Khách lẻ")
with col3:
    bill_id = st.text_input("Mã hóa đơn", value=st.session_state.current_bill_id)
    bill_date = st.text_input("Ngày lập", value=datetime.now().strftime("%d/%m/%Y %H:%M"))

st.divider()

# Thêm món từ danh mục có sẵn
st.subheader("1. Chọn món hàng")
menu_names = [m["Món hàng"] for m in st.session_state.menu]
c_item, c_qty, c_price, c_btn = st.columns([3, 1, 2, 1])
with c_item:
    chosen = st.selectbox("Chọn món từ menu", menu_names)
    default_price = next(m["Đơn giá"] for m in st.session_state.menu if m["Món hàng"] == chosen)
with c_qty:
    qty = st.number_input("Số lượng", min_value=1, value=1, step=1)
with c_price:
    price = st.number_input("Đơn giá (VNĐ)", min_value=0, value=int(default_price), step=1000)
with c_btn:
    st.write("")
    st.write("")
    if st.button("➕ Thêm món", use_container_width=True):
        st.session_state.current_items.append({
            "Món hàng": chosen,
            "Số lượng": qty,
            "Đơn giá": price,
            "Thành tiền": qty * price,
        })
        st.rerun()

# Bảng chỉnh sửa trực tiếp hóa đơn
st.subheader("2. Chi tiết hóa đơn (có thể sửa trực tiếp số lượng & đơn giá)")
df_input = pd.DataFrame(st.session_state.current_items) if st.session_state.current_items else pd.DataFrame(
    columns=["Món hàng", "Số lượng", "Đơn giá", "Thành tiền"]
)

edited_df = st.data_editor(
    df_input,
    num_rows="dynamic",
    use_container_width=True,
    column_config={
        "Món hàng": st.column_config.TextColumn("Món hàng", required=True),
        "Số lượng": st.column_config.NumberColumn("Số lượng", min_value=1, step=1, default=1),
        "Đơn giá": st.column_config.NumberColumn("Đơn giá (VNĐ)", min_value=0, step=1000, format="%d"),
        "Thành tiền": st.column_config.NumberColumn("Thành tiền (tự tính)", disabled=True, format="%d"),
    },
    key="invoice_editor",
)

# Tự động tính lại Thành tiền
if not edited_df.empty:
    edited_df["Số lượng"] = pd.to_numeric(edited_df["Số lượng"], errors="coerce").fillna(1).astype(int)
    edited_df["Đơn giá"] = pd.to_numeric(edited_df["Đơn giá"], errors="coerce").fillna(0).astype(int)
    edited_df["Thành tiền"] = edited_df["Số lượng"] * edited_df["Đơn giá"]
    st.session_state.current_items = edited_df.to_dict(orient="records")
else:
    st.session_state.current_items = []

# ================= TÍNH THUẾ & TỔNG TIỀN =================
st.divider()
col_tax, col_sum = st.columns([1, 1])

with col_tax:
    st.subheader("3. Giảm giá & Thuế")
    discount_pct = st.number_input("Giảm giá (%)", min_value=0.0, max_value=100.0, value=0.0, step=1.0)
    tax_pct = st.number_input("Thuế suất GTGT / Hộ KD (%)", min_value=0.0, max_value=100.0, value=8.0, step=0.5)

subtotal = int(edited_df["Thành tiền"].sum()) if not edited_df.empty else 0
discount_amt = round(subtotal * discount_pct / 100)
after_discount = subtotal - discount_amt
tax_amt = round(after_discount * tax_pct / 100)
total = after_discount + tax_amt

with col_sum:
    st.subheader("Tổng kết thanh toán")
    st.markdown(f"- **Tạm tính:** `{subtotal:,}` VNĐ")
    st.markdown(f"- **Giảm giá ({discount_pct}%):** `-{discount_amt:,}` VNĐ")
    st.markdown(f"- **Thuế ({tax_pct}%):** `+{tax_amt:,}` VNĐ")
    st.markdown(f"### 💰 Tổng cộng: **{total:,} VNĐ**")

# ================= LƯU & XUẤT FILE =================
st.divider()
bill_info = {
    "bill_id": bill_id,
    "date": bill_date,
    "shop_name": shop_name,
    "address": address,
    "phone": phone,
    "customer": customer,
    "discount_pct": discount_pct,
    "discount_amt": discount_amt,
    "tax_pct": tax_pct,
    "tax_amt": tax_amt,
    "subtotal": subtotal,
    "total": total,
    "items": st.session_state.current_items,
}

c_save, c_csv, c_xlsx, c_pdf = st.columns(4)

with c_save:
    if st.button("💾 Lưu hóa đơn", type="primary", use_container_width=True):
        st.session_state.bills[bill_id] = bill_info
        save_bills(st.session_state.bills)
        st.success(f"Đã lưu {bill_id}!")

with c_csv:
    csv_data = edited_df.to_csv(index=False).encode("utf-8-sig")
    st.download_button(
        label="📊 Xuất CSV",
        data=csv_data,
        file_name=f"{bill_id}.csv",
        mime="text/csv",
        use_container_width=True,
    )

with c_xlsx:
    excel_buffer = BytesIO()
    with pd.ExcelWriter(excel_buffer, engine="openpyxl") as writer:
        edited_df.to_excel(writer, index=False, sheet_name="HoaDon")
    excel_buffer.seek(0)
    st.download_button(
        label="📗 Xuất Excel (.xlsx)",
        data=excel_buffer,
        file_name=f"{bill_id}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        use_container_width=True,
    )

with c_pdf:
    pdf_buffer = generate_pdf(bill_info, edited_df)
    st.download_button(
        label="📄 Xuất PDF",
        data=pdf_buffer,
        file_name=f"{bill_id}.pdf",
        mime="application/pdf",
        use_container_width=True,
    )
