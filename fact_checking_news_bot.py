import json
import sqlite3
import requests
from datetime import datetime
from typing import List, Dict, Any, Tuple
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import nltk
from nltk.tokenize import sent_tokenize, word_tokenize
from nltk.corpus import stopwords
import re

# Download required NLTK data
try:
    nltk.data.find('tokenizers/punkt')
except LookupError:
    nltk.download('punkt')

try:
    nltk.data.find('corpora/stopwords')
except LookupError:
    nltk.download('stopwords')

class NewsDatabase:
    """Manages the database of reputable news sources"""
    
    def __init__(self, db_path: str = "news_database.db"):
        self.db_path = db_path
        self.init_database()
        
    def init_database(self):
        """Initialize the SQLite database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS news_articles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                source TEXT NOT NULL,
                url TEXT,
                published_date TEXT,
                credibility_score REAL DEFAULT 0.8,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        conn.commit()
        conn.close()
        
    def add_article(self, title: str, content: str, source: str, url: str = None, 
                   published_date: str = None, credibility_score: float = 0.8):
        """Add a news article to the database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO news_articles (title, content, source, url, published_date, credibility_score)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (title, content, source, url, published_date, credibility_score))
        
        conn.commit()
        conn.close()
        
    def search_articles(self, query: str, limit: int = 10) -> List[Dict]:
        """Search for relevant articles using flexible keyword matching"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Split query into individual keywords for flexible matching
        keywords = [word.lower().strip() for word in query.split() if len(word) > 2]
        
        if not keywords:
            conn.close()
            return []
        
        # Build flexible search query - match ANY of the keywords
        like_conditions = []
        params = []
        
        for keyword in keywords:
            like_conditions.append("(LOWER(title) LIKE ? OR LOWER(content) LIKE ?)")
            params.extend([f"%{keyword}%", f"%{keyword}%"])
        
        # Combine conditions with OR (match any keyword)
        where_clause = " OR ".join(like_conditions)
        
        query_sql = f'''
            SELECT * FROM news_articles 
            WHERE {where_clause}
            ORDER BY credibility_score DESC, created_at DESC
            LIMIT ?
        '''
        
        all_params = params + [limit]
        cursor.execute(query_sql, all_params)
        
        articles = []
        rows = cursor.fetchall()
        
        for row in rows:
            articles.append({
                'id': row[0],
                'title': row[1],
                'content': row[2],
                'source': row[3],
                'url': row[4],
                'published_date': row[5],
                'credibility_score': row[6],
                'created_at': row[7]
            })
        
        conn.close()
        return articles

class SelfRAGFactChecker:
    """Main fact-checking bot using Self-RAG approach"""
    
    def __init__(self, news_db: NewsDatabase):
        self.news_db = news_db
        self.stop_words = set(stopwords.words('english'))
        
    def extract_claims(self, text: str) -> List[str]:
        """Extract individual claims from the input text"""
        # Simple sentence-based claim extraction
        sentences = sent_tokenize(text)
        
        # Filter out very short sentences and questions
        claims = []
        for sentence in sentences:
            if len(sentence.split()) > 5 and not sentence.strip().endswith('?'):
                claims.append(sentence.strip())
        
        return claims
    
    def retrieve_evidence(self, claim: str, top_k: int = 5) -> List[Dict]:
        """Retrieve relevant evidence from the news database"""
        # Extract key terms from the claim
        key_terms = self._extract_key_terms(claim)
        search_query = " ".join(key_terms)
        
        # Search for relevant articles
        articles = self.news_db.search_articles(search_query, limit=top_k * 2)
        
        if not articles:
            return []
        
        # Rank articles by relevance using simple text similarity
        ranked_articles = []
        for article in articles:
            relevance_score = self._calculate_relevance(claim, article)
            article['relevance_score'] = relevance_score
            ranked_articles.append(article)
        
        # Sort by relevance score and take top_k
        ranked_articles.sort(key=lambda x: x['relevance_score'], reverse=True)
        return ranked_articles[:top_k]
    
    def _calculate_relevance(self, claim: str, article: Dict) -> float:
        """Calculate relevance score between claim and article"""
        claim_terms = set(self._extract_key_terms(claim.lower()))
        article_text = f"{article['title']} {article['content']}".lower()
        article_terms = set(self._extract_key_terms(article_text))
        
        if not claim_terms or not article_terms:
            return 0.1
        
        # Calculate Jaccard similarity
        intersection = len(claim_terms.intersection(article_terms))
        union = len(claim_terms.union(article_terms))
        
        if union == 0:
            return 0.1
        
        jaccard_score = intersection / union
        
        # Boost score if title contains claim terms
        title_terms = set(self._extract_key_terms(article['title'].lower()))
        title_overlap = len(claim_terms.intersection(title_terms))
        title_boost = min(title_overlap * 0.2, 0.4)
        
        return min(jaccard_score + title_boost, 1.0)
    
    def _extract_key_terms(self, text: str) -> List[str]:
        """Extract key terms from text for search"""
        # Simple keyword extraction
        words = word_tokenize(text.lower())
        key_terms = []
        
        for word in words:
            if (len(word) > 3 and 
                word.isalpha() and 
                word not in self.stop_words and
                not word.startswith(('http', 'www'))):
                key_terms.append(word)
        
        return key_terms[:10]  # Limit to top 10 terms
    
    def determine_stance(self, claim: str, evidence: Dict) -> str:
        """Determine if evidence supports, refutes, or is neutral to the claim"""
        evidence_text = evidence['content'].lower()
        claim_lower = claim.lower()
        
        # Extract key entities/terms from claim
        claim_terms = set(self._extract_key_terms(claim_lower))
        evidence_terms = set(self._extract_key_terms(evidence_text))
        
        # Check term overlap first
        term_overlap = len(claim_terms.intersection(evidence_terms)) / max(len(claim_terms), 1)
        
        if term_overlap < 0.2:  # Low overlap means likely neutral
            return "neutral"
        
        # Simple keyword-based stance detection
        supporting_indicators = ['confirms', 'proves', 'shows', 'demonstrates', 'supports', 
                               'evidence', 'data', 'research', 'study', 'found']
        refuting_indicators = ['denies', 'refutes', 'contradicts', 'disputes', 'false', 
                             'incorrect', 'debunked', 'questions', 'doubts']
        
        # Count indicators with context
        support_score = 0
        refute_score = 0
        
        words = evidence_text.split()
        for i, word in enumerate(words):
            if word in supporting_indicators:
                # Check if it's in context of the claim terms
                context = ' '.join(words[max(0, i-10):i+10])
                if any(term in context for term in claim_terms):
                    support_score += 1
            elif word in refuting_indicators:
                context = ' '.join(words[max(0, i-10):i+10])
                if any(term in context for term in claim_terms):
                    refute_score += 1
        
        # Determine stance based on scores and overlap
        if refute_score > support_score and term_overlap > 0.3:
            return "refutes"
        elif support_score > refute_score and term_overlap > 0.3:
            return "supports"
        else:
            return "neutral"
    
    def generate_summary(self, claim: str, evidence_list: List[Dict]) -> Dict[str, Any]:
        """Generate a summary of the fact-checking results"""
        if not evidence_list:
            return {
                'claim': claim,
                'verdict': 'insufficient_evidence',
                'confidence': 0.0,
                'summary': 'No relevant evidence found in the database.',
                'evidence_count': 0,
                'stance_breakdown': {'supports': 0, 'refutes': 0, 'neutral': 0}
            }
        
        # Analyze stances with proper weighting
        stance_counts = {'supports': 0, 'refutes': 0, 'neutral': 0}
        total_weight = 0
        
        for evidence in evidence_list:
            stance = self.determine_stance(claim, evidence)
            relevance = evidence.get('relevance_score', 0.1)
            credibility = evidence.get('credibility_score', 0.5)
            
            # Weight stance by relevance and credibility
            weight = max(relevance * credibility, 0.1)  # Minimum weight of 0.1
            stance_counts[stance] += weight
            total_weight += weight
        
        # Normalize stance counts
        if total_weight > 0:
            for stance in stance_counts:
                stance_counts[stance] = stance_counts[stance] / total_weight
        
        # Determine overall verdict
        max_stance = max(stance_counts, key=stance_counts.get)
        max_score = stance_counts[max_stance]
        
        confidence = max_score
        
        if confidence > 0.7:
            if max_stance == 'supports':
                verdict = 'likely_true'
            elif max_stance == 'refutes':
                verdict = 'likely_false'
            else:
                verdict = 'mixed_evidence'
        elif confidence > 0.5:
            if max_stance == 'supports':
                verdict = 'probably_true'
            elif max_stance == 'refutes':
                verdict = 'probably_false'
            else:
                verdict = 'uncertain'
        else:
            verdict = 'uncertain'
        
        # Calculate averages
        avg_relevance = sum(e.get('relevance_score', 0) for e in evidence_list) / len(evidence_list)
        avg_credibility = sum(e.get('credibility_score', 0) for e in evidence_list) / len(evidence_list)
        
        # Generate summary text
        summary = self._generate_summary_text(claim, verdict, confidence, stance_counts, 
                                            len(evidence_list), avg_relevance, avg_credibility)
        
        return {
            'claim': claim,
            'verdict': verdict,
            'confidence': round(confidence, 3),
            'summary': summary,
            'evidence_count': len(evidence_list),
            'stance_breakdown': {k: round(v, 3) for k, v in stance_counts.items()},
            'avg_relevance': round(avg_relevance, 3),
            'avg_credibility': round(avg_credibility, 3)
        }
    
    def _generate_summary_text(self, claim: str, verdict: str, confidence: float, 
                              stance_counts: Dict, evidence_count: int, 
                              avg_relevance: float, avg_credibility: float) -> str:
        """Generate human-readable summary text"""
        verdict_descriptions = {
            'likely_true': '✅ LIKELY TRUE',
            'probably_true': '✅ PROBABLY TRUE',
            'likely_false': '❌ LIKELY FALSE', 
            'probably_false': '❌ PROBABLY FALSE',
            'mixed_evidence': '⚖️ MIXED EVIDENCE',
            'uncertain': '❓ UNCERTAIN',
            'insufficient_evidence': '🔍 INSUFFICIENT EVIDENCE'
        }
        
        summary = f"📊 **ANALYSIS RESULT**: {verdict_descriptions.get(verdict, '❓ UNCERTAIN')}\n"
        summary += f"🎯 **Confidence Level**: {confidence:.1%}\n"
        summary += f"📚 **Sources Analyzed**: {evidence_count}\n\n"
        
        if evidence_count > 0:
            summary += f"📈 **Evidence Breakdown**:\n"
            summary += f"   • Supporting: {stance_counts['supports']:.1%}\n"
            summary += f"   • Refuting: {stance_counts['refutes']:.1%}\n"
            summary += f"   • Neutral: {stance_counts['neutral']:.1%}\n\n"
            summary += f"🏆 **Source Quality**:\n"
            summary += f"   • Average Credibility: {avg_credibility:.1%}\n"
            summary += f"   • Average Relevance: {avg_relevance:.1%}"
        
        return summary
    
    def critique_summary(self, summary_result: Dict) -> Dict[str, Any]:
        """Self-critique the generated summary for bias and accuracy"""
        critique = {
            'potential_biases': [],
            'reliability_issues': [],
            'suggestions': [],
            'overall_quality': 'good'
        }
        
        # Check for low evidence count
        if summary_result['evidence_count'] < 3:
            critique['reliability_issues'].append(
                f"⚠️ Limited evidence ({summary_result['evidence_count']} sources). More sources would improve reliability."
            )
        
        # Check for low average credibility
        if summary_result.get('avg_credibility', 0) < 0.6:
            critique['reliability_issues'].append(
                f"⚠️ Low source credibility (avg: {summary_result.get('avg_credibility', 0):.1%}). Results may be less reliable."
            )
        
        # Check for low relevance
        if summary_result.get('avg_relevance', 0) < 0.3:
            critique['potential_biases'].append(
                f"🔍 Low relevance scores suggest sources may not directly address the claim."
            )
        
        # Check confidence vs evidence strength
        confidence = summary_result['confidence']
        evidence_count = summary_result['evidence_count']
        
        if confidence > 0.8 and evidence_count < 5:
            critique['potential_biases'].append(
                f"⚡ High confidence with limited evidence. Consider more sources."
            )
        
        # Generate suggestions
        if summary_result['evidence_count'] < 5:
            critique['suggestions'].append("🔄 Try broader search terms to find more sources")
        
        if summary_result.get('avg_relevance', 0) < 0.4:
            critique['suggestions'].append("🎯 Refine search to find more directly relevant evidence")
        
        # Overall quality assessment
        issues_count = len(critique['potential_biases']) + len(critique['reliability_issues'])
        if issues_count == 0:
            critique['overall_quality'] = 'excellent'
        elif issues_count <= 2:
            critique['overall_quality'] = 'good'
        else:
            critique['overall_quality'] = 'needs_improvement'
        
        return critique
    
    def fact_check(self, input_text: str) -> Dict[str, Any]:
        """Main fact-checking pipeline"""
        # Step 1: Extract claims
        claims = self.extract_claims(input_text)
        
        if not claims:
            return {
                'input_text': input_text,
                'error': 'No verifiable claims found in the input text.'
            }
        
        results = []
        
        # Step 2: Process each claim
        for claim in claims:
            # Retrieve evidence
            evidence = self.retrieve_evidence(claim)
            
            # Generate summary
            summary = self.generate_summary(claim, evidence)
            
            # Self-critique
            critique = self.critique_summary(summary)
            
            results.append({
                'claim': claim,
                'evidence': evidence,
                'summary': summary,
                'critique': critique
            })
        
        return {
            'input_text': input_text,
            'claims_analyzed': len(claims),
            'results': results,
            'timestamp': datetime.now().isoformat()
        }

def demonstrate_output():
    """Demonstrate the fact-checking bot with sample output"""
    print("🤖 FACT-CHECKING NEWS BOT - ENHANCED DEMONSTRATION")
    print("=" * 80)
    
    # Initialize database
    import os
    db_path = "news_database.db"
    if os.path.exists(db_path):
        os.remove(db_path)
    
    news_db = NewsDatabase(db_path)
    print("📚 Initializing fresh database...")
    
    # Add comprehensive sample data
    sample_articles = [
        {
            'title': 'NASA Confirms 2024 Global Temperature Records',
            'content': 'NASA and NOAA scientists have officially confirmed that 2024 set new global temperature records. Data from weather stations worldwide shows average temperatures rose 1.3 degrees Celsius above pre-industrial levels. This represents the highest global temperatures ever recorded since systematic measurement began in 1880. The warming is primarily attributed to greenhouse gas emissions and El Niño effects.',
            'source': 'NASA Climate Division',
            'credibility_score': 0.95,
            'published_date': '2024-12-15'
        },
        {
            'title': 'MIT Solar Panel Breakthrough Achieves 30% Efficiency Gain', 
            'content': 'MIT researchers have successfully developed revolutionary perovskite-silicon tandem solar cells showing 30% efficiency improvements. Laboratory testing demonstrates the new technology converts 31.25% of sunlight to electricity, compared to traditional silicon panels at 22%. The research team published findings in Nature Energy journal. Commercial production is planned for 2026.',
            'source': 'MIT Technology Review',
            'credibility_score': 0.90,
            'published_date': '2024-11-20'
        },
        {
            'title': 'Employment Statistics Show Record Low Unemployment',
            'content': 'Bureau of Labor Statistics data reveals unemployment dropped to 3.1%, marking a 50-year low. The report shows 250,000 new jobs created last month, with strong growth in technology and healthcare sectors. Economists credit consumer spending and business investment for job growth. Some analysts warn about potential inflation from tight labor markets.',
            'source': 'Bureau of Labor Statistics', 
            'credibility_score': 0.85,
            'published_date': '2024-12-01'
        },
        {
            'title': 'Experts Question Solar Panel Efficiency Claims',
            'content': 'Independent researchers are questioning recent solar panel efficiency improvement claims. Stanford University Dr. Robert Martinez notes laboratory results often differ significantly from real-world performance. Independent testing has not verified the claimed 30% improvements. The solar industry has historically overstated efficiency gains before market release.',
            'source': 'Energy Research Institute',
            'credibility_score': 0.80,
            'published_date': '2024-12-10'
        },
        {
            'title': 'Climate Data Validates Global Warming Acceleration',
            'content': 'Multiple climate research institutions confirm accelerating global warming trends. Temperature data from satellite measurements and ground stations show consistent warming patterns. Scientists report the warming rate has increased significantly in the past decade. Research indicates human activities remain the primary driver of climate change.',
            'source': 'International Climate Research Center',
            'credibility_score': 0.88,
            'published_date': '2024-12-05'
        }
    ]
    
    # Add articles to database
    for i, article in enumerate(sample_articles, 1):
        news_db.add_article(**article)
        print(f"  ✅ Added: {article['title'][:50]}...")
    
    print(f"📊 Database populated with {len(sample_articles)} articles")
    
    # Initialize fact checker
    fact_checker = SelfRAGFactChecker(news_db)
    
    # Test cases with better variety
    test_cases = [
        {
            'input': "Global temperatures reached record highs in 2024 according to NASA scientists.",
            'description': "Climate claim with strong evidence"
        },
        {
            'input': "MIT developed solar panels that are 30% more efficient than current technology.",
            'description': "Technology claim with mixed evidence"
        },
        {
            'input': "Unemployment has fallen to historically low levels with strong job growth.",
            'description': "Economic claim with supporting data"
        },
        {
            'input': "Space aliens visited Earth and met with government officials last week.",
            'description': "Unsubstantiated claim"
        }
    ]
    
    for i, test_case in enumerate(test_cases, 1):
        print(f"\n{'🔍' * 40}")
        print(f"TEST CASE {i}: {test_case['description'].upper()}")
        print(f"📝 CLAIM: \"{test_case['input']}\"")
        print(f"{'🔍' * 40}")
        
        result = fact_checker.fact_check(test_case['input'])
        
        if 'error' in result:
            print(f"❌ ERROR: {result['error']}")
            continue
        
        print(f"\n📊 **ANALYSIS OVERVIEW**")
        print(f"   Claims Processed: {result['claims_analyzed']}")
        print(f"   Analysis Time: {result['timestamp']}")
        
        for j, claim_result in enumerate(result['results'], 1):
            print(f"\n{'='*60}")
            print(f"🎯 ANALYZING CLAIM {j}")
            print(f"{'='*60}")
            print(f"📄 \"{claim_result['claim']}\"")
            
            # Show evidence sources
            evidence_count = len(claim_result['evidence'])
            print(f"\n📚 **EVIDENCE SOURCES FOUND**: {evidence_count}")
            
            if evidence_count > 0:
                print("┌" + "─" * 70 + "┐")
                for k, evidence in enumerate(claim_result['evidence'][:3], 1):
                    relevance = evidence.get('relevance_score', 0)
                    credibility = evidence.get('credibility_score', 0)
                    stance = fact_checker.determine_stance(claim_result['claim'], evidence)
                    
                    stance_emoji = {'supports': '✅', 'refutes': '❌', 'neutral': '⚪'}
                    
                    print(f"│ {k}. {evidence['title'][:55]}")
                    print(f"│    📰 Source: {evidence['source']}")
                    print(f"│    🎯 Relevance: {relevance:.1%} | 🏆 Credibility: {credibility:.1%}")
                    print(f"│    {stance_emoji.get(stance, '⚪')} Stance: {stance.upper()}")
                    if k < len(claim_result['evidence'][:3]):
                        print("├" + "─" * 70 + "┤")
                print("└" + "─" * 70 + "┘")
            
            # Show verdict with better formatting
            summary = claim_result['summary']
            print(f"\n🏆 **FINAL VERDICT**")
            print("┌" + "─" * 50 + "┐")
            verdict_emoji = {
                'likely_true': '✅', 'probably_true': '✅',
                'likely_false': '❌', 'probably_false': '❌', 
                'mixed_evidence': '⚖️', 'uncertain': '❓',
                'insufficient_evidence': '🔍'
            }
            verdict = summary['verdict']
            print(f"│ {verdict_emoji.get(verdict, '❓')} Status: {verdict.upper().replace('_', ' ')}")
            print(f"│ 🎯 Confidence: {summary['confidence']:.1%}")
            print(f"│ 📊 Evidence Quality: {summary['avg_credibility']:.1%}")
            print("└" + "─" * 50 + "┘")
            
            # Show detailed summary  
            print(f"\n📋 **DETAILED ANALYSIS**")
            print(summary['summary'])
            
            # Show critique with better formatting
            critique = claim_result['critique']
            print(f"\n🔬 **QUALITY ASSESSMENT**: {critique['overall_quality'].upper()}")
            
            if critique['potential_biases'] or critique['reliability_issues']:
                print("⚠️  **Issues Identified:**")
                for bias in critique['potential_biases']:
                    print(f"   • {bias}")
                for issue in critique['reliability_issues']:
                    print(f"   • {issue}")
            
            if critique['suggestions']:
                print("💡 **Suggestions:**")
                for suggestion in critique['suggestions']:
                    print(f"   • {suggestion}")
            
            if not any([critique['potential_biases'], critique['reliability_issues']]):
                print("✨ **No significant issues detected**")
    
    print(f"\n{'🎉' * 20}")
    print("DEMONSTRATION COMPLETE!")
    print(f"{'🎉' * 20}")

def main():
    """Main function to run the demonstration"""
    demonstrate_output()

if __name__ == "__main__":
    main()