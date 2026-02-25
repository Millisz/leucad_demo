# leucad_auto_classifier.py
"""
Leucad Auto-Classifier - AI-Powered Severity & Likelihood Detection
Automatically determines Severity and Likelihood from incident descriptions
when these columns are missing from uploaded data.

Uses NLP and keyword pattern matching to classify incidents.
"""

import re
import pandas as pd
from collections import defaultdict

# ============================================================================
# SEVERITY CLASSIFICATION RULES
# ============================================================================

SEVERITY_KEYWORDS = {
    'Critical': {
        'primary': [
            'death', 'died', 'fatal', 'fatality', 'killed',
            'amputation', 'permanent disability', 'paralysis', 'coma',
            'multiple injuries', 'severe trauma', 'life-threatening',
            'critical condition', 'intensive care', 'ICU'
        ],
        'secondary': [
            'severe', 'serious', 'major', 'critical', 'emergency'
        ],
        'weight': 10
    },
    
    'High': {
        'primary': [
            'hospitalized', 'hospital', 'admitted', 'emergency room',
            'fracture', 'broken bone', 'dislocation', 'concussion',
            'deep cut', 'severe burn', 'chemical burn',
            'weeks off work', 'lost time', 'disability',
            'surgery required', 'stitches', 'sutures'
        ],
        'secondary': [
            'serious', 'significant', 'major', 'severe pain',
            'unable to work', 'medical treatment'
        ],
        'weight': 7
    },
    
    'Moderate': {
        'primary': [
            'first aid', 'minor injury', 'bruise', 'sprain', 'strain',
            'cut', 'scratch', 'abrasion', 'days off work',
            'medical attention', 'clinic', 'doctor visit',
            'twisted ankle', 'sore', 'ache', 'pain'
        ],
        'secondary': [
            'minor', 'slight', 'small', 'treated', 'bandaged'
        ],
        'weight': 4
    },
    
    'Low': {
        'primary': [
            'near miss', 'close call', 'almost', 'could have',
            'no injury', 'uninjured', 'observation',
            'safety concern', 'potential hazard', 'minor incident',
            'no medical attention', 'no treatment needed'
        ],
        'secondary': [
            'minor', 'small', 'insignificant', 'negligible'
        ],
        'weight': 1
    }
}

# ============================================================================
# LIKELIHOOD CLASSIFICATION RULES
# ============================================================================

LIKELIHOOD_KEYWORDS = {
    'Frequent': {
        'patterns': [
            'happens often', 'recurring', 'repeated', 'again',
            'common occurrence', 'frequently', 'daily', 'weekly',
            'regular', 'ongoing', 'continuous', 'persistent',
            'same area', 'same location', 'multiple times'
        ],
        'weight': 4
    },
    
    'Likely': {
        'patterns': [
            'similar incident', 'previous', 'before',
            'not the first time', 'has happened', 'occurred before',
            'typical', 'usual', 'expected', 'predictable'
        ],
        'weight': 3
    },
    
    'Occasional': {
        'patterns': [
            'occasionally', 'sometimes', 'sporadic',
            'infrequent', 'rare but possible', 'can happen',
            'periodic', 'intermittent'
        ],
        'weight': 2
    },
    
    'Rare': {
        'patterns': [
            'first time', 'never before', 'unusual', 'unexpected',
            'unprecedented', 'rare', 'unique', 'isolated',
            'one-off', 'freak accident', 'extraordinary'
        ],
        'weight': 1
    }
}

# ============================================================================
# HAZARD TYPE PATTERNS (to improve classification)
# ============================================================================

HAZARD_SEVERITY_MAPPING = {
    'chemical': {
        'keywords': ['chemical', 'toxic', 'corrosive', 'acid', 'gas', 'fumes', 'exposure'],
        'default_severity': 'High',
        'default_likelihood': 'Occasional'
    },
    'electrical': {
        'keywords': ['electrical', 'shock', 'electrocution', 'current', 'voltage', 'circuit'],
        'default_severity': 'High',
        'default_likelihood': 'Rare'
    },
    'fall': {
        'keywords': ['fell', 'fall', 'falling', 'dropped', 'height', 'ladder', 'scaffold'],
        'default_severity': 'High',
        'default_likelihood': 'Likely'
    },
    'slip_trip': {
        'keywords': ['slip', 'slipped', 'trip', 'tripped', 'stumble', 'wet floor'],
        'default_severity': 'Moderate',
        'default_likelihood': 'Frequent'
    },
    'machinery': {
        'keywords': ['machine', 'equipment', 'caught', 'crushed', 'pinch', 'entangled'],
        'default_severity': 'High',
        'default_likelihood': 'Occasional'
    },
    'manual_handling': {
        'keywords': ['lifting', 'carrying', 'back', 'strain', 'heavy', 'ergonomic'],
        'default_severity': 'Moderate',
        'default_likelihood': 'Frequent'
    }
}

