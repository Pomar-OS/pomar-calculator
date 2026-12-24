"""Motor da Calculadora (sem Qt): expressão com precedência, como a Calculadora do macOS Sequoia.

- Números em Decimal (34 dígitos): 0,1 + 0,2 = 0,3 exatos; a tela mostra até 16 algarismos significativos.
- A expressão é uma lista de fichas: ('n', valor, rótulo), ('op', símbolo), ('(',), (')',).
  `=` resolve com precedência (× antes de +, xʸ antes de ×) e repete a última operação se apertado de novo.
- Funções de um operando (√, sin, x!...) agem no número atual, como no Mac, e ficam escritas na expressão: sin(30).
- Programador: inteiros com sinal em 8/16/32/64 bits (complemento de 2), bases 8, 10 e 16, operações de bits.
- Formatação pt-BR: vírgula decimal e ponto de milhar (1.234,56); notação científica para números enormes ou minúsculos.
"""
import math
import random
from decimal import (ROUND_HALF_EVEN, ROUND_HALF_UP, Context, Decimal, DivisionByZero, InvalidOperation, Overflow,
                     localcontext)

CTX = Context(prec=34, Emax=999999, Emin=-999999, traps=[InvalidOperation, DivisionByZero, Overflow])
PI = Decimal('3.141592653589793238462643383279502884')
E = Decimal('2.718281828459045235360287471352662498')
MAX_DIGITOS = 16

# Precedência dos operadores de dois operandos (maior = antes) e os associativos à direita
PREC = {'OR': 1, 'XOR': 1, 'NOR': 1, 'AND': 2, 'X<<Y': 3, 'X>>Y': 3, '+': 4, '−': 4, '×': 5, '÷': 5,
        '^': 6, 'yˣ': 6, 'ʸ√': 6, 'logy': 6, 'EE': 7}
DIREITA = {'^', 'yˣ'}
# Como cada operador aparece na expressão
ESCRITA = {'+': '+', '−': '−', '×': '×', '÷': '÷', '^': '^', 'yˣ': '^', 'ʸ√': 'ʸ√', 'logy': ' log ', 'EE': 'E',
           'AND': ' AND ', 'OR': ' OR ', 'XOR': ' XOR ', 'NOR': ' NOR ', 'X<<Y': ' << ', 'X>>Y': ' >> '}


class Erro(Exception):
    pass


# ---------------------------------------------------------------- formatação

def separadores(lang=None):
    """(decimal, milhar) pelo idioma: pt, de, es, fr... usam vírgula; en usa ponto."""
    import os
    lang = (lang if lang is not None else os.environ.get('LC_NUMERIC') or os.environ.get('LANG') or 'pt_BR').lower()
    if lang.startswith(('en', 'c.', 'c', 'posix', 'ja', 'zh', 'ko', 'he', 'th')) and not lang.startswith('ca'):
        return '.', ','
    return ',', '.'


def agrupar(inteiro, mil):
    """'1234567' → '1.234.567'."""
    s = inteiro
    partes = []
    while len(s) > 3:
        partes.insert(0, s[-3:])
        s = s[:-3]
    partes.insert(0, s)
    return mil.join(partes)


def formatar(v, dec=',', mil='.', milhar=True, casas=None, sig=MAX_DIGITOS):
    """Decimal (ou int) → texto da tela. casas: número fixo de casas decimais (None = automático)."""
    if v is None:
        return '0'
    if isinstance(v, int):
        s = str(abs(v))
        return ('-' if v < 0 else '') + (agrupar(s, mil) if milhar else s)
    if not v.is_finite():
        return 'Erro'
    if v == 0:
        v = Decimal(0)
    with localcontext(CTX):
        a = abs(v)
        exp = a.adjusted() if a else 0
        if a and (exp >= sig or exp < -9):
            return _cientifico(v, dec)
        n = casas if casas is not None else max(0, sig - 1 - exp)
        q = v.quantize(Decimal(1).scaleb(-n), rounding=ROUND_HALF_UP)
        if q.adjusted() >= sig:
            return _cientifico(v, dec)
        s = format(q, 'f')
    neg = s.startswith('-')
    s = s.lstrip('-')
    i, _, f = s.partition('.')
    if casas is None:
        f = f.rstrip('0')
    if neg and not (i.strip('0') or f.strip('0')):
        neg = False                      # -0 → 0
    r = (agrupar(i, mil) if milhar else i) + (dec + f if f else '')
    return ('-' if neg else '') + r


