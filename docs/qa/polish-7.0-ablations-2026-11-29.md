# 7.0 — doze capturas exclusivas de diagnóstico

Registro da rodada anterior. O usuário posteriormente autorizou encerrar
a7.0 e iniciar a7.1: [decisão e novos critérios](polish-7.0-decision-2026-11-29.md).
Os dados e a interpretação daquela rodada estão preservados abaixo.

**Diagnóstico em andamento, causa não isolada.** As seis capturas solicitadas
foram executadas e, com mais cinco minutos autorizados pelo usuário, repetimos
os controles em ordem simétrica. Todas as 12 capturas terminaram sem perda de
foco ou minimização, com janela visível, Roblox encerrado antes de cada sessão,
áudio ligado, seed37, chefe final/fase3,20 inimigos e500 partículas constantes.
Nenhuma correção de performance foi aplicada ao jogo nesta rodada.

São capturas **instrumentadas de30 s**, com5 s de warmup, todas com
`eligible_fps_baseline=false`. Servem para diagnóstico. Não substituem os
controles de60 s sem instrumentação diagnóstica nem o estresse de120 s.
Os contadores habituais de animação, permitidos no protocolo anterior,
podem permanecer iguais nos dois lados do par de aceite.

## As seis ablações solicitadas

| Caso, em ordem de execução | Mediana (ms) | p95 (ms) | Alterações reais de texto, alinhadas ao render |
| --- | ---: | ---: | ---: |
| Fase5 otimizada | 10,46620 | 17,4838 | 1.171 |
| Fase6 completa | 11,03345 | 16,7720 | 1.173 |
| Sem overlay de dano | 10,89790 | 20,4901 | 1.167 |
| Sem tremor | 9,80335 | 14,9913 | 1.178 |
| Sem dicas | 10,51420 | 18,7006 | 1.176 |
| Sem overlay/tremor/dicas | 8,91570 | 14,0702 | 1.181 |

Desligar tremor reduziu o p95 em1,7807 ms contra o caso completo desta
sequência. Desligar os três efeitos reduziu2,7018 ms. Entretanto, o caso
completo já teve p95 **0,7118 ms abaixo da fase5**, e retirar apenas flash
ou dicas piorou o resultado. A mediana do caso completo subiu0,56725 ms.
Não há uma reprovação de p95 reproduzida aqui que permita usar apenas
"a ablação passou" como teste causal.

Esses números também são mais altos que os do par formal anterior, inclusive
na fase5. Compará-los diretamente aos10,6922 ms antigos misturaria sessões
e instrumentação. O orçamento continua relativo à fase5 do mesmo controle.

## Repetição para verificar o aparente efeito do tremor

Mantivemos código e instrumentação e executamos fase5 / completo / sem tremor /
sem tremor / completo / fase5. Não houve escolha posterior da melhor captura.

| Caso, em ordem de execução | Mediana (ms) | p95 (ms) | Alterações reais de texto |
| --- | ---: | ---: | ---: |
| Fase5 inicial | 10,27040 | 15,8389 | 1.177 |
| Completo inicial | 10,04010 | 16,3955 | 1.178 |
| Sem tremor, primeira repetição | 10,08615 | 15,6934 | 1.177 |
| Sem tremor, segunda repetição | 9,98250 | 15,8316 | 1.180 |
| Completo final | 9,39015 | 15,8235 | 1.183 |
| Fase5 final | 9,51300 | 15,1580 | 1.172 |

Primeiro contraste sem tremor − completo: **−0,7021 ms** de p95.
Segundo contraste, com o completo final: **+0,0081 ms**. O ganho inicial
de1,7807 ms não se repetiu. Isso não prova custo zero do tremor; impede
atribuí-lo como causa confirmada do excesso anterior.

A própria fase5 mudou−0,6809 ms entre os extremos dessa sessão. Comparando
completo e fase5 próximos, os deltas observados foram:

| Contraste diagnóstico | Delta mediana (ms) | Delta p95 (ms) |
| --- | ---: | ---: |
| Completo inicial − fase5 inicial | −0,23030 | +0,5566 |
| Completo final − fase5 final | −0,12285 | +0,6655 |

Esses dois contrastes ficaram dentro dos limites numéricos, mas continuam
inelegíveis para aceite: são30 s com os hooks de diagnóstico. O par formal
anterior de60 s permanece preservado com **+1,3283 ms de p95**, reprovado.
Não foi substituído pelo melhor resultado desta investigação.

## As1.165 alterações anteriores eram redundantes?

