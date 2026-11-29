# 7.0 — referência corrigida e diagnóstico preparado

Registro da entrega anterior de preparo. O estado atual e as12 capturas
exclusivas executadas estão no
[relatório de ablações](polish-7.0-ablations-2026-11-29.md).
Os resultados abaixo preservam o contexto e as limitações daquela entrega.

Estado: investigação em andamento; **p95 ainda não recuperado**. A rodada
gráfica exclusiva foi adiada pelo usuário. Nenhum sprite, menu ou recurso da
7.1/7.2 foi acrescentado e nenhum código de produção em `src/` foi alterado.
Esta entrega prepara a investigação e o aceite; não identifica uma causa
definitiva nem reivindica um ganho de desempenho.

## Referência escolhida

O usuário confirmou a comparação controlada com a fase 5 otimizada. O alvo
absoluto histórico da fase 3 fica separado. Não foi substituído nem alcançado.

| Captura já existente, uncapped | Mediana (ms) | p95 (ms) |
| --- | ---: | ---: |
| Fase 5 otimizada do par controlado | 6,60550 | 10,6922 |
| Fase 6 do mesmo par | 6,36145 | 12,0205 |
| Delta fase 6 − fase 5 | −0,24405 | +1,3283 |
| Fase 3 histórica, absoluta | 3,66500 | 7,0191 |

Portanto, no par preservado, a mediana passa e o p95 reprova. Seu teto
controlado é 11,6922 ms, ou 12,1922 ms na faixa excepcional de trade-off.
Uma nova rodada deve medir novamente a fase 5 na mesma sessão e calcular os
deltas contra ela; esses números antigos não viram um teto absoluto universal.

O +0,1389 ms citado na entrega anterior pertence à **otimização da fase 5
contra o checkpoint de CPU**, com medianas 6,83035 → 6,96930 ms e p95
11,1181 → 11,1122 ms. Não é a mediana da fase 6 contra a fase 5. A mediana
6,36145 ms também não é menor que a histórica de 3,665 ms.

`check_render_performance.py --polish` aplica regressão máxima de +0,2 ms
na mediana e +1,0 ms no p95, preservando as verificações de workload, duração,
foco, minimização, áudio, hardware e cap. Melhorias maiores que 1 ms são
permitidas. A faixa +1,0 a +1,5 ms informa `tradeoff_requires_decision`, mas
continua reprovada automaticamente: exige custos identificados e uma decisão
documentada, como solicitado. Nenhum trade-off foi aceito nesta entrega.

O comparador reproduziu a reprovação original: −0,2441/+1,3283 ms. O gate
de cobertura pode ser executado com `--coverage-only`, que declara
`historical_target_evaluated=false`. O gate histórico original continua
disponível e reprovado. Aprovar cobertura isoladamente não aprova a 7.0.

## O que foi conferido

- Os rótulos da UI já usam `TextNode`, fonte compartilhada e cache de glyphs
  do Panda3D. `Label.set` evita chamadas quando o texto não muda. Os oito
  números flutuantes são criados no carregamento e reutilizados.
- Escala de HUD e tamanho/wordwrap de texto têm guardas de configuração.
  Existe um atlas de sprites compartilhado; não há troca por frame no controle.
- Fades são timers escalares em objetos existentes, sem criar `LerpFunc`.
  O `OnscreenText` legado tem verificação de mudança de texto.
- O controle de 500 partículas bloqueia ataques recebidos; não produz os oito
  números flutuantes do estresse específico de UI. São workloads distintos.

