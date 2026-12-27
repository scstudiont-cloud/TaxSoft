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
    layout="centered",
)

# CSS thu gọn bảng và viền 2 mép cho màn hình dọc điện thoại
st.markdown(
    """
    <style>
    .block-container {
        padding-top: 1rem;
        padding-bottom: 2rem;
        padding-left: 0.35rem;
        padding-right: 0.35rem;
        max-width: 760px;
    }
    .summary-box {
        border: 1px solid #374151;
        border-top: none;
        border-radius: 0 0 8px 8px;
        padding: 12px 14px;
        background-color: rgba(128, 128, 128, 0.06);
        margin-top: -16px;
        margin-bottom: 14px;
    }
    .summary-row {
        display: flex;
        justify-content: space-between;
        padding: 3px 0;
        font-size: 0.95rem;
    }
    .summary-total {
        display: flex;
        justify-content: space-between;
        padding-top: 8px;
        margin-top: 6px;
        border-top: 1px dashed #6b7280;
        font-size: 1.15rem;
        font-weight: 700;
    }
    @media (max-width: 640px) {
        .stDataEditor, .stDataFrame {
            font-size: 12px !important;
        }
        th, td {
            white-space: normal !important;
            word-wrap: break-word !important;
        }
    }
    </style>
    """,
    unsafe_allow_html=True,
)

DB_FILE = "bills_db.json"
DEFAULT_SHOP_NAME = "Nhung - Cafe ca nhạc"
DEFAULT_ADDRESS = "40 Nguyễn Đình Hoàn, Nghĩa Đô, Hà Nội"
DEFAULT_PHONE = "0983000593"

