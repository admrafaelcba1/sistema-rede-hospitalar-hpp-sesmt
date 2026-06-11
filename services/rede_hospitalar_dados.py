from __future__ import annotations

from pathlib import Path
import math
import pandas as pd

BASE_DIR = Path(__file__).resolve().parents[1]
VALIDACAO_HPP_PATH = BASE_DIR / "data" / "validacao_hpp.csv"

MUNICIPIOS = [
    {"municipio":"Cuiabá","regiao":"Baixada Cuiabana","macrorregiao":"Centro","populacao":682932,"lat":-15.6010,"lon":-56.0974,"crescimento":"alto"},
    {"municipio":"Várzea Grande","regiao":"Baixada Cuiabana","macrorregiao":"Centro","populacao":307000,"lat":-15.6467,"lon":-56.1320,"crescimento":"alto"},
    {"municipio":"Rondonópolis","regiao":"Sul Mato-Grossense","macrorregiao":"Sul","populacao":259167,"lat":-16.4673,"lon":-54.6372,"crescimento":"alto"},
    {"municipio":"Sinop","regiao":"Norte Mato-Grossense","macrorregiao":"Norte","populacao":216000,"lat":-11.8604,"lon":-55.5091,"crescimento":"muito alto"},
    {"municipio":"Sorriso","regiao":"Teles Pires","macrorregiao":"Norte","populacao":122000,"lat":-12.5425,"lon":-55.7211,"crescimento":"muito alto"},
    {"municipio":"Lucas do Rio Verde","regiao":"Teles Pires","macrorregiao":"Norte","populacao":99000,"lat":-13.0588,"lon":-55.9042,"crescimento":"muito alto"},
    {"municipio":"Primavera do Leste","regiao":"Sul Mato-Grossense","macrorregiao":"Sul","populacao":96000,"lat":-15.5606,"lon":-54.2973,"crescimento":"alto"},
    {"municipio":"Tangará da Serra","regiao":"Médio Norte","macrorregiao":"Médio Norte","populacao":112000,"lat":-14.6229,"lon":-57.4933,"crescimento":"médio"},
    {"municipio":"Cáceres","regiao":"Oeste Mato-Grossense","macrorregiao":"Oeste","populacao":94000,"lat":-16.0764,"lon":-57.6818,"crescimento":"médio"},
    {"municipio":"Barra do Garças","regiao":"Araguaia Xingu","macrorregiao":"Leste","populacao":72000,"lat":-15.8905,"lon":-52.2561,"crescimento":"médio"},
    {"municipio":"Alta Floresta","regiao":"Alto Tapajós","macrorregiao":"Norte","populacao":59000,"lat":-9.8756,"lon":-56.0861,"crescimento":"médio"},
    {"municipio":"Nova Mutum","regiao":"Centro Norte","macrorregiao":"Centro-Norte","populacao":62000,"lat":-13.8374,"lon":-56.0743,"crescimento":"muito alto"},
    {"municipio":"Campo Novo do Parecis","regiao":"Médio Norte","macrorregiao":"Médio Norte","populacao":41000,"lat":-13.6745,"lon":-57.8907,"crescimento":"alto"},
    {"municipio":"Querência","regiao":"Garças Araguaia","macrorregiao":"Leste","populacao":25000,"lat":-12.6093,"lon":-52.1821,"crescimento":"alto"},
    {"municipio":"Confresa","regiao":"Araguaia Xingu","macrorregiao":"Leste","populacao":36000,"lat":-10.6437,"lon":-51.5679,"crescimento":"alto"},
    {"municipio":"Juína","regiao":"Noroeste Mato-Grossense","macrorregiao":"Noroeste","populacao":41000,"lat":-11.4234,"lon":-58.7582,"crescimento":"médio"},
    {"municipio":"Pontes e Lacerda","regiao":"Oeste Mato-Grossense","macrorregiao":"Oeste","populacao":52000,"lat":-15.2261,"lon":-59.3352,"crescimento":"médio"},
    {"municipio":"Água Boa","regiao":"Garças Araguaia","macrorregiao":"Leste","populacao":31000,"lat":-14.0510,"lon":-52.1601,"crescimento":"médio"},
    {"municipio":"Peixoto de Azevedo","regiao":"Vale do Peixoto","macrorregiao":"Norte","populacao":35000,"lat":-10.2262,"lon":-54.9794,"crescimento":"médio"},
    {"municipio":"Campo Verde","regiao":"Sul Mato-Grossense","macrorregiao":"Sul","populacao":52000,"lat":-15.5450,"lon":-55.1626,"crescimento":"alto"},
    {"municipio":"Canarana","regiao":"Garças Araguaia","macrorregiao":"Leste","populacao":23000,"lat":-13.5524,"lon":-52.2705,"crescimento":"médio"},
    {"municipio":"Colíder","regiao":"Vale do Peixoto","macrorregiao":"Norte","populacao":34000,"lat":-10.8135,"lon":-55.4610,"crescimento":"médio"},
    {"municipio":"Jaciara","regiao":"Sul Mato-Grossense","macrorregiao":"Sul","populacao":28000,"lat":-15.9658,"lon":-54.9687,"crescimento":"médio"},
    {"municipio":"Jangada","regiao":"Baixada Cuiabana","macrorregiao":"Centro","populacao":8500,"lat":-15.2350,"lon":-56.4912,"crescimento":"baixo"},
    {"municipio":"Vila Bela da Santíssima Trindade","regiao":"Oeste Mato-Grossense","macrorregiao":"Oeste","populacao":17500,"lat":-15.0062,"lon":-59.9500,"crescimento":"baixo"},
]

