# leucad_core_v3_demo.py
"""
Leucad v3 – Demo Version (No Network Required)
Simulates NLP with enhanced keyword matching + confidence scoring
"""

import pandas as pd
import numpy as np
import re
from datetime import datetime
from collections import Counter
import warnings
warnings.filterwarnings('ignore')

# Configuration
CONFIG = {
    'base_confidence': 0.75,
    'risk_score_cap': 100.0
}

# Enhanced hazard keywords with weights
HAZARD_KEYWORDS = {
    "Physical": {
        "slip": 0.9, "slipped": 0.9, "slippery": 0.85,
        "trip": 0.9, "tripped": 0.9,
        "fall": 0.9, "fell": 0.9, "fallen": 0.85, "falling": 0.85,
        "tumble": 0.85, "stumble": 0.85,
        "impact": 0.80, "collision": 0.80, "dropped": 0.75
    },
    "Chemical": {
        "spill": 0.9, "leak": 0.9, "leaking": 0.85,
        "exposure": 0.85, "exposed": 0.85,
        "toxic": 0.95, "fumes": 0.90, "vapors": 0.85,
        "chemical": 0.85, "corrosive": 0.90, "gas": 0.80
    },
    "Biological": {
        "virus": 0.90, "bacteria": 0.90, "bacterial": 0.90,
        "infection": 0.85, "contamination": 0.90, "contaminated": 0.90,
        "biohazard": 0.95, "pathogen": 0.90
    },
    "Ergonomic": {
        "strain": 0.90, "strained": 0.90,
        "repetitive": 0.85, "posture": 0.80,
        "lifting": 0.85, "manual handling": 0.90,
        "back pain": 0.85, "wrist pain": 0.85,
        "rsi": 0.90
    },
    "Electrical": {
        "shock": 0.95, "electrocution": 0.95,
        "electrical": 0.85, "circuit": 0.80,
        "voltage": 0.85, "current": 0.80,
        "short circuit": 0.90, "power": 0.70
    },
    "Mechanical": {
        "machine": 0.85, "machinery": 0.85,
        "equipment": 0.75, "caught": 0.90,
        "entanglement": 0.95, "crushing": 0.95,
        "moving part": 0.90, "guard": 0.85,
        "pinch point": 0.90
    },
    "Behavioral": {
        "fatigue": 0.90, "tired": 0.80,
        "lack of ppe": 0.95, "no ppe": 0.95,
        "unsafe behavior": 0.95, "unsafe": 0.85,
        "training": 0.75, "untrained": 0.90,
        "rushed": 0.85, "rushing": 0.85,
        "complacency": 0.90
    }
}

# Risk scoring weights
SEVERITY_WEIGHTS = {"Low": 1, "Moderate": 2, "High": 3, "Critical": 4}
LIKELIHOOD_WEIGHTS = {"Rare": 1, "Occasional": 2, "Likely": 3, "Frequent": 4}

# Mitigation recommendations
MITIGATION_MAP = {
    "Physical": "Provide PPE, install anti-slip mats, improve lighting, enforce housekeeping standards",
    "Chemical": "Ensure proper ventilation, provide MSDS, install emergency showers, enforce PPE usage",
    "Biological": "Sanitize areas regularly, provide PPE, implement hygiene protocols, vaccinate workers",
    "Ergonomic": "Adjust workstations, provide ergonomic training, implement job rotation, use lifting aids",
    "Electrical": "Inspect circuits regularly, provide lockout/tagout procedures, ensure proper grounding",
    "Mechanical": "Guard machinery, enforce safe operation procedures, provide training, implement maintenance schedule",
    "Behavioral": "Conduct safety training, enforce PPE compliance, implement fatigue management, monitor work hours"
}

def has_negation(text):
    """Enhanced negation detection"""
    negation_patterns = [
        r'\b(no|not|none|never|without|neither)\b',
        r'\b(didn\'t|wasn\'t|isn\'t|haven\'t|hasn\'t|won\'t)\b',
        r'\b(no\s+\w+\s+occurred)\b',
        r'\b(nothing|nobody)\b'
    ]
    return any(re.search(pattern, text, re.IGNORECASE) for pattern in negation_patterns)

