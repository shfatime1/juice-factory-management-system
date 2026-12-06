"""Bağlı nasazlıqlar arasında TF-IDF və kosinus oxşarlığı ilə axtarış."""

import re

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


EQUIPMENT_TAG = re.compile(r"\bZ[0-9]{2}(?:-[A-Z0-9]+){2,}\b", re.IGNORECASE)


def find_similar(connection, fault, can_view, limit=3):
    """Yalnız istifadəçinin baxa bildiyi bağlı nasazlıqları sıralayır."""
    query = EQUIPMENT_TAG.sub(" ", fault.get("tesvir") or "").strip()
    if not query:
        return []
    target = connection.execute("SELECT tip FROM equipment WHERE tag = ?", (fault["qurgu_tag"],)).fetchone()
    target_type = target["tip"] if target else ""
    candidates = connection.execute("""SELECT f.*, e.tip AS qurgu_tipi FROM faults f
        LEFT JOIN equipment e ON e.tag = f.qurgu_tag
        WHERE f.status = 'baglandi' AND f.id != ? AND TRIM(COALESCE(f.tesvir, '')) != ''
        ORDER BY f.id DESC""", (fault["id"],)).fetchall()
    candidates = [dict(row) for row in candidates if can_view(connection, row)]
    if not candidates:
        return []

    descriptions = [EQUIPMENT_TAG.sub(" ", row["tesvir"]) for row in candidates]
    documents = [f"{query} {target_type or ''}"]
    documents.extend(f"{description} {row['qurgu_tipi'] or ''}" for row, description in zip(candidates, descriptions))
    vectorizer = TfidfVectorizer()
    try:
        matrix = vectorizer.fit_transform(documents)
    except ValueError as error:
        if "empty vocabulary" in str(error):
            return []
        raise
    scores = cosine_similarity(matrix[0:1], matrix[1:]).ravel()
    # Qurğu tipi və ya etiketi təkbaşına uyğunluq sayılmır.
    analyzer = vectorizer.build_analyzer()
    query_words = set(analyzer(query))
    ranked = sorted(zip(candidates, scores, descriptions), key=lambda item: (-item[1], -item[0]["id"]))
    return [{**row, "oxsarliq": round(float(score) * 100)} for row, score, description in ranked
            if score > 0 and query_words.intersection(analyzer(description))][:limit]
