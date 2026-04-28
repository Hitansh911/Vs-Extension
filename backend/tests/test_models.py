import pytest
from app.models.error_detector import ErrorDetector
from app.models.code_explainer import CodeExplainer
from app.models.suggestion_model import SuggestionModel
from app.models.code_model import CodeModel

# Skip model loading if CUDA not available
import torch
MODEL_AVAILABLE = torch.cuda.is_available()

class TestErrorDetector:
    """Test Error Detection Model"""
    
    def setup_method(self):
        self.detector = ErrorDetector()
    
    def test_syntax_error_detection(self):
        """Test detection of syntax errors"""
        code = "def hello()\n    print('Hello')"  # Missing colon
        errors = self.detector.detect_errors(code)
        
        syntax_errors = [e for e in errors if e['error_type'] == 'syntax_error']
        assert len(syntax_errors) > 0
    
    def test_correct_code(self):
        """Test correct code returns no serious errors"""
        code = "def hello():\n    print('Hello World')\n    return True"
        errors = self.detector.detect_errors(code)
        
        critical_errors = [e for e in errors if e['severity'] == 'error']
        assert len(critical_errors) == 0
    
    def test_undefined_variable_warning(self):
        """Test warning for potentially undefined variables"""
        code = "x = y + 5\nprint(x)"
        errors = self.detector.detect_errors(code)
        
        # Should have at least some feedback about variable usage
        assert len(errors) > 0
    
    def test_division_by_zero_warning(self):
        """Test warning for division by zero"""
        code = "result = 100 / 0"
        errors = self.detector.detect_errors(code)
        
        div_errors = [e for e in errors if 'division' in e['message'].lower()]
        assert len(div_errors) > 0
    
    def test_correct_lines_marked(self):
        """Test that correct lines are marked as correct"""
        code = "x = 10\ny = 20\nprint(x + y)"
        errors = self.detector.detect_errors(code)
        
        correct_lines = [e for e in errors if e['is_correct']]
        assert len(correct_lines) > 0

class TestCodeExplainer:
    """Test Code Explanation Model"""
    
    def setup_method(self):
        self.explainer = CodeExplainer()
    
    def test_basic_explanation(self):
        """Test basic code explanation"""
        code = "print('Hello World')"
        explanation = self.explainer.explain_code(code)
        
        assert 'summary' in explanation
        assert 'line_by_line' in explanation
        assert len(explanation['line_by_line']) > 0
    
    def test_function_explanation(self):
        """Test function explanation"""
        code = "def add(a, b):\n    return a + b"
        explanation = self.explainer.explain_code(code)
        
        assert any('function' in str(line) for line in explanation['line_by_line'])
    
    def test_complexity_analysis(self):
        """Test complexity analysis"""
        code = "def loop():\n    for i in range(10):\n        for j in range(5):\n            print(i, j)"
        explanation = self.explainer.explain_code(code)
        
        assert 'complexity' in explanation
        assert explanation['complexity']['nested_loop_count'] > 0

class TestSuggestionModel:
    """Test Code Suggestion Model"""
    
    def setup_method(self):
        self.suggester = SuggestionModel()
    
    def test_suggestions_generated(self):
        """Test that suggestions are generated"""
        code = "x = 5\ny = 10\nprint(x + y)"
        suggestions = self.suggester.suggest_improvements(code)
        
        assert isinstance(suggestions, list)
    
    def test_add_comments(self):
        """Test comment generation"""
        code = "def hello(name):\n    return 'Hello ' + name"
        commented = self.suggester.add_comments(code)
        
        assert '#' in commented
        assert len(commented) > len(code)
    
    def test_best_practice_suggestions(self):
        """Test best practice suggestions"""
        code = "def my_function(x=[]):\n    x.append(1)\n    return x"
        suggestions = self.suggester.suggest_improvements(code)
        
        mutable_suggestions = [s for s in suggestions 
                              if 'mutable' in str(s.get('issue', '')).lower()]
        assert len(mutable_suggestions) > 0

@pytest.mark.skipif(not MODEL_AVAILABLE, reason="CUDA not available")
class TestCodeModel:
    """Test Main Code Model (requires GPU)"""
    
    def setup_method(self):
        self.model = CodeModel()
    
    def test_model_loaded(self):
        """Test model is loaded"""
        assert self.model is not None
        assert self.model.tokenizer is not None