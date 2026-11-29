# Fase 6 — primeira sessão e acessibilidade

O onboarding tem seis dicas: proximidade da fogueira, primeiro combate,
parry bem-sucedido do jogador, entrada de chefe, coleta de item (incluindo
recompensa de chefe) e level up. O texto usa os vínculos atuais de teclado,
nos dois idiomas. Dicas podem ser desligadas em Opções → Acessibilidade.

As dicas são da primeira sessão do perfil local, compartilhadas entre slots.
Cada uma entra numa fila sem duplicatas e só é marcada como vista quando
aparece. Menus/pausa/morte suspendem a leitura. Desligar dicas limpa a fila.
Parry, entrada de chefe e combate têm prioridade. A dica de riposte aparece
no próximo render, interrompendo uma dica menos urgente; essa leitura retoma
depois com o tempo restante, sem gravar a flag duas vezes.
Restaurar as opções de acessibilidade também reinicia o histórico de dicas.
O painel é reutilizado e estático, com duração de 6 s de apresentação.

As flags ficam em memória durante gameplay. O TOML é gravado atomicamente ao
entrar num menu ou fechar a aplicação, junto das demais preferências; não há
fsync por frame/evento de combate. Falhas de escrita mantêm flags pendentes
para nova tentativa. Isso não muda a regra de fechamento do SQLite: fechar
a janela continua descartando alterações ainda não salvas da campanha.

## Preferências funcionais

| Opção | Comportamento |
| --- | --- |
| HUD | 75/100/125/150% pela UI; valores históricos válidos continuam carregáveis |
| Tremor | 0/50/100% pela UI, preservando a configuração anterior ao carregar |
| Reduzir flashes | Desliga flash de dano na tela e realce de impacto; mantém telegraph |
| Texto maior | Aumenta em20% os textos dos menus, com novo wordwrap |
| Mensagens | Três tamanhos para mensagens de contexto e dicas |
| Paletas | Padrão/protanopia/deuteranopia/tritanopia para vitalidade e estamina |
| Correr/bloquear | Segurar ou alternar; repetição de tecla não alterna novamente |
| Lock-on | Segurar ou alternar; soltar cancela no modo segurar |
| Remapeamento | UI existente de teclado/mouse, com captura, conflitos e navegação |

As paletas são semânticas do HUD, acompanhadas de rótulos/ícones distintos.
Não são um filtro global ou uma certificação clínica. O modo de alto contraste
existente permanece. Gamepad continua experimental, sem validação física.

Pausa e perda de foco limpam as ações alternadas; teclas ainda pressionadas
ficam suprimidas até soltar. Não foram alteradas dificuldade, stamina, janelas
de ataque/parry, efeitos de status, dados de chefes ou o passo fixo.

## Feedback e layout

Dano recebido tem feedback vermelho breve e tremor configurável. Dano causado
usa oito rótulos flutuantes pré-criados, com projeção no ponto de contato,
subida/fade e reutilização limitada. Pausa limpa esses rótulos. O retículo
de lock-on gira; redução de flashes mantém o marcador estático. Os sons,
partículas, telegraphs e eventos existentes continuam ligados à composição.

O painel de dicas e os rótulos são criados no carregamento; não existem
partículas novas de UI nem uma malha/shader por toast. O texto de cada dica
só é refeito quando muda a dica, idioma ou configuração. Os handlers não
avançam a simulação para produzir feedback.

882 testes locais passaram em19,56 s, preservando os830 da referência e
incluindo52 casos novos de onboarding, acessibilidade e contratos do estresse.

A galeria nativa verificou24 cenários em720p e24 em1080p, nos dois idiomas,
incluindo dicas com fonte grande, duas páginas de opções, quatro escalas de
HUD, três paletas e reutilização dos rótulos de dano. Houve uma primeira
falha de layout no texto grande, preservada nos artefatos; o painel foi
ajustado e as48 verificações finais não tiveram texto fora da caixa.
Snapshots foram preservados e as preferências reabertas do TOML.
São fixtures com gatilhos roteirizados, não avaliação humana de compreensão.

## Isolamento do custo

A referência anterior à UI é o commit de partículas
`97ac4ae09cd0939484a9ba6bf361331c488a08b6`, congelado em
`artifacts/particles-opt-2026-11-28/phase5-frozen/`.
Ele passou no gate comparável com delta+0,1389/−0,0059 ms e59,99 FPS no cap60;
[830 testes passaram em cada sistema](https://github.com/Powerplayer02/a-vigilia-das-cinzas/actions/runs/46160347067).
Os números da UI foram comparados separadamente com essa referência.
O estresse pós-UI tem fixture explícita:16 números por segundo, pool limitado
a oito rótulos ativos e as seis dicas enfileiradas, sobre combate/poses e
2.000 partículas. A fixture não envia comandos aos atores. Um gate exige
evidência de todas as dicas e do teto de oito, além dos controles de janela,
duração e frame time. Ela não substitui um playtest de onboarding humano.
O alvo absoluto histórico e a causa do pico antigo permanecem registrados,
sem inferir correção a partir de testes funcionais.

### Resultado pós-UI: p95 reprovado

Os seis relatórios ficaram válidos, com zero minimizações e perda de foco.
Foram quatro controles de60 s/5 s de warmup, seguidos de dois estresses120 s.
O Roblox foi encerrado antes das amostras, com autorização do usuário.
Não rodaram testes pesados ou outro contexto gráfico de QA em paralelo.

| Amostra | Mediana / p95 (ms) | Máximo (ms) | FPS médio |
| --- | --- | --- | --- |
| Fase5 cap60 | 16,6657 / 16,7444 | 26,714 | 59,96 |
| Fase6 cap60 | 16,6668 / 16,7392 | 31,976 | 59,83 |
| Fase5 livre | 6,6055 / 10,6922 | 19,794 | 145,50 |
| Fase6 livre | 6,36145 / 12,0205 | 25,378 | 137,70 |
| Fase5,2.000 partículas,120 s | 11,2019 / 15,3821 | 36,038 | 87,95 |
| Fase6,2.000 partículas e estresse UI,120 s | 12,3495 / 16,5668 | 36,470 | 81,31 |

A mediana livre caiu0,2441 ms, mas o **p95 aumentou1,3283 ms**. O gate
comparativo de ±1 ms foi executado e reprovou. Não se escolheu só a mediana
para aprovar a UI. A média de tempo da chamada `Game.frame` foi3,2683→3,4293 ms;
inclui trabalho de parede e uma mistura diferente de passos por render.
Ela não isola GPU nem demonstra a causa do delta do p95.

Ambos os estresses mantiveram2.000 partículas em todos os frames e não tiveram
nenhum frame acima de50 ms. A execução interrompida anterior da fase5 foi
efetivamente repetida. A fase6 exibiu as seis dicas, produziu1.920 números
flutuantes e atingiu oito rótulos ativos, sem comandos extras aos atores.

Na cobertura da fase6, animação simples1,0895/1,4645 ms; escopo inclusivo com
arma/feedback2,2570/3,0523 ms (mediana/p95), aceito com nota de2–4 ms. O alvo
histórico absoluto3,665/7,0191 ms ±1 ms também continua reprovado.
Não houve aceite gráfico integral, certificação de release ou início da fase7.

[Índice de evidências, fontes e hashes](onboarding-2026-11-29.json).

Artefatos locais em `artifacts/onboarding-2026-11-28/`; nenhum teste abre o
banco ou as preferências reais do usuário. A fase 7 não foi iniciada.
