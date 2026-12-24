🇧🇷 Português · [🇺🇸 English](README.en.md)

# Pomar Calculadora

A calculadora do macOS: Básica, Científica e Programador, com a conta visível, histórico e conversões.

Faz parte do **[Pomar OS](https://github.com/Pomar-OS/pomar-os)**, que dá o jeito do Mac a qualquer computador com Ubuntu 24.04, principalmente aos Macs antigos. O desenvolvimento acontece no `pomar-os`; este repositório é uma cópia sincronizada a cada versão, para quem quer estudar ou reaproveitar só este programa.

![Calculadora](https://raw.githubusercontent.com/Pomar-OS/pomar-os/main/docs/imagens/calculadora.webp)

## O que faz

- Básica (⌘1), Científica (⌘2) e Programador (⌘3), com as teclas redondas do Mac
- A conta aparece enquanto você digita e respeita a precedência (2+3×4 = 14); = de novo repete
- Científica: memória, 2nd, graus ou radianos, potências, raízes, logaritmos, trigonometria, x!, EE e Rand
- Programador: bases 8, 10 e 16, palavras de 8 a 64 bits, bits clicáveis, AND/OR/XOR/NOR, deslocamentos e ASCII/Unicode
- Histórico na lateral (⇧⌘H) e conversões de comprimento, massa, temperatura, volume, área, velocidade, tempo, dados, energia, pressão e ângulo
- Números em português (1.234,56) e contas exatas: 0,1 + 0,2 dá 0,3

## Atalhos

| Atalho | O que faz |
|---|---|
| ⌘1 / ⌘2 / ⌘3 | Básica / Científica / Programador |
| ⇧⌘H | histórico |
| Esc | limpar tudo (AC) |
| ⌫ | apagar o último dígito |
| ⌘C / ⌘V | copiar o resultado / colar um número |

## Usar

O jeito mais simples é instalar o Pomar OS inteiro: veja o [guia de instalação](https://github.com/Pomar-OS/pomar-os/blob/main/docs/INSTALAR.md).

Para estudar ou rodar só este programa num Ubuntu 24.04 com KDE Plasma 5, o código está em `src/` (com `src/comum/`, a biblioteca comum dos apps). As dependências de cada app estão na etapa `75-macos.sh` do pomar-os.

Os nomes que aparecem na tela vêm do pacote de marca (`src/comum/marca.py`).

## Testes

Os arquivos `teste_*.py` rodam sem tela (`QT_QPA_PLATFORM=offscreen`), com dados e serviços falsos.

## Licença e autores

GPL-3.0. Criado por **Alan Grossi** e **Claude** (Anthropic), 2026.

