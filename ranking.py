import numpy as np
from sklearn.metrics.pairwise import cosine_similarity
from embeddings import get_embedding, string_to_embedding
from models import get_candidates_by_job, get_job_by_id, get_db


def rank_candidates(resume_embedding, job_embedding):
    """
    Compute cosine similarity between resume and job description embeddings.
    Returns a float score between 0.0 and 1.0.
    """
    if isinstance(resume_embedding, list):
        resume_embedding = np.array(resume_embedding)
    if isinstance(job_embedding, list):
        job_embedding = np.array(job_embedding)

    # Reshape for sklearn
    resume_vec = resume_embedding.reshape(1, -1)
    job_vec    = job_embedding.reshape(1, -1)

    score = cosine_similarity(resume_vec, job_vec)[0][0]
    return float(score)


def score_resume_against_job(resume_text, job_description_text):
    """
    Full pipeline: takes raw text and returns a similarity score (0–100).
    """
    resume_embedding = get_embedding(resume_text)
    job_embedding    = get_embedding(job_description_text)
    score            = rank_candidates(resume_embedding, job_embedding)
    return round(score * 100, 2)


def get_ranked_candidates_for_job(job_id):
    """
    Fetch all candidates for a job and return them sorted by score descending.
    Returns a list of dicts with candidate info and score.
    """
    job        = get_job_by_id(job_id)
    candidates = get_candidates_by_job(job_id)

    if not job or not candidates:
        return []

    job_embedding = get_embedding(job["description"])
    ranked        = []

    for candidate in candidates:
        try:
            if candidate["embedding"]:
                resume_embedding = string_to_embedding(candidate["embedding"])
            else:
                resume_embedding = get_embedding(candidate["resume_text"])

            score = rank_candidates(resume_embedding, job_embedding)

            ranked.append({
                "id"       : candidate["id"],
                "name"     : candidate["name"],
                "filename" : candidate["filename"],
                "score"    : round(score * 100, 2),
                "job_id"   : job_id,
            })
        except Exception as e:
            print(f"⚠️ Skipping candidate {candidate['id']}: {e}")
            continue

    # Sort by score descending
    ranked.sort(key=lambda x: x["score"], reverse=True)
    return ranked


def update_all_scores_for_job(job_id):
    """
    Recalculate and update scores for all candidates of a given job in DB.
    """
    job = get_job_by_id(job_id)
    if not job:
        return

    job_embedding = get_embedding(job["description"])
    candidates    = get_candidates_by_job(job_id)
    conn          = get_db()

    for candidate in candidates:
        try:
            if candidate["embedding"]:
                resume_embedding = string_to_embedding(candidate["embedding"])
            else:
                resume_embedding = get_embedding(candidate["resume_text"])

            score = rank_candidates(resume_embedding, job_embedding)
            conn.execute(
                "UPDATE candidates SET score = ? WHERE id = ?",
                (round(score * 100, 2), candidate["id"])
            )
        except Exception as e:
            print(f"⚠️ Could not update candidate {candidate['id']}: {e}")
            continue

    conn.commit()
    conn.close()
    print(f"✅ Scores updated for job_id={job_id}")


if __name__ == "__main__":
    # Quick test
    resume_text = """
    John Doe | Python Developer
    Skills: Python, Flask, Machine Learning, NLP, SQL, Docker
    Experience: 4 years building AI-powered applications.
    """
    job_text = """
    We are looking for a Python Developer with experience in
    Machine Learning, NLP, Flask, and REST APIs.
    """
    score = score_resume_against_job(resume_text, job_text)
    print(f"✅ Match Score: {score}%")