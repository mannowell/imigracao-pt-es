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
    .metric-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 1rem;
        border-radius: 10px;
        color: white;
        text-align: center;
    }
    .stProgress > div > div > div > div {
        background-color: #1E88E5;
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
        return pd.read_csv(csv_path)
    except FileNotFoundError:
        st.error(f"❌ CSV não encontrado: {csv_path}")
        st.stop()

def carregar_checklist(fase: str) -> pd.DataFrame:
    """Carrega CSV de checklist específico."""
    arquivos = {
        'pre_partida': BASE_DIR / "pre_partida_60_dias.csv",
        'primeira_semana': BASE_DIR / "primeira_semana_pt.csv",
        'primeiro_mes': BASE_DIR / "primeiro_mes_pt.csv"
    }
    caminho = arquivos.get(fase)
    if caminho and caminho.exists():
        return pd.read_csv(caminho)
    return pd.DataFrame()

def carregar_progresso() -> Dict:
    """Carrega progresso salvo dos checklists."""
    if PROGRESSO_FILE.exists():
        with open(PROGRESSO_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {}

def salvar_progresso(progresso: Dict):
    """Salva progresso dos checklists."""
    with open(PROGRESSO_FILE, 'w', encoding='utf-8') as f:
        json.dump(progresso, f, ensure_ascii=False, indent=2)

# ============ CÁLCULOS ============
def calcular_custos_mensais(df: pd.DataFrame, cidade: str, familia: Familia, 
                           tipo_aluguel: str, estilo_vida: str) -> Dict:
    """Calcula custos mensais para uma cidade específica."""
    
    # Fatores de estilo de vida
    multiplicadores = {
        'Econômico': {'utilidades': 0.8, 'alimentacao': 0.8, 'lazer': 0.5, 'transporte': 0.7},
        'Médio': {'utilidades': 1.0, 'alimentacao': 1.0, 'lazer': 1.0, 'transporte': 1.0},
        'Conforto': {'utilidades': 1.2, 'alimentacao': 1.3, 'lazer': 1.8, 'transporte': 1.3}
    }
    m = multiplicadores.get(estilo_vida, multiplicadores['Médio'])
    
    # Mapeamento de tipos de aluguel
    aluguel_map = {
        'T1 Centro': 'Aluguel T1 Centro',
        'T1 Fora Centro': 'Aluguel T1 Fora Centro',
        'T3 Centro': 'Aluguel T3 Centro',
        'T3 Fora Centro': 'Aluguel T3 Fora Centro'
    }
    
    def get_valor(item: str) -> float:
        row = df[df['Item'] == item]
        if not row.empty:
            val = row[cidade].values[0]
            try:
                return float(val) if val not in ('Sim', 'Não', '') else 0.0
            except (ValueError, TypeError):
                return 0.0
        return 0.0
    
    # Calcular cada categoria
    aluguel = get_valor(aluguel_map.get(tipo_aluguel, 'Aluguel T3 Centro'))
    energia_gas = get_valor('Energia + Gás') * m['utilidades']
    agua = get_valor('Água') * m['utilidades']
    internet = get_valor('Internet/TV') * m['utilidades']
    
    # Alimentação
    if familia.adultos == 1 and familia.criancas == 0:
        base_ali = get_valor('Supermercado Solteiro')
    else:
        base_ali = get_valor('Supermercado Casal')
    alimentacao = base_ali * m['alimentacao'] * (1 + 0.4 * familia.criancas)
    
    # Transporte
    passe_muni = get_valor('Passe Municipal')
    passe_metro = get_valor('Passe Metropolitano')
    passe = passe_metro if passe_metro > 0 else passe_muni
    
    if familia.total_pessoas <= 1:
        transporte = passe
    elif familia.total_pessoas == 2:
        transporte = passe * 2
    else:
        teto_familia = get_valor('Passe Familia Teto')
        transporte = min(passe * familia.adultos, teto_familia) if teto_familia > 0 else passe * familia.adultos
    transporte *= m['transporte']
    
    # Saúde
    seguro_individual = get_valor('Seguro Privado Pessoa')
    seguro_familiar = get_valor('Seguro Familiar')
    if familia.total_pessoas <= 2:
        saude = seguro_individual * familia.adultos
    else:
        saude = seguro_familiar if seguro_familiar > 0 else (seguro_individual * familia.total_pessoas)
    
    # Lazer
    if familia.adultos == 1:
        base_lazer = get_valor('Lazer Solteiro')
    else:
        base_lazer = get_valor('Lazer Casal')
    lazer = base_lazer * m['lazer'] * (1 + 0.2 * familia.criancas)
    
    # Educação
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
            except (ValueError, TypeError):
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

# ============ INTERFACE ============
def main():
    # Header
    st.markdown('<h1 class="main-header">🇵🇹🇪🇸 Imigração PT/ES 2026</h1>', 
                unsafe_allow_html=True)
    st.markdown("### Planejamento Completo de Custo de Vida e Checklists")
    st.divider()
    
    # Carregar dados
    csv_path = BASE_DIR / "calculadora-csv-template.csv"
    df = carregar_dados_csv(str(csv_path))
    
    # Obter cotação EUR/BRL
    row_eur = df[df['Item'] == 'EUR_BRL']
    eur_brl = float(row_eur['Lisboa'].values[0]) if not row_eur.empty else 5.90
    
    # Sidebar - Configurações da Família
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
        
        # Mostrar resumo
        st.info(f"""
        **Resumo da Família:**
        - Total: {familia.total_pessoas} pessoa(s)
        - Aluguel: {tipo_aluguel}
        - Estilo: {estilo_vida}
        """)
    
    # Tabs principais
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
        
        # Seleção de cidade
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
        
        # Calcular custos
        custos = calcular_custos_mensais(df, cidade_selecionada, familia, 
                                        tipo_aluguel, estilo_vida)
        
        # Métricas principais
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("Total Mensal", f"€{custos['TOTAL']:,.2f}")
        with col2:
            st.metric("Em Reais", f"R${custos['TOTAL']*eur_brl:,.2f}")
        with col3:
            st.metric("Aluguel", f"€{custos['Aluguel']:,.0f}")
        with col4:
            st.metric("Alimentação", f"€{custos['Alimentação']:,.0f}")
        
        st.divider()
        
        # Gráfico de pizza - Distribuição de custos
        col1, col2 = st.columns([2, 1])
        
        with col1:
            st.subheader("📊 Distribuição de Custos")
            
            # Criar DataFrame para gráfico
            df_custos = pd.DataFrame({
                'Categoria': list(custos.keys())[:-1],  # Excluir TOTAL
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
            st.plotly_chart(fig_pizza, use_container_width=True)
        
        with col2:
            st.subheader("💰 Detalhamento")
            
            # Tabela de custos
            for categoria, valor in custos.items():
                if categoria != 'TOTAL' and valor > 0 and custos['TOTAL'] > 0:
                    pct = (valor / custos['TOTAL']) * 100
                    st.write(f"**{categoria}:**")
                    st.write(f"€{valor:,.2f} ({pct:.1f}%)")
                    st.divider()
        
        # Gráfico de barras horizontais
        st.subheader("📈 Comparativo Visual")
        fig_barras = go.Figure()
        fig_barras.add_trace(go.Bar(
            y=list(custos.keys())[:-1],
            x=list(custos.values())[:-1],
            orientation='h',
            marker=dict(
                color=['#1E88E5', '#43A047', '#FB8C00', '#8E24AA', 
                       '#E53935', '#00ACC1', '#FDD835', '#78909C', '#5C6BC0'],
                line=dict(color='white', width=1)
            )
        ))
        fig_barras.update_layout(
            xaxis_title="Valor (€)",
            yaxis_title="Categoria",
            height=400,
            showlegend=False
        )
        st.plotly_chart(fig_barras, use_container_width=True)
    
    # ========== TAB 2: CHECKLIST PRÉ-PARTIDA ==========
    with tab2:
        st.header("✈️ Checklist Pré-Partida (60 dias antes)")
        st.markdown("Marque as tarefas conforme for concluindo:")
        
        checklist_df = carregar_checklist('pre_partida')
        if not checklist_df.empty:
            progresso = carregar_progresso()
            
            # Calcular progresso
            total_itens = len(checklist_df)
            itens_concluidos = sum(1 for idx in range(total_itens) 
                                  if progresso.get(f'pre_partida_{idx}', False))
            pct_progresso = (itens_concluidos / total_itens * 100) if total_itens > 0 else 0
            
            # Barra de progresso
            st.progress(pct_progresso / 100)
            col1, col2 = st.columns([3, 1])
            with col1:
                st.write(f"**Progresso:** {itens_concluidos}/{total_itens} itens concluídos")
            with col2:
                st.metric("Conclusão", f"{pct_progresso:.0f}%")
            
            st.divider()
            
            # Display dos itens
            for idx, row in checklist_df.iterrows():
                key = f'pre_partida_{idx}'
                checked = progresso.get(key, False)
                
                col1, col2, col3 = st.columns([0.5, 6, 1])
                with col1:
                    novo_check = st.checkbox("", value=checked, key=key, 
                                           label_visibility="collapsed")
                    if novo_check != checked:
                        progresso[key] = novo_check
                        salvar_progresso(progresso)
                        st.rerun()
                
                with col2:
                    obrigatorio = row.get('Obrigatorio', 'Não')
                    cor = "🔴" if obrigatorio == 'Sim' else "🟠" if obrigatorio == 'Condicional' else "⚪"
                    st.write(f"{cor} **{row['Categoria']}:** {row['Item']}")
                    if pd.notna(row.get('Observacoes')) and row['Observacoes']:
                        st.caption(f"💡 {row['Observacoes']}")
                
                st.divider()
    
    # ========== TAB 3: CHECKLIST 1ª SEMANA ==========
    with tab3:
        st.header("📅 Checklist 1ª Semana em Portugal")
        
        checklist_df = carregar_checklist('primeira_semana')
        if not checklist_df.empty:
            progresso = carregar_progresso()
            
            total_itens = len(checklist_df)
            itens_concluidos = sum(1 for idx in range(total_itens) 
                                  if progresso.get(f'primeira_semana_{idx}', False))
            pct_progresso = (itens_concluidos / total_itens * 100) if total_itens > 0 else 0
            
            st.progress(pct_progresso / 100)
            st.write(f"**Progresso:** {itens_concluidos}/{total_itens} ({pct_progresso:.0f}%)")
            st.divider()
            
            # Agrupar por dia
            for dia in checklist_df['Dia'].unique():
                st.subheader(f"Dia {dia}")
                itens_dia = checklist_df[checklist_df['Dia'] == dia]
                
                for idx, row in itens_dia.iterrows():
                    key = f'primeira_semana_{idx}'
                    checked = progresso.get(key, False)
                    
                    col1, col2 = st.columns([0.5, 8])
                    with col1:
                        novo_check = st.checkbox("", value=checked, key=key,
                                               label_visibility="collapsed")
                        if novo_check != checked:
                            progresso[key] = novo_check
                            salvar_progresso(progresso)
                            st.rerun()
                    
                    with col2:
                        obrigatorio = row.get('Obrigatorio', 'Não')
                        cor = "🔴" if obrigatorio == 'Sim' else "🟠" if obrigatorio == 'Condicional' else "⚪"
                        st.write(f"{cor} **{row['Categoria']}:** {row['Item']}")
                        if pd.notna(row.get('Observacoes')) and row['Observacoes']:
                            st.caption(f"💡 {row['Observacoes']}")
                
                st.divider()
    
    # ========== TAB 4: CHECKLIST 1º MÊS ==========
    with tab4:
        st.header("🗓️ Checklist 1º Mês em Portugal")
        
        checklist_df = carregar_checklist('primeiro_mes')
        if not checklist_df.empty:
            progresso = carregar_progresso()
            
            total_itens = len(checklist_df)
            itens_concluidos = sum(1 for idx in range(total_itens) 
                                  if progresso.get(f'primeiro_mes_{idx}', False))
            pct_progresso = (itens_concluidos / total_itens * 100) if total_itens > 0 else 0
            
            st.progress(pct_progresso / 100)
            st.write(f"**Progresso:** {itens_concluidos}/{total_itens} ({pct_progresso:.0f}%)")
            st.divider()
            
            for idx, row in checklist_df.iterrows():
                key = f'primeiro_mes_{idx}'
                checked = progresso.get(key, False)
                
                col1, col2 = st.columns([0.5, 8])
                with col1:
                    novo_check = st.checkbox("", value=checked, key=key,
                                           label_visibility="collapsed")
                    if novo_check != checked:
                        progresso[key] = novo_check
                        salvar_progresso(progresso)
                        st.rerun()
                
                with col2:
                    obrigatorio = row.get('Obrigatorio', 'Não')
                    cor = "🔴" if obrigatorio == 'Sim' else "🟠" if obrigatorio == 'Condicional' else "⚪"
                    st.write(f"{cor} **{row['Categoria']}:** {row['Item']}")
                    if pd.notna(row.get('Observacoes')) and row['Observacoes']:
                        st.caption(f"💡 {row['Observacoes']}")
                
                st.divider()
    
    # ========== TAB 5: VISTO D7 ==========
    with tab5:
        st.header("ℹ️ Informações sobre Visto D7")
        
        # Calcular requisitos D7
        d7_info = calcular_renda_d7(df, familia)
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Renda Mínima Mensal", f"€{d7_info['renda_mensal']:,.2f}")
        with col2:
            st.metric("Reserva 12 Meses", f"€{d7_info['reserva_12meses']:,.2f}")
        with col3:
            st.metric("Cotação EUR/BRL", f"R$ {eur_brl:.2f}")
        
        st.divider()
        
        # Detalhes
        st.subheader("📋 Requisitos Financeiros Detalhados")
        
        col1, col2 = st.columns(2)
        with col1:
            st.info(f"""
            **Titular:** €{d7_info['titular']:,.2f}/mês
            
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
        
        # Informações adicionais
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
        
        # Links úteis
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
        
        # Calcular para todas as cidades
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
        
        # Tabela
        st.subheader("🏆 Ranking de Cidades (mais baratas primeiro)")
        st.dataframe(
            df_resultados[['Cidade', 'País', 'Total (€)', 'Total (R$)']],
            use_container_width=True,
            hide_index=True
        )
        
        st.divider()
        
        # Gráfico comparativo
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
            st.plotly_chart(fig_total, use_container_width=True)
        
        with col2:
            st.subheader("🏠 Custo de Aluguel")
            fig_aluguel = px.bar(
                df_resultados,
                x='Cidade',
                y='Aluguel',
                color='País',
                title='Aluguel T3 Centro (€)',
                color_discrete_map={'🇵🇹 Portugal': '#43A047', '🇪🇸 Espanha': '#FB8C00'}
            )
            fig_aluguel.update_layout(height=400, showlegend=False)
            st.plotly_chart(fig_aluguel, use_container_width=True)
        
        # Exportar dados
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