import re
import streamlit as st
from typing import List, Dict, Any

def count_syllables(word: str) -> int:
    """Estimates the syllable count of an English word using phonetic heuristics."""
    word = word.lower().strip(",.!?:;()\"'")
    if not word or len(word) <= 2:
        return 1
        
    vowels = "aeiouy"
    count = 0
    
    # Check if first letter is a vowel
    if word[0] in vowels:
        count += 1
        
    # Check vowel transitions
    for index in range(1, len(word)):
        if word[index] in vowels and word[index - 1] not in vowels:
            count += 1
            
    # Silent 'e' at the end
    if word.endswith("e"):
        count -= 1
        
    # 'le' ending with preceding consonant
    if word.endswith("le") and len(word) > 2 and word[-3] not in vowels:
        count += 1
        
    # Safeguard minimum
    return max(1, count)

def calculate_readability(text: str) -> float:
    """Calculates the Flesch Reading Ease score mathematically.
    
    Formula: 206.835 - 1.015 * (words/sentences) - 84.6 * (syllables/words)
    """
    if not text or not text.strip():
        return 0.0
        
    # Strip markdown headers, bold, links, etc. for cleaner analysis
    clean_text = re.sub(r'[#*`_\-\[\]\(\)]', ' ', text)
    
    words = [w for w in clean_text.split() if w.strip()]
    sentences = [s for s in re.split(r'[.!?\n]+', text) if s.strip()]
    
    total_words = len(words)
    total_sentences = len(sentences)
    
    if total_words == 0 or total_sentences == 0:
        return 0.0
        
    total_syllables = sum(count_syllables(w) for w in words)
    
    asl = total_words / total_sentences
    asw = total_syllables / total_words
    
    score = 206.835 - (1.015 * asl) - (84.6 * asw)
    return round(max(0.0, min(100.0, score)), 2)

def get_readability_label(score: float) -> str:
    """Returns a reader-grade interpretation of the Flesch Reading Ease score."""
    if score >= 90:
        return "Very Easy (5th Grade level)"
    elif score >= 80:
        return "Easy (6th Grade level)"
    elif score >= 70:
        return "Fairly Easy (7th Grade level)"
    elif score >= 60:
        return "Standard (8th & 9th Grade level)"
    elif score >= 50:
        return "Fairly Difficult (High School level)"
    elif score >= 30:
        return "Difficult (College level)"
    else:
        return "Very Confusing (College Graduate level)"

class ContentQualityAuditor:
    """Utility class to review grammar and run plagiarism checks."""
    
    @staticmethod
    def audit_grammar_basic(text: str) -> List[Dict[str, Any]]:
        """Simulates grammar checking with regex filters for typical errors."""
        issues = []
        # Check double spaces
        for match in re.finditer(r' {2,}', text):
            issues.append({
                "type": "Spacing",
                "message": "Multiple consecutive spaces found.",
                "context": text[max(0, match.start() - 10): min(len(text), match.end() + 10)].strip()
            })
        
        # Check basic punctuation formatting (space before comma)
        for match in re.finditer(r' \s*[,.!?;:]', text):
            issues.append({
                "type": "Punctuation",
                "message": "Space found immediately before punctuation mark.",
                "context": text[max(0, match.start() - 10): min(len(text), match.end() + 10)].strip()
            })
            
        # Check basic capitalization after sentences
        sentence_starts = re.finditer(r'(?<=[.!?]\s)([a-z])', text)
        for match in sentence_starts:
            issues.append({
                "type": "Capitalization",
                "message": "Sentence does not begin with an uppercase letter.",
                "context": text[max(0, match.start() - 10): min(len(text), match.end() + 10)].strip()
            })

        return issues

    @staticmethod
    def check_plagiarism_placeholder(text: str) -> Dict[str, Any]:
        """A professional integration placeholder for plagiarism checking.
        
        To connect to an API (e.g. Copyleaks, Grammarly, PlagScan), 
        replace this implementation with a POST request utilizing your API key.
        """
        # Mock calculations for demonstration
        import random
        # Low background rate for standard texts
        similarity_index = round(random.uniform(1.2, 5.8), 2)
        
        return {
            "api_connected": False,
            "api_name": "Copyleaks / PlagScan Placeholder",
            "similarity_score": similarity_index,
            "status": "Safe (Mock validation)",
            "integration_docs": "To connect a live scanner: Import requests and POST the content payload to https://api.copyleaks.com/v3/detector/scan."
        }

def inject_custom_css():
    """Injects high-quality styling to custom-build a premium glassmorphic visual aesthetic."""
    css = """
    <link href="https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600;700&display=swap" rel="stylesheet">
    <style>
        /* Base typography settings */
        html, body, [class*="css"] {
            font-family: 'Outfit', -apple-system, BlinkMacSystemFont, sans-serif;
        }

        /* Glassmorphic Metric card design */
        .metric-card {
            background: rgba(255, 255, 255, 0.03);
            backdrop-filter: blur(10px);
            -webkit-backdrop-filter: blur(10px);
            border: 1px solid rgba(255, 255, 255, 0.05);
            border-radius: 12px;
            padding: 20px;
            margin-bottom: 15px;
            box-shadow: 0 4px 30px rgba(0, 0, 0, 0.1);
            transition: transform 0.2s, box-shadow 0.2s;
        }
        
        .metric-card:hover {
            transform: translateY(-2px);
            box-shadow: 0 8px 30px rgba(0, 0, 0, 0.15);
            border-color: rgba(99, 102, 241, 0.3); /* indigo glow on hover */
        }
        
        .metric-header {
            font-size: 0.85rem;
            color: #94a3b8;
            font-weight: 500;
            text-transform: uppercase;
            letter-spacing: 0.05em;
            margin-bottom: 8px;
        }
        
        .metric-value {
            font-size: 1.8rem;
            font-weight: 700;
            background: linear-gradient(135deg, #6366f1 0%, #a855f7 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
        }
        
        /* Modern side-nav overrides */
        section[data-testid="stSidebar"] {
            background-color: #0f172a !important; /* dark slate sidebar */
            border-right: 1px solid rgba(255, 255, 255, 0.05);
        }
        
        /* Glowing CTA Buttons */
        div.stButton > button:first-child {
            background: linear-gradient(135deg, #4f46e5 0%, #7c3aed 100%) !important;
            color: white !important;
            border: none !important;
            border-radius: 8px !important;
            padding: 10px 24px !important;
            font-weight: 600 !important;
            box-shadow: 0 4px 14px rgba(99, 102, 241, 0.4) !important;
            transition: all 0.3s ease !important;
        }
        
        div.stButton > button:first-child:hover {
            transform: translateY(-1px) !important;
            box-shadow: 0 6px 20px rgba(99, 102, 241, 0.6) !important;
        }
        
        /* Form inputs styling */
        div[data-baseweb="input"] {
            border-radius: 8px !important;
        }
        
        /* Custom Header Styling */
        .title-gradient {
            background: linear-gradient(135deg, #3b82f6 0%, #8b5cf6 50%, #ec4899 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            font-weight: 800;
            font-size: 2.8rem;
            letter-spacing: -0.02em;
            margin-bottom: 5px;
        }
    </style>
    """
    st.markdown(css, unsafe_allow_html=True)
