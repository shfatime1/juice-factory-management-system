"""Bağlı nasazlıqlar arasında TF-IDF və kosinus oxşarlığı ilə axtarış."""

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


def find_similar(connection, fault, can_view, limit=3):
    """Yalnız istifadəçinin baxa bildiyi bağlı nasazlıqları sıralayır."""
    if not (fault.get("tesvir") or "").strip():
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

    def document(description, equipment_type):
        return f"{description or ''} {equipment_type or ''}"

    documents = [document(fault["tesvir"], target_type)]
    documents.extend(document(row["tesvir"], row["qurgu_tipi"]) for row in candidates)
    vectorizer = TfidfVectorizer()
    try:
        matrix = vectorizer.fit_transform(documents)
    except ValueError as error:
        if "empty vocabulary" in str(error):
            return []
        raise
    scores = cosine_similarity(matrix[0:1], matrix[1:]).ravel()
    # Yalnız qurğu tipinin eyni olması əlaqəsiz təsvirləri təklif etməsin.
    analyzer = vectorizer.build_analyzer()
    query_words = set(analyzer(fault["tesvir"]))
    ranked = sorted(zip(candidates, scores), key=lambda item: (-item[1], -item[0]["id"]))
    return [{**row, "oxsarliq": round(float(score) * 100)} for row, score in ranked
            if score > 0 and query_words.intersection(analyzer(row["tesvir"]))][:limit]
