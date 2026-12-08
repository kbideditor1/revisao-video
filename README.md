# Revisão de Vídeo

Página local para pedir edições em vídeos, no estilo Frame.io, sem conta e sem nuvem.
Quem revisa assiste ao vídeo, para no ponto exato e escreve o que mudar.
Quem edita recebe uma lista organizada por vídeo, tempo e tipo de ajuste.

## A ideia

Pedir ajuste por WhatsApp ("lá pelo meio, quando ele fala de metas...") gera retrabalho.
Aqui cada pedido nasce preso a um quadro do vídeo:

1. **Abrir o vídeo** na lista da esquerda (agrupada por pasta; mostra só a versão mais nova, `_v1`, `_v2`...).
2. **Parar no ponto certo**: quadro a quadro, ±1 s, velocidade 0,25× a 2×.
3. **Marcar um ponto ou um trecho** (`I` início, `O` fim).
4. **Escolher o tipo**: Legenda, Corte/ritmo, Gráfico, Imagem/take, Áudio/voz, Texto/fala, Outro.
5. **Escrever o pedido**. Ele é salvo com o tempo, o número do quadro e uma miniatura da cena.

Depois disso:

- Cada pedido aparece como um ponto na barra de tempo. Clicar nele leva direto à cena.
- O editor marca **✓ feito** quando resolve (o ponto fica verde).
- O botão **Copiar pedidos** copia todos os pendentes em texto.
- O arquivo `PEDIDOS.md` é atualizado a cada gravação, pronto para entregar ao editor ou a uma IA.

## Como usar

Precisa só de Python 3 (nenhuma biblioteca extra).

```
python server.py "C:/caminho/dos/renders"
```

Abra http://127.0.0.1:7788 no navegador.
Sem argumento, ele lê a pasta `videos/` ao lado do `server.py`. Porta diferente: `--porta 8000`.

No Windows, dá para dar dois cliques em `Abrir revisao.bat`.

### Atalhos

| Tecla | Ação |
|---|---|
| Espaço | play / pausa |
| ← → | 1 quadro |
| Shift + ← → | 1 segundo |
| I / O | início / fim do trecho |
| C | escrever comentário |
| Ctrl + Enter | salvar comentário |

## Arquivos

| Arquivo | O que é |
|---|---|
| `server.py` | servidor local: lista os vídeos, entrega com seek e grava os comentários |
| `index.html` | a página de revisão |
| `comentarios.json` | todos os pedidos (criado no primeiro uso; cópia `.bak` a cada gravação) |
| `PEDIDOS.md` | lista legível dos pedidos, gerada automaticamente |

O servidor escuta só em `127.0.0.1` (o próprio computador).
Para revisar com outra pessoa, compartilhe a tela ou envie o `PEDIDOS.md`.

## Licença

MIT
