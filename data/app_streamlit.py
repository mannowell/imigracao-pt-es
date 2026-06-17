#!/usr/bin/env python3
"""
Imigração PT/ES 2026 - Versão Web Streamlit
============================================
Aplicação web interativa para planejamento de imigração.
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from pathlib import Path
import json
from dataclasses import dataclass
from typing import Dict, List
from datetime import datetime
import csv

# ============ CONFIGURAÇÃO DA PÁGINA ============
st.set_page_config(
    page_title="🇵🇹🇪🇸 Imigração PT/ES 2026",
    page_icon="🌍",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ============ CSS PERSONALIZADO ============
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1E88E5;
        text-align: center;
        margin-bottom: 2rem;
    }
    .stProgress > div > div > div > div {
        background-color: #1E88E5;
    }
    .task-done {
        text-decoration: line-through;
        opacity: 0.6;
    }
</style>
""", unsafe_allow_html=True)

# ============ CONSTANTES ============
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)
PROGRESSO_FILE = DATA_DIR / "progresso_streamlit.json"

CIDADES_PT = ["Lisboa", "Porto", "Braga", "Faro", "Coimbra", "Leiria"]
CIDADES_ES = ["Madrid", "Barcelona", "Valencia", "Sevilha"]
TODAS_CIDADES = CIDADES_PT + CIDADES_ES

# ============ CLASSES DE DADOS ============
@dataclass
class Familia:
    adultos: int = 2
    criancas: int = 0
    idosos: int = 0

    @property
    def total_pessoas(self) -> int:
        return self.adultos + self.criancas + self.idosos

# ============ CARREGAMENTO DE DADOS ============
@st.cache_data
def carregar_dados_csv(csv_path: str) -> pd.DataFrame:
    """Carrega o CSV principal com cache."""
    try:
        return pd.read_csv(csv_path, encoding='utf-8')
    except FileNotFoundError:
        st.error(f"❌ CSV não encontrado: {csv_path}")
        st.stop()

def ler_csv_checklist_tolerante(caminho: Path) -> pd.DataFrame:
    """
    Lê CSV de checklist tolerando campos com vírgulas não escapadas.
    Corrige automaticamente linhas com mais campos que o esperado,
    juntando campos extras no campo 'Item'.
    """
    linhas_corrigidas = []
    linhas_corrigidas_count = 0
    
    with open(caminho, 'r', encoding='utf-8') as f:
        reader = csv.reader(f)
        headers = next(reader)
        num_cols = len(headers)
        linhas_corrigidas.append(headers)
        
        for row in reader:
            if not any(cell.strip() for cell in row):  # Pula linhas vazias
                continue
            if len(row) > num_cols:
                excesso = len(row) - num_cols
                # Juntar campos extras no campo Item (índice 1)
                item_partes = row[1:2+excesso]
                item_corrigido = ','.join(item_partes)
                row_corrigido = [row[0], item_corrigido] + row[2+excesso:]
                linhas_corrigidas.append(row_corrigido)
                linhas_corrigidas_count += 1
            else:
                linhas_corrigidas.append(row)
    
    if linhas_corrigidas_count > 0:
        st.info(f"🔧 {linhas_corrigidas_count} linha(s) com formatação irregular foram corrigidas automaticamente em {caminho.name}")
    
    return pd.DataFrame(linhas_corrigidas[1:], columns=linhas_corrigidas[0])