**Não:** a instrumentação só conta `text_changes` quando o conteúdo real do
`TextNode` muda. Nas12 capturas, os totais de requisições e de mudanças reais
foram iguais. Não houve reescrita redundante com o mesmo texto nesse workload.

Na primeira captura da fase5, a divisão por chave foi455 HP,390 estamina,
318 mensagem de combate e8 status:1.171 mudanças. Na fase6 completa, as
mesmas chaves dominaram:456 HP,390 estamina,319 mensagem,9 status e1 dica.
Almas, nome do chefe e números flutuantes não mudaram. A soma dessa última
contagem por chave é1.175, enquanto as colunas alinhadas ao render somam1.173;
a diferença de borda é explicada abaixo. Não a tratamos como duas mudanças
extras apresentadas ao jogador.

O método `HUD.tick` é idêntico à fase5 por comparação de AST. HP e estamina
já são formatados como inteiros antes de `Label.set`, que evita a chamada ao
backend se a string não muda. O contador de almas não atualizou nesta cena.
O HUD do chefe usa barra contínua e texto de nome/fase; não há texto numérico
de HP do chefe para aplicar o limiar de1% sugerido.

A carga de texto está perto de39 mudanças/s **nas duas fases**. Seu custo
pode existir, mas a contagem não identifica um custo novo da fase6.
Reduzi-la a10/s exigiria atrasar/agrupar feedback de valores que mudaram;
não foi feito sem evidência de que isso resolve a regressão.

O cache de glyphs não elimina todo o custo de reconstrução de texto, como
explica a [documentação do Panda3D](https://docs.panda3d.org/1.10/python/optimization/performance-issues/too-many-text-updates).
Tempos diretos do método do HUD não incluem todo o trabalho adiado até o render.
Por isso, os cerca de0,09 ms típicos observados nesse método não foram usados
para declarar texto "inocente". Tampouco o resultado inconclusivo das outras
ablações prova que o culpado seja o texto: existem outras variáveis.

## Limites e correção de uma borda do diagnóstico

Houve variação de tempo de parede e da proporção de renders com dois ou mais
passos fixos. Na primeira sequência, essa proporção dentro dos5% mais lentos
foi de10,7% a45,8%, conforme o caso. É uma diferença de mistura das amostras,
não autorização para mudar a simulação. Escopos aninhados não foram somados;
render/swap continua sendo tempo de parede, não medição exclusiva de GPU.

O total global e as colunas sempre estiveram alinhados aos renders concluídos.
Encontramos uma diferença na contagem **por chave**: ela também acumulava
mudanças da última atualização, cujo render não entrava nas colunas. Corrigimos
o helper para consolidar os contadores por chave no mesmo instante das colunas,
com teste que exclui warmup parcial e atualização final não apresentada.
Isso não modifica os tempos do benchmark nem as12 capturas já coletadas.
Os arquivos originais foram preservados com seus hashes e com o harness
exato usado; não foram regravados com o helper corrigido.

908 testes locais passaram em25,88 s, preservando os907 anteriores e
acrescentando a regressão dessa borda de contagem.

## Estado e próximo teste

A referência de aceite continua sendo a fase5 otimizada controlada:
mediana até+0,2 ms e p95 até+1,0 ms. O alvo absoluto da fase3 permanece
separado. A faixa excepcional até+1,5 ms exige custo identificado e decisão
documentada; não foi usada para aprovar esta etapa.

O próximo controle é o par preparado de60 s sem hooks diagnósticos, cap60 e
uncapped, seguido de120 s de estresse com2.000 partículas/oito rótulos. Se o
excesso reaparecer, o resultado orientará um teste específico adicional; não
há uma otimização de20 linhas demonstrada pelos dados atuais. Se não reaparecer,
o relatório deverá distinguir "não reproduzido" de "corrigido".

O estado atual é **diagnóstico em andamento, medição executada, sem causa
isolada e sem recuperação certificada**. A disponibilidade do computador
limitou sessões anteriores; isso não foi uma dispensa do requisito de medir.
A7.1 permanece bloqueada. Nenhum sprite, regra de combate, passo fixo,
preferência ou feedback de produção foi alterado.

[JSON de evidências e hashes](polish-7.0-ablations-2026-11-29.json).
Os12 JSONs brutos, logs e harness estão em
`artifacts/polish-7.0-2026-11-29/ablations-12-evidence.zip`.
SHA-256:`74997b5475f0831025efc450e0e1e5b88d27fa78c3438cad8c094b000c21ee22`.
O save jogável conserva o SHA-256
`f0b24f3a502357b263055447fe0c4942efe55a66fd4e78ec826ed5974cc198c6`.
