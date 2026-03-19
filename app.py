import streamlit as st
import pandas as pd
import plotly.express as px
import re
from datetime import datetime

# Configuração da página
st.set_page_config(page_title="HDC Técnico", layout="wide")
# Interface - Cabeçalho
st.title("HDC Técnico - Help Desk Comercial")

def processar_dados_hdc(arquivos):
    registos = []
    # Regex para capturar datas isoladas no formato DD/MM/AAAA
    padrao_data = re.compile(r"^(\d{2}/\d{2}/\d{4})$")
        
    for arq in arquivos:
        conteudo = arq.read().decode("utf-8")
        linhas = conteudo.split('\n')
        data_corrente = None
        
        for linha in linhas:
            linha = linha.strip()
            if not linha: continue
            
            # 1. Verifica se a linha é um cabeçalho e guarda a data
            match_data = padrao_data.match(linha)
            if match_data:
                try:
                    data_corrente = datetime.strptime(match_data.group(1), "%d/%m/%Y").date()
                    continue
                except: pass
            
            # 2. Processa o Incidente (INC - Técnico - Local - Grupo - Status)
            if "INC" in linha.upper() and data_corrente:
                try:
                    partes = [p.strip() for p in re.split(r'\s*[\-\u2013\u2014]\s*', linha)]
                    
                    if len(partes) >= 5:
                        registos.append({
                            "Data": data_corrente,
                            "Protocolo": partes[0].strip().upper(),
                            "Técnico": partes[1].strip().title(),  # Normaliza: "bruno" -> "Bruno"   
                            "Local": partes[2].strip().upper(),
                            "Grupo": partes[3].strip().title(),
                            "Status": partes[4].strip().title()    # Normaliza: "NOVO" -> "Novo" 
                        })
                except: continue
                
    df_temp = pd.DataFrame(registos)
    if not df_temp.empty:
        df_temp = df_temp.dropna(subset=['Data'])
    return df_temp

# --- INTERFACE ---
# Imagem logo HDC
   
########

# 1. Inicializa o estado do uploader se não existir
if "file_uploader_key" not in st.session_state:
    st.session_state["file_uploader_key"] = 0

def limpar_filtros():
    # Incrementa a chave para forçar o Streamlit a renderizar um novo widget vazio
    st.session_state["file_uploader_key"] += 1
    # Adicione aqui os resets de outros filtros se necessário, ex:
    # st.session_state["outra_chave"] = "Todos"

# 2. O uploader utiliza a key dinâmica do session_state
ficheiros = st.sidebar.file_uploader(
    "Subir Log .txt", 
    accept_multiple_files=True, 
    key=f"uploader_{st.session_state['file_uploader_key']}"
)

# 3. Botão para limpar tudo (incluindo o arquivo)
if st.sidebar.button("🧹Limpar Dados"):
    limpar_filtros()
    st.rerun()

if ficheiros:
    df = processar_dados_hdc(ficheiros)
    
    if not df.empty:
        # Garantir que a coluna Data é do tipo date
        df['Data'] = pd.to_datetime(df['Data']).dt.date

        st.sidebar.divider()
        st.sidebar.subheader("🔍 Consultar Dados")
        
        # --- FILTRO DE DATAS ---
         # Formatação Brasileira para exibição
        data_min = df['Data'].min()
        data_max = df['Data'].max()
        
        periodo = st.sidebar.date_input(
            "Selecione o Período",
            value=(data_min, data_max),
            min_value=data_min,
            max_value=data_max,
            format="DD/MM/YYYY" # Formato BR no seletor
        )

        # Filtros Adicionais
        tec_sel = st.sidebar.selectbox("Filtrar Técnico", ["Todos"] + sorted(df['Técnico'].unique().tolist()))
        grp_sel = st.sidebar.selectbox("Filtrar Grupo", ["Todos"] + sorted(df['Grupo'].unique().tolist()))
        sts_sel = st.sidebar.selectbox("Filtrar Status", ["Todos"] + sorted(df['Status'].unique().tolist()))

        # --- APLICAÇÃO DOS FILTROS ---
        df_f = df.copy()
        df_f['Data BR'] = df_f['Data'].apply(lambda x: x.strftime('%d/%m/%Y'))
        
        # Filtro de Data (Verifica se o usuário selecionou início e fim)
        if isinstance(periodo, tuple) and len(periodo) == 2:
            df_f = df_f[(df_f['Data'] >= periodo[0]) & (df_f['Data'] <= periodo[1])]
        
        if tec_sel != "Todos": df_f = df_f[df_f['Técnico'] == tec_sel]
        if grp_sel != "Todos": df_f = df_f[df_f['Grupo'] == grp_sel]
        if sts_sel != "Todos": df_f = df_f[df_f['Status'] == sts_sel]

        # --- LINHA DE RESUMO (KPIs) ---
        total = len(df_f)
        espera = len(df_f[df_f['Status'].str.contains("Espera", case=False, na=False)])
        andamento = len(df_f[df_f['Status'].str.contains("Andamento", case=False, na=False)])
        resolvido = len(df_f[df_f['Status'].str.contains("Resolvido", case=False, na=False)])
        encerrado = len(df_f[df_f['Status'].str.contains("Encerrado", case=False, na=False)])
        
        
        st.info(f"📋 Resumo Filtrado: Em espera {espera} | Em andamento {andamento} | Resolvido {resolvido} | Encerrado {encerrado} | Total {total}")

        # --- GRÁFICOS ---
        col1, col2 = st.columns(2)
        with col1:
            st.subheader("👨‍💻 Produtividade (Técnicos)")
            resumo_tec = df_f['Técnico'].value_counts().reset_index()
            resumo_tec.columns = ['Técnico', 'Quantidade']
            st.plotly_chart(px.bar(resumo_tec, x='Técnico', y='Quantidade', color='Técnico', text_auto=True), use_container_width=True)

        with col2:
            st.subheader("📁 Demandas por Grupo")
            resumo_grp = df_f['Grupo'].value_counts().reset_index()
            resumo_grp.columns = ['Grupo', 'Total']
            st.plotly_chart(px.bar(resumo_grp, x='Grupo', y='Total', color='Grupo', text_auto=True), use_container_width=True)

        col3, col4 = st.columns(2)
        with col3:
            st.subheader("🏆 Ranking por Local (Lojas)")
            resumo_loc = df_f['Local'].value_counts().reset_index()
            resumo_loc.columns = ['Local', 'Chamados']
            st.plotly_chart(px.bar(resumo_loc, x='Chamados', y='Local', orientation='h', text_auto=True), use_container_width=True)

        with col4:
            st.subheader("📈 Distribuição por Status")
            st.plotly_chart(px.pie(df_f, names='Status', hole=0.4), use_container_width=True)

        st.divider()
        st.subheader("📋 Tabela Detalhada")
        st.dataframe(df_f[['Data BR', 'Técnico', 'Protocolo', 'Local', 'Status']].sort_values(by='Data BR'), use_container_width=True)

    else:
        st.error("Nenhum dado encontrado para os filtros selecionados.")
else:
    st.info("Aguardando upload do arquivo .txt...")