A documentação oficial recomenda evitar atualizações desnecessárias de texto,
mas isso não demonstra que sejam a origem desta regressão. O font cache já
existe: não foi apresentado como uma correção nova.
[Atualizações de texto](https://docs.panda3d.org/1.10/python/optimization/performance-issues/too-many-text-updates),
[DynamicTextFont](https://docs.panda3d.org/1.10/python/reference/panda3d.core.DynamicTextFont).

## Diagnóstico preliminar, sem valor de aceite

Uma sonda nativa de 5 s verificou os hooks. Duas capturas offscreen de 30 s
testaram a instrumentação na fase 5 e na fase 6. O Roblox estava aberto no
ambiente; não são medições gráficas controladas nem prova causal de custo.
Os JSONs têm `eligible_fps_baseline=false` e ficam preservados em
`artifacts/polish-7.0-2026-11-29/`.

Na captura instrumentada da fase 6: zero criações/destruições de widgets,
zero mudanças de escala/tamanho de texto, zero trocas de atlas, cinco páginas
de fonte durante toda a captura, zero números flutuantes, uma alteração no
texto da dica e zero chamadas ao texto legado. Houve 1.165 alterações reais
de texto da UI. Página constante não prova ausência de construção de geometria
de texto; a instrumentação agora discrimina as alterações por chave.

Seis coletas de GC somaram 0,5389 ms observados e nenhuma coincidiu com os
5% mais lentos dessa captura. Flash esteve ativo em 81,4% desses quadros e
tremor em 55,8%, mas ambos acompanham dano/passos de simulação e atualização
do HUD. **Correlação não separa os custos.** Não há evidência suficiente para
culpar GC, fonte, flash ou tremor, nem para aplicar uma otimização às cegas.

## Ferramentas preparadas

`tail_diagnostics.py` usa buffers numéricos pré-alocados, marca os 5% mais
lentos e registra passos fixos, texto por chave, fades, rótulos, dicas,
flash/tremor, mudanças de atlas, páginas da fonte e GC. Há tempos de parede
do frame, passo fixo, HUD, animações de UI, dicas, polish e render/swap.
Os escopos podem ser aninhados: não devem ser somados. Render/swap não é
tempo de GPU e inclui esperas/agendamento.

O intervalo medido pertence ao render **já concluído**, não à atualização
seguinte. A primeira amostra parcial de warmup é excluída apenas do diagnóstico;
as amostras brutas do benchmark não são alteradas. Os hooks são restaurados ao
fechar. O diagnóstico altera o workload e pode afetar GC, por isso fica fora
do aceite mesmo quando usa janela visível.

Ablações temporárias, exclusivas do benchmark: `no-flash` desliga somente o
overlay de dano; `no-shake` zera tremor; `no-hints` oculta/desliga dicas;
`no-feedback` combina essas três intervenções. Não mudam preferências salvas,
regras de combate ou dados de produção. Não representam uma versão final do jogo.

`polish_qa.py` executa cada processo em sequência, registra logs e interrupções,
recusa reaproveitar uma pasta de evidências e interrompe a rodada se perder foco
ou minimizar. Não fecha outros aplicativos. Confere 126 arquivos de
`src/data/main.py` da referência congelada contra o commit
`97ac4ae09cd0939484a9ba6bf361331c488a08b6`, normalizando apenas CRLF/LF.
Hash normalizado: `a2690e89e41dacaf69a866bdb30fa8ebd2d730c9166b91e2b327c8173400fdc0`.
Isso não é um hash dos assets gerados nem do harness. Só os helpers de benchmark
são sincronizados com a referência; sua produção permanece congelada.

Sem `--run`, os comandos abaixo verificam a referência e imprimem o plano,
sem abrir janela. Os dois planos foram verificados. Para medir, acrescentar
`--run` após combinar a janela exclusiva de uso do computador.

```powershell
.venv/Scripts/python.exe tools/polish_qa.py --baseline-root artifacts/particles-opt-2026-11-28/phase5-frozen --suite diagnostic --output artifacts/polish-7.0-2026-11-29/diagnostic-next
.venv/Scripts/python.exe tools/polish_qa.py --baseline-root artifacts/particles-opt-2026-11-28/phase5-frozen --suite acceptance --output artifacts/polish-7.0-2026-11-29/acceptance-next
```

A sessão diagnóstica tem seis casos de 30 s + 5 s de warmup: fase 5,
fase 6 completa e quatro ablações. Reservar aproximadamente cinco minutos,
incluindo boot. Depois da análise e eventual correção, o aceite tem quatro
controles de 60 s + 5 s (fase 5/candidata, cap60/uncapped) e estresse de
120 s + 5 s com 2.000 partículas, seis famílias, catálogo de animações,
seis dicas e pico de oito rótulos. Reservar cerca de oito minutos com boot.
Não é necessário reservar essas duas sessões consecutivamente.

## Verificações e pendências

907 testes locais passaram em24,56 s: os882 anteriores e25 novos casos.
Os detalhes estruturados, hashes e capturas preservadas estão no
[JSON de evidências](polish-7.0-2026-11-29.json).

Os testes cobrem alinhamento com o render anterior, último frame do tremor,
restauração dos hooks, texto inalterado, rejeição de capturas instrumentadas,
limites do comparador, métricas não finitas, preservação de evidência,
interrupção por foco/processo e integridade da fonte congelada.

O save jogável conserva o SHA-256
`f0b24f3a502357b263055447fe0c4942efe55a66fd4e78ec826ed5974cc198c6`.
Não houve mudança no passo fixo, imports de produção, regras da fogueira,
balanceamento, áudio, UI ou acessibilidade. As 48 verificações nativas da fase 6
são evidência anterior; não são recontadas como uma nova rodada desta entrega.

Pendente: diagnóstico exclusivo, atribuição de custo, correção justificada e
novo par de aceite. O último p95 válido continua **+1,3283 ms**. A 7.1 permanece
bloqueada. As alterações desta entrega são ferramentas/testes/documentação.