def ler_csv_checklist_tolerante(caminho: Path) -> pd.DataFrame:
    """
    Lê CSV de checklist tolerando campos com vírgulas não escapadas.
    Corrige automaticamente linhas com mais campos que o esperado,
    juntando campos extras no campo 'Item'.
    """
    linhas_corrigidas = []
    linhas_corrigidas_count = 0
    
    with open(caminho, 'r', encoding='utf-8') as f:
        reader = csv.reader(f)
        headers = next(reader)
        num_cols = len(headers)
        linhas_corrigidas.append(headers)
        
        for row in reader:
            if not any(cell.strip() for cell in row):  # Pula linhas vazias
                continue
            if len(row) > num_cols:
                excesso = len(row) - num_cols
                # Juntar campos extras no campo Item (índice 1)
                item_partes = row[1:2+excesso]
                item_corrigido = ','.join(item_partes)
                row_corrigido = [row[0], item_corrigido] + row[2+excesso:]
                linhas_corrigidas.append(row_corrigido)
                linhas_corrigidas_count += 1
            else:
                linhas_corrigidas.append(row)
    
    if linhas_corrigidas_count > 0:
        st.info(f"🔧 {linhas_corrigidas_count} linha(s) com formatação irregular foram corrigidas automaticamente em {caminho.name}")
    
    return pd.DataFrame(linhas_corrigidas[1:], columns=linhas_corrigidas[0])

def carregar_checklist(fase: str) -> pd.DataFrame:
    """Carrega CSV de checklist específico com parser tolerante."""
    arquivos = {
        'pre_partida': BASE_DIR / "pre_partida_60_dias.csv",
        'primeira_semana': BASE_DIR / "primeira_semana_pt.csv",
        'primeiro_mes': BASE_DIR / "primeiro_mes_pt.csv"
    }
    caminho = arquivos.get(fase)
    if caminho and caminho.exists():
        try:
            # USAR O PARSER TOLERANTE AQUI (não pd.read_csv direto!)
            df = ler_csv_checklist_tolerante(caminho)
            
            # Verificar colunas essenciais
            colunas_essenciais = ['Categoria', 'Item', 'Obrigatorio']
            colunas_faltando = [c for c in colunas_essenciais if c not in df.columns]
            if colunas_faltando:
                st.warning(f"⚠️ Colunas faltando em {caminho.name}: {colunas_faltando}")
                return pd.DataFrame()
            
            return df
        except Exception as e:
            st.error(f"❌ Erro ao carregar {caminho.name}: {e}")
            return pd.DataFrame()
    return pd.DataFrame()

