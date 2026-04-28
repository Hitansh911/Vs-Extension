import re
from typing import List, Optional, Dict
import nltk
from nltk.tokenize import sent_tokenize, word_tokenize
from nltk.corpus import stopwords
import logging

logger = logging.getLogger(__name__)

class TextProcessor:
    """Process and analyze text explanations"""
    
    def __init__(self):
        try:
            nltk.download('punkt', quiet=True)
            nltk.download('stopwords', quiet=True)
            self.stop_words = set(stopwords.words('english'))
        except:
            logger.warning("NLTK data download failed. Using basic processing.")
            self.stop_words = set()
    
    def simplify_explanation(self, text: str, level: str = "beginner") -> str:
        """Simplify explanation based on level"""
        
        if level == "beginner":
            # Replace technical terms with simple explanations
            text = self._replace_technical_terms(text)
            
            # Break long sentences
            text = self._break_long_sentences(text)
            
            # Add analogies
            text = self._add_analogies(text)
        
        elif level == "intermediate":
            # Keep technical terms but add context
            text = self._add_context(text)
        
        return text
    
    def extract_key_points(self, text: str, num_points: int = 5) -> List[str]:
        """Extract key points from explanation"""
        sentences = sent_tokenize(text)
        
        # Score sentences based on importance
        scored_sentences = []
        for sentence in sentences:
            score = self._score_sentence_importance(sentence, text)
            scored_sentences.append((sentence, score))
        
        # Sort by score and get top sentences
        scored_sentences.sort(key=lambda x: x[1], reverse=True)
        key_points = [sent for sent, _ in scored_sentences[:num_points]]
        
        return key_points
    
    def generate_summary(self, text: str, max_length: int = 200) -> str:
        """Generate concise summary"""
        key_points = self.extract_key_points(text, 3)
        summary = ' '.join(key_points)
        
        if len(summary) > max_length:
            summary = summary[:max_length-3] + '...'
        
        return summary
    
    def highlight_important_terms(self, text: str) -> List[Dict]:
        """Highlight important technical terms"""
        terms = []
        
        # Find code-related terms
        code_terms = re.findall(r'`([^`]+)`', text)
        for term in code_terms:
            terms.append({
                "term": term,
                "type": "code",
                "position": text.index(term)
            })
        
        # Find technical keywords
        technical_keywords = [
            'function', 'variable', 'class', 'method', 'object',
            'array', 'list', 'dictionary', 'loop', 'condition',
            'parameter', 'argument', 'return', 'value', 'type'
        ]
        
        for keyword in technical_keywords:
            for match in re.finditer(r'\b' + keyword + r'\b', text, re.IGNORECASE):
                terms.append({
                    "term": match.group(),
                    "type": "keyword",
                    "position": match.start()
                })
        
        return sorted(terms, key=lambda x: x['position'])
    
    def calculate_readability(self, text: str) -> Dict:
        """Calculate readability scores"""
        sentences = sent_tokenize(text)
        words = word_tokenize(text)
        
        if not sentences or not words:
            return {"error": "Empty text"}
        
        # Calculate metrics
        avg_sentence_length = len(words) / len(sentences)
        avg_word_length = sum(len(word) for word in words) / len(words)
        
        # Count syllables (approximate)
        syllable_count = sum(self._count_syllables(word) for word in words)
        
        # Flesch Reading Ease
        if len(sentences) > 0 and len(words) > 0:
            flesch_score = 206.835 - 1.015 * (len(words) / len(sentences)) \
                          - 84.6 * (syllable_count / len(words))
        else:
            flesch_score = 0
        
        # Interpret score
        if flesch_score >= 90:
            level = "Very Easy"
        elif flesch_score >= 80:
            level = "Easy"
        elif flesch_score >= 70:
            level = "Fairly Easy"
        elif flesch_score >= 60:
            level = "Standard"
        elif flesch_score >= 50:
            level = "Fairly Difficult"
        elif flesch_score >= 30:
            level = "Difficult"
        else:
            level = "Very Difficult"
        
        return {
            "flesch_score": round(flesch_score, 2),
            "reading_level": level,
            "avg_sentence_length": round(avg_sentence_length, 2),
            "avg_word_length": round(avg_word_length, 2),
            "total_sentences": len(sentences),
            "total_words": len(words)
        }
    
    def _replace_technical_terms(self, text: str) -> str:
        """Replace technical terms with simple explanations"""
        replacements = {
            'function': 'reusable block of code',
            'variable': 'container for storing data',
            'class': 'blueprint for creating objects',
            'method': 'function that belongs to a class',
            'parameter': 'input value',
            'argument': 'actual value passed',
            'return': 'give back a result',
            'iterate': 'go through each item',
            'conditional': 'decision-making statement',
            'exception': 'unexpected error'
        }
        
        for term, replacement in replacements.items():
            text = re.sub(
                r'\b' + term + r'\b',
                replacement,
                text,
                flags=re.IGNORECASE
            )
        
        return text
    
    def _break_long_sentences(self, text: str) -> str:
        """Break long sentences into shorter ones"""
        sentences = re.split(r'(?<=[.!?])\s+', text)
        
        result = []
        for sentence in sentences:
            if len(sentence.split()) > 25:
                # Split on conjunctions
                parts = re.split(r'\s+(and|but|or|because|so)\s+', sentence)
                if len(parts) > 1:
                    for i in range(0, len(parts), 2):
                        if i + 1 < len(parts):
                            result.append(f"{parts[i]} {parts[i+1]}.")
                        else:
                            result.append(parts[i])
                else:
                    result.append(sentence)
            else:
                result.append(sentence)
        
        return ' '.join(result)
    
    def _add_analogies(self, text: str) -> str:
        """Add analogies for better understanding"""
        analogies = {
            'function': " Think of it like a recipe - you write it once and use it many times.",
            'variable': " Imagine it as a labeled box where you can store things.",
            'loop': " It's like doing the same action for each item on a shopping list.",
            'condition': " Like making a decision: if it's raining, take an umbrella.",
        }
        
        for term, analogy in analogies.items():
            if term in text.lower():
                text = text.rstrip('.') + '.' + analogy
        
        return text
    
    def _add_context(self, text: str) -> str:
        """Add context to technical terms"""
        # Already technical, just ensure clarity
        return text
    
    def _score_sentence_importance(self, sentence: str, full_text: str) -> float:
        """Score sentence importance"""
        words = word_tokenize(sentence.lower())
        
        # Remove stop words
        important_words = [w for w in words if w not in self.stop_words]
        
        if not important_words:
            return 0.0
        
        # Check word frequency in full text
        word_scores = []
        for word in important_words:
            frequency = full_text.lower().count(word)
            word_scores.append(frequency)
        
        return sum(word_scores) / len(word_scores)
    
    def _count_syllables(self, word: str) -> int:
        """Approximate syllable count"""
        word = word.lower()
        count = 0
        vowels = 'aeiouy'
        
        if word[0] in vowels:
            count += 1
        
        for i in range(1, len(word)):
            if word[i] in vowels and word[i-1] not in vowels:
                count += 1
        
        if word.endswith('e'):
            count -= 1
        
        if word.endswith('le') and len(word) > 2 and word[-3] not in vowels:
            count += 1
        
        if count == 0:
            count = 1
        
        return count