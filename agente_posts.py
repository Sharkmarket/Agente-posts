"""
Agente Criador de Posts — Interface Streamlit
Gemini 2.0 Flash + Google Search nativo

Instalar:
    pip install google-genai streamlit

Rodar:
    streamlit run agente_posts_app.py
"""

import re
import json
import streamlit as st
from datetime import datetime
from google import genai
from google.genai import types

# ─────────────────────────────────────────────
# CONFIGURAÇÃO
# ─────────────────────────────────────────────
import streamlit as st
API_KEY = st.secrets["GEMINI_API_KEY"]
MODEL   = "gemini-2.5-flash"

REDES = {
    "Instagram":  {"limite": 2200,  "emoji": "📸", "cor": "#E1306C", "estilo": "visual, emojis, hashtags no final, parágrafos curtos"},
    "LinkedIn":   {"limite": 3000,  "emoji": "💼", "cor": "#0077B5", "estilo": "profissional, dados e insights, call-to-action no final"},
    "X/Twitter":  {"limite": 280,   "emoji": "🐦", "cor": "#14171A", "estilo": "direto e impactante, máx 270 chars, 1-2 hashtags"},
    "Facebook":   {"limite": 63206, "emoji": "📘", "cor": "#1877F2", "estilo": "conversacional, termine com pergunta para engajar"},
    "Threads":    {"limite": 500,   "emoji": "🧵", "cor": "#000000", "estilo": "opinativo, casual e conciso"},
}

TONS = [
    "Informativo e envolvente",
    "Educativo e acessível",
    "Engajador e provocativo",
    "Inspiracional",
    "Análise técnica",
]

# ─────────────────────────────────────────────
# CSS — toda a parte visual fica aqui
# ─────────────────────────────────────────────
CSS = """
<style>
/* ── Fonte e fundo geral ── */
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
}

/* ── Header principal ── */
.hero {
    background: linear-gradient(135deg, #1a1a2e 0%, #16213e 50%, #0f3460 100%);
    border-radius: 16px;
    padding: 2rem 2rem 1.5rem;
    margin-bottom: 1.5rem;
    text-align: center;
}
.hero h1 {
    color: #ffffff;
    font-size: 1.8rem;
    font-weight: 600;
    margin: 0 0 0.4rem;
}
.hero p {
    color: #a0aec0;
    font-size: 0.95rem;
    margin: 0;
}

/* ── Card de contexto ── */
.ctx-card {
    background: #1e1b4b;
    border: 1px solid #4c1d95;
    border-radius: 12px;
    padding: 1rem 1.25rem;
    margin-bottom: 1.2rem;
}
.ctx-card .ctx-title {
    color: #a78bfa;
    font-size: 0.78rem;
    font-weight: 600;
    text-transform: uppercase;
    letter-spacing: 0.08em;
    margin-bottom: 0.4rem;
}
.ctx-card .ctx-body {
    color: #c4b5fd;
    font-size: 0.9rem;
    line-height: 1.6;
}

/* ── Card de post ── */
.post-card {
    background: #0d1117;
    border: 1px solid #21262d;
    border-radius: 14px;
    margin-bottom: 1rem;
    overflow: hidden;
}
.post-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 0.65rem 1rem;
    border-bottom: 1px solid #21262d;
}
.net-badge {
    display: flex;
    align-items: center;
    gap: 7px;
    font-size: 0.82rem;
    font-weight: 600;
    color: #e6edf3;
}
.net-dot {
    width: 10px;
    height: 10px;
    border-radius: 50%;
    display: inline-block;
}
.char-count {
    font-size: 0.75rem;
    color: #8b949e;
}
.post-body {
    padding: 1rem;
    color: #e6edf3;
    font-size: 0.9rem;
    line-height: 1.7;
    white-space: pre-wrap;
    word-break: break-word;
}
.hashtag-row {
    padding: 0.5rem 1rem 0.75rem;
    color: #58a6ff;
    font-size: 0.82rem;
}

/* ── Botão gerar (Streamlit override) ── */
div.stButton > button {
    background: linear-gradient(135deg, #7c3aed, #4f46e5) !important;
    color: white !important;
    border: none !important;
    border-radius: 10px !important;
    padding: 0.6rem 2rem !important;
    font-size: 0.95rem !important;
    font-weight: 600 !important;
    width: 100% !important;
    transition: opacity 0.2s !important;
}
div.stButton > button:hover {
    opacity: 0.88 !important;
}

/* ── Spinner ── */
.stSpinner > div {
    border-top-color: #7c3aed !important;
}

/* ── Selectbox e multiselect ── */
div[data-baseweb="select"] {
    border-radius: 10px !important;
}

/* ── Rodapé ── */
.footer {
    text-align: center;
    color: #4a5568;
    font-size: 0.78rem;
    margin-top: 2.5rem;
    padding-top: 1rem;
    border-top: 1px solid #21262d;
}
</style>
"""

