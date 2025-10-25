import pandas as pd
from datetime import datetime
import time
import requests 
import json     

# 1. DEFINIÇÕES
data_inicio_str = '01/03/2012' 
data_fim_str = datetime.now().strftime('%d/%m/%Y')

# --- ARQUIVO LOCAL ---
arquivo_selic_local = 'selic_comdinheiro.xlsx'
arquivo_saida_final = 'dados_svar_trimestral.xlsx'

codigos_sgs_bacen = {
    'PIB': 22109,
    'Desemprego': 24369,
    'Cambio': 3695,
    'IPCA_12m': 13522,
}

base_url = 'https://api.bcb.gov.br/dados/serie/bcdata.sgs.'

# 2. BUSCA DOS DADOS

# --- ETAPA 1: LER A SELIC LOCAL DA COMDINHEIRO ---
print(f"Lendo Selic (diária) do arquivo local: {arquivo_selic_local}...")
try:
    df_selic_bruto = pd.read_excel(arquivo_selic_local)
    
    col_data_nome = 'Data'
    col_valor_nome = 'Valor'

    if col_data_nome not in df_selic_bruto.columns or col_valor_nome not in df_selic_bruto.columns:
         print(f"Erro: Colunas 'Data' e 'Valor' não encontradas no {arquivo_selic_local}")
         exit()

    df_selic_bruto[col_data_nome] = pd.to_datetime(df_selic_bruto[col_data_nome], format='%d/%m/%Y')
    df_selic_bruto = df_selic_bruto.set_index(col_data_nome)
    df_selic_bruto = df_selic_bruto.rename(columns={col_valor_nome: 'Selic_Meta'})
    df_selic_bruto = df_selic_bruto.loc[data_inicio_str:] # Filtra período
    print("Selic local lida com sucesso.")

except Exception as e:
    print(f"ERRO ao ler o arquivo Excel da Selic: {e}")
    exit()


# --- ETAPA 2: BAIXAR AS OUTRAS SÉRIES DO BACEN ---
print("Iniciando busca das séries do Bacen (PIB, Desemprego, Cambio, IPCA)...")
dfs_bacen = {}

for nome, codigo in codigos_sgs_bacen.items():
    url_sufixo = f'/dados?formato=json&dataInicial={data_inicio_str}&dataFinal={data_fim_str}'
    url = f'{base_url}{codigo}{url_sufixo}'
    
    print(f"Buscando {nome} (código {codigo})...")
    try:
        response = requests.get(url)
        response.raise_for_status() 
        dados = response.json()
        
        df = pd.DataFrame(dados)
        df['data'] = pd.to_datetime(df['data'], format='%d/%m/%Y')
        df['valor'] = pd.to_numeric(df['valor'])
        
        df = df.set_index('data').rename(columns={'valor': nome})
        dfs_bacen[nome] = df
        
        print(f"{nome} baixado com sucesso.")
        time.sleep(0.5) 
        
    except Exception as e:
        print(f"Erro ao buscar {nome}: {e}")
        exit() 


# 3. TRATAMENTO DE FREQUÊNCIA (CONVERSÃO PARA TRIMESTRAL)
print("Iniciando tratamento de frequência (agregação para trimestral)...")

# 'QE' (Quarter-End)
# Agrega a Selic (diária)
df_selic_q = df_selic_bruto['Selic_Meta'].resample('QE').mean().to_frame()

# Agrega o IPCA (mensal)
df_ipca_q = dfs_bacen['IPCA_12m']['IPCA_12m'].resample('QE').last().to_frame()

# Pega as séries que JÁ SÃO trimestrais
df_pib_q = dfs_bacen['PIB']
df_desemprego_q = dfs_bacen['Desemprego']
df_cambio_q = dfs_bacen['Cambio']

# --- ETAPA DE DEBUG (O que você pediu) ---
print("\n--- DEBUG: Checando índices antes da junção ---")
print("\nPIB (BASE):")
print(df_pib_q.head(3))
df_pib_q.info()

print("\nDESEMPREGO:")
print(df_desemprego_q.head(3))
df_desemprego_q.info()

print("\nCAMBIO:")
print(df_cambio_q.head(3))
df_cambio_q.info()

print("\nSELIC (Resampled):")
print(df_selic_q.head(3))
df_selic_q.info()

print("\nIPCA (Resampled):")
print(df_ipca_q.head(3))
df_ipca_q.info()
print("--- FIM DO DEBUG ---\n")


# 4. JUNÇÃO FINAL (Método Robusto com 'reindex')
print("Combinando séries em um DataFrame final (usando 'reindex')...")

# 1. Define o PIB como a base de datas
df_final = df_pib_q.copy()

# 2. Reindexa as outras séries usando o índice do PIB
# 'method='nearest'' garante que pegamos o valor mais próximo daquela data
# 'tolerance' evita pegar dados muito distantes (ex: 7 dias)
tol = pd.Timedelta('7 days')

df_final['Desemprego'] = df_desemprego_q.reindex(df_final.index, method='nearest', tolerance=tol)
df_final['Cambio'] = df_cambio_q.reindex(df_final.index, method='nearest', tolerance=tol)
df_final['Selic_Meta'] = df_selic_q.reindex(df_final.index, method='nearest', tolerance=tol)
df_final['IPCA_12m'] = df_ipca_q.reindex(df_final.index, method='nearest', tolerance=tol)

print("Junção por reindexação completa.")

# 3. Remove linhas que falharam na junção (ex: primeiro trimestre incompleto)
df_final = df_final.dropna()

# 5. VERIFICAÇÃO E SALVAMENTO
print("\n--- Amostra dos Dados Finais (Trimestral) ---")
print(df_final.head()) 

print("\n--- Informações do DataFrame Final ---")
df_final.info() 

# Salva o arquivo final tratado
df_final.to_excel(arquivo_saida_final)

print(f"\nSucesso! Dados trimestrais salvos em '{arquivo_saida_final}'")