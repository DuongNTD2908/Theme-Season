# -*- coding: utf-8 -*-
"""
CSS Sanitization Utility
Validates CSS content to prevent XSS and other security issues.
"""
import re
import logging
from odoo.exceptions import ValidationError
from odoo import _

_logger = logging.getLogger(__name__)

# Dangerous patterns that could be used for XSS attacks
DANGEROUS_PATTERNS = [
    (r'javascript\s*:', 'JavaScript URLs'),
    (r'expression\s*\(', 'CSS expressions'),
    (r'url\s*\(\s*["\']?data:\s*text/html', 'Data URLs with HTML'),
    (r'-moz-binding', 'Mozilla bindings'),
    (r'behavior\s*:', 'IE behaviors'),
    (r'@import\s+url\s*\(["\']?https?:', 'External @import'),
    (r'<script', 'Script tags'),
    (r'<\/script', 'Script closing tags'),
    (r'on\w+\s*=', 'Event handlers'),
]

# Less dangerous but potentially problematic
WARNING_PATTERNS = [
    (r'position\s*:\s*fixed', 'Fixed positioning (could overlay UI)'),
    (r'z-index\s*:\s*\d{5,}', 'Very high z-index values'),
]


def sanitize_css(css_content, strict=True):
    """
    Validate and sanitize CSS content.
    
    Args:
        css_content: The CSS string to validate
        strict: If True, raise ValidationError on dangerous patterns.
                If False, just log warnings and remove patterns.
    
    Returns:
        Sanitized CSS content
        
    Raises:
        ValidationError: If dangerous patterns are found and strict=True
    """
    if not css_content:
        return css_content
    
    css_lower = css_content.lower()
    
    # Check for dangerous patterns
    for pattern, description in DANGEROUS_PATTERNS:
        if re.search(pattern, css_lower, re.IGNORECASE):
            error_msg = _("CSS contains potentially dangerous pattern: %s") % description
            _logger.warning(f"CSS Sanitization blocked: {description}")
            if strict:
                raise ValidationError(error_msg)
            else:
                # Remove the dangerous content
                css_content = re.sub(pattern, '/* BLOCKED */', css_content, flags=re.IGNORECASE)
    
    # Log warnings for potentially problematic patterns
    for pattern, description in WARNING_PATTERNS:
        if re.search(pattern, css_lower, re.IGNORECASE):
            _logger.info(f"CSS Sanitization warning: {description}")
    
    return css_content


def validate_css_syntax(css_content):
    """
    Basic CSS syntax validation.
    Checks for balanced braces and common syntax errors.
    
    Returns:
        tuple: (is_valid, error_message)
    """
    if not css_content:
        return True, None
    
    # Check balanced braces
    open_braces = css_content.count('{')
    close_braces = css_content.count('}')
    
    if open_braces != close_braces:
        return False, _("Unbalanced braces: %d opening vs %d closing") % (open_braces, close_braces)
    
    # Check for empty rules
    empty_rule_pattern = r'\{[\s\n]*\}'
    if re.search(empty_rule_pattern, css_content):
        _logger.info("CSS contains empty rules - this is allowed but may be unintentional")
    
    return True, None


def minify_css(css_content):
    """
    Basic CSS minification.
    Removes comments, extra whitespace, and newlines.
    
    For production, consider using csscompressor library instead.
    """
    if not css_content:
        return css_content
    
    try:
        # Try to use csscompressor if available
        import csscompressor
        return csscompressor.compress(css_content)
    except ImportError:
        _logger.debug("csscompressor not installed, using basic minification")
    except Exception as e:
        _logger.warning(f"CSS compression failed: {e}")
    
    # Basic minification fallback
    # Remove comments
    css = re.sub(r'/\*.*?\*/', '', css_content, flags=re.DOTALL)
    # Remove extra whitespace
    css = re.sub(r'\s+', ' ', css)
    # Remove space around special characters
    css = re.sub(r'\s*([{};:,>~+])\s*', r'\1', css)
    # Remove trailing semicolon before }
    css = re.sub(r';}', '}', css)
    
    return css.strip()
