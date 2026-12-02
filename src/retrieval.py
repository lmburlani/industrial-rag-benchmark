import json
from functools import lru_cache
from pathlib import Path
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from db import query

KNOWLEDGE_PATH = Path(__file__).resolve().parents[1] / "data" / "knowledge.json"
MODEL_NAME = "paraphrase-multilingual-MiniLM-L12-v2"  # base e perguntas estão em português

# resumo de cada máquina em texto: é assim que um RAG "enxerga" dados numéricos
SUMMARY_SQL = """
SELECT machine_id, machine_type, factory,
       ROUND(AVG(temperature), 1) AS temp, ROUND(AVG(pressure), 1) AS pressure,
       ROUND(AVG(vibration), 2) AS vib, ROUND(SUM(energy_kwh)) AS energy,
       SUM(is_anomaly::INT) AS anomalies
FROM sensor_readings
GROUP BY machine_id, machine_type, factory
ORDER BY machine_id
"""


def load_docs():
    docs = json.loads(KNOWLEDGE_PATH.read_text(encoding="utf-8"))
    for r in query(SUMMARY_SQL).itertuples():
        docs.append({
            "id": f"summary_machine_{r.machine_id}",
            "text": (f"Máquina {r.machine_id} ({r.machine_type}, {r.factory}): temperatura média {r.temp} °C, "
                     f"pressão média {r.pressure} bar, vibração média {r.vib}, "
                     f"consumo total de energia {r.energy:.0f} kWh, {r.anomalies} leituras anômalas."),
        })
    return docs


class Retriever:
    def __init__(self, method="embeddings"):
        self.docs = load_docs()
        texts = [d["text"] for d in self.docs]
        if method == "tfidf":
            vectorizer = TfidfVectorizer(strip_accents="unicode")
            self.matrix = vectorizer.fit_transform(texts)
            self.encode = lambda q: vectorizer.transform([q])
        else:
            from sentence_transformers import SentenceTransformer
            model = SentenceTransformer(MODEL_NAME)
            self.matrix = model.encode(texts, normalize_embeddings=True)
            self.encode = lambda q: model.encode([q], normalize_embeddings=True)

    def search(self, question, k=3):
        scores = cosine_similarity(self.encode(question), self.matrix)[0]
        top = scores.argsort()[::-1][:k]
        return [{**self.docs[i], "score": float(scores[i])} for i in top]


@lru_cache(maxsize=None)
def get_retriever(method="embeddings"):
    return Retriever(method)