HOSPITAIS = [
    {"nome":"Hospital Estadual Santa Casa","cnes":"9000010","municipio":"Cuiabá","endereco":"Av. General Valle, s/n","tipo":"estadual","gestao":"estadual","perfil":"Alta complexidade, clínica, cirurgia e oncologia","vocacao_atual":"Alta complexidade estadual","vocacao_proposta":"Alta complexidade, oncologia, trauma e cardiologia","leitos_clinicos":160,"leitos_cirurgicos":85,"uti_adulto":42,"uti_pediatrica":10,"uti_neonatal":18,"centro_cirurgico":"sim","maternidade":"sim","urgencia":"sim","pop_ref":1200000,"municipios_ref":"Cuiabá; Várzea Grande; Jangada; Nobres; Chapada dos Guimarães","producao_anual":72000,"ocupacao":91,"expansao":"média","situacao":"estratégico"},
    {"nome":"Hospital Metropolitano","cnes":"9000020","municipio":"Várzea Grande","endereco":"Av. Doutor Paraná, s/n","tipo":"estadual","gestao":"estadual","perfil":"Hospital geral, ortopedia e cirurgias eletivas","vocacao_atual":"Retaguarda cirúrgica","vocacao_proposta":"Ortopedia, retaguarda macrorregional e cirurgias eletivas","leitos_clinicos":115,"leitos_cirurgicos":70,"uti_adulto":30,"uti_pediatrica":6,"uti_neonatal":8,"centro_cirurgico":"sim","maternidade":"não","urgencia":"sim","pop_ref":760000,"municipios_ref":"Várzea Grande; Cuiabá; Nossa Senhora do Livramento; Poconé","producao_anual":44500,"ocupacao":82,"expansao":"alta","situacao":"adequado"},
    {"nome":"Hospital Regional de Rondonópolis","cnes":"9000030","municipio":"Rondonópolis","endereco":"Rua Rio Branco, s/n","tipo":"hospital regional","gestao":"estadual","perfil":"Urgência, trauma, clínica e cirurgia","vocacao_atual":"Hospital regional resolutivo","vocacao_proposta":"Trauma, AVC, UTI regional e materno-infantil de apoio","leitos_clinicos":125,"leitos_cirurgicos":58,"uti_adulto":24,"uti_pediatrica":6,"uti_neonatal":8,"centro_cirurgico":"sim","maternidade":"sim","urgencia":"sim","pop_ref":580000,"municipios_ref":"Rondonópolis; Primavera do Leste; Campo Verde; Jaciara; Guiratinga","producao_anual":53000,"ocupacao":94,"expansao":"alta","situacao":"sobrecarregado"},
    {"nome":"Hospital Regional de Sinop","cnes":"9000040","municipio":"Sinop","endereco":"Av. das Itaúbas, s/n","tipo":"hospital regional","gestao":"estadual","perfil":"Hospital regional, urgência e cirurgias","vocacao_atual":"Polo regional norte","vocacao_proposta":"Alta complexidade regional e trauma norte","leitos_clinicos":132,"leitos_cirurgicos":65,"uti_adulto":28,"uti_pediatrica":4,"uti_neonatal":8,"centro_cirurgico":"sim","maternidade":"sim","urgencia":"sim","pop_ref":650000,"municipios_ref":"Sinop; Sorriso; Lucas do Rio Verde; Colíder; Peixoto de Azevedo","producao_anual":61000,"ocupacao":96,"expansao":"média","situacao":"sobrecarregado"},
    {"nome":"Hospital Regional de Sorriso","cnes":"9000050","municipio":"Sorriso","endereco":"Perimetral Sudoeste, s/n","tipo":"hospital regional","gestao":"estadual","perfil":"Urgência, clínica, diagnóstico e cirurgias","vocacao_atual":"Apoio regional norte","vocacao_proposta":"Cardiologia regional, diagnóstico e retaguarda de Sinop","leitos_clinicos":86,"leitos_cirurgicos":34,"uti_adulto":16,"uti_pediatrica":0,"uti_neonatal":4,"centro_cirurgico":"sim","maternidade":"sim","urgencia":"sim","pop_ref":330000,"municipios_ref":"Sorriso; Lucas do Rio Verde; Nova Mutum; Ipiranga do Norte","producao_anual":30500,"ocupacao":88,"expansao":"alta","situacao":"estratégico"},
    {"nome":"Hospital São Lucas de Tangará","cnes":"9000060","municipio":"Tangará da Serra","endereco":"Av. Brasil, s/n","tipo":"filantrópico","gestao":"contratualizado","perfil":"Hospital geral, obstetrícia e cirurgias","vocacao_atual":"Hospital geral regional","vocacao_proposta":"Trauma regional, UTI e retaguarda cirúrgica","leitos_clinicos":78,"leitos_cirurgicos":28,"uti_adulto":12,"uti_pediatrica":2,"uti_neonatal":4,"centro_cirurgico":"sim","maternidade":"sim","urgencia":"sim","pop_ref":355000,"municipios_ref":"Tangará da Serra; Campo Novo do Parecis; Sapezal; Barra do Bugres","producao_anual":28700,"ocupacao":81,"expansao":"média","situacao":"adequado"},
    {"nome":"Hospital Regional de Cáceres","cnes":"9000070","municipio":"Cáceres","endereco":"Av. Getúlio Vargas, s/n","tipo":"hospital regional","gestao":"estadual","perfil":"Maternidade, urgência e clínica","vocacao_atual":"Regional oeste","vocacao_proposta":"Materno-infantil, trauma regional e apoio fronteira","leitos_clinicos":82,"leitos_cirurgicos":30,"uti_adulto":12,"uti_pediatrica":4,"uti_neonatal":6,"centro_cirurgico":"sim","maternidade":"sim","urgencia":"sim","pop_ref":315000,"municipios_ref":"Cáceres; Pontes e Lacerda; Vila Bela; Mirassol d'Oeste","producao_anual":26000,"ocupacao":92,"expansao":"alta","situacao":"em expansão"},
    {"nome":"Hospital Municipal Milton Pessoa Morbeck","cnes":"9000080","municipio":"Barra do Garças","endereco":"Rua Independência, s/n","tipo":"municipal","gestao":"municipal","perfil":"Hospital geral e urgência municipal","vocacao_atual":"Urgência municipal ampliada","vocacao_proposta":"Hospital regional de apoio Araguaia","leitos_clinicos":58,"leitos_cirurgicos":18,"uti_adulto":8,"uti_pediatrica":0,"uti_neonatal":0,"centro_cirurgico":"sim","maternidade":"sim","urgencia":"sim","pop_ref":250000,"municipios_ref":"Barra do Garças; Pontal do Araguaia; Araguaiana; General Carneiro","producao_anual":21500,"ocupacao":87,"expansao":"média","situacao":"crítico"},
    {"nome":"Hospital Regional de Alta Floresta","cnes":"9000090","municipio":"Alta Floresta","endereco":"Av. Ariosto da Riva, s/n","tipo":"hospital regional","gestao":"estadual","perfil":"Urgência regional e retaguarda clínica","vocacao_atual":"Regional norte extremo","vocacao_proposta":"Retaguarda regional, UTI e diagnóstico avançado","leitos_clinicos":62,"leitos_cirurgicos":18,"uti_adulto":8,"uti_pediatrica":0,"uti_neonatal":0,"centro_cirurgico":"sim","maternidade":"sim","urgencia":"sim","pop_ref":180000,"municipios_ref":"Alta Floresta; Carlinda; Paranaíta; Apiacás; Nova Bandeirantes","producao_anual":17600,"ocupacao":93,"expansao":"média","situacao":"crítico"},
    {"nome":"Hospital Municipal de Juína","cnes":"9000100","municipio":"Juína","endereco":"Av. Londrina, s/n","tipo":"municipal","gestao":"municipal","perfil":"Hospital geral, urgência e obstetrícia","vocacao_atual":"Referência municipal ampliada","vocacao_proposta":"Retaguarda regional noroeste e saúde mental","leitos_clinicos":52,"leitos_cirurgicos":16,"uti_adulto":6,"uti_pediatrica":0,"uti_neonatal":0,"centro_cirurgico":"sim","maternidade":"sim","urgencia":"sim","pop_ref":170000,"municipios_ref":"Juína; Castanheira; Aripuanã; Juruena; Colniza","producao_anual":15800,"ocupacao":95,"expansao":"baixa","situacao":"crítico"},
    {"nome":"Hospital Regional de Água Boa","cnes":"9000110","municipio":"Água Boa","endereco":"Av. Planalto, s/n","tipo":"hospital regional","gestao":"estadual","perfil":"Clínica, obstetrícia e cirurgias de médio porte","vocacao_atual":"Regional leste","vocacao_proposta":"Retaguarda regional, trauma leve e acesso Araguaia","leitos_clinicos":60,"leitos_cirurgicos":20,"uti_adulto":10,"uti_pediatrica":0,"uti_neonatal":0,"centro_cirurgico":"sim","maternidade":"sim","urgencia":"sim","pop_ref":210000,"municipios_ref":"Água Boa; Querência; Canarana; Nova Xavantina; Campinápolis","producao_anual":20300,"ocupacao":84,"expansao":"média","situacao":"adequado"},
    {"nome":"Hospital Regional de Peixoto de Azevedo","cnes":"9000120","municipio":"Peixoto de Azevedo","endereco":"Av. Brasil, s/n","tipo":"hospital regional","gestao":"estadual","perfil":"Urgência e retaguarda regional","vocacao_atual":"Retaguarda clínica","vocacao_proposta":"Diagnóstico, estabilização e retaguarda norte","leitos_clinicos":55,"leitos_cirurgicos":14,"uti_adulto":6,"uti_pediatrica":0,"uti_neonatal":0,"centro_cirurgico":"sim","maternidade":"sim","urgencia":"sim","pop_ref":185000,"municipios_ref":"Peixoto de Azevedo; Matupá; Guarantã do Norte; Colíder","producao_anual":15400,"ocupacao":90,"expansao":"média","situacao":"crítico"},
    {"nome":"Hospital Municipal de Confresa","cnes":"9000130","municipio":"Confresa","endereco":"Rua Goiás, s/n","tipo":"municipal","gestao":"municipal","perfil":"Urgência, clínica e obstetrícia","vocacao_atual":"Hospital municipal isolado","vocacao_proposta":"Ponto regional de estabilização e retaguarda nordeste","leitos_clinicos":38,"leitos_cirurgicos":10,"uti_adulto":0,"uti_pediatrica":0,"uti_neonatal":0,"centro_cirurgico":"sim","maternidade":"sim","urgencia":"sim","pop_ref":115000,"municipios_ref":"Confresa; Vila Rica; Porto Alegre do Norte; São Félix do Araguaia","producao_anual":12300,"ocupacao":97,"expansao":"média","situacao":"sobrecarregado"},
    {"nome":"Hospital de Pequeno Porte de Jangada","cnes":"9001010","municipio":"Jangada","endereco":"Centro, s/n","tipo":"HPP","gestao":"municipal","perfil":"Pequeno porte, observação e estabilização","vocacao_atual":"Atendimento local básico","vocacao_proposta":"Unidade de estabilização articulada com Cuiabá","leitos_clinicos":16,"leitos_cirurgicos":0,"uti_adulto":0,"uti_pediatrica":0,"uti_neonatal":0,"centro_cirurgico":"não","maternidade":"não","urgencia":"sim","pop_ref":18000,"municipios_ref":"Jangada; Acorizal","producao_anual":2600,"ocupacao":24,"expansao":"baixa","situacao":"ocioso"},
    {"nome":"Hospital de Pequeno Porte de Vila Bela","cnes":"9001020","municipio":"Vila Bela da Santíssima Trindade","endereco":"Centro, s/n","tipo":"HPP","gestao":"municipal","perfil":"Pequeno porte em área distante","vocacao_atual":"Hospital local isolado","vocacao_proposta":"Hospital local qualificado/estabilização territorial","leitos_clinicos":22,"leitos_cirurgicos":2,"uti_adulto":0,"uti_pediatrica":0,"uti_neonatal":0,"centro_cirurgico":"não","maternidade":"sim","urgencia":"sim","pop_ref":32000,"municipios_ref":"Vila Bela; áreas rurais e comunidades dispersas","producao_anual":3900,"ocupacao":38,"expansao":"baixa","situacao":"estratégico"},
]

