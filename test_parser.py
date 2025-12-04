"""Simple tests for the parser"""
from compiler.lexer import Lexer
from compiler.parser import Parser

def test_simple_expression():
    """Test simple arithmetic expressions"""
    source = """
    int main() {
        int result = 5 + 3 * 2;
        return result;
    }
    """
    lexer = Lexer(source)
    tokens = lexer.run()
    parser = Parser(tokens)
    ast = parser.parse()
    print("[PASS] Simple expression test passed")

def test_if_else():
    """Test if-else statements"""
    source = """
    int main() {
        int x = 10;
        if (x > 5) {
            x = 1;
        } else {
            x = 0;
        }
        return x;
    }
    """
    lexer = Lexer(source)
    tokens = lexer.run()
    parser = Parser(tokens)
    ast = parser.parse()
    print("[PASS] If-else test passed")

def test_nested_expressions():
    """Test nested and complex expressions"""
    source = """
    int main() {
        int a = (10 + 5) * 2;
        int b = -a;
        return a == b;
    }
    """
    lexer = Lexer(source)
    tokens = lexer.run()
    parser = Parser(tokens)
    ast = parser.parse()
    print("[PASS] Nested expressions test passed")

def test_function_with_params():
    """Test function with parameters"""
    source = """
    int add(int a, int b) {
        return a + b;
    }
    """
    lexer = Lexer(source)
    tokens = lexer.run()
    parser = Parser(tokens)
    ast = parser.parse()
    print("[PASS] Function with parameters test passed")

def test_multiple_declarations():
    """Test multiple variable declarations"""
    source = """
    int main() {
        int x = 1;
        int y = 2;
        int z = 3;
        return x + y + z;
    }
    """
    lexer = Lexer(source)
    tokens = lexer.run()
    parser = Parser(tokens)
    ast = parser.parse()
    print("[PASS] Multiple declarations test passed")

if __name__ == "__main__":
    print("Running parser tests...\n")
    test_simple_expression()
    test_if_else()
    test_nested_expressions()
    test_function_with_params()
    test_multiple_declarations()
    print("\n[SUCCESS] All tests passed!")
