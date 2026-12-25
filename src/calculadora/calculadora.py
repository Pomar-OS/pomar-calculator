#!/usr/bin/env python3
"""Calculadora: a Calculadora do macOS Sequoia (Básica, Científica e Programador), com histórico e conversões.

- Básica (⌘1), Científica (⌘2) e Programador (⌘3); o botão da calculadora, embaixo à esquerda, troca o modo.
- A conta aparece enquanto é digitada (2+3×4) e resolve com precedência; depois do =, ela sobe para a linha de
  cima e o resultado fica grande. ⌫ apaga enquanto se digita; AC limpa tudo (Esc).
- Histórico (⇧⌘H) na lateral; Conversões (Comprimento, Massa, Temperatura...) abaixo da tela.
- Teclado: números, + - * / ^ % ( ), Enter ou =, Esc, ⌫; ⌘C copia o resultado e ⌘V cola um número.
- Números em pt-BR (1.234,56), contas exatas (Decimal). A janela não muda de tamanho e lembra o modo e o lugar.
O motor fica em motor.py (instalado junto, em /usr/local/share/pomar/calculadora/).
"""
import json
import os
import shutil
import subprocess
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))
for _p in (AQUI, '/usr/local/share/pomar/calculadora', os.path.join(AQUI, '..', 'comum')):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import motor as M                     # noqa: E402

try:
    import macmenu                    # menus no estilo do Mac (comum/macmenu.py)
except ImportError:
    macmenu = None
try:
    import som                        # comum/som.py: sons do sistema (Ajustes ▸ Som)
except ImportError:
    som = None
if som:
    som.ligar_beep()                  # QApplication.beep() toca o som de alerta escolhido

from PyQt5.QtCore import QFileSystemWatcher, QPoint, QPointF, QRectF, QSize, QTimer, Qt, pyqtSignal     # noqa: E402
from PyQt5.QtGui import (QColor, QFont, QFontMetricsF, QIcon, QKeySequence, QPainter, QPainterPath,   # noqa: E402
                         QPalette, QPen)
from PyQt5.QtWidgets import (QAbstractButton, QAction, QActionGroup, QApplication, QComboBox, QHBoxLayout,  # noqa: E402
                             QLabel, QListWidget, QListWidgetItem, QMainWindow, QMenu, QPushButton, QVBoxLayout,
                             QWidget)

__version__ = '1.0.0'
NOME = 'Calculadora'
LARANJA = QColor('#ff9f0a')
CONFIG = os.path.join(os.environ.get('XDG_CONFIG_HOME') or os.path.expanduser('~/.config'), 'macbook-calculadora.json')
APARENCIA = os.path.join(os.environ.get('XDG_CONFIG_HOME') or os.path.expanduser('~/.config'), 'macbook-aparencia')


# ---------------------------------------------------------------- aparência

def tema_escuro():
    """MACBOOK_APARENCIA (testes e capturas) > ~/.config/macbook-aparencia > paleta do sistema."""
    v = os.environ.get('MACBOOK_APARENCIA', '').strip()
    if v in ('claro', 'escuro'):
        return v == 'escuro'
    try:
        with open(APARENCIA) as f:
            return f.read().strip() == 'escuro'
    except OSError:
        app = QApplication.instance()
        return bool(app) and app.palette().color(QPalette.Window).lightness() < 128


class Cores:
    def __init__(self, escuro):
        self.escuro = escuro
        if escuro:
            self.fundo, self.texto, self.sub = QColor('#1f1f21'), QColor('#ffffff'), QColor('#98989d')
            self.num, self.fun, self.sci = QColor('#3b3b3e'), QColor('#5e5e62'), QColor('#2c2c2e')
            self.txt_tecla, self.lateral, self.linha = QColor('#ffffff'), QColor('#262628'), QColor(255, 255, 255, 28)
            self.bit_on, self.bit_off = QColor('#ffffff'), QColor('#6e6e73')
        else:
            self.fundo, self.texto, self.sub = QColor('#ececee'), QColor('#1c1c1e'), QColor('#8a8a8e')
            self.num, self.fun, self.sci = QColor('#ffffff'), QColor('#d4d4d8'), QColor('#e2e2e6')
            self.txt_tecla, self.lateral, self.linha = QColor('#1c1c1e'), QColor('#e3e3e6'), QColor(0, 0, 0, 22)
            self.bit_on, self.bit_off = QColor('#1c1c1e'), QColor('#aeaeb2')


def paleta(escuro):
    p = QPalette()
    c = Cores(escuro)
    p.setColor(QPalette.Window, c.fundo)
    p.setColor(QPalette.WindowText, c.texto)
    p.setColor(QPalette.Base, QColor('#2a2a2c') if escuro else QColor('#ffffff'))
    p.setColor(QPalette.AlternateBase, c.lateral)
    p.setColor(QPalette.Text, c.texto)
    p.setColor(QPalette.Button, QColor('#3a3a3c') if escuro else QColor('#ffffff'))
    p.setColor(QPalette.ButtonText, c.texto)
    p.setColor(QPalette.Highlight, QColor('#0a84ff'))
    p.setColor(QPalette.HighlightedText, QColor('#ffffff'))
    p.setColor(QPalette.ToolTipBase, QColor('#2c2c2e') if escuro else QColor('#ffffff'))
    p.setColor(QPalette.ToolTipText, c.texto)
    for g in (QPalette.Disabled,):
        p.setColor(g, QPalette.Text, c.sub)
        p.setColor(g, QPalette.WindowText, c.sub)
        p.setColor(g, QPalette.ButtonText, c.sub)
    return p


# ---------------------------------------------------------------- teclas

