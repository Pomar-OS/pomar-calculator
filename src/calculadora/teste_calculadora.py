#!/usr/bin/env python3
"""Testes da Calculadora, sem tela (offscreen), com HOME falso.
Uso: python3 teste_calculadora.py [caminho/do/calculadora]     SO=trecho filtra os casos."""
import os
import shutil
import sys
import tempfile
import traceback
from decimal import Decimal
from importlib.machinery import SourceFileLoader
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

os.environ['QT_QPA_PLATFORM'] = 'offscreen'
os.environ['LANG'] = 'pt_BR.UTF-8'
os.environ.pop('LC_NUMERIC', None)
os.environ['MACBOOK_APARENCIA'] = 'escuro'
BASE = Path(tempfile.mkdtemp(prefix='teste-calculadora-'))
os.environ['HOME'] = str(BASE)
os.environ['XDG_CONFIG_HOME'] = str(BASE / 'config')
os.environ['XDG_DATA_HOME'] = str(BASE / 'dados')
AQUI = Path(__file__).resolve().parent
CALC = Path(sys.argv[1] if len(sys.argv) > 1 else AQUI / 'calculadora.py')
# o motor fica ao lado do app (repositório) ou em /usr/local/share/pomar/calculadora (instalado)
for p in (str(AQUI), '/usr/local/share/pomar/calculadora'):
    if os.path.isfile(os.path.join(p, 'motor.py')):
        sys.path.insert(0, p)
        break
import motor as M     # noqa: E402

casos = []


def caso(f):
    casos.append(f)
    return f


def conta(teclas, modo='basica', motor=None):
    """Aperta as teclas (separadas por espaço) num motor novo; devolve (linha de cima, linha grande)."""
    m = motor or M.Motor()
    m.dec, m.mil = ',', '.'
    if m.modo != modo:
        m.definir_modo(modo)
    for t in teclas.split():
        if t == '=':
            m.igual()
        elif t == ',':
            m.virgula()
        elif t == '(':
            m.abre()
        elif t == ')':
            m.fecha()
        elif t == '%':
            m.porcentagem()
        elif t == '±':
            m.trocar_sinal()
        elif t == '⌫':
            m.apagar()
        elif t == 'AC':
            m.limpar_tudo()
        elif t in ('π', 'e'):
            m.constante(t)
        elif t in m.FUNCOES_ROTULO:
            m.funcao(t)
        elif t in M.PREC:
            m.operador(t)
        else:
            for d in t:
                m.digito(d)
    return m.linha_pequena(), m.linha_grande()


def igual(a, b, msg=''):
    assert a == b, f'{msg} esperado {b!r}, veio {a!r}'


# ---------------------------------------------------------------- aritmética

@caso
def precedencia_basica():
    igual(conta('2 + 3 × 4 ='), ('2+3×4', '14'))
    igual(conta('10 − 4 ÷ 2 ='), ('10−4÷2', '8'))
    igual(conta('2 × 3 + 4 × 5 ='), ('2×3+4×5', '26'))
    igual(conta('8 ÷ 4 ÷ 2 ='), ('8÷4÷2', '1'), 'divisão da esquerda para a direita')


@caso
def decimais_exatos():
    igual(conta('0 , 1 + 0 , 2 =')[1], '0,3')
    igual(conta('1 ÷ 3 =')[1], '0,3333333333333333')
    igual(conta('1 ÷ 3 × 3 =')[1], '1')
    igual(conta('2 √ =')[1], '1,414213562373095', 'raiz de 2')


@caso
def igual_repete_e_troca_de_operador():
    igual(conta('2 + 3 = =')[1], '8')
    igual(conta('2 + × 3 =')[1], '6', '+ trocado por ×')
    igual(conta('5 + =')[1], '10', '5 + = usa o 5 de novo')
    igual(conta('2 + 3 = × 4 =')[1], '20', 'continua do resultado')
    igual(conta('2 + 3 = 7')[1], '7', 'dígito depois do = começa outra conta')


@caso
def porcentagem_como_no_mac():
    igual(conta('50 + 10 % =')[1], '55')
    igual(conta('200 − 25 % =')[1], '150')
    igual(conta('80 × 25 % =')[1], '20')
    igual(conta('5 %')[1], '5%')
    igual(conta('5 % =')[1], '0,05')


