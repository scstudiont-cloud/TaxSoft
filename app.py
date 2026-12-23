import streamlit as st
import pandas as pd
import json
import os
import urllib.request
from datetime import datetime
from io import BytesIO
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

# ================= CẤU HÌNH TRANG =================
st.set_page_config(
    page_title="Nhung - Cafe ca nhạc | Tính Thuế & Xuất Hóa Đơn",
    page_icon="🧾",
    layout="wide",
)

DB_FILE = "bills_db.json"
DEFAULT_SHOP_NAME = "Nhung - Cafe ca nhạc"
DEFAULT_ADDRESS = "40 Nguyễn Đình Hoàn, Nghĩa Đô, Hà Nội"
DEFAULT_PHONE = "0983000593"

DEFAULT_MENU = {
    "Hát phòng riêng (giờ)": 350000,
    "Hát cafe chung (bài)": 10000,
    "Cà phê sữa đá": 35000,
    "Trà đào cam sả": 45000,
    "Bia lon": 25000,
    "Rượu vang": 550000,
    "Đĩa hạt điều": 60000,
    "Nước suối": 15000,
}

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

# ================= HÀM ĐẢM BẢO FONT TIẾNG VIỆT CHO PDF =================
def get_vn_font_path():
    candidates = [
        "DejaVuSans.ttf",
        "arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/dejavu/DejaVuSans.ttf",
        "C:\\Windows\\Fonts\\arial.ttf",
        "C:\\Windows\\Fonts\\tahomabd.ttf",
        "/Library/Fonts/Arial.ttf",
        "/System/Library/Fonts/Supplemental/Arial.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            return path

    # Tự động tải DejaVuSans.ttf nếu máy/server chưa có font tiếng Việt
    local_font = "DejaVuSans.ttf"
    try:
        url = "https://github.com/dejavu-fonts/dejavu-fonts/raw/master/ttf/DejaVuSans.ttf"
        urllib.request.urlretrieve(url, local_font)
        return local_font
    except Exception:
        return None

# ================= KHỞI TẠO SESSION STATE =================
if "bills" not in st.session_state:
    st.session_state.bills = load_bills()
if "menu" not in st.session_state:
    st.session_state.menu = DEFAULT_MENU.copy()
if "current_items" not in st.session_state:
    st.session_state.current_items = [
        {"Món hàng": "Hát phòng riêng (giờ)", "Số lượng": 1.0, "Đơn giá": 350000, "Thành tiền": 350000}
    ]
if "current_bill_id" not in st.session_state:
    st.session_state.current_bill_id = f"HD-{datetime.now().strftime('%Y%m%d-%H%M%S')}"

# ================= HÀM TẠO PDF =================
def generate_pdf(bill_info, df_items):
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=30,
        leftMargin=30,
        topMargin=30,
        bottomMargin=30,
    )
    elements = []

    font_path = get_vn_font_path()
    font_name = "Helvetica"
    if font_path:
        try:
            pdfmetrics.registerFont(TTFont("VNFont", font_path))
            font_name = "VNFont"
        except Exception:
            font_name = "Helvetica"

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "TitleVN",
        parent=styles["Heading1"],
        fontName=font_name,
        fontSize=16,
        alignment=1,
        spaceAfter=6,
    )
    normal_style = ParagraphStyle(
        "NormalVN",
        parent=styles["Normal"],
        fontName=font_name,
        fontSize=10,
        leading=14,
    )

    elements.append(Paragraph(bill_info["shop_name"].upper(), title_style))
    elements.append(Paragraph(f"Địa chỉ: {bill_info['address']}", normal_style))
    elements.append(Paragraph(f"Số điện thoại: {bill_info['phone']}", normal_style))
    elements.append(Paragraph(f"Mã hóa đơn: {bill_info['bill_id']} | Ngày: {bill_info['date']}", normal_style))
    elements.append(Paragraph(f"Khách hàng: {bill_info['customer']}", normal_style))
    elements.append(Spacer(1, 14))

    # Bảng món hàng
    table_data = [["STT", "Món hàng / Dịch vụ", "SL / Giờ", "Đơn giá (VNĐ)", "Thành tiền (VNĐ)"]]
    for idx, row in df_items.iterrows():
        qty_val = float(row["Số lượng"])
        qty_str = f"{int(qty_val)}" if qty_val.is_integer() else f"{qty_val:.2f}".rstrip("0").rstrip(".")
        table_data.append([
            str(idx + 1),
            str(row["Món hàng"]),
            qty_str,
            f"{int(round(row['Đơn giá'])):,}",
            f"{int(round(row['Thành tiền'])):,}",
        ])

    t = Table(table_data, colWidths=[35, 225, 60, 105, 110])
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

# ================= SIDEBAR: QUẢN LÝ BILL & MENU =================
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
    new_item_name = st.text_input("Tên món / dịch vụ mới")
    new_item_price = st.number_input("Giá mặc định (VNĐ)", min_value=0, step=1000, value=30000)
    if st.button("Thêm vào danh sách chọn", use_container_width=True):
        if new_item_name.strip():
            st.session_state.menu[new_item_name.strip()] = int(new_item_price)
            st.success(f"Đã thêm '{new_item_name}'")
            st.rerun()

