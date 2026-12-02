def top(expr, n):
    return f"SELECT machine_id FROM sensor_readings GROUP BY machine_id ORDER BY {expr} DESC LIMIT {n}"


ANOMALOUS = "SELECT DISTINCT machine_id FROM sensor_readings WHERE is_anomaly"
HIGH_INSPECTION = ("SELECT machine_id FROM maintenance_events "
                   "WHERE event_type = 'inspection_required' AND severity = 'high'")

# gold_sql: gabarito numérico | doc: texto que deveria ser recuperado
# keywords: a resposta precisa citar pelo menos 2 (ou a única, se só houver 1)
CASES = [
    # numéricas: só o SQL responde
    {"category": "numérica", "question": "Quais são as 3 máquinas com maior vibração média?",
     "gold_sql": top("AVG(vibration)", 3)},
    {"category": "numérica", "question": "Quais são as 3 máquinas com maior temperatura média?",
     "gold_sql": top("AVG(temperature)", 3)},
    {"category": "numérica", "question": "Quais são as 3 máquinas com maior pressão média?",
     "gold_sql": top("AVG(pressure)", 3)},
    {"category": "numérica", "question": "Quais são as 3 máquinas com maior consumo total de energia?",
     "gold_sql": top("SUM(energy_kwh)", 3)},
    {"category": "numérica", "question": "Quais máquinas tiveram leituras anômalas?",
     "gold_sql": ANOMALOUS},
    {"category": "numérica", "question": "Quais máquinas tiveram evento de inspeção com severidade alta?",
     "gold_sql": HIGH_INSPECTION},
    # conceituais: só a base de conhecimento responde
    {"category": "conceitual", "question": "O que pode indicar um aumento sustentado de vibração?",
     "doc": "metric_vibration", "keywords": ["rolamento", "desbalanceamento", "folga"]},
    {"category": "conceitual", "question": "O que significa pressão fora da faixa normal?",
     "doc": "metric_pressure", "keywords": ["vazamento", "bloqueio", "controle"]},
    {"category": "conceitual", "question": "Como interpretar um aumento no consumo de energia?",
     "doc": "metric_energy", "keywords": ["carga", "eficiência"]},
    {"category": "conceitual", "question": "Como o rótulo de anomalia é definido neste dataset?",
     "doc": "anomaly_definition", "keywords": ["simulad", "gerad", "linha de base"]},
    {"category": "conceitual", "question": "Quais são as falhas típicas de bombas?",
     "doc": "machine_pump", "keywords": ["cavitação", "vedação", "desalinhamento"]},
    {"category": "conceitual", "question": "Quais são as falhas típicas de compressores?",
     "doc": "machine_compressor", "keywords": ["superaquecimento", "vazamento", "válvula"]},
    {"category": "conceitual", "question": "Quais são as falhas típicas de esteiras?",
     "doc": "machine_conveyor", "keywords": ["correia", "desalinhamento", "rolamento"]},
    {"category": "conceitual", "question": "O que significa severidade alta em um evento de manutenção?",
     "doc": "severity_levels", "keywords": ["imediata"]},
    # mistas: precisam dos dois
    {"category": "mista", "question": "Qual máquina tem a maior vibração média e o que isso pode indicar?",
     "gold_sql": top("AVG(vibration)", 1), "doc": "metric_vibration",
     "keywords": ["rolamento", "desbalanceamento", "folga"]},
    {"category": "mista", "question": "Quais são as 3 máquinas com maior temperatura média e qual a causa possível?",
     "gold_sql": top("AVG(temperature)", 3), "doc": "metric_temperature",
     "keywords": ["atrito", "refrigeração", "sobrecarga"]},
    {"category": "mista", "question": "Quais máquinas tiveram leituras anômalas e o que o rótulo de anomalia significa?",
     "gold_sql": ANOMALOUS, "doc": "anomaly_definition", "keywords": ["simulad", "gerad", "linha de base"]},
    {"category": "mista", "question": "Qual máquina consome mais energia no total e como interpretar consumo alto?",
     "gold_sql": top("SUM(energy_kwh)", 1), "doc": "metric_energy", "keywords": ["carga", "eficiência"]},
    {"category": "mista", "question": "Qual máquina tem a maior pressão média e o que pressão fora da faixa pode indicar?",
     "gold_sql": top("AVG(pressure)", 1), "doc": "metric_pressure", "keywords": ["vazamento", "bloqueio", "controle"]},
]
