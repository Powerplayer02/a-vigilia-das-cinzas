# 7.1 — protocolo longo de247 regiões, tentativas inválidas por foco

**Resultado atual:0 de6 capturas válidas;0 de3 pares válidos.** Não existe
delta de p95 aceito. A7.2 continua bloqueada pelo gate. A entrega da arte7.1
permanece disponível; esta sessão não demonstrou regressão nem aprovação de
desempenho desse lote.

O usuário solicitou300 s×3 por versão, na mesma cena de menu completo,
uncapped e sem PStats. Isso são30 minutos de coleta para as duas condições,
mais warmup/carregamentos. Após uma tentativa inválida, a disponibilidade foi
reduzida a um par de10 minutos. A repetição também perdeu foco antes dos300 s;
nenhum outro teste de GPU foi iniciado após encerrar essa janela de uso.

## Cobertura da cena

A galeria anterior mostrava42 símbolos em dois tamanhos e seis botões. Ela
não mostrava todas as247 variantes simultaneamente. A nova fixture`all247-v1`
desenha cada chave nome/tamanho/estado em uma grade fixa de19 colunas,
com seis botões adicionais. Todos os quads e suas legendas ficam dentro de1280×720.
Nenhuma região é percorrida/ciclada durante a coleta: todas ficam presentes.

| Prova nativa, sem valor de FPS | Fase6 | 7.1 |
| --- | ---: | ---: |
| Instâncias de regiões visíveis | 247 | 247 |
| Regiões UV distintas disponíveis | 36 | 247 |
| Texturas de atlas vinculadas aos quads | 1 | 1 |
| Imagem-base em RAM | 4 MiB | 16 MiB |
| Buffers de geometria distintos nos247 quads | 247 | 2 |
| Mesmas malhas entre criação e verificação final | sim | sim |
| Regiões fora do viewport | 0 | 0 |

A referência recebe as mesmas posições, dimensões e quantidades. Estados
que não existiam usam a arte antiga; seis símbolos novos usam seu placeholder.
Isso é registrado no metadata, sem inventar assets retroativos para a fase6.
A7.1 usa apenas o perfil1080p nessa resolução. Os outros dois PNGs não são
carregados simultaneamente por essa cena.

Regiões de atlas não são texturas individuais. Trocar uma região reaproveita
geometria, mas isso tampouco significa que toda a UI seja um único draw call.
As contagens de buffers/texturas acima não são medições de draw calls do driver.
O campo de mipmaps em RAM nos JSONs não é um inventário dos níveis residentes
na GPU; ele não foi usado para comparar qualidade/custo entre os motores.

## Protocolo predefinido

- Fase6 congelada no commit`2efb7a5d92445b4a91a4562aa33f82a17d54ae71`.
  Produção7.1 no commit`627cedc0a805c584c08451a8ffeee5a6d72e53dc`.
  Ambos são conferidos contra Git antes da execução. Produção/assets não mudaram.
- Mesmos helpers,1280×720, seed37, áudio ligado,500 partículas, chefe final
  e20 comuns na cena subjacente pausada. GC normal, VSync desligado, cap0.
- 300 s por captura, três capturas por condição. Ordem AB/BA/AB: fase6/7.1,
  7.1/fase6, fase6/7.1. O warmup atual é15 s por processo.
- Somente os intervalos de frame por`perf_counter`; sem PStats, cProfile,
  `tail_diagnostics` ou wrappers de tempo de animação nesta rodada longa.
- Resumo primário registrado antes da coleta: mediana dos três p95 da7.1
  menos mediana dos três p95 da fase6. Mostrar também cada captura, os três
  deltas pareados e a dispersão observada. Não assumir ruído fixo de0,3–0,5 ms.
- Primário até+1,5 ms libera o gate de menu da7.2; acima disso, isolar e
  corrigir antes da integração seguinte. Isso não certifica o release da7.4.

O comparador exige as seis capturas, verifica os300 s e os dados brutos,
recalcula mediana/p95, confere as247 chaves visíveis, uma textura vinculada,
mesmos meshes, mesma build em cada condição e configurações equivalentes.
Recusa cap, VSync, instrumentação extra, perda de foco, minimização ou dados
incompletos. Não declara equivalência estatística só porque o delta passou.