@caso
def sinal_apagar_e_ac():
    igual(conta('12 ±')[1], '-12')
    igual(conta('12 ± ±')[1], '12')
    igual(conta('2 + 3 = ±')[1], '-5')
    m = M.Motor()
    conta('123', motor=m)
    igual(m.rotulo_apagar(), '⌫')
    conta('⌫', motor=m)
    igual(m.linha_grande(), '12')
    conta('+ ⌫', motor=m)
    igual(m.linha_grande(), '12', '⌫ tira o operador')
    conta('=', motor=m)
    igual(m.rotulo_apagar(), 'AC')
    igual(conta('9 + 9 AC')[1], '0')


@caso
def divisao_por_zero_e_recuperacao():
    m = M.Motor()
    igual(conta('1 ÷ 0 =', motor=m)[1], 'Erro')
    igual(conta('7', motor=m)[1], '7', 'dígito depois do erro recomeça')


@caso
def parenteses():
    igual(conta('( 2 + 3 ) × 4 =', 'cientifica')[1], '20')
    igual(conta('2 ( 3 + 1 ) =', 'cientifica')[1], '8', 'multiplicação implícita')
    igual(conta('( 1 + 2 =', 'cientifica')[1], '3', 'fecha sozinho')


@caso
def formatacao_pt_br():
    f = lambda v, **k: M.formatar(Decimal(v), ',', '.', **k)     # noqa: E731
    igual(f('1234567.5'), '1.234.567,5')
    igual(f('-1234.56'), '-1.234,56')
    igual(f('1234.5', milhar=False), '1234,5')
    igual(f('1e20'), '1e20')
    igual(f('1.5e-12'), '1,5e-12')
    igual(f('2', casas=2), '2,00')
    igual(f('-0'), '0')
    igual(M.formatar_digitado('1234.50', ',', '.'), '1.234,50', 'zeros digitados ficam')
    igual(M.formatar_digitado('0.', ',', '.'), '0,')
    igual(conta('1234567 , 5')[1], '1.234.567,5')
    igual(M.separadores('en_US.UTF-8'), ('.', ','))
    igual(M.separadores('pt_BR.UTF-8'), (',', '.'))


@caso
def colar_numeros():
    for t, v in (('1.234,56', '1234.56'), ('1,234.56', '1234.56'), ('3,5', '3.5'), ('3.5', '3.5'),
                 ('1.234', '1234'), ('-2e3', '-2000'), ('1 234,5', '1234.5'), ('1.234.567', '1234567')):
        igual(M.ler_numero(t), Decimal(v), t)
    igual(M.ler_numero('abc'), None)


@caso
def limite_de_digitos():
    m = M.Motor()
    conta('1' * 20, motor=m)
    igual(len(m.txt), 16)


# ---------------------------------------------------------------- científica

@caso
def funcoes_cientificas():
    c = lambda t: conta(t, 'cientifica')[1]     # noqa: E731
    igual(c('3 x² ='), '9')
    igual(c('2 x³ ='), '8')
    igual(c('2 ^ 10 ='), '1.024')
    igual(c('2 + 3 ^ 2 ='), '11', 'xʸ antes de +')
    igual(c('2 ^ 3 ^ 2 ='), '512', 'xʸ à direita')
    igual(c('27 ∛ ='), '3')
    igual(c('8 ± ∛ ='), '-2')
    igual(c('16 ʸ√ 4 ='), '2')
    igual(c('4 1/x ='), '0,25')
    igual(c('5 x! ='), '120')
    igual(c('1 eˣ ='), '2,718281828459045')
    igual(c('3 10ˣ ='), '1.000')
    igual(c('100 log10 ='), '2')
    igual(c('8 log2 ='), '3')
    igual(c('1 ln ='), '0')
    igual(c('2 EE 3 ='), '2.000')
    igual(c('π ='), '3,141592653589793')
    igual(c('e ='), '2,718281828459045')
    igual(c('1 ± ln ='), 'Erro')
    igual(c('0 1/x ='), 'Erro')


