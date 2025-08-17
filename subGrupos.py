def TruckClass(qtn_eixos,subconjuntos):
    veiculo_dict['eixos_detectados'] = qtn_eixos
    veiculo_dict['subconjuntos_eixos'] = subconjuntos
    
    print(f"Subconjuntos de eixos para caminhão: {subconjuntos}")
    print(f"Quantidade total de eixos detectados: {qtn_eixos}")

    num_eixos = len(eixo_detections)
    num_isolados = subconjuntos['isolados']
    num_duplos = subconjuntos['duplos']
    num_trios = subconjuntos['trios']

    if num_eixos == 2 :
        classe = "2C"
    elif num_eixos == 3 :
        if num_isolados == 1 and num_duplos == 1:
            classe = "3C"
        elif num_isolados == 3:
            classe = "2S1"
    elif num_eixos == 4 :
        if num_isolados == 2 and num_duplos == 1:
            #classificar entre 2S2, 2I2, 3S1
            classe = "4"
        elif num_isolados == 4:
            #classificar entre 2C2, 2DL
            classe = "4"

    elif num_eixos == 5 :
        classe = "5T (trio-duplo)"
    elif num_eixos == 6 :
        classe = "6T (trio-simples)"
    elif num_eixos == 7 :
        classe = "7T (trio-trio)"
    elif num_eixos == 8 :
        classe = "8T (simples-simples-simples)"
    elif num_eixos == 9 :
        classe = "9T (simples-simples-duplo)"
    else:
        classe = "Classe não definida"

    veiculo_dict['classe_truck'] = classe
    return