# ─────────────────────────────────────────────
# FUNÇÃO DE GERAÇÃO
# ─────────────────────────────────────────────
def gerar_posts(tema, redes_selecionadas, tom, idioma):
    redes_desc = []
    for r in redes_selecionadas:
        info = REDES[r]
        redes_desc.append(
            f"- {r} (máx {info['limite']} chars | estilo: {info['estilo']})"
        )

    prompt = f"""Pesquise na web as informações mais recentes sobre: "{tema}"

Com base no que encontrar, crie posts em {idioma} com tom {tom} para:

{chr(10).join(redes_desc)}

Retorne APENAS JSON válido neste formato (sem markdown, sem texto fora do JSON):
{{
  "summary": "resumo do que foi encontrado em 2-3 frases",
  "posts": [
    {{
      "network": "nome exato da rede",
      "content": "texto completo do post",
      "hashtags": "hashtags separadas por espaço ou string vazia"
    }}
  ]
}}"""

    client = genai.Client(api_key=API_KEY)
    search_tool = types.Tool(google_search=types.GoogleSearch())

    response = client.models.generate_content(
        model=MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            tools=[search_tool],
            temperature=0.7,
        )
    )

    raw   = response.text.strip()
    clean = raw.replace("```json", "").replace("```", "").strip()
    match = re.search(r'\{.*\}', clean, re.DOTALL)
    if not match:
        raise ValueError("Resposta inválida da API. Tente novamente.")

    resultado = json.loads(match.group())

    for post in resultado.get("posts", []):
        post["chars"] = len(post.get("content", "")) + len(post.get("hashtags", ""))

    return resultado

# ─────────────────────────────────────────────
# INTERFACE STREAMLIT
# ─────────────────────────────────────────────
def main():
    # Configuração da página
    st.set_page_config(
        page_title="Agente de Posts",
        page_icon="✨",
        layout="centered",
    )

    # Injeta o CSS
    st.markdown(CSS, unsafe_allow_html=True)

    # ── Hero header ──
    st.markdown("""
    <div class="hero">
        <h1>✨ Agente Criador de Posts</h1>
        <p>Digite o tema do dia · escolha as redes · gere posts completos com IA</p>
    </div>
    """, unsafe_allow_html=True)

    # ── Formulário ──
    tema = st.text_input(
        "📌 Tema ou hashtag do dia",
        placeholder="Ex: #CZonBNBInterview, Bitcoin ETF, IA no mercado...",
    )

    col1, col2 = st.columns(2)
    with col1:
        tom = st.selectbox("🎙️ Tom dos posts", TONS)
    with col2:
        idioma = st.selectbox("🌐 Idioma", ["Português", "Inglês", "Espanhol"])

    redes_selecionadas = st.multiselect(
        "📲 Redes sociais",
        options=list(REDES.keys()),
        default=["Instagram", "LinkedIn", "X/Twitter"],
    )

    st.write("")  # espaço
    gerar = st.button("🚀 Gerar posts agora")

    # ── Geração ──
    if gerar:
        if not tema.strip():
            st.warning("Digite o tema do dia antes de gerar!")
            return
        if not redes_selecionadas:
            st.warning("Selecione ao menos uma rede social!")
            return

        with st.spinner(f"🔍 Pesquisando sobre **{tema}** e gerando posts..."):
            try:
                resultado = gerar_posts(tema, redes_selecionadas, tom, idioma)
            except Exception as e:
                st.error(f"Erro ao gerar posts: {e}")
                return

        st.success("✅ Posts gerados com sucesso!")
        st.write("")

        # ── Card de contexto ──
        st.markdown(f"""
        <div class="ctx-card">
            <div class="ctx-title">📋 Contexto pesquisado — {tema}</div>
            <div class="ctx-body">{resultado.get("summary", "")}</div>
        </div>
        """, unsafe_allow_html=True)

        # ── Cards dos posts ──
        for post in resultado.get("posts", []):
            rede   = post.get("network", "")
            conteudo = post.get("content", "")
            hashtags = post.get("hashtags", "")
            chars  = post.get("chars", len(conteudo))
            limite = REDES.get(rede, {}).get("limite", 2200)
            cor    = REDES.get(rede, {}).get("cor", "#888")
            emoji  = REDES.get(rede, {}).get("emoji", "🌐")

            # Texto completo para copiar
            texto_completo = conteudo
            if hashtags:
                texto_completo += f"\n\n{hashtags}"

            st.markdown(f"""
            <div class="post-card">
                <div class="post-header">
                    <span class="net-badge">
                        <span class="net-dot" style="background:{cor}"></span>
                        {emoji} {rede}
                    </span>
                    <span class="char-count">{chars} / {limite} caracteres</span>
                </div>
                <div class="post-body">{conteudo}</div>
                {"<div class='hashtag-row'>" + hashtags + "</div>" if hashtags else ""}
            </div>
            """, unsafe_allow_html=True)

            # Botão copiar nativo do Streamlit
            st.code(texto_completo, language=None)
            st.write("")

        # ── Rodapé ──
        st.markdown(f"""
        <div class="footer">
            Gerado em {datetime.now().strftime('%d/%m/%Y às %H:%M')} · 
            Gemini 2.0 Flash + Google Search
        </div>
        """, unsafe_allow_html=True)

# ─────────────────────────────────────────────
if __name__ == "__main__":
    main()