def _caminho_simbolo(nome, r):
    """Símbolos desenhados (como os SF Symbols do Mac): + − × ÷ = ± ⌫ e o da calculadora."""
    c = r.center()
    s = min(r.width(), r.height())
    p = QPainterPath()
    k = s * 0.17
    if nome == '+':
        p.moveTo(c.x() - k, c.y()); p.lineTo(c.x() + k, c.y())
        p.moveTo(c.x(), c.y() - k); p.lineTo(c.x(), c.y() + k)
    elif nome == '−':
        p.moveTo(c.x() - k, c.y()); p.lineTo(c.x() + k, c.y())
    elif nome == '×':
        q = k * 0.78
        p.moveTo(c.x() - q, c.y() - q); p.lineTo(c.x() + q, c.y() + q)
        p.moveTo(c.x() + q, c.y() - q); p.lineTo(c.x() - q, c.y() + q)
    elif nome == '÷':
        p.moveTo(c.x() - k, c.y()); p.lineTo(c.x() + k, c.y())
        d = k * 0.17
        p.addEllipse(QPointF(c.x(), c.y() - k * 0.62), d, d)
        p.addEllipse(QPointF(c.x(), c.y() + k * 0.62), d, d)
    elif nome == '=':
        p.moveTo(c.x() - k, c.y() - k * 0.32); p.lineTo(c.x() + k, c.y() - k * 0.32)
        p.moveTo(c.x() - k, c.y() + k * 0.32); p.lineTo(c.x() + k, c.y() + k * 0.32)
    elif nome == '±':
        q = k * 0.55
        p.moveTo(c.x() - k * 0.95 - q, c.y() - q * 0.9); p.lineTo(c.x() - k * 0.95 + q, c.y() - q * 0.9)
        p.moveTo(c.x() - k * 0.95, c.y() - q * 1.9); p.lineTo(c.x() - k * 0.95, c.y() + q * 0.1)
        p.moveTo(c.x() - q * 0.6, c.y() + q * 1.4); p.lineTo(c.x() + q * 0.6, c.y() - q * 1.4)
        p.moveTo(c.x() + k * 0.95 - q, c.y() + q * 0.9); p.lineTo(c.x() + k * 0.95 + q, c.y() + q * 0.9)
    elif nome == '⌫':
        w, h = k * 2.2, k * 1.5
        x0, y0 = c.x() - w / 2 + k * 0.2, c.y() - h / 2
        p.moveTo(x0, y0); p.lineTo(x0 + w, y0); p.lineTo(x0 + w, y0 + h); p.lineTo(x0, y0 + h)
        p.lineTo(x0 - k * 0.6, c.y()); p.closeSubpath()
        cx, q = x0 + w * 0.52, h * 0.22
        p.moveTo(cx - q, c.y() - q); p.lineTo(cx + q, c.y() + q)
        p.moveTo(cx + q, c.y() - q); p.lineTo(cx - q, c.y() + q)
    elif nome == 'calc':
        w, h = k * 1.55, k * 2.1
        x0, y0 = c.x() - w / 2, c.y() - h / 2
        p.addRoundedRect(QRectF(x0, y0, w, h), k * 0.25, k * 0.25)
        p.addRect(QRectF(x0 + w * 0.2, y0 + h * 0.14, w * 0.6, h * 0.2))
        for i in range(3):
            for j in range(2):
                p.addEllipse(QPointF(x0 + w * (0.3 + 0.4 * j), y0 + h * (0.52 + 0.18 * i)), k * 0.07, k * 0.07)
    return p