HPP_EXTRA = [
    {"nome":"HPP de Campo Novo do Parecis","cnes":"9001030","municipio":"Campo Novo do Parecis","regiao":"Médio Norte","endereco":"Av. Brasil, s/n","lat":-13.6745,"lon":-57.8907,"leitos_informados":28,"leitos_operacionais":20,"producao_anual":5200,"ocupacao":42,"distancia_resolutivo_min":110,"servicos_declarados":"clínica; estabilização; parto eventual","servicos_realizados":"clínica; estabilização","equipe_minima":"parcial","funciona_24h":"sim","centro_cirurgico_ativo":"não","parto":"eventual","sala_estabilizacao":"sim","ambulancia":"sim","custo_mensal":620000,"essencialidade":"média","ociosidade":"moderada","confiabilidade":"média","recomendacao":"transformar em hospital local qualificado"},
    {"nome":"HPP de Querência","cnes":"9001040","municipio":"Querência","regiao":"Garças Araguaia","endereco":"Av. Central, s/n","lat":-12.6093,"lon":-52.1821,"leitos_informados":24,"leitos_operacionais":18,"producao_anual":4700,"ocupacao":46,"distancia_resolutivo_min":135,"servicos_declarados":"clínica; urgência; estabilização","servicos_realizados":"clínica; estabilização","equipe_minima":"parcial","funciona_24h":"sim","centro_cirurgico_ativo":"não","parto":"não","sala_estabilizacao":"sim","ambulancia":"sim","custo_mensal":590000,"essencialidade":"alta","ociosidade":"moderada","confiabilidade":"média","recomendacao":"manter e fortalecer"},
    {"nome":"HPP de Campo Verde","cnes":"9001050","municipio":"Campo Verde","regiao":"Sul Mato-Grossense","endereco":"Rua Brasília, s/n","lat":-15.5450,"lon":-55.1626,"leitos_informados":20,"leitos_operacionais":12,"producao_anual":2500,"ocupacao":28,"distancia_resolutivo_min":75,"servicos_declarados":"clínica; urgência; pequenos procedimentos","servicos_realizados":"clínica; observação","equipe_minima":"parcial","funciona_24h":"sim","centro_cirurgico_ativo":"não","parto":"não","sala_estabilizacao":"sim","ambulancia":"sim","custo_mensal":520000,"essencialidade":"média","ociosidade":"alta","confiabilidade":"baixa","recomendacao":"integrar a hospital regional próximo"},
    {"nome":"HPP de Canarana","cnes":"9001060","municipio":"Canarana","regiao":"Garças Araguaia","endereco":"Centro, s/n","lat":-13.5524,"lon":-52.2705,"leitos_informados":18,"leitos_operacionais":10,"producao_anual":1800,"ocupacao":22,"distancia_resolutivo_min":105,"servicos_declarados":"clínica; estabilização","servicos_realizados":"observação; clínica simples","equipe_minima":"incompleta","funciona_24h":"não","centro_cirurgico_ativo":"não","parto":"não","sala_estabilizacao":"parcial","ambulancia":"sim","custo_mensal":420000,"essencialidade":"média","ociosidade":"alta","confiabilidade":"baixa","recomendacao":"exige visita técnica/amostragem"},
]

