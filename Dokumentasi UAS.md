# Tugas Proyek Akhir: Representasi Tahapan Kompilasi

Berikut adalah bagaimana tugas ini dikerjakan.

### 1. Pilihan Konstruksi
**Konstruksi yang dipilih:** Perulangan (*Looping*: `While-Loop`)

### 2. *Pattern* (Pola Sintaks)
Pola didefinisikan menggunakan pendekatan *Backus-Naur Form* (BNF) sederhana:
```text
<while_stmt> ::= "while" "(" <condition> ")" "{" <statements> "}"
<condition>  ::= <expr> <relop> <expr>
<expr>       ::= <term> { ("+" | "-") <term> }
<term>       ::= <factor> { ("*" | "/") <factor> }
<factor>     ::= <identifier> | <number> | "(" <expr> ")"
<statements> ::= <identifier> "=" <expr> ";"
<relop>      ::= "<" | ">" | "<=" | ">=" | "==" | "!="
```

### 3. Implementasi Program
*(Program di bawah menggunakan Python untuk menyimulasikan seluruh tahapan kompilasi dari sebuah struktur `while-loop`: Leksikal → Sintaksis (AST) → Semantik → Three-Address Code)*

```python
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
                raise SemanticError(f"Variabel '{node.name}' digunakan sebelum dideklarasikan.")
            return self.symbol_table[node.name]
        if isinstance(node, BinOp):
            self.analyze_expr(node.left)
            self.analyze_expr(node.right)
            return "int"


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


# --- Contoh Penggunaan ---
source = """
i = 0;
sum = 0;
while (i < 5) {
    i = i + 1;
    sum = sum + i;
}
"""

tokens = tokenize(source)
print("--- Hasil Analisis Leksikal (Tokens) ---")
print(tokens)

ast = Parser(tokens).parse_program()
print("\n--- Hasil Analisis Semantik ---")
SemanticAnalyzer().analyze(ast)
print("Status: OK, tidak ada error semantik.")

print("\n--- Generasi Three-Address Code (TAC) ---")
print(TACGenerator().generate(ast))
```

**Output program:**
```text
--- Hasil Analisis Leksikal (Tokens) ---
[<ID:i>, <ASSIGN:=>, <NUMBER:0>, <SEMI:;>, <ID:sum>, <ASSIGN:=>, <NUMBER:0>, <SEMI:;>,
 <WHILE:while>, <LPAREN:(>, <ID:i>, <RELOP:<>, <NUMBER:5>, <RPAREN:)>, <LBRACE:{>,
 <ID:i>, <ASSIGN:=>, <ID:i>, <ARITHOP:+>, <NUMBER:1>, <SEMI:;>,
 <ID:sum>, <ASSIGN:=>, <ID:sum>, <ARITHOP:+>, <ID:i>, <SEMI:;>, <RBRACE:}>, <EOF:None>]

--- Hasil Analisis Semantik ---
Status: OK, tidak ada error semantik.

--- Generasi Three-Address Code (TAC) ---
i = 0
sum = 0
L1:
t1 = i < 5
ifFalse t1 goto L2
t2 = i + 1
i = t2
t3 = sum + i
sum = t3
goto L1
L2:
```
