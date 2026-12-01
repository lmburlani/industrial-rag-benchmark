from functools import lru_cache
from pathlib import Path
import json
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

KNOWLEDGE_PATH = Path(__file__).resolve().parents[1] / "data" / "knowledge.json"
MODEL_NAME = "paraphrase-multilingual-MiniLM-L12-v2"  # base e perguntas estão em português


class Retriever:
    def __init__(self, method="embeddings"):
        self.docs = json.loads(KNOWLEDGE_PATH.read_text(encoding="utf-8"))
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
