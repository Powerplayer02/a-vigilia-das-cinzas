# 7.0 — encerramento de escopo e liberação da7.1

O usuário autorizou encerrar a7.0 e seguir para a7.1, considerando a variação
observada nas repetições e o custo de prolongar esta investigação antes do
polish. Esta é uma decisão de aceite de escopo; não uma correção de código
que eliminou uma causa demonstrada.

O par formal anterior permanece preservado com delta de p95+1,3283 ms,
acima da régua então vigente. As12 capturas instrumentadas não confirmaram
um efeito consistente nem identificaram um componente culpado. Não foram
convertidas retroativamente em capturas elegíveis para aquele aceite.

A faixa observada entre contrastes não foi calibrada como intervalo de
confiança ou limite de detecção do instrumento. Instrumentação, duração,
ordem e mistura de passos/render também diferem entre sessões. Efeitos de
ablações podem interagir; sua soma não foi usada como teste estatístico.
Contagens iguais de texto tampouco demonstram igualdade de todo o custo
gráfico, embora não sustentem a hipótese de reescritas redundantes novas.

## Regra autorizada para7.1–7.3

- Comparar cada lote com a **fase6 congelada**, usando o mesmo harness e
  workload, mantendo as capturas brutas e as tentativas inválidas.
- Se o lote acrescentar mais de+1,5 ms ao p95, interromper o avanço para a
  próxima subfase, investigar e corrigir. Não acumular outro lote por cima.
- Manter cap60, verificação de UI, acessibilidade e estresse. Um gate de lote
  aprovado não certifica o release nem resolve o alvo histórico da fase3.

##7.4 — protocolo reservado ao aceite final

Capturas de300 s, três repetições por condição (fase5, checkpoint7.3 e
release), mesma cena/configuração, sem outro jogo e com janela selecionada.
Alternar a ordem dos controles, preservar cada rodada e reportar a variação
entre repetições junto dos deltas de mediana/p95.

Um excesso consistente acima de+1,5 ms contra a fase5 exige correção ou
decisão de trade-off documentada. A expressão "sem regressão detectada neste
protocolo" deverá ser sustentada pelos dados; sobreposição de intervalos,
isoladamente, não será apresentada como prova de equivalência.

A7.1 está liberada. As evidências anteriores ficam no
[relatório das12 capturas](polish-7.0-ablations-2026-11-29.md).
