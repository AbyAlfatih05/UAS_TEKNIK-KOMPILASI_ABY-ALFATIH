"""
Simulasi Tahapan Kompilasi untuk Konstruksi WHILE-LOOP
========================================================
Tahapan: Lexical Analysis -> Syntax Analysis (AST) -> Semantic Analysis -> TAC Generation

Grammar (BNF):
    <program>    ::= { <statement> }
    <statement>  ::= <assign_stmt> | <while_stmt>
    <assign_stmt>::= <identifier> "=" <expr> ";"
    <while_stmt> ::= "while" "(" <condition> ")" "{" { <statement> } "}"
    <condition>  ::= <expr> <relop> <expr>
    <expr>       ::= <term> { ("+" | "-") <term> }
    <term>       ::= <factor> { ("*" | "/") <factor> }
    <factor>     ::= <identifier> | <number> | "(" <expr> ")"
    <relop>      ::= "<" | ">" | "<=" | ">=" | "==" | "!="
"""

import re

# =========================================================
# 1. LEXICAL ANALYSIS
# =========================================================

TOKEN_SPEC = [
    ("NUMBER",  r"\d+(\.\d+)?"),
    ("ID",      r"[A-Za-z_][A-Za-z0-9_]*"),
    ("RELOP",   r"<=|>=|==|!=|<|>"),
    ("ASSIGN",  r"="),
    ("ARITHOP", r"[+\-*/]"),
    ("LPAREN",  r"\("),
    ("RPAREN",  r"\)"),
    ("LBRACE",  r"\{"),
    ("RBRACE",  r"\}"),
    ("SEMI",    r";"),
    ("SKIP",    r"[ \t\n]+"),
    ("MISMATCH",r"."),
]

KEYWORDS = {"while"}

class Token:
    def __init__(self, type_, value):
        self.type = type_
        self.value = value

    def __repr__(self):
        return f"<{self.type}:{self.value}>"


def tokenize(source_code):
    tok_regex = "|".join(f"(?P<{name}>{pattern})" for name, pattern in TOKEN_SPEC)
    tokens = []
    for match in re.finditer(tok_regex, source_code):
        kind = match.lastgroup
        value = match.group()
        if kind == "SKIP":
            continue
        if kind == "MISMATCH":
            raise SyntaxError(f"Karakter tidak dikenal: {value!r}")
        if kind == "ID" and value in KEYWORDS:
            kind = "WHILE"
        tokens.append(Token(kind, value))
    tokens.append(Token("EOF", None))
    return tokens


# =========================================================
# 2. SYNTAX ANALYSIS (AST)
# =========================================================

class Assign:
    def __init__(self, var, expr):
        self.var = var
        self.expr = expr

class While:
    def __init__(self, condition, body):
        self.condition = condition
        self.body = body

class Condition:
    def __init__(self, left, relop, right):
        self.left = left
        self.relop = relop
        self.right = right

class BinOp:
    def __init__(self, left, op, right):
        self.left = left
        self.op = op
        self.right = right

class Var:
    def __init__(self, name):
        self.name = name

class Num:
    def __init__(self, value):
        self.value = value


