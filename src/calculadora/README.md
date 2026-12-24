# Calculadora

A Calculadora do macOS Sequoia, feita para o Pomar OS (PyQt5). Substitui o KCalc, que continua instalado como
reserva (fora da Colheita e da Dock).

## O que tem
- **Básica (⌘1)**, **Científica (⌘2)** e **Programador (⌘3)**; o botão da calculadora, embaixo à esquerda, abre o
  menu de modos e o **Converter**, como no Sequoia.
- A conta aparece enquanto é digitada (`2+3×4`) e resolve com precedência; depois do `=` ela sobe para a linha de
  cima e o resultado fica grande. `=` de novo repete a última operação. `⌫` apaga enquanto se digita; `AC` limpa.
- `%` como no Mac (`50 + 10 %` = 55), `±`, números longos encolhem na tela; notação científica para os enormes.
- Científica: `( )`, `mc m+ m- mr`, `2nd` (inversas, hiperbólicas inversas, yˣ, 2ˣ, logᵧ, log₂), `Rad/Deg`, `x² x³ xʸ
  eˣ 10ˣ ¹/x √ ∛ ʸ√x ln log₁₀ x! sin cos tan sinh cosh tanh e π EE Rand`.
- Programador: bases 8/10/16, palavras de 8/16/32/64 bits (complemento de 2), a fileira de bits clicáveis,
  `AND OR NOR XOR << >> X<<Y X>>Y RoL RoR 2's 1's byte flip word flip`, `A–F`, `FF`, `00`, ASCII/Unicode.
- **Histórico** (⇧⌘H) na lateral, guardado entre as aberturas; clicar reaproveita o resultado.
- **Conversões**: Comprimento, Massa, Temperatura, Volume, Área, Velocidade, Tempo, Dados, Energia, Pressão e
  Ângulo. Moeda aparece desativada (precisaria de cotação pela internet).
- Teclado: números, `+ - * / ^ % ( )`, Enter ou `=`, Esc (AC), ⌫, Delete (limpa o número); no Programador `a–f`,
  `&`, `|`, `<`, `>`. ⌘C copia o resultado; ⌘V cola um número (`1.234,56`, `1,234.56`, `0xFF`...).
- Números em pt-BR (`1.234,56`), com Visualizar ▸ Mostrar Separador de Milhar e Casas Decimais. Contas exatas com
  `Decimal` (0,1 + 0,2 = 0,3).
- Janela de tamanho fixo em cada modo; lembra o modo, o lugar, o histórico e a conversão. Claro/escuro seguem o
  sistema (`~/.config/macbook-aparencia`) na hora.

## Arquivos
- `calculadora.py` → `/usr/local/bin/macbook-calculadora` (janela, teclas desenhadas, menus)
- `motor.py` → `/usr/local/share/pomar/calculadora/motor.py` (contas, formatação, conversões; sem Qt)
- `macbook-calculadora.desktop`, `instalar.sh` (root: `instalar.sh <usuário>`, `--remover <usuário>`)
- `teste_calculadora.py`: `python3 teste_calculadora.py [/usr/local/bin/macbook-calculadora]` (offscreen)

Opções: `--basica`, `--cientifica`, `--programador`, `--historico`, `--converter`, `--version`.
Configuração: `~/.config/macbook-calculadora.json`; histórico: `~/.local/share/macbook-calculadora/historico.json`.