# ================= GIAO DIỆN CHÍNH =================
st.title("🧾 Phần Mềm Tính Thuế & Xuất Hóa Đơn")

col1, col2, col3 = st.columns(3)
with col1:
    shop_name = st.text_input("Tên quán / Doanh nghiệp", value=DEFAULT_SHOP_NAME)
    address = st.text_input("Địa chỉ", value=DEFAULT_ADDRESS)
with col2:
    phone = st.text_input("Số điện thoại", value=DEFAULT_PHONE)
    customer = st.text_input("Tên khách hàng", value="Khách lẻ")
with col3:
    bill_id = st.text_input("Mã hóa đơn", value=st.session_state.current_bill_id)
    bill_date = st.text_input("Ngày lập", value=datetime.now().strftime("%d/%m/%Y %H:%M"))

st.divider()

# ================= BẢNG HÓA ĐƠN TÍCH HỢP CHỌN MÓN =================
st.subheader("1. Chi tiết hóa đơn (Chọn món trực tiếp & chỉnh SL/Giờ lẻ)")
st.caption("💡 Bấm dấu `+` cuối bảng để thêm dòng mới. Hát phòng riêng có thể nhập số lẻ theo giờ (ví dụ `1.5`, `2.25`, `4.5`).")

menu_options = list(st.session_state.menu.keys())
df_input = pd.DataFrame(st.session_state.current_items) if st.session_state.current_items else pd.DataFrame(
    columns=["Món hàng", "Số lượng", "Đơn giá", "Thành tiền"]
)

edited_df = st.data_editor(
    df_input,
    num_rows="dynamic",
    use_container_width=True,
    column_config={
        "Món hàng": st.column_config.SelectboxColumn(
            "Món hàng / Dịch vụ",
            options=menu_options,
            required=True,
            default=menu_options[0],
        ),
        "Số lượng": st.column_config.NumberColumn(
            "Số lượng / Giờ",
            min_value=0.1,
            step=0.5,
            default=1.0,
            format="%.2f",
        ),
        "Đơn giá": st.column_config.NumberColumn(
            "Đơn giá (VNĐ)",
            min_value=0,
            step=1000,
            default=350000,
            format="%d",
        ),
        "Thành tiền": st.column_config.NumberColumn(
            "Thành tiền (tự tính)",
            disabled=True,
            format="%d",
        ),
    },
    key="invoice_editor",
)

# Tự động đồng bộ đơn giá khi đổi món & tính lại thành tiền
if not edited_df.empty:
    prev_items = st.session_state.current_items
    updated_rows = []
    for i, row in edited_df.iterrows():
        item_name = row["Món hàng"] if pd.notna(row["Món hàng"]) else menu_options[0]
        qty = float(row["Số lượng"]) if pd.notna(row["Số lượng"]) else 1.0

        # Nếu là dòng mới thêm hoặc vừa đổi tên món -> tự điền giá theo menu
        is_new_row = i >= len(prev_items)
        name_changed = (not is_new_row) and (prev_items[i].get("Món hàng") != item_name)
        if is_new_row or name_changed or pd.isna(row["Đơn giá"]):
            unit_price = int(st.session_state.menu.get(item_name, 0))
        else:
            unit_price = int(row["Đơn giá"])

        line_total = int(round(qty * unit_price))
        updated_rows.append({
            "Món hàng": item_name,
            "Số lượng": qty,
            "Đơn giá": unit_price,
            "Thành tiền": line_total,
        })

    calc_df = pd.DataFrame(updated_rows)
    st.session_state.current_items = updated_rows
else:
    calc_df = pd.DataFrame(columns=["Món hàng", "Số lượng", "Đơn giá", "Thành tiền"])
    st.session_state.current_items = []

# ================= TÍNH THUẾ & TỔNG TIỀN =================
st.divider()
col_tax, col_sum = st.columns([1, 1])

with col_tax:
    st.subheader("2. Giảm giá & Thuế")
    discount_pct = st.number_input("Giảm giá (%)", min_value=0.0, max_value=100.0, value=0.0, step=1.0)
    tax_pct = st.number_input("Thuế suất GTGT / Hộ KD (%)", min_value=0.0, max_value=100.0, value=8.0, step=0.5)

subtotal = int(calc_df["Thành tiền"].sum()) if not calc_df.empty else 0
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
    csv_data = calc_df.to_csv(index=False).encode("utf-8-sig")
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
        calc_df.to_excel(writer, index=False, sheet_name="HoaDon")
    excel_buffer.seek(0)
    st.download_button(
        label="📗 Xuất Excel (.xlsx)",
        data=excel_buffer,
        file_name=f"{bill_id}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        use_container_width=True,
    )

with c_pdf:
    pdf_buffer = generate_pdf(bill_info, calc_df)
    st.download_button(
        label="📄 Xuất PDF",
        data=pdf_buffer,
        file_name=f"{bill_id}.pdf",
        mime="application/pdf",
        use_container_width=True,
    )