class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.pos = 0

    def current(self):
        return self.tokens[self.pos]

    def eat(self, expected_type):
        tok = self.current()
        if tok.type != expected_type:
            raise SyntaxError(f"Diharapkan {expected_type}, ditemukan {tok.type} ({tok.value})")
        self.pos += 1
        return tok

    def parse_program(self):
        statements = []
        while self.current().type != "EOF":
            statements.append(self.parse_statement())
        return statements

    def parse_statement(self):
        if self.current().type == "WHILE":
            return self.parse_while()
        return self.parse_assign()

    def parse_assign(self):
        var_tok = self.eat("ID")
        self.eat("ASSIGN")
        expr = self.parse_expr()
        self.eat("SEMI")
        return Assign(var_tok.value, expr)

    def parse_while(self):
        self.eat("WHILE")
        self.eat("LPAREN")
        condition = self.parse_condition()
        self.eat("RPAREN")
        self.eat("LBRACE")
        body = []
        while self.current().type != "RBRACE":
            body.append(self.parse_statement())
        self.eat("RBRACE")
        return While(condition, body)

    def parse_condition(self):
        left = self.parse_expr()
        relop = self.eat("RELOP").value
        right = self.parse_expr()
        return Condition(left, relop, right)

    def parse_expr(self):
        node = self.parse_term()
        while self.current().type == "ARITHOP" and self.current().value in ("+", "-"):
            op = self.eat("ARITHOP").value
            right = self.parse_term()
            node = BinOp(node, op, right)
        return node

    def parse_term(self):
        node = self.parse_factor()
        while self.current().type == "ARITHOP" and self.current().value in ("*", "/"):
            op = self.eat("ARITHOP").value
            right = self.parse_factor()
            node = BinOp(node, op, right)
        return node

    def parse_factor(self):
        tok = self.current()
        if tok.type == "NUMBER":
            self.eat("NUMBER")
            return Num(tok.value)
        if tok.type == "ID":
            self.eat("ID")
            return Var(tok.value)
        if tok.type == "LPAREN":
            self.eat("LPAREN")
            node = self.parse_expr()
            self.eat("RPAREN")
            return node
        raise SyntaxError(f"Token tak terduga pada faktor: {tok}")


# =========================================================
# 3. SEMANTIC ANALYSIS
# =========================================================

class SemanticError(Exception):
    pass

class SemanticAnalyzer:
    def __init__(self):
        self.symbol_table = {}  # nama_variabel -> tipe data

    def infer_type(self, value_str):
        return "float" if "." in value_str else "int"

    def analyze(self, statements):
        for stmt in statements:
            self.analyze_statement(stmt)

    def analyze_statement(self, stmt):
        if isinstance(stmt, Assign):
            expr_type = self.analyze_expr(stmt.expr)
            if stmt.var in self.symbol_table:
                if self.symbol_table[stmt.var] != expr_type and expr_type is not None:
                    print(f"  [WARNING] Variabel '{stmt.var}' berubah tipe dari "
                          f"{self.symbol_table[stmt.var]} ke {expr_type}")
            self.symbol_table[stmt.var] = expr_type or self.symbol_table.get(stmt.var, "int")
        elif isinstance(stmt, While):
            self.analyze_condition(stmt.condition)
            for s in stmt.body:
                self.analyze_statement(s)

    def analyze_condition(self, cond):
        self.analyze_expr(cond.left)
        self.analyze_expr(cond.right)

    def analyze_expr(self, node):
        if isinstance(node, Num):
            return self.infer_type(node.value)
        if isinstance(node, Var):
            if node.name not in self.symbol_table:
                raise SemanticError(f"Variabel '{node.name}' digunakan sebelum dideklarasikan/diberi nilai.")
            return self.symbol_table[node.name]
        if isinstance(node, BinOp):
            left_type = self.analyze_expr(node.left)
            right_type = self.analyze_expr(node.right)
            if left_type != right_type:
                print(f"  [WARNING] Operasi '{node.op}' antar tipe berbeda: {left_type} dan {right_type}")
            return left_type if left_type == "float" or right_type == "float" else "int"
        raise SemanticError(f"Node ekspresi tidak dikenal: {node}")


# =========================================================
# 4. TAC (THREE-ADDRESS CODE) GENERATION
# =========================================================

