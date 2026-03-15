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
    Grade an essay using either:
    - Model Answer Mode: Compare against lecturer's model answer
    - AI Mode: Use AI's knowledge to assess against rubric criteria
    """
    # Get essay and rubric
    essay = db.query(Essay).filter(Essay.id == essay_id).first()
    rubric = db.query(Rubric).filter(Rubric.id == essay.rubric_id).first()
    
    if not essay.extracted_text:
        raise ValueError("Essay has no extracted text")
    
    # Get the model
    model = get_model()
    
    # Encode the essay once
    essay_embedding = model.encode(essay.extracted_text, convert_to_tensor=True)
    
    criteria_scores = []
    
    # Check if rubric has grading_mode (default to 'ai' if not)
    grading_mode = getattr(rubric, 'grading_mode', 'ai')
    
    # MODE 1: Model Answer Mode
    if grading_mode == "model_answer" and rubric.model_answer and rubric.model_answer.strip():
        print(f"Grading using MODEL ANSWER mode")
        
        # Encode model answer
        model_answer_embedding = model.encode(rubric.model_answer, convert_to_tensor=True)
        
        # Calculate overall similarity
        overall_similarity = util.pytorch_cos_sim(essay_embedding, model_answer_embedding).item()
        
        # For each criterion, use the overall similarity but add slight variation
        # based on keyword matching to make scores more realistic
        for criterion in rubric.criteria:
            criterion_name = criterion["criterion"]
            max_score = criterion["max_score"]
            
            # Check if essay mentions keywords related to this criterion
            keywords = criterion_name.lower().split()
            essay_lower = essay.extracted_text.lower()
            
            # Count keyword mentions (capped at 5)
            keyword_matches = 0
            for kw in keywords:
                if kw in essay_lower:
                    keyword_matches += 1
            
            # Adjust similarity based on keyword matches (max 0.2 boost)
            keyword_boost = min(0.2, keyword_matches * 0.05)
            
            # Final similarity with boost, capped at 1.0
            criterion_similarity = min(1.0, overall_similarity + keyword_boost)
            
            # Score based on similarity
            score = round(criterion_similarity * max_score, 1)
            
            criteria_scores.append({
                "criterion": criterion_name,
                "score": score,
                "max_score": max_score,
                "similarity": round(criterion_similarity, 3),
                "keyword_matches": keyword_matches,
                "grading_method": "model_answer_comparison"
            })
        
        # Generate feedback for model answer mode
        feedback = generate_model_answer_feedback(overall_similarity, criteria_scores)
    
    # MODE 2: AI Assessment Mode (default)
    else:
        print(f"Grading using AI ASSESSMENT mode")
        
        # For each criterion, assess independently using rich descriptions
        for criterion in rubric.criteria:
            criterion_name = criterion["criterion"]
            max_score = criterion["max_score"]
            
            # Create a rich, detailed description for this criterion
            criterion_description = f"""
            Academic assessment criterion: {criterion_name}.
            
            When evaluating a student essay on this specific aspect, consider:
            - Does the essay demonstrate deep understanding of {criterion_name}?
            - Are there specific, relevant examples that illustrate {criterion_name}?
            - Is the reasoning clear, logical, and well-developed?
            - Does the essay show critical thinking about {criterion_name}?
            - How well does this section meet academic standards for {criterion_name}?
            
            A strong response will show mastery of {criterion_name} with clear explanation,
            appropriate examples, and logical development. A weak response will be superficial,
            lack examples, or show misunderstanding.
            
            Maximum possible score for this criterion: {max_score} points.
            """
            
            # Encode the rich criterion description
            criterion_embedding = model.encode(criterion_description, convert_to_tensor=True)
            
            # Calculate similarity for this specific criterion
            similarity = util.pytorch_cos_sim(essay_embedding, criterion_embedding).item()
            
            # Scale to max_score
            score = round(similarity * max_score, 1)
            
            criteria_scores.append({
                "criterion": criterion_name,
                "score": score,
                "max_score": max_score,
                "similarity": round(similarity, 3),
                "grading_method": "ai_assessment"
            })
        
        overall_similarity = sum(c["similarity"] for c in criteria_scores) / len(criteria_scores)
        feedback = generate_ai_feedback(criteria_scores, essay.extracted_text)
    
    # Calculate total score
    total_score = sum(c["score"] for c in criteria_scores)
    
    return {
        "total_score": round(total_score, 1),
        "criteria_scores": criteria_scores,
        "feedback": feedback,
        "grading_mode": grading_mode,
        "overall_similarity": round(overall_similarity, 3)
    }

def generate_model_answer_feedback(similarity, criteria_scores):
    """Feedback when using model answer mode"""
    if similarity > 0.8:
        quality = "excellent match"
    elif similarity > 0.7:
        quality = "good match"
    elif similarity > 0.6:
        quality = "solid match"
    elif similarity > 0.5:
        quality = "moderate match"
    elif similarity > 0.4:
        quality = "partial match"
    else:
        quality = "needs significant improvement"
    
    feedback = f"Your essay shows a {quality} with the model answer (overall similarity: {similarity:.2f}). "
    
    # Add specific feedback based on criteria
    strengths = []
    improvements = []
    
    for c in criteria_scores:
        percentage = (c["score"] / c["max_score"]) * 100
        if percentage >= 70:
            strengths.append(c["criterion"])
        elif percentage < 50:
            improvements.append(c["criterion"])
    
    if strengths:
        feedback += f"Strong areas: {', '.join(strengths)}. "
    if improvements:
        feedback += f"Areas needing more attention: {', '.join(improvements)}. "
    
    return feedback

def generate_ai_feedback(criteria_scores, essay_text):
    """Feedback when using AI assessment mode"""
    feedback_parts = []
    
    # Calculate overall percentage
    total_score = sum(c["score"] for c in criteria_scores)
    total_max = sum(c["max_score"] for c in criteria_scores)
    overall_pct = (total_score / total_max) * 100 if total_max > 0 else 0
    
    # Overall assessment
    if overall_pct >= 85:
        feedback_parts.append("🎓 Excellent work! Your essay demonstrates strong understanding across all criteria.")
    elif overall_pct >= 70:
        feedback_parts.append("👍 Good job! Your essay covers the key concepts well.")
    elif overall_pct >= 55:
        feedback_parts.append("📝 Satisfactory attempt. You've addressed the basics, but there's room for deeper analysis.")
    elif overall_pct >= 40:
        feedback_parts.append("🔍 Your essay shows some understanding, but needs more development.")
    else:
        feedback_parts.append("📚 Your essay needs significant revision. Let's focus on the fundamentals.")
    
    # Criterion-specific feedback
    strengths = []
    improvements = []
    
    for c in criteria_scores:
        pct = (c["score"] / c["max_score"]) * 100
        if pct >= 70:
            strengths.append(f"{c['criterion']} ({c['score']}/{c['max_score']})")
        elif pct < 50:
            improvements.append(f"{c['criterion']} ({c['score']}/{c['max_score']})")
    
    if strengths:
        feedback_parts.append(f"\n✅ Strengths: {', '.join(strengths)}.")
    if improvements:
        feedback_parts.append(f"\n📈 Areas for improvement: {', '.join(improvements)}.")
    
    # Add improvement suggestions based on essay length
    word_count = len(essay_text.split())
    if word_count < 300:
        feedback_parts.append(f"\n💡 Your essay is {word_count} words. Consider expanding with more detailed explanations and examples (aim for 500+ words for full coverage).")
    elif word_count > 1000:
        feedback_parts.append(f"\n💡 Good length at {word_count} words. Focus on quality over quantity—ensure every paragraph adds value.")
    
    return " ".join(feedback_parts)