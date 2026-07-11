# 🇵🇹🇪🇸 Imigração PT/ES — Planejamento Interativo

> Aplicação web interativa para planejamento de imigração para Portugal e Espanha, com calculadora de custos de vida, checklists de tarefas e informações sobre o Visto D7.

[![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.30+-red.svg)](https://streamlit.io/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](https://opensource.org/licenses/MIT)

---

## 📋 Sobre o Projeto

Esta aplicação ajuda brasileiros no planejamento de imigração para **Portugal** e **Espanha**, oferecendo:

- 💶 **Calculadora de Custos** — Comparativo detalhado entre 10 cidades (6 PT + 4 ES)
- ✈️ **Checklist Pré-Partida** — 28 tarefas essenciais antes de viajar
- 📅 **Checklist 1ª Semana** — 21 tarefas organizadas por dia após chegada
- 🗓️ **Checklist 1º Mês** — 18 tarefas para o primeiro mês de residência
- ℹ️ **Informações Visto D7** — Requisitos financeiros atualizados (Junho/2026)
- 📊 **Comparativo Visual** — Gráficos interativos entre cidades

---

## 🎯 Funcionalidades

### 💶 Calculadora de Custos
- Cálculo personalizado por composição familiar
- 3 estilos de vida: Econômico, Médio, Conforto
- 4 tipos de imóvel: T1/T3 Centro ou Fora Centro
- Gráficos de pizza e barras interativos
- Conversão automática EUR ↔ BRL

### 📋 Checklists Interativos
- Progresso salvo automaticamente
- Badges de prioridade (🔴 Obrigatório | 🟠 Condicional | ⚪ Opcional)
- Agrupamento por categoria ou por dia
- Observações detalhadas para cada tarefa
- Botão de reset por checklist

### 📊 Dados em Tempo Real
- Cotação EUR/BRL atualizada (Junho/2026: R$ 5,90)
- Salário mínimo PT 2026: €920
- Requisitos D7 calculados automaticamente
- Taxas consulares com VFS

---

## 🚀 Instalação

### Pré-requisitos
- Python 3.10+
- pip

### Passos
```bash
git clone https://github.com/mannowell/imigracao-pt-es.git
cd imigracao-pt-es
pip install -r requirements.txt
streamlit run app_streamlit.py
```

### Executar
```bash
# Desenvolvimento
streamlit run app_streamlit.py

# Com porta específica
streamlit run app_streamlit.py --server.port 8501
```

---

## 📁 Estrutura do Projeto

```
imigracao-pt-es/
├── app_streamlit.py              # Aplicação principal (Streamlit)
├── calculadora-csv-template.csv  # Dados de custos por cidade
├── calculadora-csv-template.html # Template HTML (referência)
├── pre_partida_60_dias.csv       # Tarefas pré-partida (28 itens)
├── primeira_semana_pt.csv        # Tarefas 1ª semana (21 itens)
├── primeiro_mes_pt.csv           # Tarefas 1º mês (18 itens)
├── requirements.txt              # Dependências Python
├── .gitignore
├── data/
│   └── progresso_streamlit.json  # Progresso salvo dos checklists
└── README.md
```

---

## 🛠️ Tecnologias

| Tecnologia | Uso |
|------------|-----|
| Python 3.10+ | Backend |
| Streamlit | Interface web |
| Pandas | Manipulação de dados |
| Plotly | Gráficos interativos |

---

## 📄 Licença

Distribuído sob licença **MIT**.

---

## 👤 Autor

**Wellison Oliveira (Mannowell)**

- 🌐 [GitHub](https://github.com/mannowell)
- 💼 [LinkedIn](https://linkedin.com/in/wellison-nascimento-79ba6b65/)
- 📧 [Email](mailto:manofama@gmail.com)
- 🔗 [Portfolio](https://mannowell.github.io/Portifolio/)