def detect_hazards(description):
    """
    Enhanced keyword-based hazard detection with confidence scoring
    Returns: list of (hazard, confidence) tuples
    """
    description = str(description).lower().strip()
    
    # Handle negation
    if has_negation(description):
        return []
    
    detected = {}  # Use dict to track max confidence per category
    
    for category, keywords in HAZARD_KEYWORDS.items():
        max_conf = 0.0
        
        for keyword, base_confidence in keywords.items():
            # Use word boundaries for exact matches
            pattern = r'\b' + re.escape(keyword) + r'\b'
            if re.search(pattern, description):
                # Add slight randomness to simulate semantic matching
                confidence = base_confidence + np.random.uniform(-0.05, 0.05)
                confidence = max(0.5, min(1.0, confidence))  # Clamp to [0.5, 1.0]
                max_conf = max(max_conf, confidence)
        
        if max_conf > 0:
            detected[category] = round(max_conf, 3)
    
    return [(cat, conf) for cat, conf in detected.items()]

def clean_incident_data(df):
    """Enhanced data cleaning and validation"""
    print(f"Initial rows: {len(df)}")
    
    # Remove duplicates
    df = df.drop_duplicates()
    print(f"After deduplication: {len(df)}")
    
    # Check required columns
    required_cols = ['Description', 'Severity', 'Likelihood', 'Location', 'Date']
    missing_cols = [col for col in required_cols if col not in df.columns]
    if missing_cols:
        raise ValueError(f"Missing required columns: {missing_cols}")
    
    # Drop rows with missing critical data
    initial_len = len(df)
    df = df.dropna(subset=required_cols)
    if len(df) < initial_len:
        print(f"Dropped {initial_len - len(df)} rows with missing data")
    
    # Validate and clean Severity/Likelihood
    valid_severity = ["Low", "Moderate", "High", "Critical"]
    valid_likelihood = ["Rare", "Occasional", "Likely", "Frequent"]
    
    df = df[df['Severity'].isin(valid_severity)]
    df = df[df['Likelihood'].isin(valid_likelihood)]
    
    # Convert and validate dates
    df['Date'] = pd.to_datetime(df['Date'], errors='coerce')
    df = df.dropna(subset=['Date'])
    
    print(f"Final cleaned rows: {len(df)}")
    return df.reset_index(drop=True)

def risk_score(severity, likelihood, frequency, confidence):
    """Calculate risk score with confidence weighting and capping"""
    base_score = (
        SEVERITY_WEIGHTS.get(severity, 1) * 
        LIKELIHOOD_WEIGHTS.get(likelihood, 1) * 
        frequency
    )
    
    # Weight by confidence (0-1 range)
    weighted_score = base_score * confidence
    
    # Cap the risk score
    return min(weighted_score, CONFIG['risk_score_cap'])

def analyze_incident_report(file_path):
    """Main analysis function with enhanced hazard detection"""
    # Load data
    df = pd.read_csv(file_path) if file_path.endswith(".csv") else pd.read_excel(file_path)
    df = clean_incident_data(df)
    
    # Detect hazards (optimized - single pass)
    print("Detecting hazards using enhanced keyword analysis...")
    hazard_data = df['Description'].apply(detect_hazards)
    
    # Separate rows with and without hazards
    df['HazardData'] = hazard_data
    df['HasHazards'] = df['HazardData'].apply(lambda x: len(x) > 0)
    
    # Track incidents with no detected hazards
    df_no_hazards = df[~df['HasHazards']].copy()
    print(f"Incidents with no detected hazards: {len(df_no_hazards)}")
    
    # Process incidents with hazards
    df_with_hazards = df[df['HasHazards']].copy()
    
    # Explode hazard data into separate columns
    df_with_hazards['Hazards'] = df_with_hazards['HazardData'].apply(
        lambda x: [h[0] for h in x]
    )
    df_with_hazards['HazardConfidence'] = df_with_hazards['HazardData'].apply(
        lambda x: [h[1] for h in x]
    )
    
    # Create exploded dataframe
    df_exploded = df_with_hazards.explode(['Hazards', 'HazardConfidence']).copy()
    
    # Calculate risk score for each hazard
    df_exploded['Frequency'] = 1
    df_exploded['RiskScore'] = df_exploded.apply(
        lambda row: risk_score(
            row['Severity'], 
            row['Likelihood'], 
            row['Frequency'], 
            row['HazardConfidence']
        ), 
        axis=1
    )
    
    # Aggregate patterns
    patterns = df_exploded.groupby(['Location', 'Hazards']).agg({
        'RiskScore': 'sum',
        'Frequency': 'sum',
        'HazardConfidence': 'mean'
    }).reset_index()
    
    patterns = patterns.sort_values('RiskScore', ascending=False).reset_index(drop=True)
    
    return df_exploded, patterns, df_no_hazards

