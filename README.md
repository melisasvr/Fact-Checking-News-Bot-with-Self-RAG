# 🤖 Fact-Checking News Bot with Self-RAG
- An intelligent fact-checking system that uses **Self-Reflective Retrieval-Augmented Generation (Self-RAG)** to verify news claims against a database of reputable sources.
- The bot not only finds evidence but also critiques its analysis to identify potential biases and limitations.

## 🌟 Features
### Core Functionality
- **📰 Claim Extraction**: Automatically identifies verifiable claims from input text
- **🔍 Evidence Retrieval**: Searches database using flexible keyword matching and TF-IDF similarity
- **⚖️ Stance Detection**: Determines if evidence supports, refutes, or is neutral to claims
- **🎯 Confidence Scoring**: Provides percentage confidence based on evidence quality and relevance
- **🔬 Self-Critique**: Automatically identifies potential biases and reliability issues in its analysis

### Self-RAG Implementation
- **Retrieve**: Finds relevant evidence using intelligent search algorithms
- **Generate**: Creates detailed summaries with verdict and confidence scores
- **Critique**: Self-assesses analysis quality and suggests improvements

### Advanced Analytics
- **📊 Evidence Breakdown**: Shows supporting vs. refuting evidence ratios
- **🏆 Source Quality Assessment**: Tracks credibility and relevance scores
- **🚨 Bias Detection**: Identifies high confidence with limited evidence, mixed signals, etc.
- **💡 Improvement Suggestions**: Provides actionable recommendations for better analysis

## 🚀 Quick Start

### Prerequisites
```bash
pip install scikit-learn nltk numpy sqlite3
```

### Basic Usage
```python
from fact_checking_news_bot import NewsDatabase, SelfRAGFactChecker

# Initialize database and fact checker
news_db = NewsDatabase()
fact_checker = SelfRAGFactChecker(news_db)

# Add some news articles
news_db.add_article(
    title="NASA Confirms 2024 Temperature Records",
    content="NASA scientists report 2024 had the highest global temperatures...",
    source="NASA Climate Division",
    credibility_score=0.95
)

# Fact-check a claim
result = fact_checker.fact_check("Global temperatures reached record highs in 2024")
print(f"Verdict: {result['results'][0]['summary']['verdict']}")
print(f"Confidence: {result['results'][0]['summary']['confidence']:.1%}")
```

### Run Demo
```bash
python fact_checking_news_bot.py
```

## 📋 Output Example

```
🔍 ANALYZING CLAIM 1
============================================================
📄 "Global temperatures reached record highs in 2024 according to NASA scientists."

📚 **EVIDENCE SOURCES FOUND**: 3
┌──────────────────────────────────────────────────────────────────────┐
│ 1. NASA Confirms 2024 Global Temperature Records
│    📰 Source: NASA Climate Division
│    🎯 Relevance: 61.4% | 🏆 Credibility: 95.0%
│    ✅ Stance: SUPPORTS
├──────────────────────────────────────────────────────────────────────┤
│ 2. Climate Data Validates Global Warming Acceleration
│    📰 Source: International Climate Research Center
│    🎯 Relevance: 26.2% | 🏆 Credibility: 88.0%
│    ⚪ Stance: NEUTRAL
└──────────────────────────────────────────────────────────────────────┘

🏆 **FINAL VERDICT**
┌──────────────────────────────────────────────────┐
│ ✅ Status: PROBABLY TRUE
│ 🎯 Confidence: 56.2%
│ 📊 Evidence Quality: 89.3%
└──────────────────────────────────────────────────┘

🔬 **QUALITY ASSESSMENT**: EXCELLENT
✨ **No significant issues detected**
```

## 🏗️ Architecture

### Database Layer (`NewsDatabase`)
- **SQLite backend** for storing news articles
- **Flexible search** with keyword extraction and fuzzy matching
- **Source credibility tracking** with configurable scores
- **Article metadata** including publication date, URL, etc.

### Self-RAG Engine (`SelfRAGFactChecker`)
- **Claim extraction** using NLTK sentence tokenization
- **Evidence retrieval** with TF-IDF similarity ranking
- **Stance detection** using keyword-based analysis
- **Summary generation** with confidence calculation
- **Self-critique system** for bias and quality assessment