@caso
def trigonometria_graus_e_radianos():
    m = M.Motor()
    m.definir_modo('cientifica')
    m.graus = True
    igual(conta('30 sin =', 'cientifica', m)[1], '0,5')
    igual(conta('60 cos =', 'cientifica', m)[1], '0,5')
    igual(conta('45 tan =', 'cientifica', m)[1], '1')
    igual(conta('180 sin =', 'cientifica', m)[1], '0')
    igual(conta('90 tan =', 'cientifica', m)[1], 'Erro')
    igual(conta('0 , 5 asin =', 'cientifica', m)[1], '30')
    m.graus = False
    igual(conta('π sin =', 'cientifica', m)[1], '0')
    igual(conta('0 cosh =', 'cientifica', m)[1], '1')
    igual(conta('1 atanh =', 'cientifica', m)[1], 'Erro')
    igual(conta('30 sin', 'cientifica', m)[1], 'sin(30)', 'a função fica escrita na conta')


@caso
def memoria():
    m = M.Motor()
    m.definir_modo('cientifica')
    conta('5', 'cientifica', m)
    m.memoria_somar(1)
    conta('AC 3', 'cientifica', m)
    m.memoria_somar(1)
    m.memoria_somar(-1)
    m.memoria_somar(-1)
    m.limpar_tudo()
    m.memoria_ler()
    igual(conta('+ 1 =', 'cientifica', m)[1], '3')
    m.memoria_limpar()
    igual(m.memoria, 0)


# ---------------------------------------------------------------- programador

@caso
def programador_bases_e_bits():
    m = M.Motor()
    m.definir_modo('programador')
    m.base = 16
    igual(conta('FF AND 0F =', 'programador', m)[1], 'F')
    igual(conta('F0 OR 0F =', 'programador', m)[1], 'FF')
    igual(conta('FF XOR 0F =', 'programador', m)[1], 'F0')
    m.definir_bits(8)
    igual(conta('0 NOR 0 =', 'programador', m)[1], 'FF')
    igual(conta('0 − 1 =', 'programador', m)[1], 'FF', '8 bits: -1 é FF')
    igual(conta('7F + 1 =', 'programador', m)[1], '80', 'estouro dá a volta')
    m.definir_base(10)
    igual(m.linha_grande(), '-128', 'decimal com sinal')
    m.definir_bits(16)
    m.limpar_tudo()
    igual(conta('1 X<<Y 4 =', 'programador', m)[1], '16')
    igual(conta('256 X>>Y 4 =', 'programador', m)[1], '16')
    igual(conta('7 ÷ 2 =', 'programador', m)[1], '3', 'divisão inteira')
    igual(conta('2 + 3 × 4 =', 'programador', m)[1], '14')
    m.definir_base(8)
    igual(m.linha_grande(), '16', '14 em octal')
    assert not m.digito('8'), '8 não existe em octal'
    m.definir_base(16)
    m.limpar_tudo()
    assert not m.digito('1') or not (m.digito('0') and m.digito('0') and m.digito('0') and m.digito('0')), \
        '16 bits não cabem 5 dígitos hex'


@caso
def programador_funcoes_de_bits():
    m = M.Motor()
    m.definir_modo('programador')
    m.base = 16
    m.definir_bits(8)
    for t, r in (('81 RoL', '3'), ('81 RoR', 'C0'), ('01 <<', '2'), ('80 >>', '40'), ("01 2's", 'FF'),
                 ("0F 1's", 'F0')):
        m.limpar_tudo()
        conta(t, 'programador', m)
        m.igual()
        igual(m.linha_grande(), r, t)
    m.definir_bits(32)
    m.limpar_tudo()
    conta('12345678 byte', 'programador', m)
    m.igual()
    igual(m.linha_grande(), '78563412', 'byte flip')
    m.limpar_tudo()
    conta('12345678 word', 'programador', m)
    m.igual()
    igual(m.linha_grande(), '56781234', 'word flip')
    m.limpar_tudo()
    conta('0', 'programador', m)
    m.trocar_bit(31)
    igual(m.linha_grande(), '80000000')
    m.trocar_bit(40)                     # fora da palavra: nada
    igual(m.linha_grande(), '80000000')
    igual(M.com_sinal(0xFFFF, 16), -1)
    igual(M.sem_sinal(-1, 8), 255)


@caso
def troca_de_modo_mantem_o_numero():
    m = M.Motor()
    conta('42 , 7 =', motor=m)
    m.definir_modo('programador')
    igual(m.linha_grande(), '42', 'o Programador trunca')
    m.definir_modo('basica')
    igual(m.linha_grande(), '42')


# ---------------------------------------------------------------- conversões

