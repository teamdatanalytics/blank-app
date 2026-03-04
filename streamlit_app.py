import streamlit as st
import pandas as pd
import plotly.express as px

st.set_page_config(page_title="Dashboard Survei P2K2", layout="wide")
st.title("📊 Dashboard Survei P2K2 (Excel)")
st.caption("Upload file Excel → pilih sheet → eksplorasi grafik & ringkasan")

# ---------- Helpers ----------
@st.cache_data(show_spinner=False)
def load_excel(file) -> dict:
    xls = pd.ExcelFile(file)
    sheets = {}
    for name in xls.sheet_names:
        try:
            sheets[name] = xls.parse(name)
        except Exception:
            pass
    return sheets

def nice_series(s: pd.Series) -> pd.Series:
    # normalize for plotting
    if s.dtype == "object":
        s = s.astype(str).str.strip()
        s = s.replace({"nan": None, "None": None, "": None})
    return s

# ---------- UI: Upload ----------
uploaded = st.file_uploader("📎 Upload file Excel (.xlsx)", type=["xlsx"])

if not uploaded:
    st.info("Silakan upload file Excel survei Anda untuk mulai.")
    st.stop()

sheets = load_excel(uploaded)
if not sheets:
    st.error("Tidak bisa membaca file Excel. Pastikan format .xlsx dan tidak terenkripsi.")
    st.stop()

# ---------- Sidebar controls ----------
st.sidebar.header("⚙️ Kontrol")
sheet_name = st.sidebar.selectbox("Pilih sheet", list(sheets.keys()))
df = sheets[sheet_name].copy()

st.sidebar.write(f"Rows: **{len(df):,}** | Columns: **{len(df.columns)}**")

with st.expander("🔎 Preview data"):
    st.dataframe(df.head(30), use_container_width=True)

# Identify likely categorical columns (good for bar/pie)
cat_cols = []
num_cols = []
for c in df.columns:
    if pd.api.types.is_numeric_dtype(df[c]):
        num_cols.append(c)
    else:
        # object / mixed / low cardinality
        nun = df[c].nunique(dropna=True)
        if nun <= 50:
            cat_cols.append(c)

st.sidebar.subheader("📌 Grafik kategori (count)")
if not cat_cols:
    st.sidebar.warning("Tidak ada kolom kategori yang jelas (<= 50 unique). Pilih kolom manual di bawah.")
    default_col = df.columns[0]
else:
    default_col = cat_cols[0]

col_choice = st.sidebar.selectbox("Kolom untuk dihitung (count)", list(df.columns), index=list(df.columns).index(default_col))
top_n = st.sidebar.slider("Top N kategori", min_value=5, max_value=40, value=20, step=1)
chart_type = st.sidebar.radio("Tipe chart", ["Bar", "Pie"], index=0)
show_missing = st.sidebar.checkbox("Tampilkan Missing/Blank", value=False)

# ---------- Build distribution ----------
s = nice_series(df[col_choice])
if not show_missing:
    s = s.dropna()
vc = s.value_counts(dropna=show_missing).head(top_n).reset_index()
vc.columns = [col_choice, "count"]

# ---------- Layout ----------
left, right = st.columns([1.2, 1])

with left:
    st.subheader(f"Distribusi: {col_choice}")
    if chart_type == "Pie":
        fig = px.pie(vc, names=col_choice, values="count")
    else:
        fig = px.bar(vc, x=col_choice, y="count")
        fig.update_layout(xaxis_title=col_choice, yaxis_title="Count")
    st.plotly_chart(fig, use_container_width=True)

with right:
    st.subheader("Ringkasan cepat")
    total = len(df)
    non_missing = int(df[col_choice].notna().sum())
    missing = total - non_missing

    st.metric("Total respon", f"{total:,}")
    st.metric("Non-missing", f"{non_missing:,}")
    st.metric("Missing", f"{missing:,}")

    st.write("Top kategori (tabel):")
    st.dataframe(vc, use_container_width=True, height=360)

st.divider()

# ---------- Cross-tab (2 categorical columns) ----------
st.subheader("🧮 Crosstab (2 kolom kategori)")
c1, c2 = st.columns(2)
with c1:
    col_a = st.selectbox("Kolom A", list(df.columns), index=0)
with c2:
    col_b = st.selectbox("Kolom B", list(df.columns), index=min(1, len(df.columns)-1))

if col_a == col_b:
    st.info("Pilih dua kolom yang berbeda untuk crosstab.")
else:
    a = nice_series(df[col_a])
    b = nice_series(df[col_b])
    ct = pd.crosstab(a, b, dropna=False)

    st.write("Crosstab (count):")
    st.dataframe(ct, use_container_width=True)

    # Heatmap for easier read
    if ct.shape[0] <= 50 and ct.shape[1] <= 50:
        fig2 = px.imshow(ct, aspect="auto")
        st.plotly_chart(fig2, use_container_width=True)
    else:
        st.caption("Crosstab terlalu besar untuk heatmap. Kurangi kategori atau pilih kolom lain.")