### Key Components
```
fact_checking_news_bot.py
├── NewsDatabase              # Article storage & retrieval
├── SelfRAGFactChecker       # Main fact-checking engine
│   ├── extract_claims()     # Identify verifiable claims
│   ├── retrieve_evidence()  # Find relevant sources
│   ├── assess_relevance()   # Score evidence quality
│   ├── determine_stance()   # Support/refute/neutral
│   ├── generate_summary()   # Create final verdict
│   └── critique_summary()   # Self-assessment
└── Output formatting        # Clean, readable results
```

## 🎯 Verdict Types

| Verdict | Description | Confidence Threshold |
|---------|-------------|---------------------|
| **✅ LIKELY TRUE** | Strong supporting evidence | >60% supporting |
| **❌ LIKELY FALSE** | Strong refuting evidence | >60% refuting |
| **⚖️ MIXED EVIDENCE** | Conflicting sources | Balanced evidence |
| **❓ UNCERTAIN** | Weak or unclear evidence | <60% any direction |
| **🚫 INSUFFICIENT EVIDENCE** | No relevant sources found | 0% evidence |

## 🔧 Configuration

### Database Setup
```python
# Initialize with custom database path
news_db = NewsDatabase("my_news.db")

# Add articles with custom credibility scores
news_db.add_article(
    title="Article Title",
    content="Full article content...",
    source="Source Name",
    credibility_score=0.85,  # 0.0 to 1.0
    url="https://example.com",
    published_date="2024-01-15"
)
```

### Search Configuration
```python
# Customize search parameters
evidence = fact_checker.retrieve_evidence(
    claim="Your claim here",
    top_k=10  # Number of sources to retrieve
)
```

## 🧪 Testing

### Run Simple Test
```bash
python simple_test.py
```

### Test Different Claim Types
- **Scientific claims**: "Global warming is accelerating"
- **Technology claims**: "New solar panels are 30% more efficient"  
- **Economic claims**: "Unemployment has reached historic lows"
- **Unsupported claims**: "Aliens visited Earth last week"

## 📊 Performance Metrics

### Evidence Quality Indicators
- **📈 Relevance Score**: TF-IDF similarity between claim and evidence
- **🏆 Credibility Score**: Source reliability (manually assigned)
- **⚖️ Stance Distribution**: Ratio of supporting vs. refuting evidence
- **🎯 Confidence Level**: Statistical confidence in verdict

### Self-Critique Categories
- **⚠️ Potential Biases**: High confidence with limited evidence, low relevance scores
- **🚨 Reliability Issues**: Low evidence count, poor source credibility
- **💡 Suggestions**: Expand search terms, find more sources, refine strategy

## 🔮 Future Enhancements

### Integration Options
- **🌐 Real-time APIs**: NewsAPI, Guardian API, Reuters
- **🤖 Advanced NLP**: Transformer models for better claim extraction
- **🔍 Semantic Search**: Sentence embeddings for improved relevance
- **📊 Fact-check APIs**: Snopes, PolitiFact, FactCheck.org integration

### Advanced Features
- **🕒 Temporal Analysis**: Check if claims are outdated
- **📍 Geographic Relevance**: Location-based fact-checking
- **🎭 Source Bias Detection**: Political lean analysis
- **📱 Web Interface**: Flask/FastAPI REST API
- **📈 Analytics Dashboard**: Claim tracking and trend analysis

## 🐛 Troubleshooting

### Common Issues

**No evidence found (all zeros)**
```bash
# Check database population
python simple_test.py
# Verify articles are added correctly
```

**Low relevance scores**
```python
# Try broader search terms
# Check claim extraction quality  
# Verify article content matches search keywords
```

**Database errors**
```bash
# Check file permissions
# Delete and recreate the database file
rm news_database.db
python fact_checking_news_bot.py
```

## 📜 License
- MIT License - Feel free to use and modify for your projects.

## 🤝 Contributing
1. Fork the repository
2. Create feature branch (`git checkout -b feature/amazing-feature`)
3. Commit changes (`git commit -m 'Add amazing feature'`)
4. Push to branch (`git push origin feature/amazing-feature`)
5. Open Pull Request

**⭐ Star this repo if you find it useful!**
---