# ============================================================================
# AUTO-CLASSIFIER CLASS
# ============================================================================

class IncidentAutoClassifier:
    """
    Automatically classify incident severity and likelihood
    from description text
    """
    
    def __init__(self):
        self.severity_keywords = SEVERITY_KEYWORDS
        self.likelihood_keywords = LIKELIHOOD_KEYWORDS
        self.hazard_mapping = HAZARD_SEVERITY_MAPPING
    
    def classify_severity(self, description, location=None):
        """
        Determine severity from incident description
        
        Returns:
            tuple: (severity_level, confidence_score)
        """
        if not description or pd.isna(description):
            return 'Moderate', 0.5  # Default fallback
        
        description = str(description).lower()
        scores = defaultdict(float)
        
        # Check primary and secondary keywords for each severity level
        for severity, rules in self.severity_keywords.items():
            # Primary keywords (stronger signal)
            for keyword in rules['primary']:
                if re.search(r'\b' + re.escape(keyword) + r'\b', description):
                    scores[severity] += rules['weight'] * 2
            
            # Secondary keywords (weaker signal)
            for keyword in rules.get('secondary', []):
                if re.search(r'\b' + re.escape(keyword) + r'\b', description):
                    scores[severity] += rules['weight'] * 0.5
        
        # Check hazard type patterns for additional context
        for hazard_type, info in self.hazard_mapping.items():
            for keyword in info['keywords']:
                if re.search(r'\b' + re.escape(keyword) + r'\b', description):
                    default_severity = info['default_severity']
                    scores[default_severity] += 3
        
        # Determine final severity
        if not scores:
            # No keywords matched - use length/complexity heuristic
            if len(description) > 200 or any(word in description for word in ['hospital', 'injury', 'hurt']):
                return 'Moderate', 0.4
            else:
                return 'Low', 0.3
        
        # Get severity with highest score
        max_severity = max(scores, key=scores.get)
        max_score = scores[max_severity]
        
        # Calculate confidence (0-1)
        total_score = sum(scores.values())
        confidence = min(max_score / (total_score + 1), 1.0)
        
        return max_severity, round(confidence, 2)
    
    def classify_likelihood(self, description, location=None, historical_data=None):
        """
        Determine likelihood from incident description and context
        
        Returns:
            tuple: (likelihood_level, confidence_score)
        """
        if not description or pd.isna(description):
            return 'Occasional', 0.5
        
        description = str(description).lower()
        scores = defaultdict(float)
        
        # Check likelihood patterns in description
        for likelihood, rules in self.likelihood_keywords.items():
            for pattern in rules['patterns']:
                if re.search(r'\b' + re.escape(pattern) + r'\b', description):
                    scores[likelihood] += rules['weight'] * 2
        
        # Check hazard type for default likelihood
        for hazard_type, info in self.hazard_mapping.items():
            for keyword in info['keywords']:
                if re.search(r'\b' + re.escape(keyword) + r'\b', description):
                    default_likelihood = info['default_likelihood']
                    scores[default_likelihood] += 2
        
        # If we have historical data, check for recurring patterns
        if historical_data is not None and location:
            # Count similar incidents at same location
            similar_count = len([
                d for d in historical_data 
                if location.lower() in str(d.get('Location', '')).lower()
            ])
            
            if similar_count >= 5:
                scores['Frequent'] += 3
            elif similar_count >= 3:
                scores['Likely'] += 3
            elif similar_count >= 1:
                scores['Occasional'] += 2
        
        # Determine final likelihood
        if not scores:
            # Default based on severity patterns
            if any(word in description for word in ['slip', 'trip', 'strain', 'fatigue']):
                return 'Likely', 0.4
            else:
                return 'Occasional', 0.3
        
        max_likelihood = max(scores, key=scores.get)
        max_score = scores[max_likelihood]
        
        total_score = sum(scores.values())
        confidence = min(max_score / (total_score + 1), 1.0)
        
        return max_likelihood, round(confidence, 2)
    
    def classify_incident(self, description, location=None, historical_data=None):
        """
        Classify both severity and likelihood for an incident
        
        Returns:
            dict: {
                'Severity': str,
                'Severity_Confidence': float,
                'Likelihood': str,
                'Likelihood_Confidence': float,
                'Auto_Classified': bool
            }
        """
        severity, sev_conf = self.classify_severity(description, location)
        likelihood, like_conf = self.classify_likelihood(description, location, historical_data)
        
        return {
            'Severity': severity,
            'Severity_Confidence': sev_conf,
            'Likelihood': likelihood,
            'Likelihood_Confidence': like_conf,
            'Auto_Classified': True
        }
    
    def enhance_dataframe(self, df):
        """
        Add Severity and Likelihood to dataframe if missing
        
        Args:
            df: DataFrame with at minimum 'Description' column
        
        Returns:
            DataFrame with Severity and Likelihood columns added/filled
        """
        df = df.copy()
        
        # Check which columns are missing
        needs_severity = 'Severity' not in df.columns or df['Severity'].isna().any()
        needs_likelihood = 'Likelihood' not in df.columns or df['Likelihood'].isna().any()
        
        if not needs_severity and not needs_likelihood:
            return df  # Nothing to do
        
        print(f"🤖 Auto-classifying incidents...")
        
        # Prepare historical data for context
        historical_data = df.to_dict('records') if len(df) > 1 else None
        
        # Classify each incident
        for idx, row in df.iterrows():
            description = row.get('Description', '')
            location = row.get('Location', None)
            
            classification = self.classify_incident(description, location, historical_data)
            
            # Add Severity if missing
            if needs_severity:
                if 'Severity' not in df.columns or pd.isna(df.loc[idx, 'Severity']):
                    df.loc[idx, 'Severity'] = classification['Severity']
                    df.loc[idx, 'Severity_Confidence'] = classification['Severity_Confidence']
            
            # Add Likelihood if missing
            if needs_likelihood:
                if 'Likelihood' not in df.columns or pd.isna(df.loc[idx, 'Likelihood']):
                    df.loc[idx, 'Likelihood'] = classification['Likelihood']
                    df.loc[idx, 'Likelihood_Confidence'] = classification['Likelihood_Confidence']
        
        print(f"✅ Auto-classified {len(df)} incidents")
        
        return df