def detect_temporal_patterns(df):
    """Detect time-based patterns in incidents"""
    df = df.copy()
    df['DayOfWeek'] = df['Date'].dt.day_name()
    df['Hour'] = df['Date'].dt.hour
    df['Month'] = df['Date'].dt.month
    df['MonthName'] = df['Date'].dt.month_name()
    
    patterns = {
        'by_day': df.groupby('DayOfWeek')['RiskScore'].agg(['sum', 'count', 'mean']).sort_values('sum', ascending=False),
        'by_month': df.groupby('MonthName')['RiskScore'].agg(['sum', 'count', 'mean']).sort_values('sum', ascending=False),
        'by_hour': df.groupby('Hour')['RiskScore'].agg(['sum', 'count', 'mean']).sort_values('sum', ascending=False),
    }
    
    return patterns

def detect_sequential_patterns(df, min_support=2):
    """
    Detect hazard combinations that frequently occur together
    """
    # Group by location and date
    df = df.copy()
    df['DateOnly'] = df['Date'].dt.date
    
    # Find hazard combinations per location per day
    combos = df.groupby(['Location', 'DateOnly'])['Hazards'].apply(list).reset_index()
    
    # Count hazard pairs
    pair_counts = Counter()
    
    for hazard_list in combos['Hazards']:
        if len(hazard_list) > 1:
            # Get unique hazards in this incident group
            unique_hazards = list(set(hazard_list))
            # Create pairs
            for i in range(len(unique_hazards)):
                for j in range(i+1, len(unique_hazards)):
                    pair = tuple(sorted([unique_hazards[i], unique_hazards[j]]))
                    pair_counts[pair] += 1
    
    # Filter by minimum support
    frequent_pairs = {pair: count for pair, count in pair_counts.items() if count >= min_support}
    
    return sorted(frequent_pairs.items(), key=lambda x: x[1], reverse=True)

def detect_anomalies(df, patterns):
    """Detect anomalous hazards - unusual hazards for a location"""
    # Build profile of "normal" hazards per location
    location_profiles = patterns.groupby('Location')['Hazards'].apply(list).to_dict()
    
    # Find incidents with hazards not typical for their location
    anomalies = []
    
    for idx, row in df.iterrows():
        location = row['Location']
        hazard = row['Hazards']
        
        if location in location_profiles:
            typical_hazards = location_profiles[location]
            
            # Count frequency of this hazard at this location
            hazard_freq = typical_hazards.count(hazard)
            
            # If this hazard is rare at this location (appears only once)
            if hazard_freq == 1:
                anomalies.append({
                    'Location': location,
                    'Hazard': hazard,
                    'Date': row['Date'],
                    'Description': row['Description'][:60] + "...",
                    'RiskScore': row['RiskScore'],
                    'Confidence': row['HazardConfidence'],
                    'Reason': f"{hazard} is unusual for {location}"
                })
    
    return pd.DataFrame(anomalies)

def generate_summary(patterns_df):
    """Generate actionable pattern summary with recommendations"""
    summary = []
    
    for idx, row in patterns_df.iterrows():
        location = row['Location']
        hazard = row['Hazards']
        risk_score_val = row['RiskScore']
        frequency = row['Frequency']
        confidence = row['HazardConfidence']
        
        # Get mitigation recommendation
        mitigation = MITIGATION_MAP.get(hazard, "Conduct risk assessment and implement appropriate controls")
        
        # Determine priority level
        if risk_score_val > 30:
            priority = "Critical"
        elif risk_score_val > 15:
            priority = "High"
        elif risk_score_val > 8:
            priority = "Medium"
        else:
            priority = "Low"
        
        summary.append({
            "Location": location,
            "Hazard": hazard,
            "Frequency": frequency,
            "RiskScore": round(risk_score_val, 2),
            "Confidence": round(confidence, 2),
            "Priority": priority,
            "RecommendedMitigation": mitigation
        })
    
    return pd.DataFrame(summary)