SERVICOS_POR_HOSPITAL = {
    "Hospital Estadual Santa Casa": "oncologia; UTI adulto; UTI neonatal; cirurgias complexas; trauma; cardiologia",
    "Hospital Metropolitano": "ortopedia; cirurgia eletiva; UTI; retaguarda",
    "Hospital Regional de Rondonópolis": "urgência; trauma; UTI; maternidade; clínica; cirurgia",
    "Hospital Regional de Sinop": "urgência; cirurgia; UTI; maternidade; trauma; diagnóstico",
    "Hospital Regional de Sorriso": "urgência; UTI; diagnóstico; cardiologia regional simulada",
    "Hospital São Lucas de Tangará": "clínica; cirurgia; maternidade; UTI adulto",
    "Hospital Regional de Cáceres": "maternidade; urgência; UTI; trauma regional",
    "Hospital Municipal Milton Pessoa Morbeck": "urgência; clínica; cirurgia; maternidade",
    "Hospital Regional de Alta Floresta": "urgência; clínica; UTI adulto; maternidade",
    "Hospital Municipal de Juína": "urgência; obstetrícia; clínica; retaguarda regional",
    "Hospital Regional de Água Boa": "clínica; obstetrícia; cirurgia; UTI adulto",
    "Hospital Regional de Peixoto de Azevedo": "urgência; clínica; diagnóstico; retaguarda",
    "Hospital Municipal de Confresa": "urgência; clínica; obstetrícia; estabilização",
    "Hospital de Pequeno Porte de Jangada": "estabilização; observação; clínica básica",
    "Hospital de Pequeno Porte de Vila Bela": "estabilização; clínica; parto de baixo risco simulado",
}


def municipios_df() -> pd.DataFrame:
    return pd.DataFrame(MUNICIPIOS)


def hospitais_df() -> pd.DataFrame:
    h = pd.DataFrame(HOSPITAIS)
    m = municipios_df()[["municipio", "regiao", "macrorregiao", "lat", "lon", "crescimento"]]
    h = h.merge(m, on="municipio", how="left")
    h["leitos_totais"] = h[["leitos_clinicos", "leitos_cirurgicos", "uti_adulto", "uti_pediatrica", "uti_neonatal"]].sum(axis=1)
    h["uti_total"] = h[["uti_adulto", "uti_pediatrica", "uti_neonatal"]].sum(axis=1)
    h["servicos_ofertados"] = h["nome"].map(SERVICOS_POR_HOSPITAL).fillna("clínica; estabilização")
    h["capacidade_indice"] = h["leitos_totais"] + h["uti_total"] * 3 + h["centro_cirurgico"].map({"sim": 15, "não": 0}).fillna(0)
    h["producao_por_leito"] = (h["producao_anual"] / h["leitos_totais"].replace(0, 1)).round(1)
    h["pressao_assistencial"] = ((h["ocupacao"] * 0.45) + (h["pop_ref"] / 20000) + (h["uti_total"] == 0).astype(int) * 8).round(1)
    return h


