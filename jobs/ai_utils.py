import os
import json
import logging
from dotenv import load_dotenv
from google import genai
from google.genai import types
from pathlib import Path

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Load environment variables from .env file in project root
BASE_DIR = Path(__file__).resolve().parent.parent  # Points to CareerCanvas directory
load_dotenv(BASE_DIR / '.env')

# Initialize the client with the API key from environment variables
api_key = os.getenv('GEMINI_API_KEY')
if not api_key:
    raise ValueError("GEMINI_API_KEY not found in environment. Please set it in the .env file.")
client = genai.Client(api_key=api_key)

def get_job_recommendations(query, jobs):
    """
    Get AI-powered job recommendations based on a user query.
    
    Args:
        query (str): The user's search query (e.g., "Software Engineer in Dhaka").
        jobs (list): List of job dictionaries with id, title, description, company, location, requirements.
    
    Returns:
        list: List of dictionaries with 'id' and 'score' (0-100) for recommended jobs.
    """
    if not query or not jobs:
        logger.warning("Empty query or job list provided.")
        return []

    try:
        # Convert job list to JSON, including requirements
        job_data_json = json.dumps(jobs)
        prompt = (
            f"Based on the user query: '{query}', recommend relevant jobs from the following list. "
            f"Consider job title, description, company, location, and requirements for relevance. "
            f"Return a JSON object with a 'jobs' key containing a list of objects, each with 'id' and 'score' (0-100, where higher scores indicate better matches). "
            f"Ensure at least one job is recommended if any fields partially match the query. "
            f"Job list: {job_data_json}"
        )
        
        response = client.models.generate_content(
            model="gemini-1.5-flash",
            contents=prompt,
            config=types.GenerateContentConfig(
                thinking_config=types.ThinkingConfig(thinking_budget=0)  # Disables thinking
            ),
        )
        
        # Process response
        response_text = response.text.strip()
        if response_text.startswith('```json') and response_text.endswith('```'):
            response_text = response_text[7:-3]
        
        try:
            result = json.loads(response_text)
            if not isinstance(result, dict) or 'jobs' not in result:
                logger.error("Invalid response format from Gemini API.")
                return fallback_recommendations(query, jobs)
            recommendations = result.get('jobs', [])
            # Validate each recommendation has 'id' and 'score'
            valid_recs = [rec for rec in recommendations if isinstance(rec, dict) and 'id' in rec and 'score' in rec]
            if not valid_recs:
                logger.warning("No valid recommendations from API. Using fallback.")
                return fallback_recommendations(query, jobs)
            return valid_recs
        except json.JSONDecodeError as e:
            logger.error(f"JSON decode error: {e}")
            return fallback_recommendations(query, jobs)
    
    except Exception as e:
        logger.error(f"Error in get_job_recommendations: {e}")
        return fallback_recommendations(query, jobs)

def fallback_recommendations(query, jobs):
    """
    Fallback method to generate recommendations based on keyword matching.
    
    Args:
        query (str): The user's search query.
        jobs (list): List of job dictionaries.
    
    Returns:
        list: List of dictionaries with 'id' and 'score' based on keyword matches.
    """
    query_terms = query.lower().split()
    recommendations = []
    
    for job in jobs:
        score = 0
        job_text = f"{job.get('title', '')} {job.get('description', '')} {job.get('company', '')} {job.get('location', '')} {job.get('requirements', '')}".lower()
        for term in query_terms:
            if term in job_text:
                score += 20  # Increment score for each matching term
        if score > 0:
            recommendations.append({"id": job["id"], "score": min(score, 100)})
    
    # Sort by score in descending order
    recommendations.sort(key=lambda x: x["score"], reverse=True)
    logger.info(f"Fallback recommendations generated: {recommendations}")
    return recommendations[:5]  # Limit to top 5 matches

if __name__ == "__main__":
    test_jobs = [
        {
            "id": 1,
            "title": "Software Engineer",
            "description": "Develop web apps using Python/Django",
            "company": "TechTrend",
            "location": "Dhaka",
            "requirements": "Python, Django, JavaScript"
        },
        {
            "id": 2,
            "title": "Data Analyst",
            "description": "Analyze data using Python",
            "company": "DataCorp",
            "location": "Chittagong",
            "requirements": "Python, SQL, Excel"
        },
        {
            "id": 3,
            "title": "Senior Software Engineer",
            "description": "Lead web development projects",
            "company": "Innovate",
            "location": "Dhaka",
            "requirements": "Python, Django, Leadership"
        }
    ]
    test_queries = [
        "Software Engineer in Dhaka",
        "Data Analyst in Chittagong",
        "Python Developer"
    ]
    for query in test_queries:
        recommendations = get_job_recommendations(query, test_jobs)
        logger.info(f"Query: {query}\nRecommendations: {recommendations}")