def _cientifico(v, dec):
    with localcontext(CTX) as c:
        c.rounding = ROUND_HALF_EVEN
        a = abs(v)
        exp = a.adjusted()
        m = (a.scaleb(-exp)).quantize(Decimal('1.000000000'), rounding=ROUND_HALF_UP)
        if m >= 10:
            m, exp = m / 10, exp + 1
        s = format(m.normalize(), 'f')
    s = s.replace('.', dec)
    return ('-' if v < 0 else '') + f'{s}e{exp}'


def formatar_digitado(txt, dec=',', mil='.', milhar=True):
    """O número como está sendo digitado ('-1234.50' → '-1.234,50'), com zeros e vírgula finais."""
    neg = txt.startswith('-')
    t = txt.lstrip('-')
    i, ponto, f = t.partition('.')
    return ('-' if neg else '') + (agrupar(i or '0', mil) if milhar else (i or '0')) + (dec + f if ponto else '')


def ler_numero(texto):
    """Número colado: '1.234,56', '1,234.56', '1234.56', '-3,5', '2e10', '1 234,5' → Decimal (ou None)."""
    t = (texto or '').strip().replace('\u2212', '-').replace('\u00a0', '').replace(' ', '').replace('\u202f', '')
    if not t:
        return None
    t = t.replace('E', 'e')
    mant, _, ex = t.partition('e')
    if ',' in mant and '.' in mant:
        if mant.rfind(',') > mant.rfind('.'):
            mant = mant.replace('.', '').replace(',', '.')
        else:
            mant = mant.replace(',', '')
    elif ',' in mant:
        if mant.count(',') > 1:
            mant = mant.replace(',', '')
        else:
            mant = mant.replace(',', '.')
    elif mant.count('.') > 1:
        mant = mant.replace('.', '')
    elif '.' in mant:
        import re
        # "1.234" sozinho: em pt-BR é mil duzentos e trinta e quatro
        if re.fullmatch(r'-?\d{1,3}\.\d{3}', mant):
            mant = mant.replace('.', '')
    try:
        with localcontext(CTX):
            return Decimal(mant + ('e' + ex if ex else ''))
    except (InvalidOperation, ValueError):
        return None


# ---------------------------------------------------------------- funções

def _dec(f):
    """float → Decimal com 15 algarismos (tira o ruído do float: sin(30°) = 0,5)."""
    if math.isnan(f) or math.isinf(f):
        raise Erro('fora do domínio')
    if abs(f) < 1e-15:
        return Decimal(0)
    return Decimal(format(f, '.15g'))


def _inteiro(x):
    return x == x.to_integral_value()


def potencia(a, b):
    with localcontext(CTX):
        if a == 0 and b < 0:
            raise Erro('divisão por zero')
        if a < 0 and not _inteiro(b):
            # raiz ímpar de negativo: (-8)^(1/3) = -2
            inv = (1 / b) if b else None
            if inv is not None and _inteiro(inv.quantize(Decimal('1e-20')) if abs(inv) < 10**15 else inv):
                n = int(inv.to_integral_value())
                if n % 2:
                    return -potencia(-a, b)
            raise Erro('fora do domínio')
        if _inteiro(b) and abs(b) <= 100000:
            return a ** int(b)
        return a ** b


def raiz(x, n):
    n = Decimal(n)
    with localcontext(CTX):
        if n == 0:
            raise Erro('raiz de índice zero')
        if x < 0:
            if _inteiro(n) and int(n) % 2:
                return -raiz(-x, n)
            raise Erro('fora do domínio')
        if n == 2:
            return x.sqrt()
        r = x ** (1 / n)
        # corrige 27^(1/3) = 2,99999... para 3
        rr = r.quantize(Decimal(1), rounding=ROUND_HALF_UP)
        if _inteiro(n) and rr ** int(n) == x:
            return rr
        return r


def fatorial(x):
    if _inteiro(x) and x >= 0:
        n = int(x)
        if n > 5000:
            raise Erro('grande demais')
        with localcontext(CTX):
            return +Decimal(math.factorial(n))
    try:
        return _dec(math.gamma(float(x) + 1))
    except (ValueError, OverflowError):
        raise Erro('fora do domínio')


def _ang_entrada(x, graus):
    return math.radians(float(x)) if graus else float(x)


def _ang_saida(r, graus):
    return math.degrees(r) if graus else r