def hpp_df() -> pd.DataFrame:
    base = hospitais_df()
    hpp_base = base[base["tipo"] == "HPP"].copy()
    rows = []
    for _, r in hpp_base.iterrows():
        rows.append({
            "nome": r["nome"], "cnes": r["cnes"], "municipio": r["municipio"], "regiao": r["regiao"], "endereco": r["endereco"], "lat": r["lat"], "lon": r["lon"],
            "leitos_informados": int(r["leitos_clinicos"] + r["leitos_cirurgicos"]), "leitos_operacionais": max(8, int((r["leitos_clinicos"] + r["leitos_cirurgicos"]) * 0.7)),
            "producao_anual": int(r["producao_anual"]), "ocupacao": int(r["ocupacao"]),
            "distancia_resolutivo_min": 65 if r["municipio"] == "Jangada" else 185,
            "servicos_declarados": "clínica; estabilização; observação", "servicos_realizados": "observação; clínica simples",
            "equipe_minima": "parcial", "funciona_24h": "sim", "centro_cirurgico_ativo": "não", "parto": "não" if r["municipio"] == "Jangada" else "eventual",
            "sala_estabilizacao": "sim", "ambulancia": "sim", "custo_mensal": 460000 if r["municipio"] == "Jangada" else 540000,
            "essencialidade": "baixa" if r["municipio"] == "Jangada" else "alta", "ociosidade": "alta" if r["ocupacao"] < 30 else "moderada",
            "confiabilidade": "média", "recomendacao": "integrar a hospital regional próximo" if r["municipio"] == "Jangada" else "manter e fortalecer",
        })
    return pd.concat([pd.DataFrame(rows), pd.DataFrame(HPP_EXTRA)], ignore_index=True)


def haversine_km(lat1, lon1, lat2, lon2) -> float:
    r = 6371
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlambda / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def acessibilidade_municipios() -> pd.DataFrame:
    m = municipios_df()
    h = hospitais_df()
    resolutivos = h[h["tipo"].isin(["estadual", "hospital regional", "filantrópico", "municipal"])]
    out = []
    for _, mun in m.iterrows():
        best = None
        for _, hosp in resolutivos.iterrows():
            km = haversine_km(mun["lat"], mun["lon"], hosp["lat"], hosp["lon"])
            tempo = km / 62 * 60
            if best is None or tempo < best["tempo_min"]:
                best = {"hospital_mais_proximo": hosp["nome"], "municipio_hospital": hosp["municipio"], "distancia_km": km, "tempo_min": tempo}
        tempo = best["tempo_min"]
        if tempo <= 60:
            classe = "adequada"
        elif tempo <= 120:
            classe = "atenção"
        elif tempo <= 240:
            classe = "difícil"
        else:
            classe = "crítica"
        out.append({**mun.to_dict(), **best, "distancia_km": round(best["distancia_km"], 1), "tempo_min": round(tempo, 0), "acessibilidade": classe})
    return pd.DataFrame(out).sort_values("tempo_min", ascending=False)


def pares_sobreposicao(max_km: float = 85) -> pd.DataFrame:
    h = hospitais_df().reset_index(drop=True)
    pares = []
    for i in range(len(h)):
        for j in range(i + 1, len(h)):
            km = haversine_km(h.loc[i, "lat"], h.loc[i, "lon"], h.loc[j, "lat"], h.loc[j, "lon"])
            if km <= max_km:
                pares.append({"hospital_a": h.loc[i, "nome"], "municipio_a": h.loc[i, "municipio"], "hospital_b": h.loc[j, "nome"], "municipio_b": h.loc[j, "municipio"], "distancia_km": round(km, 1), "leitura": "avaliar duplicidade, papel assistencial e pactuação regional"})
    return pd.DataFrame(pares).sort_values("distancia_km") if pares else pd.DataFrame(columns=["hospital_a","municipio_a","hospital_b","municipio_b","distancia_km","leitura"])


def indicadores_executivos() -> dict:
    h = hospitais_df()
    hp = hpp_df()
    a = acessibilidade_municipios()
    return {
        "hospitais": len(h),
        "hpp": len(hp),
        "estrategicos": int(h["situacao"].isin(["estratégico", "sobrecarregado", "crítico", "em expansão"]).sum()),
        "ociosos": int((h["situacao"] == "ocioso").sum() + (hp["ociosidade"] == "alta").sum()),
        "municipios_criticos": int(a["acessibilidade"].isin(["difícil", "crítica"]).sum()),
        "regioes_vazio": int(a[a["acessibilidade"].isin(["difícil", "crítica"])] ["regiao"].nunique()),
        "pop_baixa_acessibilidade": int(a[a["acessibilidade"].isin(["difícil", "crítica"])] ["populacao"].sum()),
        "expansao_2028": int(h[h["expansao"].isin(["alta", "média"]) & h["situacao"].isin(["sobrecarregado", "crítico", "em expansão", "estratégico"])].shape[0]),
        "criticos_15anos": int(h[h["situacao"].isin(["crítico", "sobrecarregado"])].shape[0] + (hp["recomendacao"].str.contains("descontinuidade|reavaliar|integrar", case=False, na=False)).sum()),
    }


def alertas_executivos_rede() -> list[str]:
    a = acessibilidade_municipios()
    h = hospitais_df()
    hp = hpp_df()
    alerts = []
    crit = a[a["tempo_min"] > 120].head(5)
    for _, r in crit.iterrows():
        alerts.append(f"🔴 {r['municipio']} está a aproximadamente {int(r['tempo_min'])} min do hospital resolutivo mais próximo ({r['hospital_mais_proximo']}).")
    crescimento = h[(h["crescimento"].isin(["alto", "muito alto"])) & (h["situacao"].isin(["sobrecarregado", "crítico"]))]
    for _, r in crescimento.head(3).iterrows():
        alerts.append(f"🟠 {r['regiao']} combina crescimento populacional {r['crescimento']} com hospital em situação {r['situacao']}: {r['nome']}.")
    ociosos = hp[(hp["ociosidade"] == "alta") & (hp["essencialidade"].isin(["baixa", "média"]))]
    for _, r in ociosos.head(3).iterrows():
        alerts.append(f"🟡 {r['nome']} apresenta baixa produção/ocupação e essencialidade {r['essencialidade']}; exige validação antes de decisão financeira.")
    sobrecarga = h[h["situacao"] == "sobrecarregado"].head(3)
    for _, r in sobrecarga.iterrows():
        alerts.append(f"⚠️ {r['nome']} tem sobrecarga potencial ({r['ocupacao']}% de ocupação simulada) e deve entrar na carteira 2028.")
    pares = pares_sobreposicao(90).head(2)
    for _, r in pares.iterrows():
        alerts.append(f"🔁 {r['municipio_a']} e {r['municipio_b']} possuem hospitais próximos ({r['distancia_km']} km); avaliar se há duplicidade ou complementaridade.")
    return alerts[:10]


