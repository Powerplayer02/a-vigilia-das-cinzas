# 7.1 — sprites refinados e estados visuais

Registro da entrega da arte. O protocolo foi posteriormente ampliado para
300 s×3 por condição e todas as247 regiões; as primeiras tentativas perderam
foco. [Estado atual da medição](sprite-region-gate-2026-11-29.md).
O texto abaixo preserva o plano e o estado da entrega inicial.

Implementação pronta para revisão. **A comparação de desempenho do lote
ainda não foi executada**: o usuário escolheu finalizar código/documentação
e medir depois. A7.0 foi encerrada por
[decisão de escopo](polish-7.0-decision-2026-11-29.md), preservando a
reprovação anterior. O avanço para7.2 depende do guard de lote autorizado,
comparando esta versão à fase6 congelada.

## Conteúdo entregue

- Atlas2048×2048 com42 símbolos,247 regiões, gutters extrudados e mipmaps.
  Os três PNGs versionados têm perfis de detalhe1080p/1440p/4K e compartilham
  exatamente o mesmo layout UV.
- Ícones com contorno, sombra, luz no canto superior esquerdo, brilho de borda
  e textura de gravação no tamanho maior. Existem regiões pré-rasterizadas
  de72×72 e144×144 para os usos pequenos/grandes; o selo tem uma região512×512.
- Todos os símbolos têm normal/foco/desabilitado. Botões têm seis desenhos:
  normal, hover, pressionado, desabilitado, foco e variante visual de gamepad.
  Esta última foi verificada por fixture; suporte físico a gamepad continua
  experimental e fora da lista de recursos validados.
- Barras usam gradiente, textura e filete de luz, com cor semântica aplicada
  pelo backend. As opções anteriores de contraste e paletas continuam atuando
  sobre vitalidade/estamina. Não foi acrescentado filtro global de daltonismo.
- As cinco áreas têm símbolos distintos no mapa, mostrados quando descobertas.
  Fogueira e jogador mantêm símbolos próprios. Descoberta e flags não mudaram.
- `data/palette.toml` define cinco temas de cinco tons: fogueira, combate,
  magia, inimigo e chefe. As cores-base anteriores continuam disponíveis;
  sombras e bordas da arte usam os temas. A unificação com áudio/partículas
  da7.3 não é reivindicada por esta entrega.

## Custo e ciclo de vida

A aplicação carrega **uma textura de atlas**, escolhida pela resolução.
Os outros dois perfis ficam no disco. Cada região está no PNG compartilhado;
não há arquivo individual por ícone nem shader por widget. A imagem-base
RGBA ocupa16 MiB; a cadeia de mipmaps soma aproximadamente21,3 MiB em RAM,
antes de qualquer overhead do driver. Isso não é uma medição de VRAM.

Mudar um ícone ou estado atualiza a transformação UV na malha existente.
Geometrias de mesmo tamanho/nine-slice compartilham um cache limitado a256
entradas. Os nove retângulos preservam cantos; o centro transparente das
molduras não é desenhado. Não há varredura de todos os botões por frame:
hover/foco/pressão reagem a eventos; somente pulsos ativos têm timer de90 ms.

O atlas é gerado offline por NumPy, com seed17 e ordenação estável. Não foi
adicionada dependência de Pillow. A sessão normal usa os PNGs versionados.
Com assets ausentes/inválidos, gera-se a reserva procedural no carregamento.
Se faltar um perfil durante um redimensionamento posterior, a imagem já
carregada é conservada, sem regenerar o atlas nesse callback.

O mesmo objeto de textura é preservado ao trocar de perfil, mantendo válidos
os widgets existentes. A imagem candidata é validada antes de substituir a
anterior. Fonte de título/corpo permanece a mesma família `assets/fonts/ui.ttf`;
os glyphs comuns são pré-carregados e retidos sem adicionar um nó de desenho.
Texto de HP/estamina/dicas continua com as proteções de mudança anteriores.

## Verificações

**928 testes locais passaram em42,17 s**: os908 anteriores e20 novos casos.
Os testes anteriores do atlas foram adaptados às regiões variáveis, mantendo
conteúdo, gutter, fallback, mipmaps, nine-slice e atualização incremental.
Dois fixtures que criam o backend sem executar seu construtor receberam o
novo conjunto vazio de timers; suas verificações de barras/fades permanecem.

Os casos novos verificam empacotamento sem sobreposição, estados, perfis
distintos, repetição por seed, cache de tamanhos, mesma geometria/textura em
trocas, ausência de geração após boot, prioridade de desabilitado, retorno
do pressionado ao foco, temas/áreas e rejeição de amostras de desempenho
inválidas ou acima do limite do lote.