class TACGenerator:
    def __init__(self):
        self.temp_counter = 1
        self.label_counter = 1
        self.code = []

    def new_temp(self):
        t = f"t{self.temp_counter}"
        self.temp_counter += 1
        return t

    def new_label(self):
        l = f"L{self.label_counter}"
        self.label_counter += 1
        return l

    def generate(self, statements):
        for stmt in statements:
            self.gen_statement(stmt)
        return "\n".join(self.code)

    def gen_statement(self, stmt):
        if isinstance(stmt, Assign):
            expr_place = self.gen_expr(stmt.expr)
            self.code.append(f"{stmt.var} = {expr_place}")
        elif isinstance(stmt, While):
            l_start = self.new_label()
            l_end = self.new_label()
            self.code.append(f"{l_start}:")
            cond_place = self.gen_condition(stmt.condition)
            self.code.append(f"ifFalse {cond_place} goto {l_end}")
            for s in stmt.body:
                self.gen_statement(s)
            self.code.append(f"goto {l_start}")
            self.code.append(f"{l_end}:")

    def gen_condition(self, cond):
        left_place = self.gen_expr(cond.left)
        right_place = self.gen_expr(cond.right)
        temp = self.new_temp()
        self.code.append(f"{temp} = {left_place} {cond.relop} {right_place}")
        return temp

    def gen_expr(self, node):
        if isinstance(node, Num):
            return node.value
        if isinstance(node, Var):
            return node.name
        if isinstance(node, BinOp):
            left_place = self.gen_expr(node.left)
            right_place = self.gen_expr(node.right)
            temp = self.new_temp()
            self.code.append(f"{temp} = {left_place} {node.op} {right_place}")
            return temp
        raise ValueError(f"Node ekspresi tidak dikenal: {node}")


# =========================================================
# UTILITAS: CETAK AST (untuk dokumentasi/visualisasi)
# =========================================================

def print_ast(statements, indent=0):
    pad = "  " * indent
    for stmt in statements:
        if isinstance(stmt, Assign):
            print(f"{pad}Assign({stmt.var} = {expr_to_str(stmt.expr)})")
        elif isinstance(stmt, While):
            print(f"{pad}While(condition: {stmt.condition.left.name if isinstance(stmt.condition.left, Var) else stmt.condition.left.value} "
                  f"{stmt.condition.relop} "
                  f"{stmt.condition.right.name if isinstance(stmt.condition.right, Var) else stmt.condition.right.value})")
            print(f"{pad}  Body:")
            print_ast(stmt.body, indent + 2)

def expr_to_str(node):
    if isinstance(node, Num):
        return node.value
    if isinstance(node, Var):
        return node.name
    if isinstance(node, BinOp):
        return f"({expr_to_str(node.left)} {node.op} {expr_to_str(node.right)})"


# =========================================================
# DRIVER / CONTOH PENGGUNAAN
# =========================================================

def run_compiler(source_code, title="Kompilasi"):
    print("=" * 60)
    print(f"SOURCE CODE - {title}")
    print("=" * 60)
    print(source_code.strip())

    print("\n--- [1] ANALISIS LEKSIKAL (Tokens) ---")
    tokens = tokenize(source_code)
    print(tokens)

    print("\n--- [2] ANALISIS SINTAKSIS (AST) ---")
    parser = Parser(tokens)
    ast = parser.parse_program()
    print_ast(ast)

    print("\n--- [3] ANALISIS SEMANTIK ---")
    analyzer = SemanticAnalyzer()
    analyzer.analyze(ast)
    print("Status: OK - tidak ada error semantik.")
    print("Symbol Table:", analyzer.symbol_table)

    print("\n--- [4] GENERASI THREE-ADDRESS CODE (TAC) ---")
    tac_gen = TACGenerator()
    tac_code = tac_gen.generate(ast)
    print(tac_code)
    print()
    return tac_code


if __name__ == "__main__":
    # Contoh 1: Kasus valid
    source_valid = """
    i = 0;
    sum = 0;
    while (i < 5) {
        i = i + 1;
        sum = sum + i;
    }
    """
    run_compiler(source_valid, "Contoh Valid (Sum 1..5)")

    # Contoh 2: Kasus dengan error semantik (variabel belum dideklarasikan)
    print("=" * 60)
    print("SOURCE CODE - Contoh Error Semantik")
    print("=" * 60)
    source_error = """
    x = 1;
    while (y < 5) {
        y = y + 1;
    }
    """
    print(source_error.strip())
    try:
        tokens = tokenize(source_error)
        ast = Parser(tokens).parse_program()
        SemanticAnalyzer().analyze(ast)
    except SemanticError as e:
        print(f"\n--- [3] ANALISIS SEMANTIK ---")
        print(f"SemanticError: {e}")