def capacidade_demanda_df() -> pd.DataFrame:
    h = hospitais_df().copy()
    acesso = acessibilidade_municipios().groupby("hospital_mais_proximo", as_index=False).agg(municipios_dependentes=("municipio","count"), pop_acesso=("populacao","sum"), tempo_medio=("tempo_min","mean"), tempo_max=("tempo_min","max"))
    df = h.merge(acesso, left_on="nome", right_on="hospital_mais_proximo", how="left")
    for c in ["municipios_dependentes", "pop_acesso", "tempo_medio", "tempo_max"]:
        df[c] = df[c].fillna(0)
    df["pop_total_pressao"] = df["pop_ref"] + df["pop_acesso"] * 0.35
    df["leitos_por_100k_ref"] = (df["leitos_totais"] / df["pop_total_pressao"].replace(0, 1) * 100000).round(1)
    df["score_pressao"] = (df["ocupacao"] * 0.5 + (100 - df["leitos_por_100k_ref"].clip(0, 100)) * 0.25 + df["tempo_max"].clip(0, 240) * 0.08 + (df["uti_total"] == 0).astype(int) * 8).round(1)
    def classe(x):
        if x >= 85: return "crítico"
        if x >= 72: return "sobrecarregado"
        if x >= 58: return "em atenção"
        if x >= 38: return "adequado"
        return "ocioso"
    df["classificacao"] = df["score_pressao"].apply(classe)
    return df.sort_values("score_pressao", ascending=False)


def area_influencia_df() -> pd.DataFrame:
    a = acessibilidade_municipios()
    h = hospitais_df()
    rows = []
    for _, hosp in h.iterrows():
        mun = a[a["hospital_mais_proximo"] == hosp["nome"]]
        if mun.empty:
            refs = [x.strip() for x in str(hosp["municipios_ref"]).split(";") if x.strip()]
            rows.append({"hospital": hosp["nome"], "municipio": hosp["municipio"], "regiao": hosp["regiao"], "municipios_referenciados": hosp["municipios_ref"], "populacao_coberta": hosp["pop_ref"], "distancia_media_min": 0, "distancia_maxima_min": 0, "servicos": hosp["servicos_ofertados"], "capacidade_estimada": hosp["capacidade_indice"], "situacao_area": "referência pactuada, mas não é o hospital mais próximo no recorte simulado", "sobreposicoes": "avaliar pactuação", "vazios": "validar com regulação"})
        else:
            vazios = "sem vazio crítico" if mun["tempo_min"].max() <= 120 else "há município dependente acima de 2h"
            situacao = "adequada" if mun["tempo_min"].mean() <= 75 and hosp["ocupacao"] < 90 else "atenção/sobrecarga"
            rows.append({"hospital": hosp["nome"], "municipio": hosp["municipio"], "regiao": hosp["regiao"], "municipios_referenciados": "; ".join(mun["municipio"].tolist()), "populacao_coberta": int(mun["populacao"].sum()), "distancia_media_min": round(mun["tempo_min"].mean(), 0), "distancia_maxima_min": round(mun["tempo_min"].max(), 0), "servicos": hosp["servicos_ofertados"], "capacidade_estimada": hosp["capacidade_indice"], "situacao_area": situacao, "sobreposicoes": "ver pares próximos" if hosp["municipio"] in pares_sobreposicao(90)[["municipio_a","municipio_b"]].values else "baixa", "vazios": vazios})
    return pd.DataFrame(rows)


def cenarios_df() -> pd.DataFrame:
    cap = capacidade_demanda_df()
    cenarios = []
    for ano, fator_pop, fator_demanda in [(2026, 1.00, 1.00), (2028, 1.08, 1.13), (2041, 1.42, 1.65)]:
        for _, r in cap.iterrows():
            pop = int(r["pop_total_pressao"] * fator_pop)
            demanda = int(r["producao_anual"] * fator_demanda)
            pressao_leitos = round((r["ocupacao"] * fator_demanda * fator_pop), 1)
            if pressao_leitos > 100:
                necessidade = "ampliar leitos/UTI e reorganizar fluxos"
            elif pressao_leitos > 88:
                necessidade = "fortalecer capacidade e monitorar filas"
            elif pressao_leitos < 45:
                necessidade = "reestruturar papel ou converter perfil"
            else:
                necessidade = "manter e qualificar"
            cenarios.append({"cenario": f"{ano}", "hospital": r["nome"], "regiao": r["regiao"], "populacao_referencia": pop, "demanda_estimada": demanda, "pressao_leitos_%": pressao_leitos, "pressao_urgencia": "alta" if r["urgencia"] == "sim" and pressao_leitos > 85 else "moderada", "necessidade_expansao": necessidade, "ampliar_papel_regional": "sim" if r["classificacao"] in ["crítico", "sobrecarregado"] and r["tipo"] != "HPP" else "não", "reestruturar": "sim" if r["tipo"] == "HPP" or r["classificacao"] == "ocioso" else "não", "novo_arranjo": "sim" if pressao_leitos > 100 or r["tipo"] == "HPP" else "monitorar"})
    return pd.DataFrame(cenarios)


