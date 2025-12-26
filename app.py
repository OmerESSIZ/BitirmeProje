"""
HR & Legal Document Intelligence Platform
Modern UI/UX Refactor
"""

import streamlit as st
import html
from pathlib import Path
import json
import re

# Core modüller
from core.extract_pdf import pdf_to_text
from core.extract_docx import docx_to_text
from core.extract_ocr import extract_text_from_image
from core.normalize import normalize
from core.rules import rule_labels
from core.spacy_ner import ner_labels, load_spacy_model, create_matcher
from core.postprocess import merge_labels, filter_empty_labels, build_structured_output, build_strict_output
from search.sqlite_db import init_db, add_doc, search, get_labels, stats, clear_db, get_all_files, delete_doc, get_doc_text, rename_doc

# --- 1. MODERN UI/UX YAPILANDIRMASI ---
st.set_page_config(
    page_title="Document Intelligence AI",
    page_icon="⚖️",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# --- THEME CONFIGURATION ---
def get_theme_css(theme_name):
    # Common CSS (Hide Header, Fonts)
    css = """
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;600;800&display=swap');
        
        /* Hide Default Streamlit Header */
        header[data-testid="stHeader"] {
            visibility: hidden;
        }
        /* Adjust top padding */
        .main .block-container {
            padding-top: 2rem;
        }
        
        .stApp {
            font-family: 'Inter', sans-serif;
        }
    """
    
    if theme_name == "Dark Future":
        css += """
        /* Dark Future Theme Colors */
        .stApp {
            background-color: #020617;
            background-image: 
                radial-gradient(at 0% 0%, rgba(56, 189, 248, 0.1) 0px, transparent 50%),
                radial-gradient(at 100% 100%, rgba(139, 92, 246, 0.1) 0px, transparent 50%);
            color: #e2e8f0;
        }
        
        /* Glassmorphism */
        .glass-container {
            background: rgba(30, 41, 59, 0.3);
            backdrop-filter: blur(12px);
            -webkit-backdrop-filter: blur(12px);
            border: 1px solid rgba(255, 255, 255, 0.05);
            border-radius: 24px;
            padding: 2rem;
            box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.3);
        }
        
        /* Buttons */
        div.stButton > button {
            background: rgba(30, 41, 59, 0.4);
            color: #cbd5e1;
            border: 1px solid rgba(255, 255, 255, 0.05);
            border-radius: 12px; /* Softened corners */
        }
        div.stButton > button:hover {
            background: rgba(51, 65, 85, 0.6);
        }
        div.stButton > button[kind="primary"] {
            background: linear-gradient(145deg, rgba(56, 189, 248, 0.1) 0%, rgba(30, 41, 59, 0.4) 100%);
            border: 1px solid rgba(56, 189, 248, 0.5);
            color: #ffffff;
            border-radius: 12px; /* Softened corners */
        }
        
        /* Cards */
        .info-card {
            background: rgba(15, 23, 42, 0.6);
            border: 1px solid rgba(255, 255, 255, 0.05);
            border-radius: 16px;
            padding: 1.5rem;
            margin-bottom: 1.5rem;
        }
        .card-header { 
            color: #94a3b8; 
            font-size: 0.85rem;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            margin-bottom: 1rem;
            border-bottom: 1px solid rgba(255,255,255,0.05);
            padding-bottom: 0.5rem;
        }
        .card-content { 
            color: #e2e8f0; 
            line-height: 1.6;
        }
        
        /* Headings */
        h1, h2, h3, h4, h5, h6, .stMarkdown h3 {
            color: #f8fafc !important;
        }
        p, .stMarkdown p {
            color: #cbd5e1 !important;
        }
        
        /* Tabs */
        .stTabs [data-baseweb="tab-list"] {
            gap: 24px;
            background-color: transparent;
            padding: 10px 0;
            border: none;
        }
        .stTabs [data-baseweb="tab"] {
            height: 50px;
            border-radius: 12px;
            color: #94a3b8;
            font-weight: 600;
            padding: 0 24px;
            background-color: rgba(30, 41, 59, 0.3);
            border: 1px solid rgba(255,255,255,0.05);
            transition: all 0.3s ease;
        }
        .stTabs [aria-selected="true"] {
            background-color: rgba(56, 189, 248, 0.15);
            color: #38bdf8 !important;
            border-color: rgba(56, 189, 248, 0.3);
            transform: translateY(-2px);
        }
        
        /* File Uploader (Dark) */
        [data-testid="stFileUploader"] section {
            background-color: rgba(30, 41, 59, 0.4);
            border: 1px dashed rgba(56, 189, 248, 0.3);
            border-radius: 16px;
        }
        [data-testid="stFileUploader"] section:hover {
            background-color: rgba(30, 41, 59, 0.6);
            border-color: rgba(56, 189, 248, 0.6);
        }
        [data-testid="stFileUploader"] section > button {
            background: linear-gradient(145deg, rgba(56, 189, 248, 0.1) 0%, rgba(30, 41, 59, 0.4) 100%);
            border: 1px solid rgba(56, 189, 248, 0.5);
            color: transparent !important;
            position: relative;
        }
        [data-testid="stFileUploader"] section > button::after {
            content: "Dosya Seç";
            color: #ffffff;
            position: absolute;
            left: 50%;
            top: 50%;
            transform: translate(-50%, -50%);
            width: 100%;
        }
        
        /* Navbar Button Styling (Theme Toggle) - Dark */
        div[data-testid="stHorizontalBlock"]:nth-of-type(1) div[data-testid="column"]:nth-of-type(3) button {
            background-color: #020617 !important;
            color: white !important;
            border: 1px solid #1e293b !important;
            box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1);
            transition: all 0.3s ease;
            padding: 0.25rem 0.75rem !important;
            font-size: 0.8rem !important;
            min-height: auto !important;
            height: auto !important;
        }
        div[data-testid="stHorizontalBlock"]:nth-of-type(1) div[data-testid="column"]:nth-of-type(3) button:hover {
            background-color: #0f172a !important;
            border-color: #334155 !important;
            transform: translateY(-1px);
        }
        
        /* File Uploader Text Translation (Dark) */
        [data-testid="stFileUploader"] section > div > div > span,
        [data-testid="stFileUploader"] section > div > div > small {
            display: none;
        }
        
        [data-testid="stFileUploader"] section > div > div::before {
            content: "Dosyayı buraya sürükleyip bırakın";
            color: #cbd5e1;
            font-size: 1rem;
            font-weight: 500;
            display: block;
            margin-bottom: 4px;
        }
        
        [data-testid="stFileUploader"] section > div > div::after {
            content: "Maksimum 200MB • PDF, DOCX, PNG, JPG, JPEG";
            color: #94a3b8;
            font-size: 0.8rem;
            display: block;
        }
        """
    else:
        # Light Professional Theme
        css += """
        /* Light Professional Theme Colors */
        .stApp {
            background-color: #f8fafc;
            color: #1e293b;
        }
        
        /* Glassmorphism (Light) */
        .glass-container {
            background: rgba(255, 255, 255, 0.7);
            backdrop-filter: blur(12px);
            border: 1px solid rgba(0, 0, 0, 0.05);
            border-radius: 24px;
            padding: 2rem;
            box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1);
        }
        
        /* Buttons */
        div.stButton > button {
            background: #ffffff;
            color: #475569;
            border: 1px solid #e2e8f0;
            box-shadow: 0 1px 2px 0 rgba(0, 0, 0, 0.05);
            border-radius: 12px; /* Softened corners */
        }
        div.stButton > button:hover {
            background: #f1f5f9;
            border-color: #cbd5e1;
        }
        div.stButton > button[kind="primary"] {
            background: #3b82f6;
            color: #ffffff;
            border: 1px solid #2563eb;
            border-radius: 12px; /* Softened corners */
        }
        div.stButton > button[kind="primary"]:hover {
            background: #2563eb;
        }
        
        /* Cards */
        .info-card {
            background: #ffffff;
            border: 1px solid #e2e8f0;
            box-shadow: 0 1px 3px 0 rgba(0, 0, 0, 0.1);
            border-radius: 16px;
            padding: 1.5rem;
            margin-bottom: 1.5rem;
        }
        .card-header { 
            color: #64748b;
            font-size: 0.85rem;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            margin-bottom: 1rem;
            border-bottom: 1px solid #f1f5f9;
            padding-bottom: 0.5rem;
        }
        .card-content { 
            color: #1e293b; 
            line-height: 1.6;
        }
        
        /* Headings */
        h1, h2, h3, h4, h5, h6, .stMarkdown h3 {
            color: #0f172a !important;
        }
        p, .stMarkdown p {
            color: #334155 !important;
        }
        
        /* File Uploader (Light) */
        [data-testid="stFileUploader"] section {
            background-color: #ffffff;
            border: 1px dashed #cbd5e1;
            border-radius: 16px;
        }
        
        [data-testid="stFileUploader"] section > button {
            color: transparent !important;
            position: relative;
        }
        [data-testid="stFileUploader"] section > button::after {
            content: "Dosya Seç";
            color: #475569;
            position: absolute;
            left: 50%;
            top: 50%;
            transform: translate(-50%, -50%);
            width: 100%;
        }

        /* File Uploader Text Translation (Light) */
        [data-testid="stFileUploader"] section > div > div > span,
        [data-testid="stFileUploader"] section > div > div > small {
            display: none;
        }
        
        /* Navbar Button Styling (Theme Toggle) - Light */
        div[data-testid="stHorizontalBlock"]:nth-of-type(1) div[data-testid="column"]:nth-of-type(3) button {
            background-color: #ffffff !important;
            color: #475569 !important;
            border: 1px solid #e2e8f0 !important;
            box-shadow: 0 1px 2px 0 rgba(0, 0, 0, 0.05);
            transition: all 0.3s ease;
            padding: 0.25rem 0.75rem !important;
            font-size: 0.8rem !important;
            min-height: auto !important;
            height: auto !important;
        }
        div[data-testid="stHorizontalBlock"]:nth-of-type(1) div[data-testid="column"]:nth-of-type(3) button:hover {
            background-color: #f8fafc !important;
            border-color: #cbd5e1 !important;
            transform: translateY(-1px);
        }
        
        [data-testid="stFileUploader"] section > div > div::before {
            content: "Dosyayı buraya sürükleyip bırakın";
            color: #334155;
            font-size: 1rem;
            font-weight: 500;
            display: block;
            margin-bottom: 4px;
        }
        
        [data-testid="stFileUploader"] section > div > div::after {
            content: "Maksimum 200MB • PDF, DOCX, PNG, JPG, JPEG";
            color: #64748b;
            font-size: 0.8rem;
            display: block;
        }
        
        /* Tabs */
        .stTabs [data-baseweb="tab-list"] {
            gap: 24px;
            background-color: transparent;
            padding: 10px 0;
            border: none;
        }
        .stTabs [data-baseweb="tab"] {
            height: 50px;
            border-radius: 12px;
            color: #64748b;
            font-weight: 600;
            padding: 0 24px;
            background-color: #ffffff;
            border: 1px solid #e2e8f0;
            box-shadow: 0 1px 2px 0 rgba(0, 0, 0, 0.05);
            transition: all 0.3s ease;
        }
        .stTabs [aria-selected="true"] {
            background-color: #eff6ff;
            color: #2563eb !important;
            border-color: #bfdbfe;
            transform: translateY(-2px);
            box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1);
        }
        """
        
    css += """
    /* Common Elements */
    .hero-title {
        font-size: 4.5rem;
        font-weight: 800;
        text-align: center;
        background: linear-gradient(to right, #38bdf8, #818cf8, #c084fc);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin-bottom: 0.5rem;
    }
    .hero-subtitle {
        font-size: 1.2rem;
        text-align: center;
        font-weight: 300;
        max-width: 700px;
        margin: 0 auto 3rem auto;
    }
    
    /* Tags */
    .tag {
        display: inline-block;
        padding: 4px 12px;
        border-radius: 99px;
        font-size: 0.8rem;
        margin-right: 6px;
        margin-bottom: 6px;
        background: rgba(56, 189, 248, 0.1);
        color: #38bdf8;
        border: 1px solid rgba(56, 189, 248, 0.2);
    }

    /* Highlights */
    .highlight-hr {
        background-color: rgba(56, 189, 248, 0.2);
        color: #38bdf8;
        padding: 0 4px;
        border-radius: 4px;
        font-weight: 600;
    }
    .highlight-legal {
        background-color: rgba(251, 191, 36, 0.2);
        color: #fbbf24;
        padding: 0 4px;
        border-radius: 4px;
        font-weight: 600;
    }
    </style>
    """
    return css

# Özel CSS Enjeksiyonu (Futuristic / Glassmorphism)
if 'theme' not in st.session_state:
    st.session_state.theme = "Dark Future"

st.markdown(get_theme_css(st.session_state.theme), unsafe_allow_html=True)

# --- CUSTOM HEADER ---
with st.container():
    c1, c2, c3 = st.columns([2, 4, 1])
    with c1:
        st.markdown("### ⚖️ DocIntel AI")
    with c2:
        if 'status_message' not in st.session_state:
            st.session_state.status_message = "Sistem Hazır"
            
        # Determine colors based on theme
        if st.session_state.theme == "Dark Future":
            status_bg = "rgba(30, 41, 59, 0.5)"
            status_border = "rgba(255,255,255,0.1)"
            status_text = "#94a3b8"
            status_highlight = "#38bdf8"
        else:
            status_bg = "#ffffff"
            status_border = "#e2e8f0"
            status_text = "#64748b"
            status_highlight = "#2563eb"

        # Status bar style
        st.markdown(f"""
        <div style="background-color: {status_bg}; padding: 10px; border-radius: 8px; border: 1px solid {status_border}; text-align: center; color: {status_text}; font-size: 0.9rem; box-shadow: 0 1px 2px 0 rgba(0,0,0,0.05);">
            ℹ️ Durum: <span style="color: {status_highlight}; font-weight: bold;">{st.session_state.status_message}</span>
        </div>
        """, unsafe_allow_html=True)
    with c3:
        # Theme Toggle Button
        current_theme = st.session_state.theme
        if current_theme == "Dark Future":
            if st.button("☀️ Aydınlık", key="theme_toggle", help="Aydınlık moda geç"):
                st.session_state.theme = "Light Professional"
                st.rerun()
        else:
            if st.button("🌙 Karanlık", key="theme_toggle", help="Karanlık moda geç"):
                st.session_state.theme = "Dark Future"
                st.rerun()

# --- 2. BAŞLIK VE NAVİGASYON ---
st.markdown("""
<div style="padding: 4rem 0; text-align: center;">
    <div class="hero-title">Belgelerinizin Gücünü<br>Açığa Çıkarın</div>
    <div class="hero-subtitle">
        İK ve Hukuk Sektörleri için Yapay Zeka Destekli Analiz.<br>
        Yapılandırılmamış verileri yeni nesil işlemeyle eyleme dönüştürülebilir içgörülere dönüştürün.
    </div>
</div>
""", unsafe_allow_html=True)

# Veritabanı Başlatma
if "db_initialized" not in st.session_state:
    init_db()
    st.session_state.db_initialized = True

# --- 3. DOMAIN SEÇİMİ (MOD) ---
# Modern Toggle Tasarımı
if "selected_domain" not in st.session_state:
    st.session_state.selected_domain = "İK / CV Analizi"

st.markdown("<br>", unsafe_allow_html=True)

col_mode_left, col_mode_right = st.columns(2)

with col_mode_left:
    is_cv = st.session_state.selected_domain == "İK / CV Analizi"
    if st.button(
        "👤 İK / CV Analizi", 
        key="btn_mode_cv", 
        use_container_width=True, 
        type="primary" if is_cv else "secondary"
    ):
        st.session_state.selected_domain = "İK / CV Analizi"
        st.rerun()
    
    if is_cv:
        st.markdown("""
        <div style="text-align: center; font-size: 0.8rem; color: #60a5fa; background-color: rgba(59, 130, 246, 0.1); padding: 8px; border-radius: 8px; margin-top: 8px; border: 1px solid rgba(59, 130, 246, 0.2);">
            ✨ <b>Yetenek & Deneyim Motoru</b><br>Özgeçmişleri tarar, teknik yetkinlikleri ve aday profilini çıkarır.
        </div>
        """, unsafe_allow_html=True)

with col_mode_right:
    is_legal = st.session_state.selected_domain == "Hukuk / Sözleşme Analizi"
    if st.button(
        "⚖️ Hukuk / Sözleşme Analizi", 
        key="btn_mode_legal", 
        use_container_width=True, 
        type="primary" if is_legal else "secondary"
    ):
        st.session_state.selected_domain = "Hukuk / Sözleşme Analizi"
        st.rerun()

    if is_legal:
        st.markdown("""
        <div style="text-align: center; font-size: 0.8rem; color: #fbbf24; background-color: rgba(245, 158, 11, 0.1); padding: 8px; border-radius: 8px; margin-top: 8px; border: 1px solid rgba(245, 158, 11, 0.2);">
            ✨ <b>Sözleşme Analiz Motoru</b><br>Tarafları, tarihleri, parasal değerleri ve kritik maddeleri tespit eder.
        </div>
        """, unsafe_allow_html=True)

selected_domain = st.session_state.selected_domain

# Mod'a göre renk ve ikon belirleme
if selected_domain == "İK / CV Analizi":
    theme_color = "blue"
    theme_icon = "👤"
    process_btn_text = "CV'yi Analiz Et"
else:
    theme_color = "orange"
    theme_icon = "⚖️"
    process_btn_text = "Sözleşmeyi İncele"

st.divider()

# --- 4. ANA AKIŞ ---

tab_upload, tab_search = st.tabs([f"{theme_icon} Analiz & Yükleme", "🔍 Akıllı Arama"])

with tab_upload:
    col_upload, col_preview = st.columns([1, 1.5])

    with col_upload:
        # --- GEÇMİŞ ANALİZLERDEN SEÇ ---
        with st.expander("📂 Geçmiş Analizlerden Seç", expanded=False):
            try:
                all_files = get_all_files()
            except Exception:
                all_files = []
                
            if all_files:
                selected_history_file = st.selectbox("Kayıtlı Dökümanlar", all_files, index=None, placeholder="Döküman seçiniz...")
                if selected_history_file:
                    if st.button("Analizi Getir", type="primary", use_container_width=True):
                        st.session_state.status_message = "📂 Veriler getiriliyor..."
                        with st.spinner("Veriler getiriliyor..."):
                            text = get_doc_text(selected_history_file)
                            labels = get_labels(selected_history_file)
                            
                            if text:
                                st.session_state['current_text'] = text
                                st.session_state['current_labels'] = labels
                                st.session_state['current_file'] = selected_history_file
                                
                                if selected_domain == "İK / CV Analizi":
                                    st.session_state['structured_data'] = build_structured_output(text, labels)
                                else:
                                    st.session_state['structured_data'] = build_strict_output(text, labels)
                                
                                st.success("Döküman yüklendi!")
                                st.session_state.status_message = "✅ Döküman Yüklendi"
                                st.rerun()
                            else:
                                st.error("Döküman içeriği bulunamadı.")
            else:
                st.info("Henüz kayıtlı döküman yok.")

        st.markdown(f"### 📤 Döküman Yükle ({selected_domain})")
        uploaded_file = st.file_uploader(
            "PDF, Word veya Görsel dosyasını sürükleyin",
            type=['pdf', 'docx', 'png', 'jpg', 'jpeg'],
            label_visibility="collapsed"
        )

        if uploaded_file:
            st.info(f"Dosya: {uploaded_file.name} ({uploaded_file.size // 1024} KB)")
            
            if st.button(process_btn_text, type="primary", use_container_width=True):
                st.session_state.status_message = "⏳ Döküman işleniyor..."
                with st.spinner("Yapay zeka dökümanı okuyor ve anlamlandırıyor..."):
                    # --- İŞLEME MANTIĞI ---
                    temp_dir = Path("temp_uploads")
                    temp_dir.mkdir(exist_ok=True)
                    file_path = temp_dir / uploaded_file.name
                    
                    with open(file_path, "wb") as f:
                        f.write(uploaded_file.getbuffer())

                    # Metin Çıkarma
                    text = ""
                    try:
                        file_ext = uploaded_file.name.lower().split('.')[-1]
                        if file_ext == 'pdf':
                            text = pdf_to_text(str(file_path))
                        elif file_ext in ['docx', 'doc']:
                            text = docx_to_text(str(file_path))
                        elif file_ext in ['png', 'jpg', 'jpeg']:
                            # Görsel dosyaları için doğrudan stream kullan
                            # Dosya pointer'ını başa al (her ihtimale karşı)
                            uploaded_file.seek(0)
                            text = extract_text_from_image(uploaded_file)
                    except Exception as e:
                        st.error(f"Hata: {e}")
                    
                    if text and len(text) > 10:
                        # Analiz
                        text = normalize(text)
                        rule_out = rule_labels(text)
                        nlp = load_spacy_model()
                        ner_out = ner_labels(text, nlp, create_matcher(nlp)) if nlp else {"custom": {}, "spacy": {}}
                        
                        labels = merge_labels(rule_out, ner_out)
                        labels = filter_empty_labels(labels)
                        
                        # DB Kayıt
                        add_doc(uploaded_file.name, text, labels, domain=selected_domain)
                        
                        # Session State Güncelleme
                        st.session_state['current_text'] = text
                        st.session_state['current_labels'] = labels
                        st.session_state['current_file'] = uploaded_file.name
                        
                        # Mod'a göre yapılandırılmış veri
                        if selected_domain == "İK / CV Analizi":
                            st.session_state['structured_data'] = build_structured_output(text, labels)
                        else:
                            # Hukuk için özel yapı (şimdilik strict output kullanıyoruz ama özelleştirilebilir)
                            st.session_state['structured_data'] = build_strict_output(text, labels)
                            
                        file_path.unlink(missing_ok=True)
                        st.success("Analiz Tamamlandı!")
                        st.session_state.status_message = "✅ Analiz Tamamlandı"
                        st.rerun()
                    else:
                        st.error("Metin çıkarılamadı.")

    # --- SONUÇ GÖSTERİMİ (SAĞ PANEL) ---
    with col_preview:
        if 'current_labels' in st.session_state:
            # Üst Bar: Başlık ve Temizle Butonu
            col_res_header, col_res_btn = st.columns([2, 1])
            with col_res_header:
                st.markdown(f"### � Analiz Sonuçları")
            with col_res_btn:
                if st.button("🗑️ Sonuçları Temizle", type="secondary", use_container_width=True, help="Mevcut analizi siler ve yeni dosya yükleme ekranına döner."):
                    keys_to_clear = ['current_text', 'current_labels', 'current_file', 'structured_data']
                    for key in keys_to_clear:
                        if key in st.session_state:
                            del st.session_state[key]
                    st.rerun()

            data = st.session_state['structured_data']
            labels = st.session_state['current_labels']
            
            # --- İK MODU GÖRÜNÜMÜ ---
            
            # --- İK MODU GÖRÜNÜMÜ ---
            if selected_domain == "İK / CV Analizi":
                # Kart 1: Kişisel Bilgiler
                info = data.get("Kişisel_Bilgiler", [])
                with st.container():
                    st.markdown(f"""
                    <div class="info-card">
                        <div class="card-header">👤 Aday Profili</div>
                        <div class="card-content">
                            {' | '.join(info) if info else "İletişim bilgisi bulunamadı."}
                        </div>
                    </div>
                    """, unsafe_allow_html=True)

                # Kart 2: Yetenekler (Tag Bulutu)
                skills = data.get("Teknik_Beceriler", [])
                if skills:
                    skills_html = "".join([f'<span class="tag tag-blue">{s}</span>' for s in skills])
                    st.markdown(f"""
                    <div class="info-card">
                        <div class="card-header">🛠 Teknik Yetkinlikler</div>
                        <div class="card-content">{skills_html}</div>
                    </div>
                    """, unsafe_allow_html=True)

                # Kart 3: Deneyim
                exp = data.get("Deneyim_ve_Projeler", [])
                if exp:
                    # Modern list structure
                    list_items = "".join([f'<div style="margin-bottom: 12px; padding-left: 12px; border-left: 2px solid rgba(56, 189, 248, 0.4);">{e}</div>' for e in exp])
                    
                    st.markdown(f"""
                    <div class="info-card">
                        <div class="card-header">💼 Deneyim & Projeler</div>
                        <div class="card-content" style="font-size: 0.95rem;">{list_items}</div>
                    </div>
                    """, unsafe_allow_html=True)

            # --- HUKUK MODU GÖRÜNÜMÜ ---
            else:
                # Kart 1: Taraflar
                parties = labels.get("taraf", [])
                with st.container():
                    parties_html = " & ".join(parties) if parties else "Taraf bilgisi tespit edilemedi."
                    st.markdown(f"""
                    <div class="info-card" style="border-left: 4px solid #f59e0b;">
                        <div class="card-header">🤝 Sözleşme Tarafları</div>
                        <div class="card-content">{parties_html}</div>
                    </div>
                    """, unsafe_allow_html=True)

                # Kart 2: Finansal & Tarih
                col_fin, col_date = st.columns(2)
                with col_fin:
                    money = labels.get("para", [])
                    money_str = money[0] if money else "-"
                    st.markdown(f"""
                    <div class="info-card">
                        <div class="card-header">💰 Sözleşme Tutarı</div>
                        <div class="card-content" style="color: #4ade80; font-weight:bold;">{money_str}</div>
                    </div>
                    """, unsafe_allow_html=True)
                with col_date:
                    dates = labels.get("tarih", [])
                    date_str = dates[0] if dates else "-"
                    st.markdown(f"""
                    <div class="info-card">
                        <div class="card-header">📅 İmza / Geçerlilik Tarihi</div>
                        <div class="card-content">{date_str}</div>
                    </div>
                    """, unsafe_allow_html=True)

                # Kart 3: Maddeler (Özet)
                maddeler = labels.get("madde", [])
                if maddeler:
                    maddeler_html = "<br>".join([f"• {m[:60]}..." for m in maddeler[:5]])
                    st.markdown(f"""
                    <div class="info-card">
                        <div class="card-header">📜 Önemli Maddeler (İlk 5)</div>
                        <div class="card-content" style="font-size: 0.9rem;">{maddeler_html}</div>
                    </div>
                    """, unsafe_allow_html=True)

            # --- HIGHLIGHT TEXT VIEWER ---
            with st.expander("📄 Döküman Önizlemesi ve Vurgular", expanded=True):
                raw_text = st.session_state.get('current_text', '')
                
                # Basit Highlight Mantığı
                highlighted_text = html.escape(raw_text)
                
                # Vurgulanacak kelimeleri belirle
                keywords_to_highlight = []
                if selected_domain == "İK / CV Analizi":
                    keywords_to_highlight = data.get("Teknik_Beceriler", []) + data.get("Eğitim_ve_Sertifikalar", [])
                    css_class = "highlight-hr"
                else:
                    keywords_to_highlight = labels.get("taraf", []) + labels.get("para", []) + labels.get("tarih", [])
                    css_class = "highlight-legal"
                
                # Text replacement (Basit implementation - production için daha kompleks regex gerekir)
                # Uzun kelimeler önce işlensin ki kısa olanlar onların içini bozmasın
                keywords_to_highlight = sorted(list(set(keywords_to_highlight)), key=len, reverse=True)
                
                for kw in keywords_to_highlight:
                    if kw and len(kw) >= 1:
                        # Case insensitive replace için basit bir hack
                        # Kelime sınırlarını koru: (?<!\w) ve (?!\w)
                        try:
                            # Regex: Kelime sınırlarını koru ve orijinal metni yakala (group 1)
                            pattern = re.compile(r'(?<!\w)(' + re.escape(kw) + r')(?!\w)', re.IGNORECASE)
                            # Yakalanan orijinal metni span içine al
                            highlighted_text = pattern.sub(f'<span class="{css_class}">\\1</span>', highlighted_text)
                        except Exception:
                            continue
                
                # Dynamic Style based on Theme
                if st.session_state.theme == "Dark Future":
                    preview_style = "background-color: #1e293b; color: #e2e8f0; border: 1px solid #334155;"
                else:
                    preview_style = "background-color: #ffffff; color: #1e293b; border: 1px solid #e2e8f0;"

                st.markdown(f"""
                <div style="{preview_style} padding: 20px; border-radius: 8px; height: 400px; overflow-y: scroll; font-family: monospace; white-space: pre-wrap;">
                    {highlighted_text}
                </div>
                """, unsafe_allow_html=True)

# --- 5. ARAMA TABI (Mevcut yapıyı koru ama stilize et) ---
with tab_search:
    st.markdown("### 🔍 Döküman Arşivi")
    
    col_search_left, col_search_right = st.columns([3, 1])
    
    with col_search_left:
        # Arama modu
        mode = st.radio(
            "Arama Kapsamı",
            options=["Akıllı (önerilen)", "Tam Metin", "Sadece Etiket/Varlık"],
            horizontal=True,
            key="search_mode_radio"
        )

        if mode == "Akıllı (önerilen)":
            search_mode = "smart"
            st.info("💡 **Akıllı Arama:** Hem metin içeriğinde hem de çıkarılan etiketlerde (yetenekler, tarihler, taraflar vb.) arama yapar. En kapsamlı sonuçları verir.")
        elif mode == "Tam Metin":
            search_mode = "text"
            st.info("📝 **Tam Metin:** Sadece dökümanın ham metni içinde arama yapar. Etiketleri dikkate almaz.")
        else:
            search_mode = "entities"
            st.info("🏷️ **Sadece Etiket/Varlık:** Sadece sistemin çıkardığı yapısal verilerde (örn: 'Python', 'Madde 1', 'Şirket A') arama yapar.")

        search_query = st.text_input("Arşivde Ara...", placeholder="Örn: Python bilen, Şirket A sözleşmesi...")
        
        # Domain Filtresi (Otomatik olarak seçili moda göre)
        search_domain = selected_domain
        st.caption(f"🔎 Arama şu kategoride yapılıyor: **{search_domain}**")

        # Belge Filtresi (Opsiyonel)
        try:
            all_files_search = get_all_files()
        except:
            all_files_search = []
            
        selected_file_filter = st.selectbox(
            "Belge Filtresi (Opsiyonel)", 
            options=["Tüm Belgeler"] + all_files_search,
            index=0,
            help="Sadece belirli bir belgede arama yapmak için seçiniz."
        )
        
        file_filter_val = None
        if selected_file_filter != "Tüm Belgeler":
            file_filter_val = selected_file_filter

        if search_query:
            results = search(search_query, mode=search_mode, domain=search_domain, file_filter=file_filter_val)
            if results:
                st.success(f"{len(results)} sonuç bulundu.")
                for file, snippet in results:
                    st.markdown(f"""
                    <div class="info-card">
                        <div class="card-header">📄 {file}</div>
                        <div class="card-content" style="font-size: 0.9rem; color: #cbd5e1;">
                            ...{snippet}...
                        </div>
                    </div>
                    """, unsafe_allow_html=True)
            else:
                st.warning("Sonuç bulunamadı.")

    with col_search_right:
        st.markdown("### ⚙️ Yönetim")
        
        # İstatistikler
        try:
            db_stats = stats()
            
            # Theme based styling for stats card
            if st.session_state.theme == "Dark Future":
                stat_bg = "#1e293b"
                stat_border = "#334155"
                stat_label = "#94a3b8"
                stat_value = "#f8fafc"
            else:
                stat_bg = "#ffffff"
                stat_border = "#e2e8f0"
                stat_label = "#64748b"
                stat_value = "#0f172a"

            st.markdown(f"""
            <div style="background-color: {stat_bg}; padding:10px; border-radius:5px; margin-bottom:10px; border:1px solid {stat_border}; box-shadow: 0 1px 2px 0 rgba(0,0,0,0.05);">
                <div style="font-size:0.8rem; color: {stat_label};">Toplam Belge</div>
                <div style="font-size:1.2rem; font-weight:bold; color: {stat_value};">{db_stats.get('dosya_sayisi', 0)}</div>
            </div>
            """, unsafe_allow_html=True)
        except Exception:
            pass

        if "confirm_clear" not in st.session_state:
            st.session_state.confirm_clear = False

        if not st.session_state.confirm_clear:
            if st.button("🗑️ Veritabanını Temizle", type="primary", use_container_width=True):
                st.session_state.confirm_clear = True
                st.rerun()
        else:
            st.warning("⚠️ Tüm veriler silinecek. Emin misiniz?")
            col_yes, col_no = st.columns(2)
            with col_yes:
                if st.button("✅ Evet, Sil", type="primary", use_container_width=True):
                    clear_db()
                    st.session_state.confirm_clear = False
                    st.toast("Veritabanı başarıyla temizlendi!", icon="✅")
                    st.rerun()
            with col_no:
                if st.button("❌ İptal", type="secondary", use_container_width=True):
                    st.session_state.confirm_clear = False
                    st.rerun()
            
        st.markdown("### 📂 Yüklü Belgeler")
        try:
            all_files = get_all_files()
            if all_files:
                # Scrollable container for files
                with st.container(height=400):
                    for f in all_files:
                        with st.expander(f"📄 {f}", expanded=False):
                            new_name = st.text_input("Yeni İsim", value=f, key=f"rename_input_{f}")
                            c_ren, c_del = st.columns([1, 1])
                            with c_ren:
                                if st.button("Kaydet", key=f"save_{f}"):
                                    if new_name and new_name != f:
                                        if rename_doc(f, new_name):
                                            st.toast(f"Dosya adı değiştirildi: {new_name}")
                                            st.rerun()
                                        else:
                                            st.error("İsim değiştirilemedi (Bu isimde dosya olabilir).")
                            with c_del:
                                if st.button("Sil", key=f"del_{f}", type="primary"):
                                    delete_doc(f)
                                    st.toast(f"{f} silindi.")
                                    st.rerun()
            else:
                st.info("Veritabanı boş.")
        except Exception as e:
            st.error(f"Dosya listesi alınamadı: {e}")

# Footer
st.markdown("""
<div style="text-align: center; margin-top: 3rem; color: #cbd5e1; font-size: 0.8rem;">
    HR & Legal Document Intelligence Platform © 2025<br>
    <span style="font-size: 0.7rem; opacity: 0.8;">Developed by Ömer Eşsiz</span>
</div>
""", unsafe_allow_html=True)

# Force reload