def carregar_progresso() -> Dict:
    """Carrega progresso salvo dos checklists."""
    if PROGRESSO_FILE.exists():
        try:
            with open(PROGRESSO_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except:
            return {}
    return {}

def salvar_progresso(progresso: Dict):
    """Salva progresso dos checklists."""
    with open(PROGRESSO_FILE, 'w', encoding='utf-8') as f:
        json.dump(progresso, f, ensure_ascii=False, indent=2)

# ============ CÁLCULOS ============
def calcular_custos_mensais(df: pd.DataFrame, cidade: str, familia: Familia, 
                           tipo_aluguel: str, estilo_vida: str) -> Dict:
    """Calcula custos mensais para uma cidade específica."""
    
    multiplicadores = {
        'Econômico': {'utilidades': 0.8, 'alimentacao': 0.8, 'lazer': 0.5, 'transporte': 0.7},
        'Médio': {'utilidades': 1.0, 'alimentacao': 1.0, 'lazer': 1.0, 'transporte': 1.0},
        'Conforto': {'utilidades': 1.2, 'alimentacao': 1.3, 'lazer': 1.8, 'transporte': 1.3}
    }
    m = multiplicadores.get(estilo_vida, multiplicadores['Médio'])
    
    aluguel_map = {
        'T1 Centro': 'Aluguel T1 Centro',
        'T1 Fora Centro': 'Aluguel T1 Fora Centro',
        'T3 Centro': 'Aluguel T3 Centro',
        'T3 Fora Centro': 'Aluguel T3 Fora Centro'
    }
    
    def get_valor(item: str) -> float:
        row = df[df['Item'] == item]
        if not row.empty and cidade in row.columns:
            val = row[cidade].values[0]
            try:
                return float(val) if str(val) not in ('Sim', 'Não', '') else 0.0
            except (ValueError, TypeError):
                return 0.0
        return 0.0
    
    aluguel = get_valor(aluguel_map.get(tipo_aluguel, 'Aluguel T3 Centro'))
    energia_gas = get_valor('Energia + Gas') * m['utilidades']
    agua = get_valor('Agua') * m['utilidades']
    internet = get_valor('Internet TV Telefone') * m['utilidades']
    
    if familia.adultos == 1 and familia.criancas == 0:
        base_ali = get_valor('Supermercado Solteiro')
    else:
        base_ali = get_valor('Supermercado Casal')
    alimentacao = base_ali * m['alimentacao'] * (1 + 0.4 * familia.criancas)
    
    passe_muni = get_valor('Passe Municipal')
    passe_metro = get_valor('Passe Metropolitano')
    passe = passe_metro if passe_metro > 0 else passe_muni
    
    if familia.total_pessoas <= 1:
        transporte = passe
    elif familia.total_pessoas == 2:
        transporte = passe * 2
    else:
        teto_familia = get_valor('Passe Familia Teto')
        if teto_familia > 0:
            transporte = min(passe * familia.adultos, teto_familia)
        else:
            transporte = passe * familia.adultos
    transporte *= m['transporte']
    
    seguro_individual = get_valor('Seguro Privado Pessoa')
    seguro_familiar = get_valor('Seguro Familiar')
    if familia.total_pessoas <= 2:
        saude = seguro_individual * familia.adultos
    else:
        saude = seguro_familiar if seguro_familiar > 0 else (seguro_individual * familia.total_pessoas)
    
    if familia.adultos == 1:
        base_lazer = get_valor('Lazer Solteiro')
    else:
        base_lazer = get_valor('Lazer Casal')
    lazer = base_lazer * m['lazer'] * (1 + 0.2 * familia.criancas)
    
    educacao = 0
    if familia.criancas > 0:
        creche = get_valor('Creche Privada')
        educacao = creche * familia.criancas
    
    total = sum([aluguel, energia_gas, agua, internet, alimentacao, 
                 transporte, saude, lazer, educacao])
    
    return {
        'Aluguel': aluguel,
        'Energia + Gás': energia_gas,
        'Água': agua,
        'Internet/TV': internet,
        'Alimentação': alimentacao,
        'Transporte': transporte,
        'Saúde/Seguro': saude,
        'Lazer': lazer,
        'Educação': educacao,
        'TOTAL': total
    }

def calcular_renda_d7(df: pd.DataFrame, familia: Familia) -> Dict:
    """Calcula requisitos financeiros do visto D7."""
    def get_valor(item: str) -> float:
        row = df[df['Item'] == item]
        if not row.empty:
            try:
                return float(row['Lisboa'].values[0])
            except (ValueError, TypeError, IndexError):
                return 0.0
        return 0.0
    
    titular = get_valor('Renda Minima Titular')
    conjuge = get_valor('Renda Minima Conjuge')
    filho = get_valor('Renda Minima Filho')
    
    renda_mensal = titular
    if familia.adultos >= 2:
        renda_mensal += conjuge * (familia.adultos - 1)
    renda_mensal += filho * familia.criancas
    
    return {
        'renda_mensal': renda_mensal,
        'reserva_12meses': renda_mensal * 12,
        'titular': titular,
        'conjuge': conjuge,
        'filho': filho
    }

# ============ RENDERIZAÇÃO DE CHECKLIST ============
def renderizar_checklist(fase: str, checklist_df: pd.DataFrame, agrupar_por_dia: bool = False):
    """Renderiza checklist interativo com progresso."""
    progresso = carregar_progresso()
    
    # Calcular progresso usando índices reais do DataFrame
    indices = checklist_df.index.tolist()
    total_itens = len(indices)
    itens_concluidos = sum(1 for idx in indices 
                          if progresso.get(f'{fase}_{idx}', False))
    pct_progresso = (itens_concluidos / total_itens * 100) if total_itens > 0 else 0
    
    # Barra de progresso
    st.progress(pct_progresso / 100)
    col1, col2, col3 = st.columns([2, 1, 1])
    with col1:
        st.write(f"**Progresso:** {itens_concluidos}/{total_itens} itens concluídos")
    with col2:
        st.metric("Conclusão", f"{pct_progresso:.0f}%")
    with col3:
        if st.button("🔄 Resetar", key=f"reset_{fase}"):
            for idx in indices:
                key = f'{fase}_{idx}'
                if key in progresso:
                    del progresso[key]
            salvar_progresso(progresso)
            st.rerun()
    
    st.divider()
    
    if agrupar_por_dia and 'Dia' in checklist_df.columns:
        # Agrupar por dia
        for dia in sorted(checklist_df['Dia'].unique(), key=lambda x: str(x)):
            st.subheader(f"📅 {dia}")
            itens_dia = checklist_df[checklist_df['Dia'] == dia]
            
            for idx, row in itens_dia.iterrows():
                renderizar_item_checklist(fase, idx, row, progresso)
            
            st.divider()
    else:
        # Agrupar por categoria
        if 'Categoria' in checklist_df.columns:
            for categoria in checklist_df['Categoria'].unique():
                st.subheader(f"📋 {categoria}")
                itens_cat = checklist_df[checklist_df['Categoria'] == categoria]
                
                for idx, row in itens_cat.iterrows():
                    renderizar_item_checklist(fase, idx, row, progresso)
                
                st.divider()
        else:
            for idx, row in checklist_df.iterrows():
                renderizar_item_checklist(fase, idx, row, progresso)

def renderizar_item_checklist(fase: str, idx, row: pd.Series, progresso: Dict):
    """Renderiza um item individual do checklist."""
    key = f'{fase}_{idx}'
    checked = progresso.get(key, False)
    
    col1, col2 = st.columns([0.3, 9])
    
    with col1:
        novo_check = st.checkbox(
            "", 
            value=checked, 
            key=key,
            label_visibility="collapsed"
        )
        if novo_check != checked:
            progresso[key] = novo_check
            salvar_progresso(progresso)
            st.rerun()
    
    with col2:
        obrigatorio = str(row.get('Obrigatorio', 'Não'))
        if obrigatorio == 'Sim':
            badge = "🔴"
        elif obrigatorio in ('Condicional', 'Importante'):
            badge = "🟠"
        else:
            badge = "⚪"
        
        item_texto = f"{badge} **{row['Item']}**"
        if checked:
            st.markdown(f"~~{item_texto}~~", unsafe_allow_html=True)
        else:
            st.markdown(item_texto, unsafe_allow_html=True)
        
        # Observações
        obs = row.get('Observacoes', '')
        if pd.notna(obs) and str(obs).strip():
            st.caption(f"💡 {obs}")

# ============ INTERFACE ============
def main():
    st.markdown('<h1 class="main-header">🇵🇹🇪🇸 Imigração PT/ES 2026</h1>', 
                unsafe_allow_html=True)
    st.markdown("### Planejamento Completo de Custo de Vida e Checklists")
    st.divider()
    
    csv_path = BASE_DIR / "calculadora-csv-template.csv"
    df = carregar_dados_csv(str(csv_path))
    
    row_eur = df[df['Item'] == 'EUR_BRL']
    eur_brl = float(row_eur['Lisboa'].values[0]) if not row_eur.empty else 5.90
    
    with st.sidebar:
        st.header("👨‍👩‍ Composição Familiar")
        
        adultos = st.number_input("Adultos", min_value=1, max_value=10, value=2)
        criancas = st.number_input("Crianças", min_value=0, max_value=10, value=0)
        idosos = st.number_input("Idosos", min_value=0, max_value=5, value=0)
        
        familia = Familia(adultos=adultos, criancas=criancas, idosos=idosos)
        
        st.divider()
        st.header("🏠 Perfil de Moradia")
        
        tipo_aluguel = st.selectbox(
            "Tipo de Imóvel",
            ["T1 Centro", "T1 Fora Centro", "T3 Centro", "T3 Fora Centro"],
            index=2
        )
        
        estilo_vida = st.selectbox(
            "Estilo de Vida",
            ["Econômico", "Médio", "Conforto"],
            index=1
        )
        
        st.divider()
        
        st.info(f"""
        **Resumo da Família:**
        - 👥 Total: {familia.total_pessoas} pessoa(s)
        - 🏠 Aluguel: {tipo_aluguel}
        - 💫 Estilo: {estilo_vida}
        """)
    
    tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
        "💶 Calculadora",
        "✈️ Pré-Partida",
        "📅 1ª Semana",
        "🗓️ 1º Mês",
        "ℹ️ Visto D7",
        "📊 Comparativo"
    ])
    
    # ========== TAB 1: CALCULADORA ==========
    with tab1:
        st.header("💶 Calculadora de Custos Mensais")
        
        col1, col2 = st.columns([3, 1])
        with col1:
            cidade_selecionada = st.selectbox(
                "Selecione a cidade:",
                TODAS_CIDADES,
                index=0
            )
        with col2:
            pais_cidade = "🇵🇹 Portugal" if cidade_selecionada in CIDADES_PT else "🇪🇸 Espanha"
            st.metric("País", pais_cidade)
        
        custos = calcular_custos_mensais(df, cidade_selecionada, familia, 
                                        tipo_aluguel, estilo_vida)
        
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("💰 Total Mensal", f"€{custos['TOTAL']:,.2f}")
        with col2:
            st.metric("💵 Em Reais", f"R${custos['TOTAL']*eur_brl:,.2f}")
        with col3:
            st.metric("🏠 Aluguel", f"€{custos['Aluguel']:,.0f}")
        with col4:
            st.metric("🛒 Alimentação", f"€{custos['Alimentação']:,.0f}")
        
        st.divider()
        
        col1, col2 = st.columns([2, 1])
        
        with col1:
            st.subheader("📊 Distribuição de Custos")
            
            df_custos = pd.DataFrame({
                'Categoria': list(custos.keys())[:-1],
                'Valor (€)': list(custos.values())[:-1]
            })
            df_custos = df_custos[df_custos['Valor (€)'] > 0]
            
            fig_pizza = px.pie(
                df_custos,
                values='Valor (€)',
                names='Categoria',
                hole=0.4,
                color_discrete_sequence=px.colors.qualitative.Pastel
            )
            fig_pizza.update_traces(textposition='inside', textinfo='percent+label')
            fig_pizza.update_layout(height=400)
            st.plotly_chart(fig_pizza, width='stretch')
        
        with col2:
            st.subheader("💰 Detalhamento")
            
            for categoria, valor in custos.items():
                if categoria != 'TOTAL' and valor > 0:
                    pct = (valor / custos['TOTAL']) * 100 if custos['TOTAL'] > 0 else 0
                    st.write(f"**{categoria}:**")
                    st.write(f"€{valor:,.2f} ({pct:.1f}%)")
        
        st.divider()
        st.subheader("📈 Comparativo Visual por Categoria")
        fig_barras = go.Figure()
        categorias = [k for k in custos.keys() if k != 'TOTAL' and custos[k] > 0]
        valores = [custos[k] for k in categorias]
        
        fig_barras.add_trace(go.Bar(
            y=categorias,
            x=valores,
            orientation='h',
            marker=dict(
                color=['#1E88E5', '#43A047', '#FB8C00', '#8E24AA', 
                       '#E53935', '#00ACC1', '#FDD835', '#78909C', '#5C6BC0'][:len(categorias)],
                line=dict(color='white', width=1)
            ),
            text=[f"€{v:,.0f}" for v in valores],
            textposition='outside'
        ))
        fig_barras.update_layout(
            xaxis_title="Valor (€)",
            height=400,
            showlegend=False,
            margin=dict(l=150)
        )
        st.plotly_chart(fig_barras, width='stretch')
    
    # ========== TAB 2: CHECKLIST PRÉ-PARTIDA ==========
    with tab2:
        st.header("✈️ Checklist Pré-Partida (60 dias antes)")
        st.markdown("Marque as tarefas conforme for concluindo. O progresso é salvo automaticamente.")
        st.markdown("**Legenda:** 🔴 Obrigatório | 🟠 Condicional/Importante | ⚪ Opcional")
        
        checklist_df = carregar_checklist('pre_partida')
        if not checklist_df.empty:
            renderizar_checklist('pre_partida', checklist_df, agrupar_por_dia=False)
        else:
            st.warning("⚠️ Arquivo pré_partida_60_dias.csv não encontrado ou vazio.")
    
    # ========== TAB 3: CHECKLIST 1ª SEMANA ==========
    with tab3:
        st.header("📅 Checklist 1ª Semana em Portugal")
        st.markdown("Tarefas organizadas por dia após a chegada.")
        st.markdown("**Legenda:** 🔴 Obrigatório | 🟠 Condicional | ⚪ Opcional")
        
        checklist_df = carregar_checklist('primeira_semana')
        if not checklist_df.empty:
            renderizar_checklist('primeira_semana', checklist_df, agrupar_por_dia=True)
        else:
            st.warning("⚠️ Arquivo primeira_semana_pt.csv não encontrado ou vazio.")
    
    # ========== TAB 4: CHECKLIST 1º MÊS ==========
    with tab4:
        st.header("🗓️ Checklist 1º Mês em Portugal")
        st.markdown("Tarefas para o primeiro mês de residência.")
        st.markdown("**Legenda:** 🔴 Obrigatório | 🟠 Condicional/Importante | ⚪ Opcional")
        
        checklist_df = carregar_checklist('primeiro_mes')
        if not checklist_df.empty:
            renderizar_checklist('primeiro_mes', checklist_df, agrupar_por_dia=True)
        else:
            st.warning("⚠️ Arquivo primeiro_mes_pt.csv não encontrado ou vazio.")
    
    # ========== TAB 5: VISTO D7 ==========
    with tab5:
        st.header("ℹ️ Informações sobre Visto D7 - Portugal")
        
        d7_info = calcular_renda_d7(df, familia)
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("💰 Renda Mínima Mensal", f"€{d7_info['renda_mensal']:,.2f}")
        with col2:
            st.metric("🏦 Reserva 12 Meses", f"€{d7_info['reserva_12meses']:,.2f}")
        with col3:
            st.metric("💱 Cotação EUR/BRL", f"R$ {eur_brl:.2f}")
        
        st.divider()
        
        st.subheader("📋 Requisitos Financeiros Detalhados")
        
        col1, col2 = st.columns(2)
        with col1:
            st.info(f"""
            **Titular:** €{d7_info['titular']:,.2f}/mês (100% SMN)
            
            **Cônjuge:** €{d7_info['conjuge']:,.2f}/mês (50% SMN)
            
            **Cada Filho:** €{d7_info['filho']:,.2f}/mês (30% SMN)
            """)
        
        with col2:
            st.success(f"""
            **Total Mensal:** €{d7_info['renda_mensal']:,.2f}
            
            **Reserva Anual:** €{d7_info['reserva_12meses']:,.2f}
            
            **Em Reais:** R${d7_info['reserva_12meses']*eur_brl:,.2f}
            """)
        
        st.divider()
        
        # Dados extras do CSV
        col1, col2, col3 = st.columns(3)
        with col1:
            salario_min = float(df[df['Item'] == 'Salario Minimo']['Lisboa'].values[0])
            st.metric("💼 Salário Mínimo PT", f"€{salario_min:,.0f}")
        with col2:
            salario_med = float(df[df['Item'] == 'Salario Medio']['Lisboa'].values[0])
            st.metric("📊 Salário Médio PT", f"€{salario_med:,.0f}")
        with col3:
            try:
                taxa_vfs = float(df[df['Item'] == 'Taxa Total BRL']['Lisboa'].values[0])
                st.metric("📋 Taxa Visto (com VFS)", f"R$ {taxa_vfs:,.2f}")
            except:
                pass
        
        st.divider()
        
        st.subheader("💡 Dicas Importantes")
        
        dicas = [
            "✅ Abrir conta bancária PT antes de viajar (Wise, Bordr, e-Residence)",
            "✅ Traduzir e apostilar todos os documentos no Brasil",
            "✅ Antecedentes criminais com menos de 90 dias",
            "✅ Seguro viagem com cobertura mínima €30.000",
            "✅ Agendar AIMA IMEDIATAMENTE após chegada (aima.gov.pt)",
            "✅ Trocar CNH em até 185 dias após emissão da AR"
        ]
        
        for dica in dicas:
            st.write(dica)
        
        st.divider()
        
        st.subheader("🔗 Links Úteis")
        st.markdown("""
        - **AIMA:** https://aima.gov.pt
        - **Portal das Finanças:** https://www.portaldasfinancas.gov.pt
        - **Segurança Social:** https://www.seg-social.pt
        - **SNS:** https://www.sns.gov.pt
        """)
    
    # ========== TAB 6: COMPARATIVO ==========
    with tab6:
        st.header("📊 Comparativo entre Cidades")
        
        resultados = []
        for cidade in TODAS_CIDADES:
            custos = calcular_custos_mensais(df, cidade, familia, tipo_aluguel, estilo_vida)
            pais = "🇵🇹 Portugal" if cidade in CIDADES_PT else "🇪🇸 Espanha"
            resultados.append({
                'Cidade': cidade,
                'País': pais,
                'Total (€)': custos['TOTAL'],
                'Total (R$)': custos['TOTAL'] * eur_brl,
                'Aluguel': custos['Aluguel'],
                'Alimentação': custos['Alimentação'],
                'Transporte': custos['Transporte']
            })
        
        df_resultados = pd.DataFrame(resultados)
        df_resultados = df_resultados.sort_values('Total (€)')
        
        st.subheader("🏆 Ranking de Cidades (mais baratas primeiro)")
        st.dataframe(
            df_resultados[['Cidade', 'País', 'Total (€)', 'Total (R$)', 'Aluguel', 'Alimentação']],
            width='stretch',
            hide_index=True
        )
        
        st.divider()
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("📈 Custo Total por Cidade")
            fig_total = px.bar(
                df_resultados,
                x='Cidade',
                y='Total (€)',
                color='País',
                title='Custo Mensal Total (€)',
                color_discrete_map={'🇵🇹 Portugal': '#1E88E5', '🇪🇸 Espanha': '#E53935'}
            )
            fig_total.update_layout(height=400, showlegend=False)
            st.plotly_chart(fig_total, width='stretch')
        
        with col2:
            st.subheader("🏠 Custo de Aluguel por Cidade")
            fig_aluguel = px.bar(
                df_resultados,
                x='Cidade',
                y='Aluguel',
                color='País',
                title=f'Aluguel {tipo_aluguel} (€)',
                color_discrete_map={'🇵🇹 Portugal': '#43A047', '🇪🇸 Espanha': '#FB8C00'}
            )
            fig_aluguel.update_layout(height=400, showlegend=False)
            st.plotly_chart(fig_aluguel, width='stretch')
        
        st.divider()
        st.subheader("💾 Exportar Dados")
        
        json_data = {
            'familia': {
                'adultos': familia.adultos,
                'criancas': familia.criancas,
                'idosos': familia.idosos
            },
            'perfil': {
                'aluguel': tipo_aluguel,
                'estilo': estilo_vida
            },
            'cotacao_eur_brl': eur_brl,
            'data_calculo': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'resultados': resultados
        }
        
        json_str = json.dumps(json_data, ensure_ascii=False, indent=2)
        
        st.download_button(
            label="📥 Download JSON Completo",
            data=json_str,
            file_name=f"comparativo_imigracao_{datetime.now().strftime('%Y%m%d')}.json",
            mime="application/json"
        )

if __name__ == "__main__":
    main()