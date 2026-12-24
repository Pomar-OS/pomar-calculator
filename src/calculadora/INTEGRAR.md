# Integrar: Calculadora (no lugar do KCalc)

Tudo está em `scripts/remote/arquivos/calculadora/`. Fora desta pasta nada foi alterado.
"Calculadora" é o nome do próprio macOS em português: vale para as duas marcas (pomar e apple), sem chave no
pacote de marca. O KCalc continua instalado (40-desktop), só sai da Colheita e da Dock.

## 1. Instalação (75-macos.sh)

Depois de instalar os apps do macOS (antes do bloco "7) Aplica agora na sessão aberta"):

```bash
# Calculadora (estilo macOS) no lugar do KCalc, que fica de reserva (NoDisplay); a Dock troca o item
bash "$ARQ/calculadora/instalar.sh" "$DESKTOP_USER" || aviso "Calculadora do Pomar não instalada (fica o KCalc)"
```

No bloco `--remover`:

```bash
  bash "$ARQ/calculadora/instalar.sh" --remover "$DESKTOP_USER" || true
```

Sem pacote novo: só `python3-pyqt5` (já instalado). O `instalar.sh` já roda o `py_compile`.

## 2. Dock padrão e Colheita (fora desta pasta; não editei)

`70-usuario.sh`, linha do `for a in arquivos macbook-launchpad ...` da Dock padrão: trocar `org.kde.kcalc` por
`macbook-calculadora`:

```
... libreoffice-startcenter macbook-editor macbook-calculadora org.kde.konsole macbook-loja systemsettings; do
```

`macos/launchpad.py`, lista `PRIMEIRA`: trocar `'org.kde.kcalc.desktop'` por `'macbook-calculadora.desktop'`.
(O KCalc já some da Colheita sozinho: o `instalar.sh` grava a cópia com `NoDisplay=true` em
/usr/local/share/applications/org.kde.kcalc.desktop.)

`central/central.py` (Central de Controle, atalho "Calculadora", linha ~750): o comando passa a ser o nosso:

```python
                             ('calc', 'Calculadora', ['macbook-calculadora']),
```

e o ícone (linha ~275) pode ficar como está (`accessories-calculator` primeiro). Rodar `central/teste_central.py`.

## 3. Testes (85-testes.sh)

Com o `teste_app` que já existe:

```bash
teste_app "Calculadora"          calculadora/teste_calculadora.py /usr/local/bin/macbook-calculadora
```

Checagens:

```bash
chk "Calculadora na Dock no lugar do KCalc" "ls $C/plank/dock1/launchers/ | grep -q macbook-calculadora.dockitem && ! ls $C/plank/dock1/launchers/ | grep -q org.kde.kcalc.dockitem"
chk "KCalc fora da Colheita"            "grep -q '^NoDisplay=true' /usr/local/share/applications/org.kde.kcalc.desktop"
```

Nas capturas (`app 43-calculadora kcalc`), trocar por:

```bash
  app 43-calculadora             macbook-calculadora --basica
  app 43b-calculadora-cientifica macbook-calculadora --cientifica
  app 43c-calculadora-programador macbook-calculadora --programador
```

## 4. docs/DECISOES.md

| Data | Decisão | Motivo |
|---|---|---|
| 2026-12-24 | Calculadora própria (`macbook-calculadora`, PyQt5) no lugar do KCalc, que fica instalado como reserva (NoDisplay) | O KCalc não tem o visual nem os modos do Mac. A nossa segue o Sequoia: Básica/Científica/Programador, teclas redondas desenhadas, a conta visível com precedência, histórico lateral (⇧⌘H) e conversões. Contas em `Decimal` (0,1+0,2 = 0,3), números em pt-BR (1.234,56) |
| 2026-12-24 | Conversões sem Moeda | Cotação exige rede e um serviço externo; a categoria aparece desativada "(requer internet)" |
| 2026-12-24 | Programador com sinal (complemento de 2) em 8/16/32/64 bits | Igual ao macOS: 0 − 1 em 8 bits = FF (hex) = −128..127 em decimal |

## 5. scripts/publicar/apps.py

```python
    dict(repo='pomar-calculator', nome='Calculadora', en='Calculator', pagina='calculadora',
         papel='Calculadora', papel_en='Calculator',
         fontes=['calculadora'], bin='macbook-calculadora',
         imagens=['calculadora', 'calculadora-cientifica', 'calculadora-programador'],
         resumo='A calculadora do macOS: Básica, Científica e Programador, com a conta visível, histórico e conversões.',
         resumo_en='The macOS calculator: Basic, Scientific and Programmer, with the expression on screen, history and conversions.',
         itens=['Básica (⌘1), Científica (⌘2) e Programador (⌘3), com as teclas redondas do Mac',
                'A conta aparece enquanto você digita e respeita a precedência (2+3×4 = 14); = de novo repete',
                'Científica: memória, 2nd, graus ou radianos, potências, raízes, logaritmos, trigonometria, x!, EE e Rand',
                'Programador: bases 8, 10 e 16, palavras de 8 a 64 bits, bits clicáveis, AND/OR/XOR/NOR, deslocamentos e ASCII/Unicode',
                'Histórico na lateral (⇧⌘H) e conversões de comprimento, massa, temperatura, volume, área, velocidade, tempo, dados, energia, pressão e ângulo',
                'Números em português (1.234,56) e contas exatas: 0,1 + 0,2 dá 0,3'],
         itens_en=['Basic (⌘1), Scientific (⌘2) and Programmer (⌘3), with the Mac\'s round keys',
                   'The expression shows while you type and follows operator precedence (2+3×4 = 14); pressing = again repeats',
                   'Scientific: memory, 2nd, degrees or radians, powers, roots, logarithms, trigonometry, x!, EE and Rand',
                   'Programmer: bases 8, 10 and 16, 8- to 64-bit words, clickable bits, AND/OR/XOR/NOR, shifts and ASCII/Unicode',
                   'History in a sidebar (⇧⌘H) and conversions for length, mass, temperature, volume, area, speed, time, data, energy, pressure and angle',
                   'Portuguese number format (1.234,56) and exact arithmetic: 0.1 + 0.2 gives 0.3'],
         atalhos=[('⌘1 / ⌘2 / ⌘3', 'Básica / Científica / Programador', 'Basic / Scientific / Programmer'),
                  ('⇧⌘H', 'histórico', 'history'), ('Esc', 'limpar tudo (AC)', 'clear all (AC)'),
                  ('⌫', 'apagar o último dígito', 'delete the last digit'),
                  ('⌘C / ⌘V', 'copiar o resultado / colar um número', 'copy the result / paste a number')]),
```

EQUIVALENCIAS (macOS → Pomar):

| pt | en |
|---|---|
| Calculadora → Calculadora (`macbook-calculadora`) | Calculator → Calculadora (`macbook-calculadora`) |
| Calculadora ▸ Visualizar ▸ Básica/Científica/Programador → os mesmos modos (⌘1/⌘2/⌘3) | Calculator ▸ View ▸ Basic/Scientific/Programmer → the same modes (⌘1/⌘2/⌘3) |
| Calculadora ▸ Converter → Converter (sem Moeda, que precisa de internet) | Calculator ▸ Convert → Converter (no Currency, which needs the internet) |
| Calculadora ▸ Histórico → Mostrar Histórico (⇧⌘H) | Calculator ▸ History → Mostrar Histórico (⇧⌘H) |

Capturas para as páginas: `docs/imagens/calculadora.png` (Básica), `calculadora-cientifica.png` (Científica com
histórico e conversão) e `calculadora-programador.png` — ver as capturas da VM no relatório.
