# 7.2 — preparação de design, sem integração

Rascunho preparado durante a medição da7.1. Nenhum widget, evento, save,
atlas ou dado de runtime é alterado por este documento. A integração depende
do gate da7.1. O código e os assets usados na coleta ficam congelados.

## Hierarquia e grid

Referência1280×720, margens24/32, padding24, intervalos8/16/24, controles
com altura48/56 e regiões clicáveis de pelo menos40. Tamanho da fonte e
espessura de traço não precisam ser múltiplos de8; posições e espaçamentos,
sim. A família tipográfica existente será preservada.

Cada tela tem três níveis: título → conteúdo → ações. Tooltip é uma descrição
contextual dentro do conteúdo, não uma quarta coluna ou uma nova hierarquia.
Menus secundários usam o mesmo esqueleto, sem decoração que concorra com a ação.

| Tela principal | Nível1 | Nível2 | Nível3 |
| --- | --- | --- | --- |
| Principal | Nome/selo | Novo jogo, continuar, opções | Confirmar, sair |
| Personagens/slots | Selecionar personagem | Slots, classe, progresso | Carregar, criar, voltar |
| Criação | Criar personagem | Classe, nome, atributos iniciais | Confirmar, voltar |
| Pausa | Vigília interrompida | Navegação das páginas | Continuar, voltar ao principal |
| Status | Personagem | Atributos, recursos, resistências | Voltar, abrir evolução quando disponível |
| Inventário | Itens | Categorias, lista, descrição contextual | Usar/equipar, voltar |
| Equipamento | Equipamento | Slots, requisitos, comparação | Equipar/remover, voltar |
| Evolução | Evoluir | Atributo selecionado, custo, prévia | Confirmar ponto, voltar |
| Mapa | Região | Áreas descobertas, marcadores, legenda | Focar região, voltar |
| Opções | Opções | Categoria e controles da página | Restaurar categoria, voltar |

Créditos, finais e modais de confirmação reutilizam esse esqueleto e continuam
na verificação nativa. Descrições longas usam paginação/rolagem dentro do conteúdo;
não reduzem silenciosamente a fonte nem criam um quarto nível.

## Foco e estados

- Foco por teclado: contorno de2 unidades, afastamento de2, cor de destaque
  da paleta, quatro cantos marcados. Alto contraste conserva forma e reforça luminância.
- Hover: borda iluminada; não remove a indicação do elemento focado pelo teclado.
- Pressionado: recuo visual breve, até90 ms, mantendo o texto legível.
- Desabilitado: contraste reduzido, texto explicativo contextual; ativar deve
  produzir feedback de indisponibilidade quando a navegação chegar ao controle.
- Variante visual de gamepad: mesma geometria de foco, marcador adicional.
  Isso não declara validação de controle físico.

Reutilizar as regiões existentes e geometria em cache. Não rasterizar fonte,
desenhar novos ícones ou construir um interpolador por frame. Foco deve ficar
visível mesmo quando outro controle estiver sob o mouse.

Feedback de hover, clique, confirmação e erro será roteado pelos eventos/SFX
existentes. Meta de resposta: até100 ms entre evento e primeiro feedback
observado; medir o caminho real de input/UI/áudio antes de alegar cumprimento.
Reduções de flashes/tremor continuam respeitadas. Mensagens de erro usam texto
e forma, não apenas cor. Nenhum feedback muda timings do combate.

## Três dicas novas — texto e condições propostas

Os vínculos devem ser interpolados pelo remapeamento atual, nos dois idiomas.
As seis dicas existentes permanecem. Duração configurável2–8 s, padrão6 s;
pausa/menu/morte suspendem leitura, sem pausar o gameplay para exibir uma dica.