DEFAULT_MENU = {
    # Dịch vụ ca nhạc
    "Hát phòng riêng (giờ)": 350000,
    "Hát cafe chung (bài)": 10000,
    # Nước trái cây
    "Nước cam": 50000,
    "Chanh muối": 40000,
    "Chanh tươi": 40000,
    "Chanh leo": 45000,
    # Nước ép
    "Ép bưởi": 70000,
    "Ép ổi": 45000,
    "Ép lê": 45000,
    "Ép táo": 45000,
    "Ép dứa": 45000,
    # Sinh tố
    "Sinh tố chanh leo": 45000,
    "Sinh tố xoài": 45000,
    "Sinh tố dứa": 45000,
    "Sinh tố dưa hấu": 45000,
    "Sinh tố bơ": 60000,
    # Bia
    "Bia Heineken": 45000,
    "Bia Tiger": 40000,
    # Caffe
    "Cafe đen": 40000,
    "Cafe nâu": 40000,
    "Cacao": 40000,
    "Lavie": 20000,
    # Trà
    "Trà Lipton": 30000,
    "Trà sữa / Mật ong": 40000,
    "Trà gừng": 30000,
    # Sữa chua
    "Sữa chua đánh đá (lẻ)": 40000,
    "Sữa chua đánh đá (cà phê, ca cao)": 45000,
    # Đồ ăn vặt
    "Bò khô": 100000,
    "Đậu phộng": 30000,
    "Bim bim": 20000,
    "Bim Thái": 30000,
    "Các loại hạt mix": 40000,
    "Hướng dương": 40000,
    # Thuốc lá
    "Thăng Long cứng": 40000,
    "Thăng Long mềm": 40000,
    "Thăng Long dẹt": 40000,
    "3 số": 70000,
    "Sài Gòn bạc": 40000,
    "Sài Gòn bấm": 50000,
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

# ================= FONT TIẾNG VIỆT (ƯU TIÊN TIMES NEW ROMAN) =================
def get_vn_font_path():
    candidates = [
        "times.ttf",
        "Times New Roman.ttf",
        "C:\\Windows\\Fonts\\times.ttf",
        "/Library/Fonts/Times New Roman.ttf",
        "/System/Library/Fonts/Supplemental/Times New Roman.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationSerif-Regular.ttf",
        "DejaVuSans.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            return path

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
        {"Món": "Hát phòng riêng (giờ)", "SL": 1.0, "Đơn giá": 350000}
    ]
if "current_bill_id" not in st.session_state:
    st.session_state.current_bill_id = f"HD-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
if "editor_version" not in st.session_state:
    st.session_state.editor_version = 0

# ================= HÀM TẠO PDF =================
def generate_pdf(bill_info, df_items):
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=28,
        leftMargin=28,
        topMargin=28,
        bottomMargin=28,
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
        fontSize=11,
        leading=15,
    )

    elements.append(Paragraph(bill_info["shop_name"].upper(), title_style))
    elements.append(Paragraph(f"Địa chỉ: {bill_info['address']}", normal_style))
    elements.append(Paragraph(f"Số điện thoại: {bill_info['phone']}", normal_style))
    elements.append(Paragraph(f"Mã hóa đơn: {bill_info['bill_id']} | Ngày: {bill_info['date']}", normal_style))
    elements.append(Paragraph(f"Khách hàng: {bill_info['customer']}", normal_style))
    elements.append(Spacer(1, 12))

    table_data = [["STT", "Món hàng / Dịch vụ", "SL / Giờ", "Đơn giá", "Thành tiền"]]
    for idx, row in df_items.iterrows():
        qty_val = float(row["SL"])
        qty_str = f"{int(qty_val)}" if qty_val.is_integer() else f"{qty_val:.2f}".rstrip("0").rstrip(".")
        table_data.append([
            str(idx + 1),
            str(row["Món"]),
            qty_str,
            f"{int(round(row['Đơn giá'])):,}",
            f"{int(round(row['Thành tiền'])):,}",
        ])

    item_row_count = len(df_items)
    table_data.append(["", "Tạm tính", "", "", f"{int(bill_info['subtotal']):,}"])
    table_data.append(["", f"Giảm giá ({bill_info['discount_pct']}%)", "", "", f"-{int(bill_info['discount_amt']):,}"])
    table_data.append(["", f"Thuế ({bill_info['tax_pct']}%)", "", "", f"+{int(bill_info['tax_amt']):,}"])
    table_data.append(["", "TỔNG CỘNG (VNĐ)", "", "", f"{int(bill_info['total']):,}"])

    t = Table(table_data, colWidths=[35, 225, 60, 100, 115])
    t.setStyle(TableStyle([
        ("FONTNAME", (0, 0), (-1, -1), font_name),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1f2937")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
        ("ALIGN", (0, 0), (-1, 0), "CENTER"),
        ("ALIGN", (0, 1), (0, item_row_count), "CENTER"),
        ("ALIGN", (2, 1), (-1, -1), "RIGHT"),
        ("GRID", (0, 0), (-1, item_row_count), 0.5, colors.grey),
        ("BOX", (0, item_row_count + 1), (-1, -1), 0.5, colors.grey),
        ("SPAN", (1, item_row_count + 1), (3, item_row_count + 1)),
        ("SPAN", (1, item_row_count + 2), (3, item_row_count + 2)),
        ("SPAN", (1, item_row_count + 3), (3, item_row_count + 3)),
        ("SPAN", (1, item_row_count + 4), (3, item_row_count + 4)),
        ("ALIGN", (1, item_row_count + 1), (3, -1), "RIGHT"),
        ("LINEABOVE", (0, -1), (-1, -1), 1, colors.black),
        ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#f3f4f6")),
        ("FONTSIZE", (0, 0), (-1, -2), 10.5),
        ("FONTSIZE", (0, -1), (-1, -1), 12),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    elements.append(t)

    doc.build(elements)
    buffer.seek(0)
    return buffer

# ================= SIDEBAR: QUẢN LÝ BILL & MENU =================
with st.sidebar:
    st.header("📂 Quản lý Hóa đơn")
    if st.button("➕ Tạo hóa đơn mới", use_container_width=True):
        st.session_state.current_bill_id = f"HD-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
        st.session_state.current_items = []
        st.session_state.editor_version += 1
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
                    loaded_items = []
                    for it in b["items"]:
                        loaded_items.append({
                            "Món": it.get("Món", it.get("Món hàng", "")),
                            "SL": float(it.get("SL", it.get("Số lượng", 1.0))),
                            "Đơn giá": int(it.get("Đơn giá", 0)),
                        })
                    st.session_state.current_items = loaded_items
                    st.session_state.editor_version += 1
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
st.title("🧾 Nhung - Cafe ca nhạc")

with st.expander("ℹ️ Thông tin quán & khách hàng", expanded=False):
    c1, c2 = st.columns(2)
    with c1:
        shop_name = st.text_input("Tên quán", value=DEFAULT_SHOP_NAME)
        address = st.text_input("Địa chỉ", value=DEFAULT_ADDRESS)
        phone = st.text_input("SĐT", value=DEFAULT_PHONE)
    with c2:
        customer = st.text_input("Khách hàng", value="Khách lẻ")
        bill_id = st.text_input("Mã HĐ", value=st.session_state.current_bill_id)
        bill_date = st.text_input("Ngày lập", value=datetime.now().strftime("%d/%m/%Y %H:%M"))

# ================= BẢNG HÓA ĐƠN (THU GỌN CHO MÀN HÌNH DỌC ĐIỆN THOẠI) =================
st.subheader("Chi tiết hóa đơn")
st.caption("💡 Bấm dấu `+` cuối bảng rồi chọn món trong danh sách. Đơn giá & tổng tiền sẽ tự nhảy ngay.")

menu_options = list(st.session_state.menu.keys())
editor_key = f"invoice_editor_{st.session_state.editor_version}"

df_display = (
    pd.DataFrame(st.session_state.current_items)
    if st.session_state.current_items
    else pd.DataFrame(columns=["Món", "SL", "Đơn giá"])
)
if not df_display.empty:
    df_display["SL"] = pd.to_numeric(df_display["SL"], errors="coerce").fillna(1.0)
    df_display["Đơn giá"] = pd.to_numeric(df_display["Đơn giá"], errors="coerce").fillna(0).astype(int)
    df_display["Thành tiền"] = (df_display["SL"] * df_display["Đơn giá"]).round().astype(int)
else:
    df_display["Thành tiền"] = pd.Series(dtype="int")

edited_df = st.data_editor(
    df_display,
    num_rows="dynamic",
    use_container_width=True,
    hide_index=True,
    column_config={
        "Món": st.column_config.SelectboxColumn(
            "Món",
            options=menu_options,
            required=False,
            width=115,
        ),
        "SL": st.column_config.NumberColumn(
            "SL",
            min_value=0.1,
            step=0.5,
            default=1.0,
            format="%.1f",
            width=50,
        ),
        "Đơn giá": st.column_config.NumberColumn(
            "Giá",
            min_value=0,
            step=1000,
            default=0,
            format="%d",
            width=68,
        ),
        "Thành tiền": st.column_config.NumberColumn(
            "Tiền",
            disabled=True,
            format="%d",
            width=75,
        ),
    },
    key=editor_key,
)

# Đọc trực tiếp delta từ st.session_state[editor_key] để cập nhật tức thì
delta = st.session_state.get(editor_key, {})
edited_rows = delta.get("edited_rows", {})
added_rows = delta.get("added_rows", [])
deleted_rows = delta.get("deleted_rows", [])

should_rerun = False
items = [dict(x) for x in st.session_state.current_items]

# 1. Sửa dòng hiện có
for row_idx, changes in edited_rows.items():
    if row_idx < len(items):
        if "Món" in changes and changes["Món"]:
            items[row_idx]["Món"] = changes["Món"]
            items[row_idx]["Đơn giá"] = int(st.session_state.menu.get(changes["Món"], 0))
            should_rerun = True
        if "SL" in changes and changes["SL"] is not None:
            items[row_idx]["SL"] = float(changes["SL"])
            should_rerun = True
        if "Đơn giá" in changes and changes["Đơn giá"] is not None and "Món" not in changes:
            items[row_idx]["Đơn giá"] = int(changes["Đơn giá"])
            should_rerun = True

# 2. Xóa dòng (từ cuối lên để không lệch index)
for row_idx in sorted(deleted_rows, reverse=True):
    if row_idx < len(items):
        items.pop(row_idx)
        should_rerun = True

# 3. CHỈ thêm dòng mới khi người dùng ĐÃ CHỌN 1 món trong tag list
for new_row in added_rows:
    m_name = new_row.get("Món")
    if m_name:
        m_qty = float(new_row.get("SL", 1.0)) if new_row.get("SL") is not None else 1.0
        if "Đơn giá" in new_row and new_row["Đơn giá"] is not None and int(new_row["Đơn giá"]) > 0:
            m_price = int(new_row["Đơn giá"])
        else:
            m_price = int(st.session_state.menu.get(m_name, 0))
        items.append({"Món": m_name, "SL": m_qty, "Đơn giá": m_price})
        should_rerun = True

if should_rerun:
    st.session_state.current_items = items
    st.session_state.editor_version += 1
    st.rerun()

# ================= GIẢM GIÁ, THUẾ & TỔNG CỘNG (GỘP SÁT ĐÁY BẢNG) =================
t_c1, t_c2 = st.columns(2)
with t_c1:
    discount_pct = st.number_input("Giảm giá (%)", min_value=0.0, max_value=100.0, value=0.0, step=1.0)
with t_c2:
    tax_pct = st.number_input("Thuế (%)", min_value=0.0, max_value=100.0, value=8.0, step=0.5)

subtotal = int(df_display["Thành tiền"].sum()) if not df_display.empty else 0
discount_amt = round(subtotal * discount_pct / 100)
after_discount = subtotal - discount_amt
tax_amt = round(after_discount * tax_pct / 100)
total = after_discount + tax_amt

st.markdown(
    f"""
    <div class="summary-box">
        <div class="summary-row"><span>Tạm tính</span><span><b>{subtotal:,} đ</b></span></div>
        <div class="summary-row"><span>Giảm giá ({discount_pct}%)</span><span>-{discount_amt:,} đ</span></div>
        <div class="summary-row"><span>Thuế ({tax_pct}%)</span><span>+{tax_amt:,} đ</span></div>
        <div class="summary-total"><span>TỔNG CỘNG</span><span>{total:,} VNĐ</span></div>
    </div>
    """,
    unsafe_allow_html=True,
)

# ================= LƯU & XUẤT FILE =================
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
    if st.button("💾 Lưu", type="primary", use_container_width=True):
        st.session_state.bills[bill_id] = bill_info
        save_bills(st.session_state.bills)
        st.success(f"Đã lưu {bill_id}!")

with c_csv:
    csv_data = df_display.to_csv(index=False).encode("utf-8-sig")
    st.download_button(
        label="📊 CSV",
        data=csv_data,
        file_name=f"{bill_id}.csv",
        mime="text/csv",
        use_container_width=True,
    )

with c_xlsx:
    excel_buffer = BytesIO()
    with pd.ExcelWriter(excel_buffer, engine="openpyxl") as writer:
        df_display.to_excel(writer, index=False, sheet_name="HoaDon")
    excel_buffer.seek(0)
    st.download_button(
        label="📗 Excel",
        data=excel_buffer,
        file_name=f"{bill_id}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        use_container_width=True,
    )

with c_pdf:
    pdf_buffer = generate_pdf(bill_info, df_display)
    st.download_button(
        label="📄 PDF",
        data=pdf_buffer,
        file_name=f"{bill_id}.pdf",
        mime="application/pdf",
        use_container_width=True,
    )
