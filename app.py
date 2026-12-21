import re
from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st

st.set_page_config(
    page_title="بوابة الفطريات الليبية | 1823–2026",
    page_icon="🍄",
    layout="wide",
    initial_sidebar_state="expanded",
)

# تنسيق RTL عربي + بطاقات أكاديمية هادئة
st.markdown(
    """
    <style>
        .main, .stMarkdown, .stDataFrame, [data-testid="stSidebar"] {
            direction: rtl;
            text-align: right;
        }
        .hero-box {
            padding: 1.2rem 1.5rem;
            border-radius: 12px;
            background: linear-gradient(135deg, #1b365d 0%, #2b5876 100%);
            color: #ffffff;
            margin-bottom: 1rem;
        }
        .hero-box h1 {
            margin: 0 0 0.35rem 0;
            font-size: 1.75rem;
        }
        .hero-box p {
            margin: 0;
            opacity: 0.92;
            font-size: 0.98rem;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

DEFAULT_PATHS = [
    Path("data/Libya_Fungi_DB_716_FINAL_v3_2026.xlsx"),
    Path("Libya_Fungi_DB_716_FINAL_v3_2026.xlsx"),
]

@st.cache_data(show_spinner="جاري تحميل قاعدة البيانات المعتمدة...")
def load_workbook_data(file_source) -> dict[str, pd.DataFrame]:
    xls = pd.ExcelFile(file_source)
    return {sheet: pd.read_excel(xls, sheet_name=sheet) for sheet in xls.sheet_names}

# الشريط الجانبي: رفع ملف بديل أو استخدام المدمج
st.sidebar.header("إعدادات البيانات")
uploaded = st.sidebar.file_uploader("رفع ملف Excel (اختياري)", type=["xlsx"])

source = uploaded
if source is None:
    for p in DEFAULT_PATHS:
        if p.exists():
            source = p
            break

if source is None:
    st.error("لم يتم العثور على ملف Libya_Fungi_DB_716_FINAL_v3_2026.xlsx. ضعيه داخل مجلد data/ أو ارفعيه من الشريط الجانبي.")
    st.stop()

sheets = load_workbook_data(source)
main_sheet = "01_القاعدة_النهائية_716" if "01_القاعدة_النهائية_716" in sheets else list(sheets.keys())[0]
df = sheets[main_sheet].copy()

# ترويسة البوابة
st.markdown(
    """
    <div class="hero-box">
        <h1>بوابة الفطريات الليبية (1823–2026)</h1>
        <p>قاعدة بيانات مرجعية مُدقّقة — إعداد: أ. أسماء المبروك عبد السيد (Asmaa A. Abdulsayed)</p>
    </div>
    """,
    unsafe_allow_html=True,
)

# الفلاتر الجانبية
st.sidebar.subheader("تصفية السجلات")
search_q = st.sidebar.text_input("بحث بالاسم العلمي / المؤلف / الموقع / المرجع").strip()

def filter_options(col: str) -> list[str]:
    if col not in df.columns:
        return []
    vals = sorted(df[col].dropna().astype(str).unique().tolist())
    return vals

sel_rank = st.sidebar.multiselect("الرتبة المكتشفة (Rank_Fixed)", filter_options("Rank_Fixed"))
sel_phylum = st.sidebar.multiselect("الشعبة", filter_options("الشعبة"))
sel_ref = st.sidebar.multiselect("المرجع", filter_options("المرجع"))
only_changed = st.sidebar.checkbox("إظهار السجلات التي طرأ عليها تعديل مطبعي فقط")

filtered = df.copy()
if search_q:
    cols_search = [c for c in ["الاسم العلمي", "Verbatim_Name", "Curated_Name", "Binomial_Key", "الموقع", "المرجع", "العائل/الركيزة"] if c in filtered.columns]
    mask = pd.Series(False, index=filtered.index)
    for c in cols_search:
        mask = mask | filtered[c].fillna("").astype(str).str.contains(re.escape(search_q), case=False, regex=True)
    filtered = filtered[mask]

if sel_rank and "Rank_Fixed" in filtered.columns:
    filtered = filtered[filtered["Rank_Fixed"].astype(str).isin(sel_rank)]
if sel_phylum and "الشعبة" in filtered.columns:
    filtered = filtered[filtered["الشعبة"].astype(str).isin(sel_phylum)]
if sel_ref and "المرجع" in filtered.columns:
    filtered = filtered[filtered["المرجع"].astype(str).isin(sel_ref)]
if only_changed and {"Verbatim_Name", "Curated_Name"}.issubset(filtered.columns):
    filtered = filtered[filtered["Verbatim_Name"].fillna("").astype(str) != filtered["Curated_Name"].fillna("").astype(str)]

# بطاقات المؤشرات الرئيسية (KPIs)
c1, c2, c3, c4 = st.columns(4)
c1.metric("إجمالي السجلات المعتمدة", f"{len(df):,}")
c2.metric("الثنائيات الفريدة", f"{df['Binomial_Key'].nunique():,}" if "Binomial_Key" in df.columns else "—")
c3.metric("نتائج التصفية الحالية", f"{len(filtered):,}")
changed_total = int((df["Verbatim_Name"].fillna("").astype(str) != df["Curated_Name"].fillna("").astype(str)).sum()) if {"Verbatim_Name", "Curated_Name"}.issubset(df.columns) else 0
c4.metric("تعديلات Curated_Name", f"{changed_total}")

# التبويبات الرئيسية
tab1, tab2, tab3, tab4 = st.tabs([
    "القاعدة الكاملة والبحث",
    "التحليلات والرسوم",
    "سجل التدقيق والـ 13 حالة",
    "التصدير والمنهجية",
])

with tab1:
    display_cols = [c for c in [
        "#", "Curated_Name", "Verbatim_Name", "Binomial_Key", "Rank_Fixed",
        "Year_Clean", "الشعبة", "الجنس", "الموقع", "المرجع", "Taxonomic_Note"
    ] if c in filtered.columns]
    st.dataframe(filtered[display_cols], use_container_width=True, height=520)

with tab2:
    col_l, col_r = st.columns(2)
    with col_l:
        if "Rank_Fixed" in filtered.columns:
            rank_counts = filtered["Rank_Fixed"].fillna("غير محدد").value_counts().reset_index()
            rank_counts.columns = ["الرتبة", "العدد"]
            fig_rank = px.bar(rank_counts, x="الرتبة", y="العدد", title="توزيع الرتب التصنيفية (Rank_Fixed)")
            st.plotly_chart(fig_rank, use_container_width=True)
    with col_r:
        if "Year_Clean" in filtered.columns:
            yrs = pd.to_numeric(filtered["Year_Clean"], errors="coerce").dropna()
            if not yrs.empty:
                decade = (yrs // 10 * 10).astype(int).value_counts().sort_index().reset_index()
                decade.columns = ["العقد", "عدد السجلات"]
                fig_yr = px.line(decade, x="العقد", y="عدد السجلات", markers=True, title="التسلسل الزمني للتوثيق (حسب العقد)")
                st.plotly_chart(fig_yr, use_container_width=True)

    if "الشعبة" in filtered.columns:
        ph_counts = filtered["الشعبة"].fillna("غير محدد").value_counts().head(10).reset_index()
        ph_counts.columns = ["الشعبة", "العدد"]
        fig_ph = px.pie(ph_counts, names="الشعبة", values="العدد", title="أبرز الشعب الفطرية")
        st.plotly_chart(fig_ph, use_container_width=True)

with tab3:
    if "00_ملخص_التدقيق_QA" in sheets:
        st.subheader("ملخص الجودة (QA)")
        st.dataframe(sheets["00_ملخص_التدقيق_QA"], use_container_width=True)

    if "02_سجل_تعديلات_التنقية" in sheets:
        st.subheader("سجل التعديلات المطبعية")
        st.dataframe(sheets["02_سجل_تعديلات_التنقية"], use_container_width=True)

    if "03_مراجعة_الثنائيات_13" in sheets:
        st.subheader("مراجعة الحالات الثنائية (الـ 13 حالة)")
        st.dataframe(sheets["03_مراجعة_الثنائيات_13"], use_container_width=True)

with tab4:
    st.markdown(
        """
        - **حماية الأصل العلمي:** يُحفظ النص المرجعي في `Verbatim_Name` وتُعرض الصياغة المنقّحة في `Curated_Name`.
        - **تفسير الفارق (716 مقابل 703):** الفارق (13) يعود إلى أصناف تحتية (`var.`) وهيئات (`f.` / `f. sp.`) وتوثيقات مرجعية متعددة، وليس تكراراً عشوائياً.
        - **ملاحظة ما قبل التسليم النهائي:** يُنصح بمراجعة الفاصلتين الطرفيتين في السجلّين **59** (*Buellia saxatilis*) و**252** (*Uromyces limonii*) داخل `Curated_Name` أو توثيقهما في سجل الملاحظات.
        """
    )
    csv_bytes = filtered.to_csv(index=False).encode("utf-8-sig")
    st.download_button(
        label="تحميل النتائج المصفّاة (CSV - UTF-8)",
        data=csv_bytes,
        file_name="libya_fungi_filtered_2026.csv",
        mime="text/csv",
    )