def matriz_decisao_hpp() -> pd.DataFrame:
    hp = hpp_df().copy()
    def pontuar(r):
        score = 0
        score += 20 if r["distancia_resolutivo_min"] > 180 else 14 if r["distancia_resolutivo_min"] > 120 else 7
        score += 15 if r["essencialidade"] == "alta" else 9 if r["essencialidade"] == "média" else 2
        score += 12 if r["funciona_24h"] == "sim" else 3
        score += 10 if r["sala_estabilizacao"] == "sim" else 4
        score += 8 if r["equipe_minima"] == "completa" else 5 if r["equipe_minima"] == "parcial" else 1
        score += 10 if r["ocupacao"] >= 50 else 5 if r["ocupacao"] >= 30 else 1
        score += 10 if r["producao_anual"] >= 4500 else 5 if r["producao_anual"] >= 2500 else 1
        score += 8 if r["custo_mensal"] <= 520000 else 4 if r["custo_mensal"] <= 620000 else 1
        score += 7 if r["confiabilidade"] == "alta" else 4 if r["confiabilidade"] == "média" else 0
        return score
    hp["pontuacao"] = hp.apply(pontuar, axis=1)
    def classe(s):
        if s >= 78: return "essencial"
        if s >= 65: return "estratégico"
        if s >= 52: return "reestruturar"
        if s >= 40: return "converter"
        if s >= 28: return "ocioso"
        return "candidato à descontinuidade"
    hp["classificacao_matriz"] = hp["pontuacao"].apply(classe)
    hp.loc[hp["confiabilidade"] == "baixa", "classificacao_matriz"] = "inconclusivo/visita técnica"
    # Alias de compatibilidade para telas antigas/novas do módulo HPP.
    hp["classificacao"] = hp["classificacao_matriz"]
    return hp.sort_values("pontuacao", ascending=False)


def recomendacoes_estrategicas() -> pd.DataFrame:
    cap = capacidade_demanda_df()
    hp = matriz_decisao_hpp()
    rows = []
    for _, r in cap.iterrows():
        if r["classificacao"] in ["crítico", "sobrecarregado"] and r["tipo"] != "HPP":
            rows.append({"prioridade":"alta", "regiao":r["regiao"], "unidade":r["nome"], "recomendacao":"fortalecer hospital regional e ampliar capacidade", "justificativa":f"Pressão assistencial {r['score_pressao']} e ocupação {r['ocupacao']}%.", "horizonte":"2028"})
        if r["uti_total"] == 0 and r["pop_ref"] > 100000:
            rows.append({"prioridade":"alta", "regiao":r["regiao"], "unidade":r["nome"], "recomendacao":"avaliar implantação/ampliação de UTI ou estabilização avançada", "justificativa":"População de referência elevada sem UTI simulada.", "horizonte":"2028"})
    for _, r in hp.iterrows():
        if r["classificacao_matriz"] in ["converter", "ocioso", "candidato à descontinuidade", "inconclusivo/visita técnica"]:
            rows.append({"prioridade":"média" if "visita" in r["classificacao_matriz"] else "alta", "regiao":r["regiao"], "unidade":r["nome"], "recomendacao":r["recomendacao"], "justificativa":f"Matriz HPP: {r['classificacao_matriz']} ({r['pontuacao']} pontos), ocupação {r['ocupacao']}%.", "horizonte":"2026-2028"})
    acesso = acessibilidade_municipios()
    for _, r in acesso[acesso["tempo_min"] > 120].head(6).iterrows():
        rows.append({"prioridade":"alta", "regiao":r["regiao"], "unidade":r["municipio"], "recomendacao":"priorizar transporte sanitário/remoção e pactuação com referência regional", "justificativa":f"Tempo simulado até hospital resolutivo: {int(r['tempo_min'])} min.", "horizonte":"imediato"})
    pares = pares_sobreposicao(90)
    for _, r in pares.head(4).iterrows():
        rows.append({"prioridade":"média", "regiao":"territorial", "unidade":f"{r['municipio_a']} / {r['municipio_b']}", "recomendacao":"evitar duplicidade de hospital em municípios vizinhos e definir papel complementar", "justificativa":f"Hospitais a {r['distancia_km']} km.", "horizonte":"2028"})
    return pd.DataFrame(rows).drop_duplicates().reset_index(drop=True)


def salvar_validacao_hpp(registro: dict) -> None:
    VALIDACAO_HPP_PATH.parent.mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame([registro])
    if VALIDACAO_HPP_PATH.exists():
        atual = pd.read_csv(VALIDACAO_HPP_PATH)
        df = pd.concat([atual, df], ignore_index=True)
    df.to_csv(VALIDACAO_HPP_PATH, index=False)


def validacoes_hpp_df() -> pd.DataFrame:
    if VALIDACAO_HPP_PATH.exists():
        return pd.read_csv(VALIDACAO_HPP_PATH)
    return pd.DataFrame()