def trig(nome, x, graus=False):
    """sin cos tan e inversas (asin...) e hiperbólicas (sinh, asinh...)."""
    try:
        if nome in ('sin', 'cos', 'tan'):
            if graus:
                with localcontext(CTX):
                    m = x % 360
                # valores exatos nos ângulos notáveis (o float erra na 16ª casa)
                if nome == 'sin' and m % 180 == 0 or nome == 'cos' and m % 180 == 90:
                    return Decimal(0)
                if nome == 'tan':
                    if m % 180 == 90:
                        raise Erro('tangente infinita')
                    if m % 180 == 0:
                        return Decimal(0)
            return _dec(getattr(math, nome)(_ang_entrada(x, graus)))
        if nome in ('asin', 'acos', 'atan'):
            return _dec(_ang_saida(getattr(math, nome)(float(x)), graus))
        return _dec(getattr(math, nome)(float(x)))      # sinh cosh tanh asinh acosh atanh
    except (ValueError, OverflowError):
        raise Erro('fora do domínio')


def log(x, base=None):
    with localcontext(CTX):
        if x <= 0:
            raise Erro('fora do domínio')
        if base is None:
            return x.ln()
        if base == 10:
            return x.log10()
        if base <= 0 or base == 1:
            raise Erro('fora do domínio')
        r = x.ln() / Decimal(base).ln()
        rr = r.quantize(Decimal(1), rounding=ROUND_HALF_UP)
        return rr if abs(r - rr) < Decimal('1e-30') else r


# ---------------------------------------------------------------- programador

def mascara(bits):
    return (1 << bits) - 1


def com_sinal(u, bits):
    """Padrão de bits → inteiro com sinal (complemento de 2)."""
    u &= mascara(bits)
    return u - (1 << bits) if u >> (bits - 1) else u


def sem_sinal(v, bits):
    return v & mascara(bits)


def girar(v, bits, esquerda=True):
    u = sem_sinal(v, bits)
    if esquerda:
        u = ((u << 1) | (u >> (bits - 1))) & mascara(bits)
    else:
        u = ((u >> 1) | ((u & 1) << (bits - 1))) & mascara(bits)
    return com_sinal(u, bits)


def inverter_bytes(v, bits):
    """byte flip: inverte a ordem dos bytes da palavra."""
    n = bits // 8
    return com_sinal(int.from_bytes(sem_sinal(v, bits).to_bytes(n, 'big'), 'little'), bits)


