from fastapi import FastAPI
from pydantic import BaseModel
from typing import List
import spacy
import pandas as pd
import joblib
import warnings
import logging

# Basic logging info 
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Remove warnings
warnings.filterwarnings("ignore", category=UserWarning)

# Fastapi setup
app = FastAPI(title="Culture Monkey Skill Trend")

nlp = spacy.load("en_core_web_sm")

# Load model
model = joblib.load("../model/model.joblib")

EMERGING_SKILLS = [
    'Generative AI', 'Large Language Models', 'LLMs', 'Prompt Engineering',
    'AI Ethics', 'Quantum Computing', 'Edge Computing', 'Blockchain',
    'Web3', 'Cybersecurity Mesh', 'Digital Twin'
]

COMMON_SKILLS = [
    'Python', 'Java', 'JavaScript', 'SQL', 'R', 'C++', 'C#', '.NET',
    'React', 'Angular', 'Vue', 'Node.js', 'AWS', 'Azure', 'Google Cloud Platform', 'GCP',
    'Docker', 'Kubernetes', 'Git', 'Jira', 'Agile', 'Scrum', 'CI/CD',
    'Machine Learning', 'Deep Learning', 'Data Science', 'Data Analysis',
    'Data Visualization', 'Big Data', 'Spark', 'Hadoop', 'Tableau', 'Power BI'
]

TREND_SCORES = {
    'PyTorch': {'category': 'established', 'trend_score': 0.82},
    'TensorFlow': {'category': 'established', 'trend_score': 0.91},
    'diffusion models': {'category': 'emerging', 'trend_score': 0.67},
    'Python': {'category': 'established', 'trend_score': 0.95},
    'Generative AI': {'category': 'emerging', 'trend_score': 0.75},
    'Large Language Models': {'category': 'emerging', 'trend_score': 0.80},
    'AWS': {'category': 'established', 'trend_score': 0.90},
    'Machine Learning': {'category': 'established', 'trend_score': 0.88},
    'Blockchain': {'category': 'emerging', 'trend_score': 0.68},
    'Data Science': {'category': 'established', 'trend_score': 0.87}
}

# Input and output formay
class JobDescription(BaseModel):
    job_description: str

class Skill(BaseModel):
    skill: str
    category: str
    trend_score: float

class SkillResponse(BaseModel):
    detected_skills: List[Skill]

# TO extract skills
def extract_skills(description, skills_list):
    extracted = {skill: 0 for skill in skills_list}
    if isinstance(description, str):
        doc = nlp(description)
        doc_tokens = {token.text.lower() for token in doc}
        for skill in skills_list:
            skill_doc = nlp(skill)
            skill_tokens = [token.text.lower() for token in skill_doc]
            doc_text = ' '.join(token.text.lower() for token in doc)
            if ' '.join(skill_tokens) in doc_text:
                extracted[skill] = 1
            elif len(skill_tokens) == 1 and skill.lower() in doc_tokens:
                extracted[skill] = 1
    return extracted

# API Endpoint
@app.post("/detect", response_model=SkillResponse)
async def detect_skills(job_desc: JobDescription):
    description = job_desc.job_description
    emerging_features = pd.Series(extract_skills(description, EMERGING_SKILLS))
    common_features = pd.Series(extract_skills(description, COMMON_SKILLS))
    all_features = pd.concat([emerging_features, common_features])

    skill_type = model.predict([all_features])[0]

    detected = []
    doc = nlp(description)
    doc_tokens = {token.text.lower() for token in doc}
    all_skills = list(TREND_SCORES.keys())
    
    for skill in all_skills:
        skill_doc = nlp(skill)
        skill_tokens = [token.text.lower() for token in skill_doc]
        doc_text = ' '.join(token.text.lower() for token in doc)
        if ' '.join(skill_tokens) in doc_text or (len(skill_tokens) == 1 and skill.lower() in doc_tokens):
            category = skill_type if skill in EMERGING_SKILLS or skill in COMMON_SKILLS else TREND_SCORES[skill]['category']
            detected.append(
                Skill(
                    skill=skill,
                    category=category,
                    trend_score=TREND_SCORES[skill]['trend_score']
                )
            )
    
    return SkillResponse(detected_skills=detected)