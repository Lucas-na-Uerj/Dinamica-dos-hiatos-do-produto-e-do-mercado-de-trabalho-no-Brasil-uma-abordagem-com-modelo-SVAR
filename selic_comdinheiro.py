import requests
import pandas as pd
import json

url = "https://api.comdinheiro.com.br/v1/ep1/import-data"

payload = "username=porto.real&password=Porto.real1%21&URL=HistoricoCotacao002.php%3F%26x%3DSELIC_META%26data_ini%3D01032012%26data_fim%3D24102025%26pagina%3D1%26d%3DMOEDA_ORIGINAL%26g%3D1%26m%3D0%26info_desejada=preco%26retorno%3Ddiscreto%26tipo_data%3Ddu_br%26tipo_ajuste%3Dtodosajustes%26num_casas%3D2%26enviar_email%3D0%26ordem_legenda%3D1S%26cabecalho_excel%3Dmodo1%26classes_ativos%3Dfklk448oj5v5r%26ordem_data%3D0%26rent_acum%3Drent_acum%26minY%3D%26maxY%3D%26deltaY%3D%26preco_nd_ant%3D0%26base_num_indice%3D100%26flag_num_indice%3D0%26eixo_x%3DData%26startX%3D0%26max_list_size%3D20%26line_width%3D2%26titulo_grafico%3D%26legenda_eixoy%3D%26tipo_grafico%3Dline%26script%3D%26tooltip%3Dunica&format=json3"
headers = {'Content-Type': 'application/x-www-form-urlencoded'}

# Nome do arquivo que o OUTRO script espera
arquivo_saida_excel = 'selic_comdinheiro.xlsx'

# 1. FAZER A REQUISIÇÃO
print("Fazendo requisição à API da Comdinheiro para a Selic (pedindo 'preco')...")
try:
    response = requests.request("POST", url, data=payload, headers=headers)
    
    # 2. CHECAR SE A REQUISIÇÃO DEU CERTO
    if response.status_code != 200:
        print(f"Erro na API! Status: {response.status_code}")
        print(f"Resposta: {response.text}")
        exit()
    
    print("Resposta recebida com sucesso.")

    # 3. CONVERTER A RESPOSTA (JSON) PARA UM DICIONÁRIO
    dados = response.json()

    # 4. EXTRAIR OS DADOS DE DENTRO DO JSON
    # --- INÍCIO DA CORREÇÃO (Baseado no JSON real) ---
    
    if 'tables' in dados and 'tab1' in dados['tables']:
        
        tabela_dados = dados['tables']['tab1']
        
        # 5. PEGAR OS CABEÇALHOS (da lin0)
        headers = tabela_dados['lin0']
        coluna_data_nome = headers['col0'] # Deve ser "Data"
        coluna_valor_nome = headers['col1'] # Deve ser "preco" (ou o que a API retornar)
        
        print(f"Cabeçalhos identificados: '{coluna_data_nome}' e '{coluna_valor_nome}'")

        # 6. CRIAR LISTA COM OS DADOS (pulando a lin0)
        lista_para_df = []
        for nome_linha, dados_linha in tabela_dados.items():
            if nome_linha == 'lin0': # Pula o cabeçalho
                continue
            
            lista_para_df.append({
                coluna_data_nome: dados_linha['col0'],
                coluna_valor_nome: dados_linha['col1']
            })
            
        # 7. CRIAR O DATAFRAME
        df = pd.DataFrame(lista_para_df)
        
        print("JSON processado (lendo 'tables['tab1']'). Amostra dos dados brutos:")
        print(df.head())

        # 8. RENOMEAR E FORMATAR
        # Renomeia para o formato que o outro script espera
        df_final = df.rename(columns={
            coluna_data_nome: 'Data',
            coluna_valor_nome: 'Valor'
        })
        
        # --- ETAPA CRUCIAL: Converter número (ex: "10,50") ---
        # 1. Remove eventuais pontos de milhar (ex: "1.000,50" -> "1000,50")
        df_final['Valor'] = df_final['Valor'].astype(str).str.replace('.', '', regex=False)
        # 2. Troca vírgula por ponto (ex: "1000,50" -> "1000.50")
        df_final['Valor'] = df_final['Valor'].str.replace(',', '.', regex=False)
        # 3. Converte para numérico
        df_final['Valor'] = pd.to_numeric(df_final['Valor'])

        # 9. SALVAR NO ARQUIVO EXCEL
        df_final[['Data', 'Valor']].to_excel(arquivo_saida_excel, index=False)
        
        print(f"\nSUCESSO! Dados da Selic salvos em '{arquivo_saida_excel}'.")
        print("Amostra dos dados convertidos:")
        print(df_final.head())
        print("\nPróximo passo: Rode o script 'downloader.py' novamente.")
    
    else:
        # Se a estrutura não for a esperada
        print("Erro: A estrutura esperada ('tables' -> 'tab1') não foi encontrada.")
        print(f"Chaves de 'tables': {dados['tables'].keys()}")

    # --- FIM DA CORREÇÃO ---


except requests.exceptions.JSONDecodeError:
    print("Erro: A resposta da API não foi um JSON válido.")
    print(f"Resposta recebida (primeiros 200 chars): {response.text[:200]}...")
except Exception as e:
    print(f"Ocorreu um erro inesperado: {e}")