## Tentativas preservadas

| Tentativa | Condição iniciada | Duração registrada | Frames | Frames sem foco | Minimizações | Uso no gate |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| `long-regions-01` | Fase6, repetição1 | 300,001 s | 31.367 | 24.230 | 0 | inválida |
| `long-regions-pair1-02` | Fase6, repetição1 | 276,939346 s | 28.696 | 1, detecção inicial | 0 | inválida/incompleta |

A primeira versão do executor detectou a perda de foco no fim dos300 s e
parou antes da candidata. Acrescentamos`--abort-on-focus-loss`: a segunda
tentativa foi encerrada assim que a janela perdeu foco, aos4min37s. O arquivo
parcial tem`valid_sample=false` e`eligible_fps_baseline=false`; não é aparado,
completado por interpolação ou misturado com outra tentativa.

O primeiro JSON tem`eligible_fps_baseline=true` porque o instrumento era
elegível, mas`valid_sample=false` pelo foco. Elegibilidade de instrumentação
não substitui validade da amostra; o gate exige ambas. Seu p95 não entra em
nenhum delta aceito. Nenhuma captura de desempenho da candidata foi iniciada.

Esses registros não identificam qual aplicativo recebeu o foco. Um helper
adicionado depois das tentativas passará a registrar, somente numa rejeição,
PID/nome do processo em primeiro plano e se pertence ao benchmark. Não lê
títulos, caminhos completos nem entrada do teclado. Não se atribuiu causa a
um aplicativo por suposição, nem se relaxou o requisito de foco.

O próximo teste também mostrará nome da captura e segundos decorridos no
título da própria janela, atualizado uma vez por segundo nos dois lados do
controle. Não acrescenta texto à cena de247 regiões. Assim é possível acompanhar
o andamento sem selecionar o chat; isso não é uma alegação de que a origem
da perda de foco tenha sido corrigida.

Os dois conjuntos de helpers usados foram reconstruídos e conferidos pelos
SHA-256 gravados antes das capturas. Os arquivos brutos e logs permanecem
intactos. O arquivo local`long-region-attempts-evidence.zip` inclui as provas
nativas e os helpers verificados; seu hash está no JSON deste relatório.

## Verificação e preparação paralela

939 testes locais passaram em46,24 s, preservando os928 anteriores. Os11 novos
casos cobrem o protocolo longo, resumos brutos, repetições/ordem, cobertura
de247 regiões, rejeição de foco/cap/duração e metadata limitado de foco.
As provas nativas conferiram as duas versões, inclusive visibilidade/bounds,
compartilhamento de textura e identidade de malhas. Isso é QA de correção,
sem valor de aceite de FPS.

O rascunho da7.2 cobre hierarquia das dez telas, grid, foco, feedback, três
dicas novas, histórico por personagem e quatro paletas propostas:
[design sem integração](../design/interface-7.2-draft.md).
Nenhum dado em`data/palette.toml`, código de UI de produção, save ou regra
de combate foi alterado durante esta coleta.

## Retomada

Plano completo, sem janela enquanto não houver`--run`:

```powershell
.venv/Scripts/python.exe tools/sprite_region_qa.py --baseline-root artifacts/polish-7.1-2026-11-29/phase6-frozen --output artifacts/polish-7.1-2026-11-29/long-next
```

Para um bloco de duas capturas, acrescentar`--pair-index 1`,2 ou3 e usar
uma pasta nova. Cada bloco precisa de pelo menos10 minutos de coleta,
mais warmup/carregamento. Somente após completar os três blocos válidos:

```powershell
.venv/Scripts/python.exe tools/check_sprite_region_performance.py --directories CAMINHO_BLOCO1_VALIDO CAMINHO_BLOCO2_VALIDO CAMINHO_BLOCO3_VALIDO --output gate-long.json
```

Diretórios inválidos permanecem como evidência e não são usados como dados
aceitos. Não escolher repetições com base no p95 mais favorável. O próximo
passo ainda é obter três capturas válidas por condição com a janela selecionada.

[JSON com hashes e estado](sprite-region-gate-2026-11-29.json).
O save jogável conserva o SHA-256
`f0b24f3a502357b263055447fe0c4942efe55a66fd4e78ec826ed5974cc198c6`.