class Tecla(QAbstractButton):
    """Tecla redonda (Básica) ou em cápsula (Científica/Programador), desenhada pelo app."""
    SIMBOLOS = {'+', '−', '×', '÷', '=', '±', '⌫', 'calc'}

    def __init__(self, rotulo, tipo, acao, pai=None, largura=1):
        super().__init__(pai)
        self.rotulo, self.tipo, self.acao, self.largura = rotulo, tipo, acao, largura
        self.ativa = False                   # operador pendente / 2nd ligada
        self.cores = Cores(True)
        self.setFocusPolicy(Qt.NoFocus)
        self.setCursor(Qt.ArrowCursor)
        self.clicked.connect(lambda: self.acao())
        self.setAccessibleName(rotulo)

    def definir(self, rotulo):
        if rotulo != self.rotulo:
            self.rotulo = rotulo
            self.setAccessibleName(rotulo)
            self.update()

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        c = self.cores
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        fundo = {'num': c.num, 'fun': c.fun, 'op': LARANJA, 'sci': c.sci}[self.tipo]
        texto = QColor('white') if self.tipo == 'op' else c.txt_tecla
        if self.ativa:
            if self.tipo == 'op':
                fundo, texto = QColor('white') if c.escuro else QColor('#fff4e5'), LARANJA
            else:
                fundo = c.fun.lighter(125) if c.escuro else c.fun.darker(112)
        if not self.isEnabled():
            texto = QColor(texto)
            texto.setAlpha(70)
            fundo = QColor(fundo)
            fundo.setAlpha(110 if c.escuro else 160)
        elif self.isDown():
            fundo = fundo.lighter(150) if (c.escuro or self.tipo == 'op') else fundo.darker(118)
        p.setPen(Qt.NoPen)
        p.setBrush(fundo)
        raio = min(r.width(), r.height()) / 2
        p.drawRoundedRect(r, raio, raio)
        if self.rotulo in self.SIMBOLOS:
            tam = min(r.width(), r.height()) * (1.0 if self.tipo != 'sci' else 0.9)
            q = QRectF(0, 0, tam, tam)
            q.moveCenter(r.center())
            caminho = _caminho_simbolo(self.rotulo, q)
            p.setPen(QPen(texto, max(1.6, tam * 0.045), Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            p.setBrush(Qt.NoBrush)
            if self.rotulo in ('÷', 'calc'):
                p.drawPath(caminho)
                if self.rotulo == '÷':
                    p.setBrush(texto)
                    p.setPen(Qt.NoPen)
                    for x in caminho.toSubpathPolygons()[1:]:
                        pp = QPainterPath()
                        pp.addPolygon(x)
                        p.drawPath(pp)
            else:
                p.drawPath(caminho)
            return
        f = QFont(self.font())
        base = r.height()
        n = len(self.rotulo)
        if self.tipo in ('num', 'op') and self.rotulo.isdigit() or self.rotulo in (',', '.'):
            f.setPixelSize(int(base * 0.46))
        elif self.tipo == 'fun' and self.rotulo in ('AC', 'C', '%'):
            f.setPixelSize(int(base * (0.38 if self.rotulo != '%' else 0.42)))
        else:
            f.setPixelSize(int(base * (0.36 if n <= 3 else 0.31 if n <= 5 else 0.26)))
        f.setWeight(QFont.Normal if self.tipo == 'sci' else QFont.Medium)
        fm = QFontMetricsF(f)
        while fm.horizontalAdvance(self.rotulo) > r.width() - 8 and f.pixelSize() > 8:
            f.setPixelSize(f.pixelSize() - 1)
            fm = QFontMetricsF(f)
        p.setFont(f)
        p.setPen(texto)
        p.drawText(r, Qt.AlignCenter, self.rotulo)


# ---------------------------------------------------------------- tela

class Tela(QWidget):
    """O mostrador: linha pequena (a conta) e a linha grande, alinhadas à direita, que encolhe com números longos."""

    def __init__(self, pai):
        super().__init__(pai)
        self.pequena, self.grande, self.extra, self.esquerda = '', '0', '', ''
        self.cores = Cores(True)
        self.maior = 46
        self.setMinimumHeight(96)

    def mostrar(self, pequena, grande, extra='', esquerda=''):
        self.pequena, self.grande, self.extra, self.esquerda = pequena, grande, extra, esquerda
        self.update()

    def tamanho_fonte(self, texto, largura):
        """O maior tamanho (até self.maior) em que o texto cabe na largura."""
        f = QFont(self.font())
        f.setWeight(QFont.Light)
        t = self.maior
        while t > 14:
            f.setPixelSize(t)
            if QFontMetricsF(f).horizontalAdvance(texto) <= largura:
                break
            t -= 1
        return t

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        c = self.cores
        r = QRectF(self.rect()).adjusted(14, 6, -16, -6)
        f = QFont(self.font())
        f.setWeight(QFont.Light)
        t = self.tamanho_fonte(self.grande, r.width())
        f.setPixelSize(t)
        p.setFont(f)
        p.setPen(c.texto)
        fm = QFontMetricsF(f)
        texto = fm.elidedText(self.grande, Qt.ElideLeft, int(r.width()))
        p.drawText(r, Qt.AlignRight | Qt.AlignBottom, texto)
        g = QFont(self.font())
        g.setPixelSize(max(13, int(self.maior * 0.42)))
        p.setFont(g)
        p.setPen(c.sub)
        acima = QRectF(r.left(), r.top(), r.width(), r.height() - fm.height() + 6)
        p.drawText(acima, Qt.AlignRight | Qt.AlignBottom,
                   QFontMetricsF(g).elidedText(self.pequena, Qt.ElideLeft, int(r.width())))
        if self.esquerda:
            h = QFont(self.font())
            h.setPixelSize(12)
            p.setFont(h)
            p.drawText(QRectF(r.left(), r.top(), r.width(), r.height() - 6), Qt.AlignLeft | Qt.AlignBottom, self.esquerda)
        if self.extra:
            h = QFont(self.font())
            h.setPixelSize(12)
            p.setFont(h)
            p.drawText(QRectF(r.left(), r.top(), r.width(), 18), Qt.AlignLeft | Qt.AlignTop, self.extra)


class Segmentos(QWidget):
    """Controle segmentado do Mac (8 | 10 | 16, 8 | 16 | 32 | 64 bits...)."""
    escolhido = pyqtSignal(object)

    def __init__(self, opcoes, valor, pai=None):
        super().__init__(pai)
        self.opcoes, self.valor = opcoes, valor     # [(valor, rótulo)]
        self.cores = Cores(True)
        self.setFixedHeight(22)
        f = QFont(self.font())
        f.setPixelSize(11)
        fm = QFontMetricsF(f)
        self.setMinimumWidth(int(max(32, max(fm.horizontalAdvance(r) for _, r in opcoes) + 18) * len(opcoes)))

    def definir(self, v):
        self.valor = v
        self.update()

    def _largura(self):
        return self.width() / len(self.opcoes)

    def mousePressEvent(self, e):
        i = int(e.pos().x() // self._largura())
        if 0 <= i < len(self.opcoes) and self.opcoes[i][0] != self.valor:
            self.valor = self.opcoes[i][0]
            self.update()
            self.escolhido.emit(self.valor)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        c = self.cores
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
        p.setPen(Qt.NoPen)
        p.setBrush(c.sci)
        p.drawRoundedRect(r, 6, 6)
        w = self._largura()
        f = QFont(self.font())
        f.setPixelSize(11)
        f.setWeight(QFont.Medium)
        p.setFont(f)
        for i, (v, rot) in enumerate(self.opcoes):
            q = QRectF(r.left() + i * w, r.top(), w, r.height())
            if v == self.valor:
                p.setPen(Qt.NoPen)
                p.setBrush(c.fun)
                p.drawRoundedRect(q.adjusted(1.5, 1.5, -1.5, -1.5), 5, 5)
            p.setPen(c.texto if v == self.valor else c.sub)
            p.drawText(q, Qt.AlignCenter, rot)


class Bits(QWidget):
    """Os 64 bits do Programador em duas linhas, de 4 em 4; clicar troca o bit."""
    trocado = pyqtSignal(int)

    def __init__(self, pai=None):
        super().__init__(pai)
        self.valor, self.bits = 0, 64
        self.cores = Cores(True)
        self.setFixedHeight(62)
        self.setMouseTracking(True)

    def definir(self, valor, bits):
        self.valor, self.bits = M.sem_sinal(int(valor), bits), bits
        self.update()

    def _geometria(self):
        """{n: retângulo do bit n}"""
        g = {}
        w = self.width() - 16
        passo = w / (8 * 4 + 7 * 0.9)            # 8 grupos de 4, com espaço entre os grupos
        for linha in range(2):
            y = 4 + linha * 30
            for i in range(32):
                n = 63 - linha * 32 - i
                grupo = i // 4
                x = 8 + (i + grupo * 0.9) * passo
                g[n] = QRectF(x, y, passo, 16)
        return g

    def mousePressEvent(self, e):
        for n, r in self._geometria().items():
            if r.adjusted(-1, -2, 1, 2).contains(QPointF(e.pos())):
                if n < self.bits:
                    self.trocado.emit(n)
                return

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        c = self.cores
        f = QFont(self.font())
        f.setPixelSize(13)
        f.setFamily('Monospace')
        f.setStyleHint(QFont.Monospace)
        idx = QFont(self.font())
        idx.setPixelSize(9)
        for n, r in self._geometria().items():
            ligado = (self.valor >> n) & 1
            p.setFont(f)
            if n >= self.bits:
                cor = QColor(c.bit_off)
                cor.setAlpha(70)
            else:
                cor = c.bit_on if ligado else c.bit_off
            p.setPen(cor)
            p.drawText(r, Qt.AlignCenter, '1' if ligado else '0')
            if n % 4 == 0 or n % 32 == 31:
                p.setFont(idx)
                p.setPen(c.sub)
                p.drawText(QRectF(r.left() - 6, r.bottom() - 1, r.width() + 12, 12), Qt.AlignCenter, str(n))


# ---------------------------------------------------------------- conversões

class Conversor(QWidget):
    """Conversões do Sequoia: categoria, unidade de origem (o número da tela) e de destino."""
    mudou = pyqtSignal()

    def __init__(self, pai=None):
        super().__init__(pai)
        v = QVBoxLayout(self)
        v.setContentsMargins(14, 2, 14, 6)
        v.setSpacing(4)
        self.categoria = QComboBox()
        for cat in M.CATEGORIAS:
            self.categoria.addItem(cat + (' (requer internet)' if cat in M.SEM_REDE else ''), cat)
            if cat in M.SEM_REDE:
                self.categoria.model().item(self.categoria.count() - 1).setEnabled(False)
        self.de, self.para = QComboBox(), QComboBox()
        self.resultado = QLabel('0')
        self.resultado.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.resultado.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.trocar = QPushButton('⇅')
        self.trocar.setFixedWidth(30)
        self.trocar.setToolTip('Trocar as unidades')
        h1 = QHBoxLayout()
        h1.addWidget(self.categoria, 1)
        h1.addWidget(self.trocar)
        h2 = QHBoxLayout()
        h2.addWidget(QLabel('De'))
        h2.addWidget(self.de, 1)
        h3 = QHBoxLayout()
        h3.addWidget(QLabel('Para'))
        h3.addWidget(self.para, 1)
        v.addLayout(h1)
        v.addLayout(h2)
        v.addLayout(h3)
        v.addWidget(self.resultado)
        self.categoria.currentIndexChanged.connect(self._nova_categoria)
        self.de.currentIndexChanged.connect(lambda: self.mudou.emit())
        self.para.currentIndexChanged.connect(lambda: self.mudou.emit())
        self.trocar.clicked.connect(self.trocar_unidades)

    def _nova_categoria(self):
        cat = self.categoria.currentData()
        for cb in (self.de, self.para):
            cb.blockSignals(True)
            cb.clear()
            cb.addItems(M.unidades(cat))
            cb.blockSignals(False)
        if self.para.count() > 1:
            self.para.setCurrentIndex(1)
        self.mudou.emit()

    def escolher(self, categoria, de=None, para=None):
        i = self.categoria.findData(categoria)
        if i < 0 or categoria in M.SEM_REDE:
            i = self.categoria.findData('Comprimento')
        self.categoria.setCurrentIndex(i)
        self._nova_categoria()
        for cb, u in ((self.de, de), (self.para, para)):
            if u and cb.findText(u) >= 0:
                cb.setCurrentIndex(cb.findText(u))

    def trocar_unidades(self):
        a, b = self.de.currentIndex(), self.para.currentIndex()
        self.de.blockSignals(True)
        self.de.setCurrentIndex(b)
        self.de.blockSignals(False)
        self.para.setCurrentIndex(a)
        self.mudou.emit()

    def estado(self):
        return self.categoria.currentData(), self.de.currentText(), self.para.currentText()


# ---------------------------------------------------------------- janela

BASICA = [[('AC', 'fun', 'apagar'), ('±', 'fun', 'sinal'), ('%', 'fun', 'pct'), ('÷', 'op', 'op:÷')],
          [('7', 'num', 'd:7'), ('8', 'num', 'd:8'), ('9', 'num', 'd:9'), ('×', 'op', 'op:×')],
          [('4', 'num', 'd:4'), ('5', 'num', 'd:5'), ('6', 'num', 'd:6'), ('−', 'op', 'op:−')],
          [('1', 'num', 'd:1'), ('2', 'num', 'd:2'), ('3', 'num', 'd:3'), ('+', 'op', 'op:+')],
          [('calc', 'num', 'menu'), ('0', 'num', 'd:0'), (',', 'num', 'virgula'), ('=', 'op', 'igual')]]
CIENTIFICA = [[('(', 'sci', 'abre'), (')', 'sci', 'fecha'), ('mc', 'sci', 'mc'), ('m+', 'sci', 'm+'),
               ('m-', 'sci', 'm-'), ('mr', 'sci', 'mr')],
              [('2nd', 'sci', 'segunda'), ('x²', 'sci', 'f:x²'), ('x³', 'sci', 'f:x³'), ('xʸ', 'sci', 'op:^'),
               ('eˣ', 'sci', 'f:eˣ'), ('10ˣ', 'sci', 'f:10ˣ')],
              [('¹/x', 'sci', 'f:1/x'), ('²√x', 'sci', 'f:√'), ('³√x', 'sci', 'f:∛'), ('ʸ√x', 'sci', 'op:ʸ√'),
               ('ln', 'sci', 'f:ln'), ('log₁₀', 'sci', 'f:log10')],
              [('x!', 'sci', 'f:x!'), ('sin', 'sci', 'f:sin'), ('cos', 'sci', 'f:cos'), ('tan', 'sci', 'f:tan'),
               ('e', 'sci', 'c:e'), ('EE', 'sci', 'op:EE')],
              [('Rad', 'sci', 'angulo'), ('sinh', 'sci', 'f:sinh'), ('cosh', 'sci', 'f:cosh'),
               ('tanh', 'sci', 'f:tanh'), ('π', 'sci', 'c:π'), ('Rand', 'sci', 'c:Rand')]]
# 2nd: o que muda em cada tecla (rótulo, ação)
SEGUNDA = {'f:eˣ': ('yˣ', 'op:yˣ'), 'f:10ˣ': ('2ˣ', 'f:2ˣ'), 'f:ln': ('logᵧ', 'op:logy'),
           'f:log10': ('log₂', 'f:log2'), 'f:sin': ('sin⁻¹', 'f:asin'), 'f:cos': ('cos⁻¹', 'f:acos'),
           'f:tan': ('tan⁻¹', 'f:atan'), 'f:sinh': ('sinh⁻¹', 'f:asinh'), 'f:cosh': ('cosh⁻¹', 'f:acosh'),
           'f:tanh': ('tanh⁻¹', 'f:atanh')}
PROGRAMADOR = [[('AND', 'sci', 'op:AND'), ('OR', 'sci', 'op:OR'), ('D', 'num', 'd:D'), ('E', 'num', 'd:E'),
                ('F', 'num', 'd:F'), ('AC', 'fun', 'apagar'), ('⌫', 'fun', 'voltar')],
               [('NOR', 'sci', 'op:NOR'), ('XOR', 'sci', 'op:XOR'), ('A', 'num', 'd:A'), ('B', 'num', 'd:B'),
                ('C', 'num', 'd:C'), ('RoL', 'sci', 'f:RoL'), ('RoR', 'sci', 'f:RoR')],
               [('<<', 'sci', 'f:<<'), ('>>', 'sci', 'f:>>'), ('7', 'num', 'd:7'), ('8', 'num', 'd:8'),
                ('9', 'num', 'd:9'), ("2's", 'sci', "f:2's"), ("1's", 'sci', "f:1's")],
               [('X<<Y', 'sci', 'op:X<<Y'), ('X>>Y', 'sci', 'op:X>>Y'), ('4', 'num', 'd:4'), ('5', 'num', 'd:5'),
                ('6', 'num', 'd:6'), ('÷', 'op', 'op:÷'), ('×', 'op', 'op:×')],
               [('byte flip', 'sci', 'f:byte'), ('word flip', 'sci', 'f:word'), ('1', 'num', 'd:1'),
                ('2', 'num', 'd:2'), ('3', 'num', 'd:3'), ('−', 'op', 'op:−'), ('+', 'op', 'op:+')],
               [('calc', 'num', 'menu'), ('(', 'sci', 'abre'), (')', 'sci', 'fecha'), ('0', 'num', 'd:0'),
                ('FF', 'num', 'ff'), ('00', 'num', '00'), ('=', 'op', 'igual')]]
MODOS = [('basica', 'Básica', 'Ctrl+1'), ('cientifica', 'Científica', 'Ctrl+2'), ('programador', 'Programador', 'Ctrl+3')]


class Calculadora(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(NOME)
        self.motor = M.Motor()
        self.cfg = self._ler_cfg()
        self.motor.historico = self._ler_historico()
        self.motor.ao_historico = self._novo_historico
        self.motor.milhar = self.cfg.get('milhar', True)
        self.motor.casas = self.cfg.get('casas')
        self.motor.graus = self.cfg.get('graus', True)
        self.motor.base = self.cfg.get('base', 10)
        self.motor.bits = self.cfg.get('bits', 64)
        self.caractere = self.cfg.get('caractere', 'ascii')
        self.teclas = []
        self.escuro = None
        self.modo = None
        central = QWidget()
        central.setObjectName('central')
        central.setAttribute(Qt.WA_StyledBackground, True)
        central.setFocusPolicy(Qt.StrongFocus)
        self.setCentralWidget(central)
        self.setFocusProxy(central)
        fora = QHBoxLayout(central)
        fora.setContentsMargins(0, 0, 0, 0)
        fora.setSpacing(0)
        corpo = QWidget()
        self.corpo = QVBoxLayout(corpo)
        self.corpo.setContentsMargins(0, 0, 0, 0)
        self.corpo.setSpacing(0)
        fora.addWidget(corpo)
        self.tela = Tela(self)
        self.corpo.addWidget(self.tela)
        self.conversor = Conversor(self)
        self.conversor.mudou.connect(self.atualizar)
        self.conversor.escolher(*self.cfg.get('conversao', ['Comprimento', 'Quilômetros', 'Milhas']))
        self.conversor.setVisible(self.cfg.get('converter', False))
        self.corpo.addWidget(self.conversor)
        # Programador: bases, palavra, caractere e bits
        self.prog = QWidget()
        pv = QVBoxLayout(self.prog)
        pv.setContentsMargins(12, 0, 12, 4)
        pv.setSpacing(4)
        h = QHBoxLayout()
        self.seg_car = Segmentos([('ascii', 'ASCII'), ('unicode', 'Unicode')], self.caractere)
        self.seg_bits = Segmentos([(8, '8'), (16, '16'), (32, '32'), (64, '64')], self.motor.bits)
        self.seg_base = Segmentos([(8, '8'), (10, '10'), (16, '16')], self.motor.base)
        self.seg_car.setToolTip('Mostrar o número como caractere')
        self.seg_bits.setToolTip('Tamanho da palavra, em bits')
        self.seg_base.setToolTip('Base: octal, decimal ou hexadecimal')
        h.addWidget(self.seg_car)
        h.addStretch(1)
        h.addWidget(self.seg_bits)
        h.addSpacing(8)
        h.addWidget(self.seg_base)
        pv.addLayout(h)
        self.bits = Bits()
        self.bits.trocado.connect(lambda n: (self.motor.trocar_bit(n), self.atualizar()))
        pv.addWidget(self.bits)
        self.seg_car.escolhido.connect(self._caractere)
        self.seg_bits.escolhido.connect(lambda b: (self.motor.definir_bits(b), self.atualizar()))
        self.seg_base.escolhido.connect(lambda b: (self.motor.definir_base(b), self.atualizar()))
        self.corpo.addWidget(self.prog)
        self.grade = QWidget()
        self.corpo.addWidget(self.grade)
        # histórico
        self.lateral = QWidget()
        self.lateral.setObjectName('lateral')
        self.lateral.setAttribute(Qt.WA_StyledBackground, True)
        lv = QVBoxLayout(self.lateral)
        lv.setContentsMargins(0, 8, 0, 8)
        lv.setSpacing(4)
        t = QLabel('Histórico')
        t.setObjectName('titulo')
        lv.addWidget(t)
        self.lista = QListWidget()
        self.lista.setObjectName('historico')
        self.lista.setFocusPolicy(Qt.NoFocus)
        self.lista.setWordWrap(True)
        self.lista.itemClicked.connect(self._usar_historico)
        lv.addWidget(self.lista, 1)
        self.b_limpar = QPushButton('Limpar')
        self.b_limpar.setObjectName('limpar')
        self.b_limpar.setFocusPolicy(Qt.NoFocus)
        self.b_limpar.clicked.connect(self.limpar_historico)
        lv.addWidget(self.b_limpar, 0, Qt.AlignHCenter)
        self.lateral.setFixedWidth(230)
        for w in (self.conversor.categoria, self.conversor.de, self.conversor.para, self.conversor.trocar,
                  self.lista, self.b_limpar):
            w.setFocusPolicy(Qt.NoFocus)
        self.lateral.setVisible(self.cfg.get('historico', False))
        fora.addWidget(self.lateral)
        self._encher_historico()
        self._menus()
        self.modo = None
        self.definir_modo(self.cfg.get('modo', 'basica'), salvar=False)
        self._aparencia()
        if self.cfg.get('pos'):
            x, y = self.cfg['pos']
            scr = QApplication.screenAt(QPoint(x + 20, y + 20))
            if scr is not None:
                self.move(x, y)
        # Seguir o modo claro/escuro do sistema
        self.vigia = QFileSystemWatcher(self)
        self._vigiar()
        self.vigia.fileChanged.connect(lambda *_: (self._vigiar(), QTimer.singleShot(150, self._aparencia)))
        self.vigia.directoryChanged.connect(lambda *_: (self._vigiar(), QTimer.singleShot(150, self._aparencia)))

    # ---------- configuração
    def _ler_cfg(self):
        try:
            with open(CONFIG, encoding='utf-8') as f:
                d = json.load(f)
                return d if isinstance(d, dict) else {}
        except (OSError, ValueError):
            return {}

    def salvar_cfg(self):
        c = self.cfg
        c.update(modo=self.modo, milhar=self.motor.milhar, casas=self.motor.casas, graus=self.motor.graus,
                 base=self.motor.base, bits=self.motor.bits, caractere=self.caractere,
                 converter=self.conversor.isVisibleTo(self), conversao=list(self.conversor.estado()),
                 historico=self.lateral.isVisibleTo(self), pos=[self.x(), self.y()])
        try:
            os.makedirs(os.path.dirname(CONFIG), exist_ok=True)
            tmp = CONFIG + '.tmp'
            with open(tmp, 'w', encoding='utf-8') as f:
                json.dump(c, f, ensure_ascii=False, indent=1)
            os.replace(tmp, CONFIG)
        except OSError:
            pass

    @staticmethod
    def _arq_historico():
        base = os.environ.get('XDG_DATA_HOME') or os.path.expanduser('~/.local/share')
        return os.path.join(base, 'macbook-calculadora', 'historico.json')

    def _ler_historico(self):
        try:
            with open(self._arq_historico(), encoding='utf-8') as f:
                itens = json.load(f)
        except (OSError, ValueError):
            return []
        r = []
        for i in itens if isinstance(itens, list) else []:
            try:
                v = int(i['v']) if i.get('modo') == 'programador' else M.Decimal(i['v'])
                r.append({'e': i['e'], 'v': v, 'modo': i.get('modo', 'basica'), 'base': i.get('base', 10)})
            except (KeyError, ValueError, TypeError, ArithmeticError):
                continue
        return r[-100:]

    def _gravar_historico(self):
        p = self._arq_historico()
        try:
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p + '.tmp', 'w', encoding='utf-8') as f:
                json.dump([dict(i, v=str(i['v'])) for i in self.motor.historico], f, ensure_ascii=False)
            os.replace(p + '.tmp', p)
        except OSError:
            pass

    def _vigiar(self):
        d = os.path.dirname(APARENCIA)
        for p in (APARENCIA, d):
            if os.path.exists(p) and p not in self.vigia.files() + self.vigia.directories():
                self.vigia.addPath(p)

    # ---------- aparência
    def _aparencia(self):
        escuro = tema_escuro()
        if escuro == self.escuro:
            return
        self.escuro = escuro
        c = Cores(escuro)
        QApplication.instance().setPalette(paleta(escuro))
        for w in [self.tela, self.bits, self.seg_bits, self.seg_base, self.seg_car] + self.teclas:
            w.cores = c
            w.update()
        hx = lambda q: q.name()       # noqa: E731
        self.setStyleSheet(f"""
            QMainWindow, QWidget#central {{ background: {hx(c.fundo)}; }}
            QWidget#lateral {{ background: {hx(c.lateral)}; border-left: 1px solid {'#000' if escuro else '#d0d0d4'}; }}
            QLabel#titulo {{ color: {hx(c.sub)}; font-size: 11px; font-weight: 600; padding-left: 12px; }}
            QListWidget#historico {{ background: transparent; border: none; outline: none; color: {hx(c.texto)}; }}
            QListWidget#historico::item {{ padding: 6px 12px; border-bottom: 1px solid {c.linha.name(QColor.HexArgb)}; }}
            QListWidget#historico::item:hover {{ background: {'#333336' if escuro else '#d6d6da'}; }}
            QPushButton#limpar {{ background: {hx(c.fun)}; color: {hx(c.texto)}; border: none; border-radius: 6px;
                                  padding: 3px 14px; font-size: 12px; }}
            QLabel {{ color: {hx(c.sub)}; font-size: 12px; }}
            QComboBox {{ background: {hx(c.sci)}; color: {hx(c.texto)}; border: none; border-radius: 5px;
                         padding: 2px 8px; min-height: 18px; }}
            QComboBox QAbstractItemView {{ background: {'#2c2c2e' if escuro else '#ffffff'}; color: {hx(c.texto)};
                                           selection-background-color: #0a84ff; }}
            QPushButton {{ background: {hx(c.sci)}; color: {hx(c.texto)}; border: none; border-radius: 5px; padding: 2px; }}
        """)
        self.conversor.resultado.setStyleSheet(f'color: {hx(c.texto)}; font-size: 20px; font-weight: 300;')
        self._encher_historico()
        self.update()

    def changeEvent(self, e):
        from PyQt5.QtCore import QEvent
        if e.type() == QEvent.ApplicationPaletteChange and not getattr(self, '_pintando', False):
            # o tema do KDE trocou a paleta: refaz a nossa se o modo mudou
            self._pintando = True
            esc, self.escuro = self.escuro, None
            self._aparencia() if tema_escuro() != esc else setattr(self, 'escuro', esc)
            self._pintando = False
        super().changeEvent(e)

    # ---------- teclado de botões
    def _montar_grade(self):
        for t in self.teclas:
            t.hide()
            t.deleteLater()
        self.teclas = []
        modo = self.modo
        if modo == 'basica':
            linhas, d, w, gap = BASICA, 56, 56, 10
            cols = 4
        elif modo == 'cientifica':
            linhas = [a + b for a, b in zip(CIENTIFICA, BASICA)]
            d, w, gap = 42, 56, 8
            cols = 10
        else:
            linhas, d, w, gap = PROGRAMADOR, 42, 62, 8
            cols = 7
        margem = 14
        larg = margem * 2 + cols * w + (cols - 1) * gap
        alt = margem + len(linhas) * d + (len(linhas) - 1) * gap + margem
        self.grade.setFixedSize(larg, alt)
        for i, linha in enumerate(linhas):
            for j, (rot, tipo, acao) in enumerate(linha):
                t = Tecla(rot, tipo, None, self.grade)
                t.chave = t.chave_original = acao
                t.rotulo_original = rot
                t.acao = (lambda a=acao, tt=t: self.apertar(a, tt))
                t.setGeometry(margem + j * (w + gap), margem + i * (d + gap), w, d)
                t.cores = Cores(bool(self.escuro))
                t.show()
                self.teclas.append(t)
        self.tela.maior = 46 if modo == 'basica' else 50
        self.tela.setFixedHeight(104 if modo != 'programador' else 112)

    def tecla(self, chave):
        for t in self.teclas:
            if t.chave == chave or t.chave_original == chave:
                return t
        return None

    def apertar(self, acao, tecla=None):
        m = self.motor
        if acao == 'menu':
            self.menu_modos(tecla)
            return
        tipo, _, arg = acao.partition(':')
        if tipo == 'd':
            m.digito(arg)
        elif acao == 'virgula':
            m.virgula()
        elif tipo == 'op':
            m.operador(arg)
        elif acao == 'igual':
            m.igual()
        elif acao == 'apagar':
            if self.tecla('apagar') and self.tecla('apagar').rotulo == 'AC':
                m.limpar_tudo()
            else:
                m.apagar()
        elif acao == 'limpar':
            m.limpar_entrada()
        elif acao == 'voltar':
            m.apagar()
        elif acao == 'sinal':
            m.trocar_sinal()
        elif acao == 'pct':
            m.porcentagem()
        elif tipo == 'f':
            m.funcao(arg)
            if m.segunda and self.modo == 'cientifica':
                m.segunda = False
                self._rotulos_segunda()
        elif tipo == 'c':
            m.constante(arg)
        elif acao == 'abre':
            m.abre()
        elif acao == 'fecha':
            m.fecha()
        elif acao == 'mc':
            m.memoria_limpar()
        elif acao == 'm+':
            m.memoria_somar(1)
        elif acao == 'm-':
            m.memoria_somar(-1)
        elif acao == 'mr':
            m.memoria_ler()
        elif acao == 'segunda':
            m.segunda = not m.segunda
            self._rotulos_segunda()
        elif acao == 'angulo':
            m.graus = not m.graus
            self.salvar_cfg()
        elif acao in ('ff', '00'):
            for _ in range(2):
                m.digito('F' if acao == 'ff' else '0')
        self.atualizar()

    def _rotulos_segunda(self):
        for t in self.teclas:
            if t.chave_original in SEGUNDA:
                rot, ac = SEGUNDA[t.chave_original] if self.motor.segunda else (t.rotulo_original, t.chave_original)
                t.chave = ac
                t.acao = (lambda a=ac, tt=t: self.apertar(a, tt))
                t.definir(rot)

    def menu_modos(self, tecla=None):
        m = macmenu.Menu('', self) if macmenu else QMenu(self)
        for k, nome, at in MODOS:
            a = QAction(nome + (f'\t{macmenu.atalho(at)}' if macmenu else ''), m)
            a.setCheckable(True)
            a.setChecked(k == self.modo)
            a.triggered.connect(lambda _=False, k=k: self.definir_modo(k))
            m.addAction(a)
        m.addSeparator()
        a = QAction('Converter', m)
        a.setCheckable(True)
        a.setChecked(self.conversor.isVisibleTo(self))
        a.setEnabled(self.modo != 'programador')
        a.triggered.connect(self.alternar_conversor)
        m.addAction(a)
        if tecla is not None:
            m.popup(tecla.mapToGlobal(tecla.rect().bottomLeft()))
        self._menu_modos = m
        return m

    # ---------- modos
    def definir_modo(self, modo, salvar=True):
        if modo not in ('basica', 'cientifica', 'programador'):
            modo = 'basica'
        self.motor.definir_modo(modo)
        self.modo = modo
        self.prog.setVisible(modo == 'programador')
        self.conversor.setVisible(self.cfg.get('converter', False) and modo != 'programador')
        self._montar_grade()
        for k, a in self.a_modos.items():
            a.setChecked(k == modo)
        self.a_converter.setEnabled(modo != 'programador')
        self.atualizar()
        self._ajustar_tamanho()
        if salvar:
            self.salvar_cfg()

    def _ajustar_tamanho(self):
        """Tamanho fixo pelo conteúdo (como no Mac, a janela não muda de tamanho à mão)."""
        self.centralWidget().layout().invalidate()
        self.corpo.activate()
        self.centralWidget().layout().activate()
        self.setMinimumSize(0, 0)
        self.setMaximumSize(16777215, 16777215)
        self.adjustSize()
        self.setFixedSize(self.sizeHint())

    def alternar_conversor(self):
        v = not self.conversor.isVisibleTo(self)
        self.cfg['converter'] = v
        self.conversor.setVisible(v and self.modo != 'programador')
        self.a_converter.setChecked(v)
        self._ajustar_tamanho()
        self.atualizar()
        self.salvar_cfg()

    def alternar_historico(self):
        v = not self.lateral.isVisibleTo(self)
        self.lateral.setVisible(v)
        self.a_historico.setText('Ocultar Histórico' if v else 'Mostrar Histórico')
        self._ajustar_tamanho()
        self.salvar_cfg()

    def _caractere(self, c):
        self.caractere = c
        self.atualizar()
        self.salvar_cfg()

    # ---------- tela
    def atualizar(self):
        if self.modo is None:
            return
        m = self.motor
        esquerda = ''
        extra = ''
        if self.modo == 'cientifica':
            esquerda = 'Rad' if not m.graus else ''
            if m.memoria != 0:
                esquerda = (esquerda + '  M').strip()
        if self.modo == 'programador':
            v = m.valor() if not m.erro else 0
            self.bits.definir(v, m.bits)
            self.seg_base.definir(m.base)
            self.seg_bits.definir(m.bits)
            extra = self.texto_caractere(v)
            for t in self.teclas:
                if t.chave.startswith('d:'):
                    t.setEnabled(t.chave[2:] in M.DIGITOS_BASE[m.base])
                elif t.chave in ('ff', '00'):
                    t.setEnabled(m.base == 16)
            esquerda = {8: 'Octal', 10: 'Decimal', 16: 'Hexadecimal'}[m.base]
        self.tela.mostrar(m.linha_pequena(), m.linha_grande(), extra, esquerda)
        ap = self.tecla('apagar')
        if ap:
            ap.definir('AC' if self.modo == 'programador' else m.rotulo_apagar())
        pend = m.op_pendente()
        for t in self.teclas:
            if t.tipo == 'op' and t.chave.startswith('op:'):
                t.ativa = t.chave[3:] == pend
                t.update()
            elif t.chave == 'segunda':
                t.ativa = m.segunda
                t.update()
            elif t.chave == 'angulo':
                t.definir('Deg' if not m.graus else 'Rad')
            elif t.chave.startswith('op:') and t.tipo == 'sci':
                t.ativa = t.chave[3:] == pend
                t.update()
        if self.conversor.isVisibleTo(self) and self.modo != 'programador':
            cat, de, para = self.conversor.estado()
            try:
                r = M.converter(M.Decimal(m.valor()), cat, de, para) if cat and de and para else None
                self.conversor.resultado.setText(M.formatar(r, m.dec, m.mil, m.milhar, m.casas) if r is not None else '')
            except (ArithmeticError, KeyError, M.Erro):
                self.conversor.resultado.setText('Erro')

    def texto_caractere(self, v):
        u = M.sem_sinal(int(v), self.motor.bits)
        if self.caractere == 'ascii':
            u &= 0xFF
            if 32 <= u < 127:
                return f'ASCII: {chr(u)}'
            return 'ASCII: ' + {0: 'NUL', 9: 'TAB', 10: 'LF', 13: 'CR', 27: 'ESC', 127: 'DEL'}.get(u, '·')
        if u <= 0x10FFFF and not (0xD800 <= u <= 0xDFFF) and u >= 32:
            return f'Unicode: {chr(u)}  U+{u:04X}'
        return f'Unicode: U+{u:04X}' if u <= 0x10FFFF else 'Unicode: —'

    # ---------- histórico
    def _item_historico(self, h):
        m = self.motor
        if h['modo'] == 'programador':
            res = M.em_base(h['v'], h.get('base', 10), 64)
        else:
            res = M.formatar(h['v'], m.dec, m.mil, m.milhar, m.casas)
        it = QListWidgetItem(f"{h['e']}\n= {res}")
        it.setData(Qt.UserRole, h)
        it.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
        return it

    def _encher_historico(self):
        self.lista.clear()
        for h in reversed(self.motor.historico):
            self.lista.addItem(self._item_historico(h))
        self.b_limpar.setEnabled(bool(self.motor.historico))

    def _novo_historico(self, h):
        self.lista.insertItem(0, self._item_historico(h))
        while self.lista.count() > 100:
            self.lista.takeItem(self.lista.count() - 1)
        self.b_limpar.setEnabled(True)
        self._gravar_historico()

    def _usar_historico(self, it):
        h = it.data(Qt.UserRole)
        self.motor.colocar(h['v'])
        self.atualizar()

    def limpar_historico(self):
        self.motor.historico.clear()
        self.lista.clear()
        self.b_limpar.setEnabled(False)
        self._gravar_historico()

    # ---------- área de transferência
    def copiar(self):
        t = self.motor.resultado_texto()
        if t:
            QApplication.clipboard().setText(t)

    def colar(self):
        texto = (QApplication.clipboard().text() or '').strip()
        m = self.motor
        if self.modo == 'programador':
            t = texto.replace(' ', '')
            try:
                if t.lower().startswith('0x'):
                    v = int(t, 16)
                elif t.lower().startswith('0o'):
                    v = int(t, 8)
                else:
                    v = int(t, m.base)
            except ValueError:
                QApplication.beep()
                return
            m.colocar(v)
        else:
            v = M.ler_numero(texto)
            if v is None:
                QApplication.beep()
                return
            m.colocar(v)
        self.atualizar()

    # ---------- menus
    def _menus(self):
        def acao(menu, nome, atalhos, f, marcavel=False):
            a = QAction(nome, self)
            if atalhos:
                a.setShortcuts([QKeySequence(x) for x in (atalhos if isinstance(atalhos, (list, tuple)) else [atalhos])])
            if marcavel:
                a.setCheckable(True)
            a.triggered.connect(lambda *_: f())
            menu.addAction(a)
            self.addAction(a)
            return a
        b = self.menuBar()
        m = b.addMenu('Arquivo')
        acao(m, 'Fechar', 'Ctrl+W', self.close)
        acao(m, 'Sair da Calculadora', 'Ctrl+Q', self.close)
        m = b.addMenu('Editar')
        acao(m, 'Copiar', ['Ctrl+C', 'Ctrl+Insert'], self.copiar)
        acao(m, 'Colar', ['Ctrl+V', 'Shift+Insert'], self.colar)
        m.addSeparator()
        acao(m, 'Limpar Tudo', None, lambda: (self.motor.limpar_tudo(), self.atualizar()))
        m = b.addMenu('Visualizar')
        g = QActionGroup(self)
        self.a_modos = {}
        for k, nome, at in MODOS:
            a = acao(m, nome, at, lambda k=k: self.definir_modo(k), marcavel=True)
            g.addAction(a)
            self.a_modos[k] = a
        m.addSeparator()
        self.a_converter = acao(m, 'Converter', None, self.alternar_conversor, marcavel=True)
        self.a_converter.setChecked(self.cfg.get('converter', False))
        self.a_historico = acao(m, 'Ocultar Histórico' if self.cfg.get('historico') else 'Mostrar Histórico',
                                'Ctrl+Shift+H', self.alternar_historico)
        m.addSeparator()
        a = acao(m, 'Mostrar Separador de Milhar', None,
                 lambda: (setattr(self.motor, 'milhar', not self.motor.milhar), self.atualizar(),
                          self._encher_historico(), self.salvar_cfg()), marcavel=True)
        a.setChecked(self.motor.milhar)
        casas = m.addMenu('Casas Decimais')
        gc = QActionGroup(self)
        for n in [None] + list(range(0, 16)):
            a = QAction('Automático' if n is None else str(n), self)
            a.setCheckable(True)
            a.setChecked(self.motor.casas == n)
            a.triggered.connect(lambda _=False, n=n: (setattr(self.motor, 'casas', n), self.atualizar(),
                                                       self._encher_historico(), self.salvar_cfg()))
            gc.addAction(a)
            casas.addAction(a)
            if n is None:
                casas.addSeparator()
        m = b.addMenu('Janela')
        acao(m, 'Minimizar', 'Ctrl+M', self.showMinimized)
        m.addSeparator()
        acao(m, 'Limpar Histórico', None, self.limpar_historico)

    # ---------- teclado físico
    def keyPressEvent(self, e):
        k, t = e.key(), e.text()
        mods = e.modifiers() & (Qt.ControlModifier | Qt.AltModifier | Qt.MetaModifier)
        if mods:
            return super().keyPressEvent(e)
        m = self.motor
        acao = None
        if k in (Qt.Key_Return, Qt.Key_Enter) or t == '=':
            acao = 'igual'
        elif k == Qt.Key_Escape:
            m.limpar_tudo()
            self.atualizar()
            return
        elif k == Qt.Key_Backspace:
            m.apagar()
            self.atualizar()
            return
        elif k == Qt.Key_Delete:
            m.limpar_entrada()
            self.atualizar()
            return
        elif t and t in '0123456789':
            acao = 'd:' + t
        elif t and self.modo == 'programador' and t.upper() in 'ABCDEF':
            acao = 'd:' + t.upper()
        elif t in (',', '.') and t:
            acao = 'virgula'
        elif t in ('+', '-', '*', '/', 'x', 'X', '×', '÷') and t:
            acao = 'op:' + {'+': '+', '-': '−', '*': '×', 'x': '×', 'X': '×', '×': '×', '/': '÷', '÷': '÷'}[t]
        elif t == '^' and self.modo == 'cientifica':
            acao = 'op:^'
        elif t == '%' and self.modo != 'programador':
            acao = 'pct'
        elif t == '(' and self.modo != 'basica':
            acao = 'abre'
        elif t == ')' and self.modo != 'basica':
            acao = 'fecha'
        elif t == '&' and self.modo == 'programador':
            acao = 'op:AND'
        elif t == '|' and self.modo == 'programador':
            acao = 'op:OR'
        elif t == '<' and self.modo == 'programador':
            acao = 'op:X<<Y'
        elif t == '>' and self.modo == 'programador':
            acao = 'op:X>>Y'
        if acao is None:
            return super().keyPressEvent(e)
        tecla = self.tecla(acao)
        if tecla:
            tecla.setDown(True)
            QTimer.singleShot(90, lambda: tecla.setDown(False) if not tecla.isHidden() else None)
        self.apertar(acao)

    def closeEvent(self, e):
        self.salvar_cfg()
        self._gravar_historico()
        super().closeEvent(e)


def main():
    if '--version' in sys.argv:
        print(f'macbook-calculadora {__version__}')
        return
    for k, v in (('XDG_CURRENT_DESKTOP', 'KDE'), ('KDE_FULL_SESSION', 'true'), ('KDE_SESSION_VERSION', '5')):
        os.environ.setdefault(k, v)
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    app = QApplication(sys.argv)
    if macmenu:
        macmenu.instalar(app)
    app.setApplicationName(NOME)
    app.setDesktopFileName('macbook-calculadora')
    app.setWindowIcon(QIcon.fromTheme('accessories-calculator'))
    j = Calculadora()
    for a in sys.argv[1:]:
        if a in ('--basica', '--cientifica', '--programador'):
            j.definir_modo(a[2:])
        elif a == '--historico' and not j.lateral.isVisibleTo(j):
            j.alternar_historico()
        elif a == '--converter' and not j.conversor.isVisibleTo(j):
            j.alternar_conversor()
    j.show()
    j.centralWidget().setFocus()
    if shutil.which('wmctrl'):
        QTimer.singleShot(250, lambda: subprocess.call(['wmctrl', '-ia', hex(int(j.winId()))], stderr=subprocess.DEVNULL))
    sys.exit(app.exec_())


if __name__ == '__main__':
    main()
