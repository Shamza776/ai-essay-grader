from sentence_transformers import SentenceTransformer, util
import numpy as np
from app.models.essay import Essay
from app.models.rubric import Rubric

# Load model once (cached)
_model = None

def get_model():
    """Load the sentence transformer model (cached)"""
    global _model
    if _model is None:
        print("Loading embedding model...")
        _model = SentenceTransformer('all-MiniLM-L6-v2')
        print("Model loaded!")
    return _model

async def grade_essay(essay_id: int, db):
    """
    Grade an essay using semantic similarity with rubric criteria
    """
    # Get essay and rubric
    essay = db.query(Essay).filter(Essay.id == essay_id).first()
    rubric = db.query(Rubric).filter(Rubric.id == essay.rubric_id).first()
    
    if not essay.extracted_text:
        raise ValueError("Essay has no extracted text")
    
    # Get the model
    model = get_model()
    
    # Prepare texts for comparison
    essay_text = essay.extracted_text
    
    # If rubric has model answer, use it as reference
    if rubric.model_answer:
        reference_text = rubric.model_answer
    else:
        # Otherwise, use the criterion names as reference
        reference_text = " ".join([c["criterion"] for c in rubric.criteria])
    
    # Encode texts
    essay_embedding = model.encode(essay_text, convert_to_tensor=True)
    reference_embedding = model.encode(reference_text, convert_to_tensor=True)
    
    # Calculate overall similarity (0-1)
    overall_similarity = util.pytorch_cos_sim(essay_embedding, reference_embedding).item()
    
    # Score each criterion
    criteria_scores = []
    for criterion in rubric.criteria:
        criterion_name = criterion["criterion"]
        max_score = criterion["max_score"]
        
        # Encode criterion
        criterion_embedding = model.encode(criterion_name, convert_to_tensor=True)
        
        # Calculate similarity for this criterion
        similarity = util.pytorch_cos_sim(essay_embedding, criterion_embedding).item()
        
        # Scale to max_score (similarity 0-1 -> score 0-max_score)
        score = round(similarity * max_score, 1)
        
        criteria_scores.append({
            "criterion": criterion_name,
            "score": score,
            "max_score": max_score,
            "similarity": round(similarity, 3)
        })
    
    # Calculate total score
    total_score = sum(c["score"] for c in criteria_scores)
    
    # Generate feedback
    feedback = generate_feedback(criteria_scores, overall_similarity)
    
    return {
        "total_score": total_score,
        "criteria_scores": criteria_scores,
        "feedback": feedback,
        "overall_similarity": overall_similarity
    }

def generate_feedback(criteria_scores, overall_similarity):
    """Generate human-readable feedback based on scores"""
    
    feedback_parts = []
    
    # Overall feedback
    if overall_similarity > 0.8:
        feedback_parts.append("Excellent work! Your essay demonstrates strong understanding.")
    elif overall_similarity > 0.6:
        feedback_parts.append("Good job! Your essay covers the key concepts well.")
    elif overall_similarity > 0.4:
        feedback_parts.append("Satisfactory attempt, but could be improved.")
    else:
        feedback_parts.append("Your essay needs significant revision to address the topic.")
    
    # Criterion-specific feedback
    strengths = []
    improvements = []
    
    for c in criteria_scores:
        percentage = (c["score"] / c["max_score"]) * 100
        if percentage >= 80:
            strengths.append(c["criterion"].lower())
        elif percentage < 50:
            improvements.append(c["criterion"].lower())
    
    if strengths:
        feedback_parts.append(f"Strengths: {', '.join(strengths)}.")
    if improvements:
        feedback_parts.append(f"Areas for improvement: {', '.join(improvements)}.")
    
    return " ".join(feedback_parts)