@caso
def conversoes():
    c = M.converter
    igual(c(Decimal(100), 'Temperatura', 'Celsius', 'Fahrenheit'), Decimal(212))
    igual(c(Decimal(32), 'Temperatura', 'Fahrenheit', 'Celsius'), Decimal(0))
    igual(c(Decimal(0), 'Temperatura', 'Celsius', 'Kelvin'), Decimal('273.15'))
    igual(M.formatar(c(Decimal(1), 'Comprimento', 'Milhas', 'Quilômetros')), '1,609344')
    igual(M.formatar(c(Decimal(1), 'Massa', 'Quilogramas', 'Libras')), '2,204622621848776')
    igual(M.formatar(c(Decimal(1), 'Dados', 'Gibibytes', 'Megabytes')), '1.073,741824')
    igual(M.formatar(c(Decimal(90), 'Velocidade', 'Quilômetros por hora', 'Metros por segundo')), '25')
    igual(M.formatar(c(Decimal(180), 'Ângulo', 'Graus', 'Radianos')), '3,141592653589793')
    igual(M.formatar(c(Decimal(1), 'Energia', 'Quilocalorias', 'Joules')), '4.184')
    igual(M.formatar(c(Decimal(1), 'Pressão', 'Atmosferas', 'Hectopascals')), '1.013,25')
    igual(M.formatar(c(Decimal(1), 'Área', 'Hectares', 'Metros quadrados')), '10.000')
    igual(M.formatar(c(Decimal(1), 'Volume', 'Galões (EUA)', 'Litros')), '3,785411784')
    igual(M.formatar(c(Decimal(2), 'Tempo', 'Horas', 'Minutos')), '120')
    for cat in M.CONVERSOES:
        us = M.unidades(cat)
        assert len(us) >= 3, cat
        for u in us:                     # ida e volta
            v = c(c(Decimal(7), cat, us[0], u), cat, u, us[0])
            assert abs(v - 7) < Decimal('1e-20'), (cat, u, v)
    assert 'Moeda' in M.CATEGORIAS and 'Moeda' in M.SEM_REDE


# ---------------------------------------------------------------- histórico e janela

@caso
def historico_do_motor():
    m = M.Motor()
    vistos = []
    m.ao_historico = vistos.append
    conta('2 + 2 =', motor=m)
    conta('3 × 3 =', motor=m)
    igual([h['e'] for h in m.historico], ['2+2', '3×3'])
    igual(vistos[-1]['v'], Decimal(9))


def janela():
    from PyQt5.QtWidgets import QApplication
    app = QApplication.instance() or QApplication(sys.argv)
    spec = spec_from_file_location('calculadora_app', CALC, loader=SourceFileLoader('calculadora_app', str(CALC)))
    mod = module_from_spec(spec)
    spec.loader.exec_module(mod)
    return app, mod


@caso
def janela_modos_tamanho_e_teclado():
    from PyQt5.QtCore import Qt
    from PyQt5.QtTest import QTest
    app, C = janela()
    j = C.Calculadora()
    j.motor.dec, j.motor.mil = ',', '.'
    j.show()
    j.definir_modo('basica')
    app.processEvents()
    tb = j.size()
    igual(j.minimumSize(), j.maximumSize(), 'Básica não muda de tamanho:')
    j.definir_modo('cientifica')
    app.processEvents()
    assert j.width() > tb.width(), 'Científica mais larga'
    assert j.tecla('f:sin') and j.tecla('mc') and j.tecla('op:EE') and j.tecla('c:Rand')
    # 2nd troca sin → sin⁻¹ e volta depois de usar
    j.apertar('segunda')
    igual(j.tecla('f:sin').rotulo, 'sin⁻¹')
    igual(j.tecla('f:ln').rotulo, 'logᵧ')
    j.apertar('segunda')
    igual(j.tecla('f:sin').rotulo, 'sin')
    j.definir_modo('programador')
    app.processEvents()
    assert j.prog.isVisible() and j.tecla('op:AND') and j.tecla('d:F')
    assert not j.tecla('d:F').isEnabled() or j.motor.base == 16
    j.definir_modo('basica')
    j.motor.limpar_tudo()
    for k in '12+3*4':
        QTest.keyClicks(j, k)
    QTest.keyClick(j, Qt.Key_Return)
    igual(j.motor.linha_grande(), '24')
    QTest.keyClick(j, Qt.Key_Escape)
    igual(j.motor.linha_grande(), '0')
    QTest.keyClicks(j, '12,5')
    QTest.keyClick(j, Qt.Key_Backspace)
    igual(j.motor.linha_grande(), '12,')
    # ⌘C / ⌘V
    j.motor.limpar_tudo()
    QTest.keyClicks(j, '1234,5')
    j.copiar()
    igual(app.clipboard().text(), '1.234,5')
    app.clipboard().setText('9.876,25')
    j.colar()
    igual(j.motor.linha_grande(), '9.876,25')
    j.close()


