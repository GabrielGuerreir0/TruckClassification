import os
import math
import json
from pathlib import Path
import csv

# --- Funções Auxiliares (mantidas) ---

def load_tipo_veiculo_csv(csv_file):
    with open(csv_file, encoding='utf-8') as f:
        dados_por_codigo = {}
        leitor = csv.DictReader(f, delimiter=';')

        for linha in leitor:
            codigo = linha['codigo']
            dados = {}
            for chave, valor in linha.items():
                valor = valor.strip()
                if chave == 'eixos':
                    dados[chave] = int(valor)
                elif chave in ['pbt', 'pbt + tolerancia 5%']:
                    dados[chave] = float(valor.replace(',', '.'))
                else:
                    dados[chave] = valor
            dados_por_codigo[codigo] = dados
        return dados_por_codigo
    return None

def lerTxtJson(caminho_txt):
    conteudo = []
    if not os.path.exists(caminho_txt):
        print(f"Aviso: Arquivo '{caminho_txt}' não encontrado. Ignorando detecções.")
        return conteudo
    try:
        with open(caminho_txt, 'r', encoding='utf-8') as f:
            conteudo = json.load(f)
        if not isinstance(conteudo, list):
            print(f"Aviso: Conteúdo de '{caminho_txt}' não é uma lista. Ignorando.")
            conteudo = []
    except json.JSONDecodeError as e:
        print(f"Erro ao ler JSON '{caminho_txt}': {e}. Ignorando detecções.")
        conteudo = []
    except Exception as e:
        print(f"Erro inesperado ao abrir ou ler '{caminho_txt}': {e}. Ignorando detecções.")
        conteudo = []
    return conteudo

def salvarTxtJson(caminho_txt, conteudo):
    try:
        with open(caminho_txt, 'w', encoding='utf-8') as f:
            json.dump(conteudo, f, ensure_ascii=False, indent=4)
        print(f"Conteúdo salvo em '{caminho_txt}' com sucesso.")
    except Exception as e:
        print(f"Erro ao salvar conteúdo em '{caminho_txt}': {e}")

# --- Função para Classificação de Subconjuntos ---
def classificar_subconjuntos_eixos(eixos_detections, max_distancia=5):
    """
    Classifica os eixos em subconjuntos (único, duplo, trio)
    com base na distância horizontal entre eles, usando as coordenadas.
    """
    if not eixos_detections:
        return {'isolados': 0, 'duplos': 0, 'trios': 0, 'subconjuntos': []}

    eixos_ordenados = sorted(eixos_detections, key=lambda d: d['box']['x1'])
    subconjuntos = []
    
    if eixos_ordenados:
        subconjunto_atual = [eixos_ordenados[0]]
        for i in range(1, len(eixos_ordenados)):
            eixo_anterior = subconjunto_atual[-1]
            eixo_atual = eixos_ordenados[i]
            distancia = abs(eixo_atual['box']['x1'] - eixo_anterior['box']['x2'])

            if distancia <= max_distancia:
                subconjunto_atual.append(eixo_atual)
            else:
                subconjuntos.append(subconjunto_atual)
                subconjunto_atual = [eixo_atual]
        subconjuntos.append(subconjunto_atual)

    classificacao = {
        'isolados': 0,
        'duplos': 0,
        'trios': 0,
        'subconjuntos': []
    }

    for sub in subconjuntos:
        num_eixos = len(sub)
        coordenadas = [eixo['box'] for eixo in sub]
        
        if num_eixos == 1:
            classificacao['isolados'] += 1
            classificacao['subconjuntos'].append({'tipo': 'unico', 'eixos': coordenadas})
        elif num_eixos == 2:
            classificacao['duplos'] += 1
            classificacao['subconjuntos'].append({'tipo': 'duplo', 'eixos': coordenadas})
        elif num_eixos == 3:
            classificacao['trios'] += 1
            classificacao['subconjuntos'].append({'tipo': 'trio', 'eixos': coordenadas})
        else:
            classificacao['subconjuntos'].append({'tipo': f'grupo_{num_eixos}', 'eixos': coordenadas})

    return classificacao

# --- Funções de Classificação de Veículos ---
def getClasseBus(veiculo_dict, eixo_detections):
    subconjuntos = classificar_subconjuntos_eixos(eixo_detections)
    veiculo_dict['subconjuntos_eixos'] = subconjuntos
    veiculo_dict['eixos_detectados'] = len(eixo_detections)
    return veiculo_dict

def getClasseTruck(veiculo_dict, eixo_detections, qtn_eixos):
    subconjuntos = classificar_subconjuntos_eixos(eixo_detections)
    
    
    classeTruck = TruckClass(qtn_eixos,subconjuntos)
    
    classe = "Classe não definida"
    if num_eixos == 2 and num_isolados == 2:
        classe = "2T (simples-simples)"
    elif num_eixos == 3 and num_isolados == 1 and num_duplos == 1:
        classe = "3T (simples-duplo)"
    elif num_eixos == 3 and num_trios == 1:
        classe = "3T (trio)"
    elif num_eixos == 4 and num_duplos == 2:
        classe = "4T (duplo-duplo)"
    
    veiculo_dict['classe_truck'] = classe
    return veiculo_dict

# --- Função Principal de Processamento ---
def process_from_annotations(input_dir_str, output_dir_str, tipo_veiculo_dic):
    input_dir = Path(input_dir_str)
    output_dir = Path(output_dir_str)
    output_dir.mkdir(parents=True, exist_ok=True)

    for filename in input_dir.iterdir():
        if filename.suffix.lower() == '.txt' and "_veic" in filename.name:
            print(f"Processando arquivo: {filename.name}")
            
            file_name_no_ext = filename.stem.replace("_veic", "")
            eixo_path = input_dir / f"{file_name_no_ext}_rna.txt" # O nome do arquivo foi corrigido para _eixo.txt

            if not eixo_path.exists():
                print(f"Aviso: Arquivo de eixos '{eixo_path.name}' não encontrado. Ignorando.")
                continue

            veic_detections = lerTxtJson(str(filename))
            eixo_detections = lerTxtJson(str(eixo_path))

            deteccoes_completas = []
            
            qtn_eixos = len(eixo_detections)
            
            if veic_detections:
                for det in veic_detections:
                    class_name = det['class_name']
                    
                    if class_name == 'bus':
                        det_classificada = getClasseBus(det, eixo_detections)
                    elif class_name == 'truck':
                        # Passando a quantidade total de eixos para a função
                        det_classificada = getClasseTruck(det, eixo_detections, qtn_eixos)
                    else:
                        det_classificada = det
                    
                    deteccoes_completas.append(det_classificada)
            
            deteccoes_completas.extend(eixo_detections)

            output_path = output_dir / f"{file_name_no_ext}_rna.txt"
            salvarTxtJson(str(output_path), deteccoes_completas)

# --- Execução Principal ---
if __name__ == "__main__":
    INPUT_DIR = r'C:\Users\gabri\pesquisa_publicacoes'
    OUTPUT_DIR = r'C:\Users\gabri\pesquisa_publicacoes\out'
    SILHOUETTE_DIR = r'C:\Users\gabri\pesquisa_publicacoes\silhuetas'
    TIPO_VEICULO_CSV = r'C:\Users\gabri\pesquisa_publicacoes\csv\classes_veiculos.csv'

    tipo_veiculo_dic = load_tipo_veiculo_csv(TIPO_VEICULO_CSV)
    process_from_annotations(INPUT_DIR, OUTPUT_DIR, tipo_veiculo_dic)

    print("\nProcessamento concluído!")