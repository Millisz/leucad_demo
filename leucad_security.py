# leucad_security.py
"""
Leucad Security Module - Lightweight Protection
Provides basic security without affecting demo usability.

Features:
- File upload validation
- Input sanitization
- Rate limiting
- Security logging
- Error handling

No extra setup required. Invisible to legitimate users.
"""

import re
import os
import base64
import hashlib
import logging
from datetime import datetime, timedelta
from collections import defaultdict
from html import escape

# ============================================================================
# CONFIGURATION
# ============================================================================

SECURITY_CONFIG = {
    # File upload limits
    'max_file_size_mb': 50,
    'allowed_extensions': {'.csv', '.xlsx', '.xls'},
    'blocked_extensions': {'.exe', '.bat', '.sh', '.py', '.js', '.php'},
    
    # Rate limiting
    'max_uploads_per_minute': 10,
    'max_exports_per_minute': 5,
    
    # Input validation
    'max_description_length': 10000,
    'max_location_length': 200,
}

# Dangerous patterns to detect in uploaded content
DANGEROUS_PATTERNS = [
    r'<script[^>]*>.*?</script>',  # XSS
    r'javascript:',
    r'eval\s*\(',
    r'exec\s*\(',
    r'__import__',
    r'subprocess\.',
    r'os\.system',
    r'DROP\s+TABLE',  # SQL injection
    r'DELETE\s+FROM',
    r'UPDATE\s+.*\s+SET',
]

# ============================================================================
# SECURITY LOGGER
# ============================================================================

security_logger = logging.getLogger('leucad_security')
security_logger.setLevel(logging.WARNING)

# Create logs directory if it doesn't exist
os.makedirs('logs', exist_ok=True)

handler = logging.FileHandler('logs/leucad_security.log')
handler.setFormatter(logging.Formatter(
    '%(asctime)s - %(levelname)s - %(message)s'
))
security_logger.addHandler(handler)

def log_security_event(event_type, details, severity='WARNING'):
    """Log security events silently"""
    log_msg = f"{event_type}: {details}"
    
    if severity == 'CRITICAL':
        security_logger.critical(log_msg)
    elif severity == 'ERROR':
        security_logger.error(log_msg)
    else:
        security_logger.warning(log_msg)

# ============================================================================
# RATE LIMITER
# ============================================================================

class RateLimiter:
    """Simple rate limiter to prevent abuse"""
    
    def __init__(self):
        self.requests = defaultdict(list)
    
    def is_allowed(self, identifier, max_requests=10, window_seconds=60):
        """
        Check if request is allowed
        
        Args:
            identifier: IP address or session ID
            max_requests: Maximum requests allowed
            window_seconds: Time window in seconds
        
        Returns:
            bool: True if allowed, False if rate limit exceeded
        """
        now = datetime.now()
        cutoff = now - timedelta(seconds=window_seconds)
        
        # Clean old requests
        self.requests[identifier] = [
            req_time for req_time in self.requests[identifier]
            if req_time > cutoff
        ]
        
        # Check limit
        if len(self.requests[identifier]) >= max_requests:
            log_security_event(
                'RATE_LIMIT_EXCEEDED',
                f"Identifier: {identifier}, Limit: {max_requests}/{window_seconds}s",
                severity='WARNING'
            )
            return False
        
        # Record this request
        self.requests[identifier].append(now)
        return True
    
    def get_remaining_requests(self, identifier, max_requests=10):
        """Get number of remaining requests"""
        current = len(self.requests.get(identifier, []))
        return max(0, max_requests - current)

# Global rate limiter instance
rate_limiter = RateLimiter()

# ============================================================================
# FILE VALIDATION
# ============================================================================