def generate_insights(df, patterns, temporal_patterns, sequential_patterns, anomalies):
    """Generate high-level insights from all pattern types"""
    insights = []
    
    # Top risk location
    location_risks = patterns.groupby('Location')['RiskScore'].sum().sort_values(ascending=False)
    if len(location_risks) > 0:
        top_location = location_risks.index[0]
        top_location_score = location_risks.iloc[0]
        insights.append(f"Highest risk location: {top_location} (Total Risk Score: {top_location_score:.1f})")
    
    # Most common hazard
    if len(patterns) > 0:
        top_hazard = patterns.loc[patterns['RiskScore'].idxmax(), 'Hazards']
        insights.append(f"Most critical hazard type: {top_hazard}")
    
    # Temporal insight
    if 'by_day' in temporal_patterns and len(temporal_patterns['by_day']) > 0:
        riskiest_day = temporal_patterns['by_day'].index[0]
        day_score = temporal_patterns['by_day'].iloc[0]['sum']
        insights.append(f"Riskiest day of week: {riskiest_day} (Risk Score: {day_score:.1f})")
    
    # Sequential patterns
    if sequential_patterns:
        top_combo = sequential_patterns[0]
        insights.append(f"Most common hazard combination: {top_combo[0][0]} + {top_combo[0][1]} ({top_combo[1]} occurrences)")
    
    # Anomalies
    if len(anomalies) > 0:
        insights.append(f"Detected {len(anomalies)} anomalous incidents requiring investigation")
    
    return insights

# Main execution
if __name__ == "__main__":
    print("="*60)
    print("LEUCAD v3 - AI Hazard Pattern Detection Engine (Demo)")
    print("="*60)
    
    incident_file = "sample_incident_report.csv"
    
    try:
        # Main analysis
        df, patterns, df_no_hazards = analyze_incident_report(incident_file)
        
        # Pattern detection
        print("\nDetecting patterns...")
        temporal_patterns = detect_temporal_patterns(df)
        sequential_patterns = detect_sequential_patterns(df)
        anomalies = detect_anomalies(df, patterns)
        
        # Generate summary
        summary = generate_summary(patterns)
        
        # Generate insights
        insights = generate_insights(df, patterns, temporal_patterns, sequential_patterns, anomalies)
        
        # Display results
        print("\n" + "="*60)
        print("KEY INSIGHTS")
        print("="*60)
        for insight in insights:
            print(f"• {insight}")
        
        print("\n" + "="*60)
        print("TOP RISK PATTERNS")
        print("="*60)
        print(summary.head(10).to_string(index=False))
        
        print("\n" + "="*60)
        print("TEMPORAL PATTERNS - By Day of Week")
        print("="*60)
        print(temporal_patterns['by_day'].head())
        
        if sequential_patterns:
            print("\n" + "="*60)
            print("SEQUENTIAL PATTERNS - Hazard Combinations")
            print("="*60)
            for pair, count in sequential_patterns[:5]:
                print(f"  {pair[0]} + {pair[1]}: {count} occurrences")
        
        if len(anomalies) > 0:
            print("\n" + "="*60)
            print(f"ANOMALIES DETECTED ({len(anomalies)} total)")
            print("="*60)
            print(anomalies[['Location', 'Hazard', 'Reason']].head(10).to_string(index=False))
        
        print("\n" + "="*60)
        print("ANALYSIS COMPLETE")
        print("="*60)
        
    except FileNotFoundError:
        print(f"\nError: Could not find {incident_file}")
        print("Please provide a sample CSV file with columns: Description, Severity, Likelihood, Location, Date")
    except Exception as e:
        print(f"\nError: {e}")
        import traceback
        traceback.print_exc()
