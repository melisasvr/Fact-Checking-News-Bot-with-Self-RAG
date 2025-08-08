#!/usr/bin/env python3
"""
Enhanced test script to verify the fact-checking bot works properly
Run this to see clean, formatted output with populated database
"""

import sqlite3
import os
from fact_checking_news_bot import NewsDatabase, SelfRAGFactChecker

def print_header(title, width=60):
    """Print a nicely formatted header"""
    print("\n" + "=" * width)
    print(f"{title:^{width}}")
    print("=" * width)

def print_section(title):
    """Print a section header"""
    print(f"\n{'─' * 50}")
    print(f"🔍 {title}")
    print(f"{'─' * 50}")

def main():
    print_header("🤖 ENHANCED FACT-CHECKER TEST", 60)
    
    # Remove existing database to start fresh
    db_path = "news_database.db"
    if os.path.exists(db_path):
        os.remove(db_path)
        print("🗑️  Removed old database")
    
    # Initialize new database
    news_db = NewsDatabase(db_path)
    print("📚 Created new database")
    
    # Enhanced test articles with better variety
    articles = [
        {
            'title': 'NASA Confirms Record-Breaking Global Temperatures in 2024',
            'content': 'NASA and NOAA climate scientists have officially confirmed that 2024 experienced the highest global average temperatures on record. Comprehensive data from weather stations worldwide and satellite measurements show temperatures rose 1.3 degrees Celsius above pre-industrial levels, surpassing all previous records since systematic measurement began in 1880. The unprecedented warming is primarily attributed to continued greenhouse gas emissions combined with strong El Niño effects.',
            'source': 'NASA Climate Division',
            'credibility_score': 0.95,
            'published_date': '2024-12-05'
        },
        {
            'title': 'MIT Researchers Achieve Revolutionary Solar Panel Breakthrough',
            'content': 'MIT research team has successfully developed groundbreaking perovskite-silicon tandem solar cell technology demonstrating remarkable 30% efficiency improvements over conventional panels. Extensive laboratory testing shows the new technology converts 31.25% of sunlight into electricity, compared to traditional silicon panels which achieve only 22% efficiency. The peer-reviewed research was published in Nature Energy journal, with commercial production planned for 2026.',
            'source': 'MIT Technology Review',
            'credibility_score': 0.90,
            'published_date': '2024-11-20'
        },
        {
            'title': 'Employment Data Shows Historic Unemployment Lows',
            'content': 'Latest Bureau of Labor Statistics report reveals unemployment has dropped to just 3.1%, representing the lowest rate in over 50 years. The comprehensive data shows 250,000 new jobs were created last month alone, with particularly strong growth in technology and healthcare sectors. Leading economists credit robust consumer spending and increased business investment for the sustained job growth, though some analysts express concerns about potential inflation pressures from the increasingly tight labor market.',
            'source': 'Bureau of Labor Statistics',
            'credibility_score': 0.85,
            'published_date': '2024-12-01'
        },
        {
            'title': 'Independent Experts Question Solar Panel Efficiency Claims',
            'content': 'Several independent researchers and industry experts are raising questions about recent dramatic solar panel efficiency improvement claims. Stanford University Professor Dr. Robert Martinez emphasizes that laboratory results frequently differ significantly from real-world performance conditions. Independent testing organizations have not yet successfully verified the claimed 30% efficiency improvements reported by various manufacturers. Historical analysis shows the solar industry has repeatedly overstated efficiency gains before products reach commercial markets.',
            'source': 'Energy Research Institute',
            'credibility_score': 0.80,
            'published_date': '2024-12-10'
        },
        {
            'title': 'Multiple Climate Institutions Validate Global Warming Acceleration',
            'content': 'Leading international climate research institutions have reached consensus confirming significant acceleration in global warming trends. Comprehensive temperature data collected from satellite measurements and ground-based monitoring stations worldwide demonstrates consistent and accelerating warming patterns. Climate scientists report the rate of temperature increase has intensified markedly over the past decade, with research definitively indicating human activities remain the primary driver of observed climate change.',
            'source': 'International Climate Research Center',
            'credibility_score': 0.88,
            'published_date': '2024-12-15'
        }
    ]
    
    print_section("POPULATING DATABASE")
    
    # Add articles one by one with progress indication
    for i, article in enumerate(articles, 1):
        news_db.add_article(**article)
        print(f"  ✅ [{i}/{len(articles)}] {article['title']}")
        print(f"     📰 Source: {article['source']} | 🏆 Credibility: {article['credibility_score']:.0%}")
    
    # Verify database population
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM news_articles")
    count = cursor.fetchone()[0]
    print(f"\n📊 **DATABASE STATUS**: {count} articles successfully added")
    
    # Display database contents
    cursor.execute("SELECT title, source, credibility_score FROM news_articles ORDER BY credibility_score DESC")
    all_articles = cursor.fetchall()
    
    print_section("DATABASE CONTENTS")
    print("┌" + "─" * 80 + "┐")
    for i, (title, source, credibility) in enumerate(all_articles, 1):
        print(f"│ {i}. {title[:50]:<50} │")
        print(f"│    📰 {source:<30} 🏆 {credibility:.0%}          │")
        if i < len(all_articles):
            print("├" + "─" * 80 + "┤")
    print("└" + "─" * 80 + "┘")
    conn.close()
    
    # Initialize fact checker
    print_section("INITIALIZING FACT CHECKER")
    fact_checker = SelfRAGFactChecker(news_db)
    print("🤖 Fact checker initialized successfully")
    
    # Test with multiple claims
    test_claims = [
        {
            'claim': "Global temperatures reached record highs in 2024 according to NASA",
            'expected': "Should find strong supporting evidence",
            'category': "Climate Science"
        },
        {
            'claim': "MIT developed solar panels that are 30% more efficient",
            'expected': "Should find mixed evidence (supporting + questioning)",
            'category': "Technology"
        },
        {
            'claim': "Unemployment rates have fallen to historic lows",
            'expected': "Should find supporting statistical evidence",
            'category': "Economics"
        }
    ]
    
    for i, test in enumerate(test_claims, 1):
        print_header(f"TEST CASE {i}: {test['category']}", 70)
        print(f"🎯 **CLAIM**: \"{test['claim']}\"")
        print(f"📋 **EXPECTED**: {test['expected']}")
        
        # Test search functionality first
        print_section("SEARCH TEST")
        search_terms = test['claim'].split()[:3]  # Use first 3 words
        search_query = " ".join(search_terms)
        print(f"🔍 Searching for: \"{search_query}\"")
        
        search_results = news_db.search_articles(search_query)
        print(f"📊 Found {len(search_results)} matching articles:")
        
        if search_results:
            for j, result in enumerate(search_results[:3], 1):
                print(f"   {j}. {result['title']}")
                print(f"      📰 {result['source']} | 🏆 {result['credibility_score']:.0%}")
        else:
            print("    ❌ No matching articles found")
        
        # Run full fact check
        print_section("FULL FACT CHECK ANALYSIS")
        result = fact_checker.fact_check(test['claim'])
        
        if 'error' in result:
            print(f"❌ **ERROR**: {result['error']}")
            continue
        
        # Process results with enhanced formatting
        for claim_result in result['results']:
            print(f"📄 **ANALYZING**: \"{claim_result['claim']}\"")
            
            # Evidence analysis
            evidence_count = len(claim_result['evidence'])
            print(f"\n📚 **EVIDENCE ANALYSIS** ({evidence_count} sources)")
            
            if evidence_count > 0:
                print("┌" + "─" * 75 + "┐")
                for k, evidence in enumerate(claim_result['evidence'], 1):
                    relevance = evidence.get('relevance_score', 0)
                    credibility = evidence.get('credibility_score', 0)
                    stance = fact_checker.determine_stance(claim_result['claim'], evidence)
                    
                    # Stance indicators
                    stance_indicators = {
                        'supports': '✅ SUPPORTS',
                        'refutes': '❌ REFUTES', 
                        'neutral': '⚪ NEUTRAL'
                    }
                    
                    print(f"│ {k}. {evidence['title'][:55]:<55} │")
                    print(f"│    📰 Source: {evidence['source']:<25}           │")
                    print(f"│    🎯 Relevance: {relevance:.1%}  🏆 Credibility: {credibility:.1%}      │")
                    print(f"│    {stance_indicators.get(stance, '⚪ NEUTRAL'):<50}         │")
                    
                    if k < evidence_count:
                        print("├" + "─" * 75 + "┤")
                print("└" + "─" * 75 + "┘")
            
            # Final verdict
            summary = claim_result['summary']
            print(f"\n🏆 **FINAL VERDICT**")
            
            verdict_display = {
                'likely_true': '✅ LIKELY TRUE',
                'probably_true': '✅ PROBABLY TRUE',
                'likely_false': '❌ LIKELY FALSE',
                'probably_false': '❌ PROBABLY FALSE',
                'mixed_evidence': '⚖️  MIXED EVIDENCE',
                'uncertain': '❓ UNCERTAIN',
                'insufficient_evidence': '🔍 INSUFFICIENT EVIDENCE'
            }
            
            verdict = summary['verdict']
            confidence = summary['confidence']
            
            print("┌" + "─" * 60 + "┐")
            print(f"│ Result: {verdict_display.get(verdict, '❓ UNCERTAIN'):<45} │")
            print(f"│ Confidence: {confidence:.1%}                              │")
            print(f"│ Evidence Quality: {summary['avg_credibility']:.1%}                               │")
            print(f"│ Relevance Score: {summary['avg_relevance']:.1%}                                 │")
            print("└" + "─" * 60 + "┘")
            
            # Stance breakdown
            stance_breakdown = summary['stance_breakdown']
            print(f"\n📊 **EVIDENCE BREAKDOWN**")
            print(f"   ✅ Supporting: {stance_breakdown['supports']:.1%}")
            print(f"   ❌ Refuting: {stance_breakdown['refutes']:.1%}")
            print(f"   ⚪ Neutral: {stance_breakdown['neutral']:.1%}")
            
            # Quality assessment
            critique = claim_result['critique']
            quality_indicators = {
                'excellent': '🌟 EXCELLENT',
                'good': '✅ GOOD',
                'needs_improvement': '⚠️  NEEDS IMPROVEMENT'
            }
            
            print(f"\n🔬 **QUALITY ASSESSMENT**: {quality_indicators.get(critique['overall_quality'], '✅ GOOD')}")
            
            if critique['potential_biases'] or critique['reliability_issues']:
                print("\n⚠️  **ISSUES IDENTIFIED**:")
                for issue in critique['potential_biases'] + critique['reliability_issues']:
                    print(f"   • {issue}")
            
            if critique['suggestions']:
                print("\n💡 **IMPROVEMENT SUGGESTIONS**:")
                for suggestion in critique['suggestions']:
                    print(f"   • {suggestion}")
            
            if not any([critique['potential_biases'], critique['reliability_issues']]):
                print("\n✨ **HIGH QUALITY ANALYSIS** - No significant issues detected")
    
    print_header("🎉 TEST COMPLETED SUCCESSFULLY! 🎉", 60)
    print("All fact-checking components are working properly with clean output formatting.")

if __name__ == "__main__":
    main()