# ============================================================================
# CONVENIENCE FUNCTIONS
# ============================================================================

def auto_classify_incidents(df):
    """
    Convenience function to auto-classify a dataframe
    
    Usage:
        df = pd.read_csv('incidents.csv')
        df = auto_classify_incidents(df)
    """
    classifier = IncidentAutoClassifier()
    return classifier.enhance_dataframe(df)

# ============================================================================
# TESTING
# ============================================================================

if __name__ == "__main__":
    # Test the classifier
    print("Testing Leucad Auto-Classifier...")
    print("="*60)
    
    classifier = IncidentAutoClassifier()
    
    test_cases = [
        {
            'description': "Worker fell from ladder and broke arm, hospitalized for 2 weeks",
            'expected_severity': 'High',
            'expected_likelihood': 'Likely'
        },
        {
            'description': "Employee slipped on wet floor in cafeteria, minor bruise",
            'expected_severity': 'Moderate',
            'expected_likelihood': 'Frequent'
        },
        {
            'description': "Near miss - chemical spill contained before exposure",
            'expected_severity': 'Low',
            'expected_likelihood': 'Occasional'
        },
        {
            'description': "Fatality - worker electrocuted by faulty equipment",
            'expected_severity': 'Critical',
            'expected_likelihood': 'Rare'
        },
        {
            'description': "Repetitive strain injury from data entry work",
            'expected_severity': 'Moderate',
            'expected_likelihood': 'Frequent'
        }
    ]
    
    for i, test in enumerate(test_cases, 1):
        print(f"\nTest {i}:")
        print(f"Description: {test['description']}")
        
        result = classifier.classify_incident(test['description'])
        
        print(f"Classified Severity: {result['Severity']} (confidence: {result['Severity_Confidence']})")
        print(f"Expected Severity: {test['expected_severity']}")
        print(f"Classified Likelihood: {result['Likelihood']} (confidence: {result['Likelihood_Confidence']})")
        print(f"Expected Likelihood: {test['expected_likelihood']}")
        
        sev_match = "✅" if result['Severity'] == test['expected_severity'] else "⚠️"
        like_match = "✅" if result['Likelihood'] == test['expected_likelihood'] else "⚠️"
        
        print(f"Result: {sev_match} Severity, {like_match} Likelihood")
    
    print("\n" + "="*60)
    print("✅ Testing complete!")