| ID proposto | Condição de primeira apresentação | Texto PT-BR |
| --- | --- | --- |
| boss_parry | Primeiro telegraph de chefe compatível com parry; conferir a definição do golpe, não assumir que todo ataque bloqueável permite parry | Observe o início do golpe. Use{parry} na janela certa para aparar e abrir uma resposta. |
| death_level | Primeira volta segura à fogueira após uma morte confirmada | Fogueiras permitem evoluir atributos com{level}. Recupere suas almas e escolha como fortalecer seu personagem. |
| weapon_swap | Primeira arma obtida no mundo diferente do equipamento inicial; não disparar no carregamento do personagem | Abra{inventory} para comparar e equipar sua nova arma. Confira seus requisitos e o peso do conjunto. |

Texto EN-US proposto:

- `boss_parry`: Watch the attack begin. Use{parry} during the right window to parry and create an opening.
- `death_level`: Bonfires let you improve attributes with{level}. Recover your souls and choose how to strengthen your character.
- `weapon_swap`: Open{inventory} to compare and equip your new weapon. Check its requirements and your equipment weight.

Não sugerir parry em agarrões/golpes incompatíveis. A dica de evolução não
pressupõe almas carregadas suficientes após morrer. Respeitar a regra existente:
descansar preserva almas e mancha. Recompensa de arma de chefe também é aquisição
de arma, mas deve aguardar o contexto seguro após o encontro.

Prioridade proposta: parry urgente → chefe/combate → evolução/arma → demais.
Coalescer duplicatas, marcar como vista apenas ao mostrar e retomar a leitura
interrompida. Não substituir a dica urgente de uma riposte por um tutorial de menu.

## Histórico por personagem

A implementação atual mantém as seis dicas no perfil. A proposta anterior da7.2
pede histórico por personagem: separar preferência global de exibir dicas do
histórico dos nove IDs. Personagens novos começam com histórico vazio.

Na migração, importar o histórico legado das seis dicas para personagens já
existentes, preservando preferência de desativação; os três IDs novos ficam
pendentes. O histórico deve entrar no snapshot do personagem e seguir os
checkpoints transacionais normais. Fechar sem salvar continua descartando
mudanças de campanha; não criar um commit de campanha escondido só por uma dica.
Testar migração, alternância de slots e falha de save antes de integrar.

## Quatro paletas semânticas — proposta, ainda fora de runtime

Estes valores são uma especificação para futura integração em`data/palette.toml`.
O arquivo real não será modificado durante a medição. As paletas serão aplicadas
a barras, HUD e sprites de status; não são um filtro do mundo3D. Cor permanece
acompanhada de símbolo, rótulo e padrão. Verificar contraste nos tamanhos reais.

| Papel | none | protanopia | deuteranopia | tritanopia |
| --- | --- | --- | --- | --- |
| Vitalidade | #B83021 | #FFA61A | #FFA61A | #F2407A |
| Estamina | #61A870 | #40ADFF | #40ADFF | #1FCCA3 |
| Mana | #57A8D4 | #CC79A7 | #CC79A7 | #E69F00 |
| Sangramento | #D65A45 | #E69F00 | #E69F00 | #D63C70 |
| Veneno | #79AD72 | #009E73 | #009E73 | #009E73 |
| Congelamento | #91D5EF | #56B4E9 | #56B4E9 | #B7D6D1 |
| Maldição | #BA93BC | #CC79A7 | #CC79A7 | #B57D68 |

Todas conservam texto claro#F0E6CA, superfície#090C0E e foco#E8B052 como ponto
de partida. O mapa continua distinguindo áreas por desenho e legenda. Validar
legibilidade, modo de alto contraste e limites de texto em1080p/1440p/4K.

## Condições para integrar

1. Gate numérico da7.1 aprovado pelo protocolo acordado, com capturas preservadas.
2. Implementar em lote separado da arte7.1; comparar o novo lote à fase6 conforme
   a decisão de escopo e isolar qualquer excesso acima de+1,5 ms antes da7.3.
3. Verificar as dez telas, páginas secundárias,9 dicas, remapeamento, quatro
   paletas e opções de redução. Guardar metadados de fonte/atlas e screenshots.
4. Reservar o aceite final de release ao protocolo da7.4.

Este documento não autoriza marcar a7.2 como entregue nem preencher medições
por estimativa. É preparação de design sem alteração do custo da build medida.