| Verificação nativa | Telas | Estouro de texto | Fonte do atlas |
| --- | ---: | ---: | --- |
| 1920×1080 | 27 | 0 | PNG1080p |
| 2560×1440 | 27 | 0 | PNG1440p |
| 3840×2160 | 27 | 0 | PNG4K |
| Assets vazios,2560×1440 | 27 | 0 | Reserva procedural |

São108 capturas de fixtures de apresentação com save/preferências temporários,
incluindo menus, classes, opções, inventário, mapa, HUD, chefe, acessibilidade
e galeria dos seis estados. Cada tela apresentou ao menos dois tipos de
sprite. Os estados não criam novas malhas. Isso não é um playthrough humano
nem uma medição de desempenho. A inspeção visual foi feita no atlas e nas
capturas da galeria/HUD; os testes de bounds não certificam percepção humana.

O passo fixo de `Game` permanece idêntico por comparação de AST à fase6.
Não houve alteração em dano, stats, inimigos, chefes, parry, persistência,
áudio, regra da fogueira ou controles de gameplay.

## Referência e plano do lote

A fase6 foi congelada antes das alterações: commit
`2efb7a5d92445b4a91a4562aa33f82a17d54ae71`, em
`artifacts/polish-7.1-2026-11-29/phase6-frozen`.
Os128 arquivos de `src/data/main.py` correspondem ao checkpoint, normalizando
somente CRLF/LF. SHA-256 normalizado:
`a08d78582e882881fbf7c5e147e46d13fac4d76266753226e16c6e01af4b31c8`.
Os assets, incluindo caches de áudio e o atlas antigo, foram copiados antes
da geração da nova arte. Não foram apontados ao diretório mutável da candidata.

`tools/sprite_qa.py` prepara sete execuções sequenciais,1280×720, seed37,
áudio ligado, chefe final/fase3 e20 comuns:

1. Fase6 e candidata: gameplay uncapped,60 s cada,500 partículas.
2. Fase6 e candidata: galeria uncapped,60 s cada,500 partículas.
3. Candidata: gameplay e galeria com cap60,60 s cada.
4. Candidata:120 s,2.000 partículas, seis famílias, catálogo de animações,
   seis dicas e até oito rótulos.

Cada caso tem5 s de warmup. A galeria usa o mesmo catálogo de42 nomes,
24/42 pixels e seis botões nos dois lados; os seis símbolos novos usam o
placeholder antigo no controle. A simulação fica pausada nessa cena.
O helper não envia comandos de ação aos atores. O metadata registra essa
diferença de conteúdo para que não pareça que a fase6 já tinha os novos ícones.

O harness compartilhado usa os contadores diretos habituais de animação,
sem PStats/cProfile/hooks de cauda. Fecha a rodada como inválida se houver
perda de foco, minimização ou interrupção. As sondas offscreen curtas dos
dois lados apenas validaram o helper e têm `eligible_fps_baseline=false`.

Sem `--run`, este comando confere a referência e imprime o plano, sem janela:

```powershell
.venv/Scripts/python.exe tools/sprite_qa.py --baseline-root artifacts/polish-7.1-2026-11-29/phase6-frozen --output artifacts/polish-7.1-2026-11-29/batch-01
```

Acrescentar `--run` quando houver aproximadamente10 minutos sem outro jogo
e com as janelas selecionadas. A pasta de saída deve ser nova; evidências
anteriores nunca são sobrescritas.

O gate aplica p95 do lote até+1,5 ms contra a fase6 em gameplay/galeria,
galeria com p95 até o de gameplay, mediana capped até16,7 ms, pelo menos
59,5 FPS nos controles capped, além de cobertura/estresse. Reporta deltas
de mediana sem convertê-los em custo de um ícone isolado. A precisão de
0,05 ms por sprite individual não foi demonstrada por esta sessão.

**Nenhum desses resultados de desempenho foi preenchido por estimativa.**
O guard ainda não passou nem reprovou: falta executar. O limite histórico
da fase3 e o par anterior de+1,3283 ms ficam preservados separadamente.
O aceite final da7.4 seguirá o protocolo solicitado de300 s×3 por condição;
aprovar este lote não será apresentado como certificação de release.

[Evidências estruturadas e hashes](sprites-refinement-2026-11-29.json).
O save jogável conserva o SHA-256
`f0b24f3a502357b263055447fe0c4942efe55a66fd4e78ec826ed5974cc198c6`.
