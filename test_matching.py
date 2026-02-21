"""
test_matching.py
Run this to verify your resume-job matching is working correctly.
Usage: python test_matching.py
"""

from embeddings import get_embedding
from ranking import rank_candidates


def test_match(label, resume_text, job_text, expect_high=True):
    r_emb = get_embedding(resume_text)
    j_emb = get_embedding(job_text)
    score = round(rank_candidates(r_emb, j_emb) * 100, 2)

    if expect_high:
        status = "✅ PASS" if score >= 50 else "❌ FAIL"
    else:
        status = "✅ PASS" if score < 40 else "❌ FAIL"

    print(f"{status} | {label:<35} | Score: {score}%")
    return score


print("=" * 65)
print("  AI HR RECRUITER — Resume Matching Test")
print("=" * 65)

# ── Test 1: Perfect Match ─────────────────────────────────────
test_match(
    label      = "Perfect match (same skills)",
    resume_text= "Software tester with 4 years experience. Skills: selenium, manual testing, jira, agile, SQL, test cases, bug reporting",
    job_text   = "We need a software tester with selenium, manual testing, agile, jira experience and strong SQL skills",
    expect_high= True
)

# ── Test 2: Good Match ────────────────────────────────────────
test_match(
    label      = "Good match (similar role)",
    resume_text= "QA engineer experienced in automation testing, python scripting, API testing, postman",
    job_text   = "Hiring QA engineer for automation and API testing with python knowledge",
    expect_high= True
)

# ── Test 3: Partial Match ─────────────────────────────────────
test_match(
    label      = "Partial match (some skills overlap)",
    resume_text= "Python developer with flask, django, SQL, REST APIs and 3 years experience",
    job_text   = "Software tester with selenium, python, SQL and automation skills",
    expect_high= True
)

# ── Test 4: Poor Match ────────────────────────────────────────
test_match(
    label      = "Poor match (different field)",
    resume_text= "Chef with 5 years cooking experience in Italian cuisine, menu planning",
    job_text   = "Software tester with selenium automation and manual testing skills",
    expect_high= False
)

# ── Test 5: No Match ──────────────────────────────────────────
test_match(
    label      = "No match (completely different)",
    resume_text= "Farmer with experience in crop management, irrigation, and harvesting",
    job_text   = "Senior Python developer with machine learning and NLP experience",
    expect_high= False
)

# ── Test 6: Your Actual Job Description ───────────────────────
print("\n" + "=" * 65)
print("  Testing with YOUR actual job: Software Tester")
print("=" * 65)

your_job = """
Degree in Engineering or any similar technical education.
3-5 years of experience in software testing.
Experience with selenium, manual testing, test cases, bug reporting,
agile methodology, jira, API testing.
"""

strong_candidate = """
Sunil Karande - QA Engineer
3 years experience in software testing
Skills: Selenium, Manual Testing, Jira, Agile, Test Cases, Bug Reporting, API Testing
Education: B.E. Computer Engineering
"""

weak_candidate = """
John Smith - Marketing Manager
5 years in digital marketing, SEO, social media campaigns
Skills: Google Analytics, Facebook Ads, Content Writing
"""

s1 = test_match("Strong candidate vs your job", strong_candidate, your_job, expect_high=True)
s2 = test_match("Weak candidate vs your job",   weak_candidate,   your_job, expect_high=False)

print("\n" + "=" * 65)
print(f"  Strong candidate score : {s1}%")
print(f"  Weak candidate score   : {s2}%")
print(f"  Difference             : {round(s1-s2, 2)}%")

if s1 > s2:
    print("  ✅ Matching is working correctly!")
else:
    print("  ❌ Something seems off - check your embeddings setup")

print("=" * 65)