@caso
def janela_historico_conversor_e_memoria_da_janela():
    app, C = janela()
    j = C.Calculadora()
    j.motor.dec, j.motor.mil = ',', '.'
    j.show()
    j.definir_modo('basica')
    j.limpar_historico()
    for a in ('d:7', 'op:×', 'd:6', 'igual'):
        j.apertar(a)
    igual(j.lista.count(), 1)
    assert '7×6' in j.lista.item(0).text() and '42' in j.lista.item(0).text()
    if not j.lateral.isVisibleTo(j):
        j.alternar_historico()
    app.processEvents()
    assert j.lateral.isVisible()
    j.apertar('AC')
    j.motor.limpar_tudo()
    j._usar_historico(j.lista.item(0))
    igual(j.motor.linha_grande(), '42')
    # conversor
    if not j.conversor.isVisibleTo(j):
        j.alternar_conversor()
    j.conversor.escolher('Temperatura', 'Celsius', 'Fahrenheit')
    j.motor.limpar_tudo()
    j.apertar('d:1')
    j.apertar('d:0')
    j.apertar('d:0')
    igual(j.conversor.resultado.text(), '212')
    item = j.conversor.categoria.model().item(j.conversor.categoria.findData('Moeda'))
    assert not item.isEnabled(), 'Moeda sem rede fica desativada'
    j.move(123, 77)
    j.close()
    # a janela nova lembra o modo, o histórico e as conversões
    j2 = C.Calculadora()
    igual(j2.modo, 'basica')
    assert j2.lateral.isVisibleTo(j2) and j2.conversor.isVisibleTo(j2)
    igual(j2.conversor.estado(), ('Temperatura', 'Celsius', 'Fahrenheit'))
    igual(j2.lista.count(), 1, 'histórico guardado')
    igual(j2.cfg.get('pos'), [123, 77])
    j2.limpar_historico()
    igual(j2.lista.count(), 0)
    j2.close()


@caso
def janela_programador_caractere_e_bits():
    app, C = janela()
    j = C.Calculadora()
    j.definir_modo('programador')
    j.seg_base.escolhido.emit(16)
    j.motor.limpar_tudo()
    j.apertar('d:4')
    j.apertar('d:1')
    j.caractere = 'ascii'
    igual(j.texto_caractere(j.motor.valor()), 'ASCII: A')
    j.caractere = 'unicode'
    j.motor.colocar(0x263A)
    assert j.texto_caractere(j.motor.valor()).startswith('Unicode: ☺')
    j.bits.trocado.emit(0)
    igual(j.motor.linha_grande(), '263B')
    j.seg_bits.escolhido.emit(8)
    igual(j.motor.bits, 8)
    igual(j.motor.linha_grande(), '3B')
    j.definir_modo('basica')
    j.close()


@caso
def aparencia_clara_e_escura():
    app, C = janela()
    os.environ['MACBOOK_APARENCIA'] = 'claro'
    j = C.Calculadora()
    assert not j.escuro and j.tela.cores.fundo.lightness() > 200
    j.close()
    os.environ['MACBOOK_APARENCIA'] = 'escuro'
    j = C.Calculadora()
    assert j.escuro and j.tela.cores.fundo.lightness() < 60
    j.grab()                             # pinta sem erro
    j.close()


def main():
    so = os.environ.get('SO', '')
    sel = [c for c in casos if so in c.__name__]
    ok = 0
    for c in sel:
        try:
            c()
            ok += 1
            print(f'OK    calculadora: {c.__name__.replace("_", " ")}')
        except Exception as e:
            print(f'FALHA calculadora: {c.__name__.replace("_", " ")}\n        → {e}')
            if os.environ.get('DEPURAR'):
                traceback.print_exc()
    print(f'== Calculadora: {ok}/{len(sel)} OK')
    shutil.rmtree(BASE, ignore_errors=True)
    return 0 if ok == len(sel) else 1


if __name__ == '__main__':
    sys.exit(main())