def validate_file_upload(contents, filename):
    """
    Comprehensive file upload validation
    
    Args:
        contents: Base64 encoded file contents
        filename: Original filename
    
    Returns:
        tuple: (is_valid, error_message)
    """
    
    # 1. Check filename is not empty
    if not filename or not filename.strip():
        log_security_event('INVALID_FILENAME', 'Empty filename', severity='WARNING')
        return False, "❌ Invalid filename"
    
    # 2. Check file extension
    ext = os.path.splitext(filename)[1].lower()
    
    if ext in SECURITY_CONFIG['blocked_extensions']:
        log_security_event(
            'BLOCKED_FILE_TYPE',
            f"Attempted upload: {filename}",
            severity='WARNING'
        )
        return False, f"❌ File type '{ext}' is not allowed for security reasons"
    
    if ext not in SECURITY_CONFIG['allowed_extensions']:
        return False, f"❌ Only CSV and Excel files are accepted. Got: {ext}"
    
    # 3. Check file size
    try:
        content_string = contents.split(',')[1]
        decoded = base64.b64decode(content_string)
        file_size_mb = len(decoded) / (1024 * 1024)
        
        max_size = SECURITY_CONFIG['max_file_size_mb']
        if file_size_mb > max_size:
            log_security_event(
                'FILE_TOO_LARGE',
                f"File: {filename}, Size: {file_size_mb:.1f}MB",
                severity='WARNING'
            )
            return False, f"❌ File too large ({file_size_mb:.1f}MB). Maximum: {max_size}MB"
    
    except Exception as e:
        log_security_event('FILE_DECODE_ERROR', f"File: {filename}, Error: {str(e)}")
        return False, "❌ Invalid file format"
    
    # 4. Check for dangerous content patterns
    try:
        content_text = decoded.decode('utf-8', errors='ignore')
        
        for pattern in DANGEROUS_PATTERNS:
            if re.search(pattern, content_text, re.IGNORECASE):
                log_security_event(
                    'MALICIOUS_CONTENT_DETECTED',
                    f"File: {filename}, Pattern: {pattern}",
                    severity='CRITICAL'
                )
                return False, "❌ File contains potentially malicious content"
    
    except Exception:
        pass  # Binary files won't decode, that's okay
    
    # All checks passed
    return True, None

# ============================================================================
# INPUT SANITIZATION
# ============================================================================

def sanitize_text_input(text, max_length=None):
    """
    Sanitize text input to prevent XSS and injection attacks
    
    Args:
        text: Input text to sanitize
        max_length: Maximum allowed length
    
    Returns:
        str: Sanitized text
    """
    if not text:
        return ""
    
    # Convert to string
    text = str(text)
    
    # Limit length
    if max_length and len(text) > max_length:
        text = text[:max_length]
        log_security_event(
            'INPUT_TRUNCATED',
            f"Input exceeded {max_length} characters",
            severity='INFO'
        )
    
    # Escape HTML special characters
    text = escape(text)
    
    # Remove dangerous patterns (but keep the text readable)
    for pattern in DANGEROUS_PATTERNS:
        text = re.sub(pattern, '[REMOVED]', text, flags=re.IGNORECASE)
    
    return text

def sanitize_dataframe(df):
    """
    Sanitize all text columns in a DataFrame
    
    Args:
        df: pandas DataFrame
    
    Returns:
        DataFrame: Sanitized DataFrame
    """
    df = df.copy()
    
    # Sanitize text columns
    text_columns = df.select_dtypes(include=['object']).columns
    
    for col in text_columns:
        if col == 'Description':
            max_len = SECURITY_CONFIG['max_description_length']
        elif col == 'Location':
            max_len = SECURITY_CONFIG['max_location_length']
        else:
            max_len = 500
        
        df[col] = df[col].apply(lambda x: sanitize_text_input(x, max_len))
    
    return df

# ============================================================================
# SAFE PATH HANDLING
# ============================================================================

def sanitize_filename(filename):
    """
    Sanitize filename to prevent path traversal
    
    Args:
        filename: Original filename
    
    Returns:
        str: Safe filename
    """
    # Get basename only (removes any path)
    filename = os.path.basename(filename)
    
    # Remove dangerous characters
    filename = re.sub(r'[^\w\s\-\.]', '_', filename)
    
    # Limit length
    if len(filename) > 255:
        name, ext = os.path.splitext(filename)
        filename = name[:250] + ext
    
    # Ensure it's not empty
    if not filename or filename.startswith('.'):
        filename = 'file_' + filename
    
    return filename

def get_safe_filepath(directory, filename):
    """
    Get safe file path within allowed directory
    
    Args:
        directory: Target directory
        filename: Filename
    
    Returns:
        str: Safe file path
    
    Raises:
        SecurityError: If path traversal detected
    """
    # Sanitize filename
    safe_name = sanitize_filename(filename)
    
    # Build path
    filepath = os.path.join(directory, safe_name)
    
    # Verify path is within directory
    real_path = os.path.realpath(filepath)
    real_dir = os.path.realpath(directory)
    
    if not real_path.startswith(real_dir):
        log_security_event(
            'PATH_TRAVERSAL_ATTEMPT',
            f"Attempted: {filename}",
            severity='CRITICAL'
        )
        raise SecurityError("Path traversal attempt detected!")
    
    return filepath