def inverter_palavras(v, bits):
    """word flip: inverte a ordem das palavras de 16 bits."""
    u = sem_sinal(v, bits)
    if bits <= 16:
        return com_sinal(u, bits)
    ws = [(u >> (16 * i)) & 0xFFFF for i in range(bits // 16)]
    r = 0
    for w in ws:
        r = (r << 16) | w
    return com_sinal(r, bits)


def em_base(v, base, bits, mil='.', milhar=False):
    if base == 10:
        return formatar(int(v), mil=mil, milhar=milhar)
    u = sem_sinal(int(v), bits)
    return format(u, 'X' if base == 16 else 'o')


DIGITOS_BASE = {16: '0123456789ABCDEF', 10: '0123456789', 8: '01234567'}


# ---------------------------------------------------------------- calculadora

class Motor:
    def __init__(self):
        self.modo = 'basica'
        self.graus = True               # macOS abre em graus (Deg); o botão mostra "Rad" para trocar
        self.segunda = False
        self.base, self.bits = 10, 64
        self.memoria = Decimal(0)
        self.casas = None
        self.dec, self.mil = separadores()
        self.milhar = True
        self.historico = []             # [{'e': expressão, 'v': valor, 'modo': modo}]
        self.ao_historico = None        # função chamada a cada conta nova
        self.limpar_tudo()

    # ---------- estado
    def limpar_tudo(self):
        self.fichas = []
        self.txt = None                 # número sendo digitado ('12.5', '-3', 'FF')
        self.val = None                 # número calculado (função, constante, memória)
        self.rot = None                 # como o número calculado aparece: 'sin(30)'
        self.resultado = self._zero()
        self.anterior = ''              # a expressão já resolvida (linha de cima)
        self.acabou = False
        self.repetir = None             # (op, operando) para = de novo
        self.erro = None

    def _zero(self):
        return 0 if self.modo == 'programador' else Decimal(0)

    def tem_operando(self):
        return self.txt is not None or self.val is not None

    def rotulo_apagar(self):
        """'⌫' enquanto há conta sendo digitada; 'AC' quando não há (como no Sequoia)."""
        if self.erro or self.acabou:
            return 'AC'
        return '⌫' if (self.txt is not None or self.fichas or self.val is not None) else 'AC'

    def op_pendente(self):
        return self.fichas[-1][1] if self.fichas and self.fichas[-1][0] == 'op' and not self.tem_operando() else None

    # ---------- valores
    def _ler_txt(self, t):
        if self.modo == 'programador':
            neg = t.startswith('-')
            v = int(t.lstrip('-') or '0', self.base)
            return com_sinal(-v if neg else v, self.bits)
        with localcontext(CTX):
            return Decimal(t if t not in ('', '-', '.', '-.') else '0')

    def operando(self):
        if self.txt is not None:
            return self._ler_txt(self.txt)
        return self.val

    def valor(self):
        """O número que a tela mostra como resultado agora (para copiar, converter e funções)."""
        if self.tem_operando():
            return self.operando()
        if self.fichas:
            try:
                return self._avaliar(self._sem_op_final(self.fichas))
            except (Erro, ArithmeticError, ZeroDivisionError):
                return self._zero()
        return self.resultado

    @staticmethod
    def _sem_op_final(f):
        f = list(f)
        while f and f[-1][0] in ('op', '('):
            f.pop()
        abertos = sum(1 for x in f if x[0] == '(') - sum(1 for x in f if x[0] == ')')
        return f + [(')',)] * max(0, abertos)

    def _conv(self, v):
        """Converte um valor para o tipo do modo atual."""
        if self.modo == 'programador':
            if isinstance(v, Decimal):
                v = int(v.to_integral_value(rounding='ROUND_DOWN')) if v.is_finite() else 0
            return com_sinal(int(v), self.bits)
        return Decimal(v) if isinstance(v, int) else v

    # ---------- entrada
    def _novo_se_acabou(self):
        if self.erro:
            self.limpar_tudo()
        if self.acabou:
            self.fichas, self.acabou, self.anterior = [], False, ''

    def digito(self, d):
        d = str(d).upper()
        if self.modo == 'programador':
            if d not in DIGITOS_BASE[self.base]:
                return False
        elif d not in '0123456789':
            return False
        self._novo_se_acabou()
        if self.val is not None:
            self.val = self.rot = None
        t = self.txt if self.txt is not None else ''
        if self.fichas and self.fichas[-1][0] == ')':
            self.fichas.append(('op', '×'))
        if t in ('0', '-0'):
            t = t[:-1]
        novo = t + d
        if self.modo == 'programador':
            if int(novo.lstrip('-') or '0', self.base) > mascara(self.bits):
                return False
        elif sum(c.isdigit() for c in novo) > MAX_DIGITOS:
            return False
        self.txt = novo
        return True

    def virgula(self):
        if self.modo == 'programador':
            return False
        self._novo_se_acabou()
        if self.val is not None:
            self.val = self.rot = None
        t = self.txt if self.txt is not None else ''
        if '.' in t:
            return False
        self.txt = (t if t.lstrip('-') else t + '0') + '.'
        return True

    def trocar_sinal(self):
        if self.erro:
            return
        if self.txt is not None:
            self.txt = self.txt[1:] if self.txt.startswith('-') else '-' + self.txt
            return
        v = self.valor()
        if self.acabou:
            self.fichas, self.acabou = [], False
        self._por_valor(self._conv(-v), None)

    def _por_valor(self, v, rot):
        self.txt, self.val, self.rot = None, v, rot

    def colocar(self, v, rot=None):
        """Põe um número pronto no lugar do operando (colar, memória, histórico, constante)."""
        self._novo_se_acabou()
        if self.fichas and self.fichas[-1][0] == ')':
            self.fichas.append(('op', '×'))
        self._por_valor(self._conv(v), rot)

    def _empurrar_operando(self):
        if self.tem_operando():
            self.fichas.append(('n', self.operando(), self.rot))
            self.txt = self.val = self.rot = None

    def operador(self, op):
        if self.erro:
            return
        if self.acabou:
            self.fichas = [('n', self.resultado, None)]
            self.acabou, self.anterior = False, ''
        if self.tem_operando():
            self._empurrar_operando()
        elif self.fichas and self.fichas[-1][0] == 'op':
            self.fichas[-1] = ('op', op)          # trocou de ideia: + depois × fica ×
            return
        elif not self.fichas or self.fichas[-1][0] == '(':
            self.fichas.append(('n', self.resultado if not self.fichas else self._zero(), None))
        self.fichas.append(('op', op))

    def abre(self):
        self._novo_se_acabou()
        if self.tem_operando() or (self.fichas and self.fichas[-1][0] in ('n', ')')):
            self._empurrar_operando()
            self.fichas.append(('op', '×'))
        self.fichas.append(('(',))

    def fecha(self):
        abertos = sum(1 for x in self.fichas if x[0] == '(') - sum(1 for x in self.fichas if x[0] == ')')
        if abertos <= 0 or self.acabou:
            return False
        if not self.tem_operando() and self.fichas and self.fichas[-1][0] in ('op', '('):
            self._por_valor(self.valor() if self.fichas[-1][0] == 'op' else self._zero(), None)
        self._empurrar_operando()
        self.fichas.append((')',))
        return True

    def apagar(self):
        """⌫: apaga o último dígito, ou a última ficha; sem nada, é AC."""
        if self.erro or self.acabou:
            self.limpar_tudo()
            return
        if self.txt is not None:
            self.txt = self.txt[:-1]
            if self.txt in ('', '-'):
                self.txt = None
            return
        if self.val is not None:
            self.val = self.rot = None
            return
        if self.fichas:
            f = self.fichas.pop()
            if f[0] == 'n':
                if f[2]:
                    self._por_valor(f[1], f[2])
                else:
                    self.txt = self._texto_de(f[1])
            return
        self.limpar_tudo()

    def _texto_de(self, v):
        if self.modo == 'programador':
            u = sem_sinal(v, self.bits)
            return format(u, 'X' if self.base == 16 else 'o' if self.base == 8 else 'd')
        s = format(v.normalize(), 'f') if v.is_finite() else '0'
        return s

    def limpar_entrada(self):
        """C: só o número atual."""
        self.txt = self.val = self.rot = None

    def porcentagem(self):
        if self.erro or self.modo == 'programador':
            return
        x = self.valor()
        rot = None
        with localcontext(CTX):
            if not self.acabou and self.fichas and self.fichas[-1][0] == 'op' and self.fichas[-1][1] in '+−':
                try:
                    base = self._avaliar(self._sem_op_final(self.fichas))
                except (Erro, ArithmeticError):
                    base = Decimal(0)
                r = base * x / 100
            else:
                r = x / 100
        rot = self._fmt(x) + '%'
        if self.acabou:
            self.fichas, self.acabou = [], False
        self._por_valor(r, rot)

    # ---------- funções de um operando
    FUNCOES_ROTULO = {'x²': '{}²', 'x³': '{}³', 'eˣ': 'e^{}', '10ˣ': '10^{}', '2ˣ': '2^{}', '1/x': '1/{}',
                      '√': '√({})', '∛': '∛({})', 'ln': 'ln({})', 'log10': 'log₁₀({})', 'log2': 'log₂({})',
                      'x!': '{}!', 'sin': 'sin({})', 'cos': 'cos({})', 'tan': 'tan({})', 'asin': 'sin⁻¹({})',
                      'acos': 'cos⁻¹({})', 'atan': 'tan⁻¹({})', 'sinh': 'sinh({})', 'cosh': 'cosh({})',
                      'tanh': 'tanh({})', 'asinh': 'sinh⁻¹({})', 'acosh': 'cosh⁻¹({})', 'atanh': 'tanh⁻¹({})',
                      '<<': '{}<<1', '>>': '{}>>1', 'RoL': 'RoL({})', 'RoR': 'RoR({})', "2's": "2's({})",
                      "1's": "1's({})", 'byte': 'flip({})', 'word': 'wflip({})'}

    def funcao(self, nome):
        if self.erro:
            return
        x = self.valor()
        try:
            r = self._calcular_funcao(nome, x)
        except (Erro, ArithmeticError, ValueError, OverflowError) as e:
            self._falhar(e)
            return
        modelo = self.FUNCOES_ROTULO.get(nome, nome + '({})')
        arg = self.rot or (self._fmt(x) if not self.txt else self._fmt_txt(self.txt))
        if self.acabou:
            self.fichas, self.acabou, self.anterior = [], False, ''
        self._por_valor(r, modelo.format(arg))

    def _calcular_funcao(self, nome, x):
        if self.modo == 'programador':
            b = self.bits
            v = int(x)
            return {'<<': lambda: com_sinal(v << 1, b), '>>': lambda: com_sinal(sem_sinal(v, b) >> 1, b),
                    'RoL': lambda: girar(v, b, True), 'RoR': lambda: girar(v, b, False),
                    "2's": lambda: com_sinal(-v, b), "1's": lambda: com_sinal(~v, b),
                    'byte': lambda: inverter_bytes(v, b), 'word': lambda: inverter_palavras(v, b)}[nome]()
        with localcontext(CTX):
            if nome == 'x²':
                return x * x
            if nome == 'x³':
                return x * x * x
            if nome == 'eˣ':
                return x.exp()
            if nome == '10ˣ':
                return potencia(Decimal(10), x)
            if nome == '2ˣ':
                return potencia(Decimal(2), x)
            if nome == '1/x':
                if x == 0:
                    raise Erro('divisão por zero')
                return 1 / x
            if nome == '√':
                return raiz(x, 2)
            if nome == '∛':
                return raiz(x, 3)
            if nome == 'ln':
                return log(x)
            if nome == 'log10':
                return log(x, 10)
            if nome == 'log2':
                return log(x, 2)
            if nome == 'x!':
                return fatorial(x)
            return trig(nome, x, self.graus)

    def constante(self, nome):
        if nome == 'π':
            self.colocar(+PI, 'π')
        elif nome == 'e':
            self.colocar(+E, 'e')
        elif nome == 'Rand':
            self.colocar(Decimal(format(random.random(), '.15f')).normalize(), None)

    # ---------- memória
    def memoria_limpar(self):
        self.memoria = Decimal(0)

    def memoria_somar(self, sinal=1):
        v = self.valor()
        with localcontext(CTX):
            self.memoria = self.memoria + (Decimal(v) if isinstance(v, int) else v) * sinal

    def memoria_ler(self):
        self.colocar(self.memoria)

    # ---------- resolver
    def _aplicar(self, op, a, b):
        if self.modo == 'programador':
            bits = self.bits
            ua, ub = sem_sinal(a, bits), sem_sinal(b, bits)
            if op == '+':
                r = a + b
            elif op == '−':
                r = a - b
            elif op == '×':
                r = a * b
            elif op == '÷':
                if b == 0:
                    raise Erro('divisão por zero')
                r = abs(a) // abs(b) * (1 if (a < 0) == (b < 0) else -1)
            elif op == 'AND':
                r = ua & ub
            elif op == 'OR':
                r = ua | ub
            elif op == 'XOR':
                r = ua ^ ub
            elif op == 'NOR':
                r = ~(ua | ub)
            elif op == 'X<<Y':
                r = ua << min(ub, bits) if ub < bits else 0
            elif op == 'X>>Y':
                r = ua >> ub if ub < bits else 0
            else:
                raise Erro('operador')
            return com_sinal(r, bits)
        with localcontext(CTX):
            if op == '+':
                return a + b
            if op == '−':
                return a - b
            if op == '×':
                return a * b
            if op == '÷':
                if b == 0:
                    raise Erro('divisão por zero')
                return a / b
            if op == '^':
                return potencia(a, b)
            if op == 'yˣ':                 # 2nd de eˣ: y elevado a x (o primeiro número é o expoente)
                return potencia(b, a)
            if op == 'ʸ√':
                return raiz(a, b)
            if op == 'logy':
                return log(a, b)
            if op == 'EE':
                if abs(b) > 999999:
                    raise Erro('expoente')
                return a.scaleb(int(b))
        raise Erro('operador')

    def _avaliar(self, fichas):
        """Shunting-yard: resolve a lista de fichas com precedência e parênteses."""
        saida, pilha = [], []

        def reduzir():
            op = pilha.pop()
            if len(saida) < 2:
                raise Erro('expressão incompleta')
            b, a = saida.pop(), saida.pop()
            saida.append(self._aplicar(op, a, b))

        for f in fichas:
            if f[0] == 'n':
                saida.append(self._conv(f[1]))
            elif f[0] == 'op':
                op = f[1]
                while pilha and pilha[-1] != '(' and (PREC[pilha[-1]] > PREC[op] or
                                                      (PREC[pilha[-1]] == PREC[op] and op not in DIREITA)):
                    reduzir()
                pilha.append(op)
            elif f[0] == '(':
                pilha.append('(')
            elif f[0] == ')':
                while pilha and pilha[-1] != '(':
                    reduzir()
                if pilha:
                    pilha.pop()
        while pilha:
            if pilha[-1] == '(':
                pilha.pop()
                continue
            reduzir()
        if len(saida) != 1:
            raise Erro('expressão incompleta')
        return saida[0]

    def igual(self):
        if self.erro:
            return
        if self.acabou or (not self.fichas and not self.tem_operando()):
            if self.repetir and self.acabou:
                op, b = self.repetir
                try:
                    r = self._aplicar(op, self.resultado, b)
                except (Erro, ArithmeticError, ZeroDivisionError) as e:
                    self._falhar(e)
                    return
                self.anterior = self._fmt(self.resultado) + ESCRITA.get(op, op) + self._fmt(b)
                self.resultado = self._arredondar(r)
                self._registrar(self.anterior, self.resultado)
            elif self.tem_operando() and not self.fichas:
                pass
            return
        if self.fichas and self.fichas[-1][0] == 'op' and not self.tem_operando():
            self._por_valor(self.valor(), None)       # 2 + = → 2 + 2, como no Mac
        if not self.fichas and self.tem_operando():
            # só um número (talvez com função): = mostra ele mesmo
            v, rot = self.operando(), self.rot
            self.anterior = rot or ''
            self.resultado = self._arredondar(v)
            self.txt = self.val = self.rot = None
            self.acabou = True
            if rot:
                self._registrar(rot, self.resultado)
            return
        self._empurrar_operando()
        fichas = self._sem_op_final(self.fichas)
        texto = self.expressao(fichas)
        try:
            r = self._avaliar(fichas)
        except (Erro, ArithmeticError, ZeroDivisionError) as e:
            self._falhar(e)
            return
        # repetir: o último operador de nível mais baixo e o operando depois dele
        self.repetir = None
        if len(fichas) >= 3 and fichas[-2][0] == 'op' and fichas[-1][0] == 'n':
            self.repetir = (fichas[-2][1], self._conv(fichas[-1][1]))
        self.anterior = texto
        self.resultado = self._arredondar(r)
        self.fichas = []
        self.acabou = True
        self._registrar(texto, self.resultado)

    def _arredondar(self, r):
        if isinstance(r, int):
            return r
        with localcontext(CTX):
            return +r

    def _falhar(self, e):
        self.erro = 'Erro'
        self.anterior = self.expressao(self.fichas + ([('n', self.operando(), self.rot)] if self.tem_operando() else []))
        self.fichas, self.txt, self.val, self.rot = [], None, None, None
        self.acabou = False

    def _registrar(self, texto, valor):
        item = {'e': texto, 'v': valor, 'modo': self.modo, 'base': self.base}
        self.historico.append(item)
        del self.historico[:-100]
        if self.ao_historico:
            self.ao_historico(item)

    # ---------- texto da tela
    def _fmt(self, v):
        if self.modo == 'programador':
            return em_base(v, self.base, self.bits, self.mil, self.milhar and self.base == 10)
        return formatar(v, self.dec, self.mil, self.milhar, self.casas)

    def _fmt_txt(self, t):
        if self.modo == 'programador':
            neg = t.startswith('-')
            return ('-' if neg else '') + t.lstrip('-').upper()
        return formatar_digitado(t, self.dec, self.mil, self.milhar)

    def expressao(self, fichas=None):
        partes = []
        for f in (self.fichas if fichas is None else fichas):
            if f[0] == 'n':
                partes.append(f[2] or self._fmt(f[1]))
            elif f[0] == 'op':
                partes.append(ESCRITA.get(f[1], f[1]))
            else:
                partes.append(f[0])
        return ''.join(partes)

    def linha_grande(self):
        """A linha grande: a conta sendo digitada, ou o resultado."""
        if self.erro:
            return self.erro
        if self.acabou:
            return self._fmt(self.resultado)
        s = self.expressao()
        if self.txt is not None:
            s += self._fmt_txt(self.txt)
        elif self.val is not None:
            s += self.rot or self._fmt(self.val)
        return s or self._fmt(self.resultado)

    def linha_pequena(self):
        """A linha de cima: a expressão que deu o resultado (depois do =)."""
        return self.anterior if (self.acabou or self.erro) else ''

    def resultado_texto(self):
        """O número mostrado, como texto (o que ⌘C copia)."""
        if self.erro:
            return ''
        return self._fmt(self.valor()) if not (self.txt is not None and not self.fichas) else self._fmt_txt(self.txt)

    # ---------- modos
    def definir_modo(self, modo):
        if modo == self.modo:
            return
        v = self.valor() if not self.erro else None
        self.modo = modo
        self.limpar_tudo()
        if v is not None:
            self.resultado = self._conv(v)
        self.segunda = False

    def definir_base(self, base):
        if base == self.base:
            return
        v = self.valor()
        self._empurrar_operando()
        self.base = base
        self.txt = self.val = self.rot = None
        if not self.fichas:
            self.resultado = v
        self.acabou = bool(not self.fichas)

    def definir_bits(self, bits):
        self.bits = bits
        self.fichas = [(f[0], com_sinal(f[1], bits), None) if f[0] == 'n' else f for f in self.fichas]
        if self.txt is not None:
            self.val, self.txt = com_sinal(self._ler_txt(self.txt), bits), None
        elif self.val is not None:
            self.val = com_sinal(int(self.val), bits)
        self.resultado = com_sinal(int(self.resultado), bits)

    def trocar_bit(self, n):
        """Clique num bit do Programador: liga/desliga o bit n do número mostrado."""
        if n >= self.bits:
            return
        v = sem_sinal(int(self.valor()), self.bits) ^ (1 << n)
        if self.acabou:
            self.fichas, self.acabou, self.anterior = [], False, ''
        self._por_valor(com_sinal(v, self.bits), None)


# ---------------------------------------------------------------- conversões

def _d(x):
    return Decimal(str(x))


# (nome, fator para a unidade de base); Temperatura é à parte
CONVERSOES = {
    'Comprimento': [('Milímetros', '0.001'), ('Centímetros', '0.01'), ('Metros', '1'), ('Quilômetros', '1000'),
                    ('Polegadas', '0.0254'), ('Pés', '0.3048'), ('Jardas', '0.9144'), ('Milhas', '1609.344'),
                    ('Milhas náuticas', '1852')],
    'Massa': [('Miligramas', '0.000001'), ('Gramas', '0.001'), ('Quilogramas', '1'), ('Toneladas', '1000'),
              ('Onças', '0.028349523125'), ('Libras', '0.45359237'), ('Stones', '6.35029318')],
    'Temperatura': [('Celsius', None), ('Fahrenheit', None), ('Kelvin', None)],
    'Volume': [('Mililitros', '0.001'), ('Litros', '1'), ('Metros cúbicos', '1000'),
               ('Colheres de chá (EUA)', '0.00492892159375'), ('Colheres de sopa (EUA)', '0.01478676478125'),
               ('Onças líquidas (EUA)', '0.0295735295625'), ('Xícaras (EUA)', '0.2365882365'),
               ('Pintas (EUA)', '0.473176473'), ('Galões (EUA)', '3.785411784'), ('Galões (RU)', '4.54609')],
    'Área': [('Milímetros quadrados', '0.000001'), ('Centímetros quadrados', '0.0001'), ('Metros quadrados', '1'),
             ('Hectares', '10000'), ('Quilômetros quadrados', '1000000'), ('Polegadas quadradas', '0.00064516'),
             ('Pés quadrados', '0.09290304'), ('Acres', '4046.8564224'), ('Milhas quadradas', '2589988.110336')],
    'Velocidade': [('Metros por segundo', '1'), ('Quilômetros por hora', str(Decimal(1) / Decimal('3.6'))),
                   ('Milhas por hora', '0.44704'), ('Nós', str(Decimal(1852) / Decimal(3600))),
                   ('Pés por segundo', '0.3048')],
    'Tempo': [('Milissegundos', '0.001'), ('Segundos', '1'), ('Minutos', '60'), ('Horas', '3600'),
              ('Dias', '86400'), ('Semanas', '604800'), ('Anos', '31536000')],
    'Dados': [('Bits', '0.125'), ('Bytes', '1'), ('Kilobytes', '1000'), ('Megabytes', '1000000'),
              ('Gigabytes', '1000000000'), ('Terabytes', '1000000000000'), ('Kibibytes', '1024'),
              ('Mebibytes', '1048576'), ('Gibibytes', '1073741824'), ('Tebibytes', '1099511627776')],
    'Energia': [('Joules', '1'), ('Quilojoules', '1000'), ('Calorias', '4.184'), ('Quilocalorias', '4184'),
                ('Watts-hora', '3600'), ('Quilowatts-hora', '3600000'), ('BTUs', '1055.05585262'),
                ('Elétrons-volt', '1.602176634e-19')],
    'Pressão': [('Pascals', '1'), ('Hectopascals', '100'), ('Quilopascals', '1000'), ('Bars', '100000'),
                ('Atmosferas', '101325'), ('Milímetros de mercúrio', '133.322387415'), ('PSI', '6894.757293168')],
    'Ângulo': [('Graus', '1'), ('Radianos', str(Decimal(180) / PI)), ('Grados', '0.9'),
               ('Minutos de arco', str(Decimal(1) / Decimal(60))), ('Segundos de arco', str(Decimal(1) / Decimal(3600))),
               ('Voltas', '360')],
}
# Moeda precisa de cotação pela internet: aparece na lista, desativada
CATEGORIAS = ['Moeda'] + list(CONVERSOES)
SEM_REDE = {'Moeda'}


def unidades(categoria):
    return [n for n, _ in CONVERSOES.get(categoria, [])]


def converter(valor, categoria, de, para):
    with localcontext(CTX):
        v = Decimal(valor) if not isinstance(valor, Decimal) else valor
        if categoria == 'Temperatura':
            k = {'Celsius': lambda x: x + Decimal('273.15'), 'Fahrenheit': lambda x: (x - 32) * 5 / 9 + Decimal('273.15'),
                 'Kelvin': lambda x: x}[de](v)
            return {'Celsius': lambda x: x - Decimal('273.15'),
                    'Fahrenheit': lambda x: (x - Decimal('273.15')) * 9 / 5 + 32, 'Kelvin': lambda x: x}[para](k)
        f = dict(CONVERSOES[categoria])
        return v * Decimal(f[de]) / Decimal(f[para])