def aglomeracoes_populacionais_df(raio_km: float = 120) -> pd.DataFrame:
    """Calcula polos candidatos por aglomeração populacional simulada.

    A lógica usa os municípios fictícios já existentes no protótipo, soma a população
    em um raio territorial e cruza com distância até hospital resolutivo, crescimento
    populacional e presença/ausência de hospital local.
    """
    m = municipios_df().copy()
    h = hospitais_df().copy()
    resolutivos = h[h["tipo"].isin(["estadual", "hospital regional", "filantrópico", "municipal"])]
    hospitais_por_municipio = h.groupby("municipio", as_index=False).agg(
        hospitais_existentes=("nome", "count"),
        leitos_existentes=("leitos_totais", "sum"),
        uti_existente=("uti_total", "sum"),
        situacoes=("situacao", lambda x: "; ".join(sorted(set(x)))),
        tipos=("tipo", lambda x: "; ".join(sorted(set(x)))),
    )

    rows = []
    for _, polo in m.iterrows():
        membros = []
        for _, mun in m.iterrows():
            km = haversine_km(polo["lat"], polo["lon"], mun["lat"], mun["lon"])
            if km <= raio_km:
                membros.append({**mun.to_dict(), "distancia_ao_polo_km": round(km, 1)})
        membros_df = pd.DataFrame(membros)
        pop_aglomerada = int(membros_df["populacao"].sum()) if not membros_df.empty else int(polo["populacao"])
        qtd_municipios = int(membros_df["municipio"].nunique()) if not membros_df.empty else 1
        pop_media = pop_aglomerada / max(qtd_municipios, 1)

        best = None
        for _, hosp in resolutivos.iterrows():
            km = haversine_km(polo["lat"], polo["lon"], hosp["lat"], hosp["lon"])
            tempo = km / 62 * 60
            if best is None or tempo < best["tempo"]:
                best = {"hospital": hosp["nome"], "municipio_hospital": hosp["municipio"], "km": km, "tempo": tempo}

        crescimento_peso = {"baixo": 0, "médio": 8, "alto": 15, "muito alto": 22}.get(polo["crescimento"], 8)
        pop_score = min(35, pop_aglomerada / 15000)
        municipios_score = min(12, qtd_municipios * 2.2)
        distancia_score = min(25, max(0, best["tempo"] - 45) / 5)
        sem_uti_bonus = 10
        hosp_local = hospitais_por_municipio[hospitais_por_municipio["municipio"] == polo["municipio"]]
        if not hosp_local.empty and int(hosp_local.iloc[0]["uti_existente"]) > 0:
            sem_uti_bonus = 0
        elif not hosp_local.empty:
            sem_uti_bonus = 5
        score = round(min(100, pop_score + municipios_score + distancia_score + crescimento_peso + sem_uti_bonus), 1)

        if score >= 78:
            classe = "crítica"
        elif score >= 64:
            classe = "alta"
        elif score >= 48:
            classe = "moderada"
        else:
            classe = "baixa"

        if hosp_local.empty:
            if pop_aglomerada >= 90000 and best["tempo"] >= 90:
                recomendacao = "estudar implantação de hospital regional ou novo arranjo resolutivo"
            elif pop_aglomerada >= 70000:
                recomendacao = "estudar unidade de estabilização robusta e referência pactuada"
            else:
                recomendacao = "priorizar transporte sanitário e pactuação regional"
        else:
            tipos = str(hosp_local.iloc[0]["tipos"])
            situacoes = str(hosp_local.iloc[0]["situacoes"])
            if "HPP" in tipos and score >= 55:
                recomendacao = "avaliar conversão/qualificação do HPP como hospital local qualificado"
            elif "sobrecarregado" in situacoes or "crítico" in situacoes:
                recomendacao = "fortalecer hospital existente e ampliar papel regional"
            elif pop_aglomerada >= 150000 and int(hosp_local.iloc[0]["uti_existente"]) == 0:
                recomendacao = "avaliar UTI, centro diagnóstico e maior resolutividade regional"
            else:
                recomendacao = "manter monitoramento e organizar fluxos regionais"

        justificativa = (
            f"Aglomeração de {pop_aglomerada:,} habitantes em {qtd_municipios} municípios no raio simulado de {int(raio_km)} km; "
            f"crescimento {polo['crescimento']}; hospital resolutivo mais próximo a {int(best['tempo'])} min."
        ).replace(",", ".")

        rows.append({
            "polo_candidato": polo["municipio"],
            "regiao": polo["regiao"],
            "macrorregiao": polo["macrorregiao"],
            "lat": polo["lat"],
            "lon": polo["lon"],
            "pop_municipio_polo": int(polo["populacao"]),
            "pop_aglomerada_120km": pop_aglomerada,
            "municipios_no_raio_120km": qtd_municipios,
            "pop_media_por_municipio": round(pop_media, 0),
            "crescimento_predominante": polo["crescimento"],
            "hospital_resolutivo_mais_proximo": best["hospital"],
            "municipio_hospital_resolutivo": best["municipio_hospital"],
            "distancia_ate_hospital_resolutivo_km": round(best["km"], 1),
            "tempo_ate_hospital_resolutivo_min": round(best["tempo"], 0),
            "hospitais_existentes_no_polo": int(hosp_local.iloc[0]["hospitais_existentes"]) if not hosp_local.empty else 0,
            "leitos_existentes_no_polo": int(hosp_local.iloc[0]["leitos_existentes"]) if not hosp_local.empty else 0,
            "uti_existente_no_polo": int(hosp_local.iloc[0]["uti_existente"]) if not hosp_local.empty else 0,
            "score_potencial": score,
            "classe_prioridade": classe,
            "recomendacao_preliminar": recomendacao,
            "justificativa": justificativa,
        })
    df = pd.DataFrame(rows)
    return df.sort_values(["score_potencial", "pop_aglomerada_120km"], ascending=[False, False]).reset_index(drop=True)


def municipios_do_aglomerado(polo: str, raio_km: float = 120) -> pd.DataFrame:
    m = municipios_df().copy()
    base = m[m["municipio"] == polo]
    if base.empty:
        return pd.DataFrame(columns=["municipio", "regiao", "macrorregiao", "populacao", "distancia_ao_polo_km", "crescimento"])
    p = base.iloc[0]
    rows = []
    for _, mun in m.iterrows():
        km = haversine_km(p["lat"], p["lon"], mun["lat"], mun["lon"])
        if km <= raio_km:
            rows.append({
                "municipio": mun["municipio"],
                "regiao": mun["regiao"],
                "macrorregiao": mun["macrorregiao"],
                "populacao": int(mun["populacao"]),
                "distancia_ao_polo_km": round(km, 1),
                "crescimento": mun["crescimento"],
            })
    return pd.DataFrame(rows).sort_values("distancia_ao_polo_km").reset_index(drop=True)


def recomendacoes_aglomeracoes() -> pd.DataFrame:
    ag = aglomeracoes_populacionais_df()
    rows = []
    for _, r in ag[ag["classe_prioridade"].isin(["alta", "crítica"])].head(8).iterrows():
        prioridade = "alta" if r["classe_prioridade"] == "crítica" else "média"
        rows.append({
            "prioridade": prioridade,
            "regiao": r["regiao"],
            "unidade": r["polo_candidato"],
            "recomendacao": r["recomendacao_preliminar"],
            "justificativa": r["justificativa"],
            "horizonte": "2028-2041",
        })
    return pd.DataFrame(rows)