class SecurityError(Exception):
    """Custom exception for security violations"""
    pass

# ============================================================================
# USER-FRIENDLY ERROR MESSAGES
# ============================================================================

def get_safe_error_message(error):
    """
    Convert technical errors to user-friendly messages
    Prevents information leakage
    
    Args:
        error: Exception object
    
    Returns:
        str: User-friendly error message
    """
    error_str = str(error).lower()
    
    # Map technical errors to user-friendly messages
    if 'permission' in error_str or 'access' in error_str:
        return "Unable to access the file. Please check file permissions."
    
    elif 'memory' in error_str:
        return "File is too large to process. Please try a smaller file."
    
    elif 'decode' in error_str or 'encoding' in error_str:
        return "File format not recognized. Please ensure it's a valid CSV or Excel file."
    
    elif 'column' in error_str:
        return "Required columns are missing. Please ensure your file has: Description, Severity, Likelihood, Location, Date"
    
    elif 'date' in error_str or 'datetime' in error_str:
        return "Date format not recognized. Please use standard date formats (YYYY-MM-DD or MM/DD/YYYY)"
    
    else:
        # Generic safe message
        return "An error occurred while processing the file. Please check the file format and try again."

# ============================================================================
# SECURITY UTILITIES
# ============================================================================

def generate_session_id():
    """Generate secure random session ID"""
    random_data = os.urandom(32)
    return hashlib.sha256(random_data).hexdigest()[:16]

def hash_identifier(identifier):
    """Hash identifier for privacy in logs"""
    if not identifier:
        return "unknown"
    return hashlib.sha256(str(identifier).encode()).hexdigest()[:12]

# ============================================================================
# SECURITY CHECKLIST
# ============================================================================

def run_security_check():
    """
    Run basic security checks
    Returns: tuple (all_passed, issues)
    """
    issues = []
    
    # Check 1: Logs directory exists
    if not os.path.exists('logs'):
        issues.append("Logs directory missing")
    
    # Check 2: Security config is valid
    if SECURITY_CONFIG['max_file_size_mb'] <= 0:
        issues.append("Invalid max file size")
    
    if not SECURITY_CONFIG['allowed_extensions']:
        issues.append("No allowed file extensions configured")
    
    # Check 3: Rate limiter works
    test_id = "test_" + str(datetime.now().timestamp())
    if not rate_limiter.is_allowed(test_id, max_requests=1):
        issues.append("Rate limiter not working")
    
    all_passed = len(issues) == 0
    
    if all_passed:
        print("✅ Security checks passed")
    else:
        print("⚠️  Security issues found:")
        for issue in issues:
            print(f"  - {issue}")
    
    return all_passed, issues

# ============================================================================
# INITIALIZATION
# ============================================================================

# Run security check on import
if __name__ != "__main__":
    run_security_check()

# ============================================================================
# DEMO MODE NOTICE
# ============================================================================

def display_security_status():
    """Display security status (for demo/testing)"""
    print("\n" + "="*60)
    print("🛡️  LEUCAD SECURITY MODULE - ACTIVE")
    print("="*60)
    print("✅ File upload validation enabled")
    print("✅ Input sanitization enabled")
    print("✅ Rate limiting enabled")
    print("✅ Security logging enabled")
    print("="*60 + "\n")

if __name__ == "__main__":
    # Test mode
    print("Leucad Security Module - Test Mode")
    print("="*60)
    
    # Run checks
    passed, issues = run_security_check()
    
    if passed:
        display_security_status()
        
        # Test file validation
        print("\nTesting file validation...")
        test_cases = [
            ("document.csv", True),
            ("report.xlsx", True),
            ("malicious.exe", False),
            ("script.py", False),
            ("data.txt", False),
        ]
        
        for filename, should_pass in test_cases:
            # Simulate file contents
            test_content = "data:text/csv;base64," + base64.b64encode(b"test,data").decode()
            is_valid, error = validate_file_upload(test_content, filename)
            
            status = "✅" if is_valid == should_pass else "❌"
            result = "PASS" if is_valid else f"BLOCKED: {error}"
            print(f"  {status} {filename:.<30} {result}")
        
        print("\n✅ All tests completed")
    else:
        print("\n❌ Security checks failed")
