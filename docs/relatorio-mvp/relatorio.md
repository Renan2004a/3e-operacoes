## Sumário executivo

O **3E Operações** é a camada operacional que faltava entre a venda e a entrega na **3E Ferro e Aço**. O pedido continua nascendo no **Top Gerente**, ERP legado que segue sendo a fonte oficial dos dados comerciais. O que muda é o que acontece depois: em vez de uma cópia impressa circular pela fábrica com anotações à mão, cada item passa a ter setor, fila, execução, ocorrência, saldo e histórico no sistema.

O problema não é a falta de um cadastro de pedidos — o ERP já faz isso. O problema é a **descontinuidade da informação** entre o comercial e o chão de fábrica. O PDF gerado pelo Top Gerente não detalha o orçamento por item; o operador recebe papel e registra o que produziu de forma inconsistente; o gerente descobre o status perguntando; o vendedor depende do gerente para responder ao cliente; e a entrega parcial fica anotada no próprio papel. Quando o papel se perde, perde-se também a verdade sobre o que foi produzido e entregue.

O MVP entrega um fluxo completo e verificável:

- **importação sob demanda** do pedido pelo número, por um conector local somente leitura;
- **desmembramento e classificação** dos itens por setor, com regras e sugestão;
- **fila de atividades** por setor e execução com apontamento de quantidade, perda, pausa e ocorrência;
- **saldo em três camadas** — solicitado, executado e entregue — sem somar unidades diferentes;
- **disponibilidade e entrega** total ou parcial, com bloqueio de entrega acima do disponível e exceção auditável;
- **painel gerencial** com produção por setor, prazos, alertas de atrasados, parados e não encaminhados;
- **consulta do vendedor** com saldo e disponibilidade por item;
- **administração** de usuários, perfis, setores e permissões, com auditoria.

A solução foi construída como **monólito modular em Next.js 16 e TypeScript**, com **Prisma 7 sobre MySQL 8.4**, hospedagem no **Railway** e integração ao legado por **Cloudflare Access/Tunnel** e um **conector local** que só executa `SELECT`. O banco próprio tem **14 tabelas e 5 views**; a migração foi validada com um ETL de **10 pedidos, 63 itens, 16 apontamentos e 9 entregas**, sem registros órfãos.

O método foi **spec-driven**: 15 features, cada uma com `spec.md`, `design.md`, `tasks.md` e `validation.md`, requisitos em EARS, gates determinísticos e verificação independente. A suíte tem **137 arquivos e 1.239 testes**: na execução completa, **1.195 passaram, 42 foram ignorados e 2 falharam por timeout de 5 s sob carga paralela**; os dois arquivos, reexecutados isoladamente, passaram **56/56**. O `typecheck` está limpo e o `lint` tem **0 erros e 10 avisos**.

O valor para o cliente é direto: **uma versão do pedido que o comercial, a produção e a expedição podem consultar sem se perguntar quem tem o papel**. O MVP não promete ROI realizado — promete uma operação instrumentada para medir tempo de resposta, cobertura de apontamentos, acurácia de saldo e atraso com dados, não com impressão.

> **Leitura honesta do estágio.** O produto está funcional e validado em ambiente hospedado, mas ainda não entrou em operação contínua na 3E. O modo offline foi adiado, o cancelamento de pedido não tem fluxo próprio, a resolução de divergências é operacional e não assistida, e o deploy é manual. Estas lacunas estão declaradas no capítulo de escopo e no roadmap.

### Números que resumem a entrega

| Dimensão | Situação em 25/11/2026 |
| --- | --- |
| Telas | 18 páginas, incluindo login, painel, vendas, produção, expedição e administração |
| API | 35 rotas, com autorização por perfil no servidor |
| Domínio | 10 módulos isolados da infraestrutura |
| Especificação | 15 features com spec, design, tasks e validation |
| Banco | 14 tabelas + 5 views, uma migração consolidada |
| Testes | 137 arquivos · 1.195 passando · 42 ignorados · 2 falhas por timeout sob carga |
| Qualidade | typecheck limpo · lint com 0 erros e 10 avisos |
| Integração | conector local read-only, callback autenticado e retentativa |
| Validação | UI 15/15 e 16/16 · Playwright 9/9 e 11/11 · health 200 no ambiente hospedado |

## 1. O problema

### 1.1 O ponto de partida

A 3E Ferro e Aço vende estruturas, telhas e produtos de revenda. O pedido é fechado por ligação, WhatsApp ou atendimento presencial e lançado no **Top Gerente**. O ERP gera um PDF com as linhas de produção, mas esse documento **não carrega o detalhamento do orçamento** — quantas telhas de cada tipo, quais peças de corte e dobra, o que é revenda. Ele mostra a quantidade final, não a composição operacional.

A partir daí, o processo é físico:

1. o pedido impresso é copiado e entregue à produção;
2. os operadores fabricam e anotam à mão o que foi concluído;
3. perdas, problemas e paradas deveriam ir para uma planilha, mas o registro não é consistente;
4. entregas parciais são anotadas no próprio papel;
5. o gerente descobre o status perguntando aos operadores;
6. o vendedor liga para a produção antes de responder ao cliente;
7. o atraso raramente é detectado, porque muitos pedidos nem têm data de entrega definida.

O diagnóstico da entrevista é preciso: a maior dificuldade é o **acompanhamento e o desdobramento dos pedidos**. As informações que o cliente gostaria de ter em tempo real — produção e entregas — não estão disponíveis de forma confiável.

### 1.2 Onde a informação se perde

| Dor observada | O que acontece hoje | Consequência operacional |
| --- | --- | --- |
| Detalhamento incompleto | O PDF do ERP não abre a composição por item e setor | O operador interpreta o pedido; o desmembramento vira conhecimento tácito |
| Registro manual | Execução, perda e entrega parcial ficam no papel | Saldo incerto, retrabalho e dependência de memória |
| Status verbal | O gerente pergunta o andamento | Tempo perdido e decisão atrasada |
| Vendedor sem autonomia | A consulta passa pelo gerente | Cliente espera; o vendedor não consegue prometer com segurança |
| Atraso sem sinal | Não há controle sistemático de prazo | Pedido atrasado é descoberto tarde, ou nunca |
| Papel como fonte única | Se o papel se perde, a verdade se perde | Divergência sem histórico e sem auditoria |

### 1.3 O custo do problema

Não existe, hoje, uma medição formal do custo. O que existe é o desenho de um processo em que **a mesma informação é reconstruída várias vezes**: o vendedor pergunta, o gerente pergunta, o operador anota, a expedição confere o papel. Cada reconstrução consome tempo e introduz erro.

Por isso o MVP não começa com uma promessa de economia: começa com **instrumentação**. O sistema registra quem executou, quanto, quando, com qual motivo de ocorrência, quanto foi entregue e qual foi a exceção autorizada. A partir desses registros, o piloto pode medir o que antes era invisível.

> **Hipótese central.** Se a operação registrar a execução no momento em que ela acontece, a empresa passa a ter uma versão única do pedido — e o tempo gasto para responder “quanto falta?” e “já pode entregar?” cai de forma mensurável.

### 1.4 Por que o ERP não resolve sozinho

O Top Gerente é um ERP comercial. Ele guarda pedidos, orçamentos e dados do cliente, mas não foi desenhado para a fila de produção por setor, para o apontamento de perda e refugo ou para a entrega parcial com saldo. Substituí-lo seria caro, arriscado e fora do escopo do projeto. A decisão de produto foi **não competir com o legado**: o 3E Operações lê o pedido e opera o que o ERP não opera.

| Alternativa | Limite |
| --- | --- |
| Continuar no papel e na planilha | Não gera histórico confiável nem visão consolidada |
| Criar telas dentro do Top Gerente | Depende do fornecedor, do schema e do risco de alterar o legado |
| Trocar o ERP | Custo e prazo incompatíveis com o problema; o comercial já funciona |
| **Camada operacional integrada** | **Lê o legado, mantém banco próprio e opera o pós-venda** |

## 2. Pessoas: personas, empatia e jornada

### 2.1 Quem usa o sistema

O MVP foi desenhado para seis perfis. Três estão no centro da operação diária; os outros três garantem administração, integração e sustentação.

| Persona | Contexto | Objetivo | Dor central | Sinal de sucesso |
| --- | --- | --- | --- | --- |
| **Operador** | Chão de fábrica, celular, vários setores | Saber o que produzir e registrar sem burocracia | Papel, anotação manual e medo de errar a quantidade | Fila clara e apontamento em poucos toques |
| **Gerente de Produção** | Coordena setores, prazos e exceções | Enxergar gargalos e decidir prioridade | Ser o único ponto de informação da fábrica | Painel confiável com alertas e ocorrências |
| **Vendedor** | Atende o cliente, lança no ERP | Responder prazo, saldo e disponibilidade | Depender do gerente para cada resposta | Consulta autônoma por pedido e item |
| **Expedição** | Separa e entrega | Entregar o que está disponível e registrar a saída | Não saber o que já foi produzido | Lista de disponíveis e entrega rastreada |
| **Responsável pelo Sistema** | Administra acessos | Garantir o acesso certo para cada pessoa | Cadastro disperso e permissão informal | Usuários, perfis e setores em um só lugar |
| **Responsável Técnico** | Sustenta a integração | Detectar e corrigir falhas sem tocar no legado | Job sem visibilidade e erro silencioso | Monitoramento, logs e retentativa |

### 2.2 Mapa de empatia

![Mapa de empatia consolidado: operador, gerente e vendedor](img/mapa-empatia.png)

O mapa consolida o que a entrevista revelou e o que o diagnóstico de uso confirmou. Três leituras importam para o produto:

- **O operador não quer um sistema; quer terminar a tarefa.** A interface mobile, a fila curta e o formulário de apontamento existem para reduzir o atrito, não para “digitalizar” o papel por si só.
- **O gerente não quer mais dados; quer exceção.** O painel prioriza atrasados, parados e não encaminhados, porque é isso que exige decisão.
- **O vendedor não quer acesso total; quer resposta.** A consulta é somente leitura nas ações de produção e mostra saldo e disponibilidade por item.

### 2.3 Jornada: do pedido à entrega

| Etapa | Como é hoje | Como fica com o 3E Operações | Ganho |
| --- | --- | --- | --- |
| Pedido fechado | Vendedor lança no Top Gerente | Mesmo fluxo; o ERP continua sendo a fonte | Nenhuma mudança no comercial |
| Importação | Cópia impressa do pedido | Vendedor solicita pelo número; conector lê o legado | Menos digitação e erro de transcrição |
| Desmembramento | Operador interpreta o PDF | Itens classificados por setor, com regra e sugestão | Menos dependência de conhecimento tácito |
| Fila | Pilha de papéis | Fila por setor, com prioridade e prazo | Ordem de trabalho visível |
| Execução | Anotação à mão | Apontamento de quantidade, perda, pausa e ocorrência | Histórico e saldo em tempo real |
| Acompanhamento | Pergunta ao gerente | Painel e detalhe do pedido | Menos interrupção e decisão mais rápida |
| Entrega | Bilhete no papel | Registro total/parcial com disponível calculado | Saldo confiável e exceção auditável |
| Pós-entrega | Papel arquivado ou perdido | Histórico, auditoria e consulta | Rastreabilidade |

## 3. Requisitos e escopo

### 3.1 Histórias de usuário

As seis histórias originais foram preservadas. O MVP entrega a versão funcional de cada uma, com uma ressalva: a HU06 (responsável técnico) é atendida por monitoramento e logs, não por uma console completa de administração da integração.

| ID | Persona | História | Como o MVP atende |
| --- | --- | --- | --- |
| HU01 | Operador | Registrar a execução de forma simples, com perdas, pausas e conclusão | Fila mobile + tela de atividade + ocorrências |
| HU02 | Gerente | Acompanhar pedidos, atividades, quantidades e prioridades | Painel, detalhe do pedido, alertas e ocorrências |
| HU03 | Vendedor | Consultar andamento, disponibilidade e saldo | Lista e detalhe do pedido, somente leitura na produção |
| HU04 | Expedição | Ver disponíveis e registrar entregas totais ou parciais | Tela de expedição com saldo e histórico |
| HU05 | Responsável pelo Sistema | Gerenciar usuários, setores, perfis e permissões | Administração com matriz de permissões |
| HU06 | Responsável Técnico | Acompanhar integração, logs e erros | Jobs, tentativas, logs de auditoria e health check |

### 3.2 Requisitos funcionais

| ID | Requisito | Entrega no MVP |
| --- | --- | --- |
| RF001 | Integração com o Top Gerente | Importação sob demanda por número, conector local read-only, job idempotente com retentativa |
| RF002 | Organização dos itens por setor | Desmembramento, regras de classificação e sugestão de setor |
| RF003 | Fila de atividades por setor | Fila operacional ordenada por prioridade e prazo |
| RF004 | Registro da execução | Apontamento de quantidade conforme, perda/refugo, pausa e conclusão |
| RF005 | Registro de ocorrências | Catálogo de motivos, registro pelo operador e consulta pelo gerente |
| RF006 | Acompanhamento da produção | Painel por setor e detalhe do pedido com status por item |
| RF007 | Gestão de prioridades | Prioridade definida pelo gerente e refletida na fila |
| RF008 | Consulta de pedidos pelo vendedor | Lista, busca, filtros e detalhe com saldo e disponibilidade |
| RF009 | Controle de disponibilidade | Disponível = executado conforme − entregue |
| RF010 | Controle de entregas | Entrega total/parcial, bloqueio acima do disponível e exceção autorizada |
| RF011 | Controle de saldo dos pedidos | Pendente = solicitado − executado; saldo a entregar por item |
| RF012 | Alertas de produção | Atrasados, parados sem execução e não encaminhados |
| RF013 | Gerenciamento de usuários | Cadastro, edição, inativação, perfis e vínculo com setores |
| RF014 | Gerenciamento de perfis e permissões | Matriz aplicada no servidor, não apenas no menu |
| RF015 | Gerenciamento de setores | Cadastro de setores e regras de classificação por produto |
| RF016 | Registro de logs | Auditoria de ações sensíveis, com antes/depois e autor |
| RF017 | Monitoramento da integração | Jobs, tentativas, erros, eventos e endpoint de saúde |
| RF018 | Impressão de ordem de produção | Ordem imprimível por atividade, com dados do pedido e do item |

### 3.3 Requisitos não funcionais

| ID | Requisito | Situação no MVP |
| --- | --- | --- |
| RFN001 | Usabilidade | Interface responsiva, linguagem do negócio, fluxo mobile para o operador |
| RFN002 | Agilidade | Importação sob demanda e fila com poucos passos |
| RFN003 | Desempenho | Pool de conexões configurável; consultas agregadas por view |
| RFN004 | Segurança de acesso | Sessão httpOnly, hash scrypt e autorização por perfil |
| RFN005 | Integridade dos dados | Unidades respeitadas, transações, chaves e trilha de auditoria |
| RFN006 | Rastreabilidade | Autoria em execução, ocorrência, entrega, exceção e log |
| RFN007 | Segurança da integração | Usuário MySQL somente `SELECT`, túnel autenticado e callback assinado |
| RFN008 | Operação offline | **Adiado**; a operação atual exige conectividade |
| RFN009 | Manutenibilidade | Monólito modular, domínio isolado, testes e especificações |

### 3.4 Regras de negócio que sustentam o produto

O conceito transversal é simples e precisa ser preservado em qualquer evolução:

**solicitado → executado conforme o setor → disponível → entregue**

| Regra | Fórmula ou decisão |
| --- | --- |
| Pendente de atendimento | `pendente = solicitado − executado` |
| Disponível para entrega | `disponível = executado − entregue` |
| Saldo a entregar | `saldo a entregar = solicitado − entregue` |
| Unidade | Nunca somar peças com metros; cada item mantém sua unidade |
| Perda e refugo | Não reduzem a obrigação de produzir o solicitado |
| Entrega parcial | Não conclui o item enquanto houver quantidade válida não entregue |
| Entrega acima do disponível | Bloqueada; exceção exige gerente, motivo e auditoria |
| Revenda | O executado é “separado”, nunca “produzido” |
| Prazo | Opcional; quando existe, é data civil no fuso de São Paulo |
| Correção de setor | Permitida com regra por perfil e bloqueio quando há registro operacional |

### 3.5 Escopo do MVP e exclusões declaradas

O MVP é um **recorte operacional completo**, não um sistema industrial inteiro. As exclusões abaixo são decisões, não esquecimentos:

| Fora do escopo | Motivo | Consequência assumida |
| --- | --- | --- |
| Operação offline (RFN008) | Complexidade de sincronização e conflito | A operação exige rede; o tema volta no roadmap |
| Cancelamento de pedido/item | Não há regra de negócio fechada para estorno e histórico | A operação trata por status e ocorrência |
| Resolução assistida de divergências | Exige fluxo de aprovação e conciliação | Divergência é registrada; a decisão é operacional |
| Indicador histórico de entrega tardia | Depende de linha de base confiável | O alerta de atraso existe; o histórico é evolução |
| Notificações push/WhatsApp | Canais e consentimento não definidos | O painel é a fonte; alertas são consultados |
| Faturamento, NF e financeiro | Pertencem ao ERP | O 3E Operações termina na entrega |
| Escrita no Top Gerente | Risco ao legado | Integração é somente leitura, por decisão |
| Multiempresa/multifilial | Fora do piloto | Modelo atual é uma empresa |

## 4. A solução

### 4.1 A proposta em uma frase

**Dar à operação a mesma verdade que o comercial já tem no ERP, sem substituir o ERP.**

O 3E Operações não é um “novo Top Gerente”. É a camada que transforma o pedido comercial em trabalho executável, registra o que foi feito e devolve ao negócio uma visão confiável de saldo, disponibilidade e prazo.

### 4.2 Fluxo ponta a ponta

![Fluxo ponta a ponta: do pedido no Top Gerente à entrega acompanhada](img/fluxo-ponta-a-ponta.png)

O fluxo tem seis estações e três estados. A separação é intencional: **pedido não é produção, produção não é entrega**. Um item pode estar solicitado e não executado; executado e não entregue; entregue parcialmente. O sistema trata cada estado com regra própria, em vez de um único “status do pedido” que esconde a realidade.

### 4.3 O conceito central

| Camada | Pergunta que responde | Onde vive |
| --- | --- | --- |
| **Solicitado** | O que o cliente comprou? | `pedidos_itens.quantidade_solicitada` |
| **Executado** | O que o setor produziu ou separou conforme? | Soma de `apontamentos.quantidade` |
| **Entregue** | O que saiu para o cliente? | Soma de `entregas.quantidade` |
| **Pendente** | Quanto falta executar? | Solicitado − executado |
| **Disponível** | Quanto pode ser entregue agora? | Executado − entregue |

Essa separação é o que permite responder, sem planilha paralela, às duas perguntas que hoje param a fábrica: “quanto falta?” e “já pode entregar?”.

### 4.4 Perfis e permissões

| Perfil | Consulta | Altera |
| --- | --- | --- |
| Operador | Atividades dos seus setores | Execução, ocorrência e status permitido |
| Gerente de Produção | Todos os pedidos e setores | Prioridade, prazo, exceção, entrega, remessa e correção justificada |
| Vendedor | Todos os pedidos | Prazo, desmembramento, correção sem registro operacional e solicitação de importação |
| Expedição | Itens disponíveis e histórico | Entrega total/parcial e remessa programada |
| Responsável pelo Sistema | Cadastros | Usuários, setores, perfis e permissões |
| Responsável Técnico | Integração, jobs e logs | Ações técnicas autorizadas |

A permissão é verificada **no servidor**, não apenas escondida no menu. A matriz fica em `src/modules/usuarios/permissoes.ts` e é aplicada nas rotas e nos casos de uso.

### 4.5 Decisões de produto que explicam o MVP

| Decisão | Por que |
| --- | --- |
| Banco próprio em português | Separar o domínio operacional do schema legado e evoluir sem migração do ERP |
| Conector local read-only | O legado não é acessível pela nuvem e não deve receber escrita |
| Unidade por item | A fábrica lida com peças e metros; somar tudo produziria número falso |
| Entrega acima do disponível bloqueada | Evita comprometer o que não existe; a exceção é consciente e auditada |
| Prazo opcional | Muitos pedidos reais não têm data; o sistema não inventa uma |
| Ocorrência com motivo | Permite analisar perda, refugo, indisponibilidade e parada |
| Remessa programada | O vendedor acompanha a promessa sem alterar a produção |
| Auditoria desde o MVP | Sem trilha, a exceção vira regra e a divergência vira palavra |

## 5. Telas e funcionalidades

Esta seção usa **capturas reais do sistema**, não mockups. As imagens foram geradas em ambiente de demonstração com pedidos de amostra; os dados são fictícios ou de teste.

### 5.1 Mapa de telas

| Área | Telas | Objetivo |
| --- | --- | --- |
| Acesso | Login e redirecionamento por perfil | Autenticar e levar cada pessoa ao seu trabalho |
| Vendas | Lista de pedidos e detalhe | Importar, filtrar, acompanhar saldo e disponibilidade |
| Gerência | Painel, pedidos, detalhe e ocorrências | Decidir prioridade, prazo, exceção e correção |
| Operação | Meus pedidos, atividade, ocorrências e ordem | Executar e registrar o trabalho |
| Expedição | Itens disponíveis, entregas e remessas | Entregar o que está disponível e manter o saldo |
| Administração | Usuários, setores e regras | Garantir acesso e classificação correta |

### 5.2 Vendedor: autonomia para responder ao cliente

![Lista de pedidos do vendedor, com busca, filtros e status](img/vendedor-lista.png)

*Figura 1 — Vendas. O vendedor busca por número ou cliente, vê status, previsão e pendências e solicita a importação de um pedido pelo número. O valor está em não precisar abrir o ERP nem ligar para a produção para saber o que existe.*

![Detalhe do pedido com solicitado, executado, entregue e disponível por item](img/vendedor-detalhe.png)

*Figura 2 — Detalhe do pedido. Cada item mostra quantidade solicitada, executada, entregue, pendente e disponível, além de prazo e histórico. É a resposta pronta para “quanto falta?” e “posso entregar?”.*

O detalhe também evidencia uma decisão importante: **os totais são por unidade**. Um pedido com peças e metros não exibe um número único que mistura grandezas. O vendedor vê o saldo certo por linha, não uma média enganosa.

### 5.3 Gerente: exceção, não relatório

![Painel do gerente com produção por setor, alertas e ocorrências](img/gerente-painel.png)

*Figura 3 — Painel do gerente. Produção por setor, pedidos ativos, alertas de atrasados, parados e não encaminhados, além do resumo de ocorrências. O painel foi desenhado para responder “o que exige decisão agora?”, não para listar tudo.*

![Detalhe do pedido na visão do gerente, com prioridade, prazo e exceções](img/gerente-detalhe.png)

*Figura 4 — Detalhe do pedido (gerente). O gerente define prioridade e prazo, corrige setor com justificativa e autoriza exceção de entrega com motivo obrigatório. Toda ação sensível gera auditoria.*

O alerta de **pedido parado** usa um parâmetro (`ALERTA_PARADO_DIAS`, padrão 5): se não há execução há mais de N dias, o pedido aparece. É uma resposta direta à dor “não existe controle preciso para identificar atraso”.

### 5.4 Operador: registro em poucos toques

![Operador no celular: fila, execução e ocorrências](img/operador-meus-pedidos.png|img/operador-atividade.png|img/operador-ocorrencias.png)

*Figura 5 — Operador em 390×844. À esquerda, a fila “Meus pedidos” com o botão “Abrir atividade”; no centro, a execução com quantidade, perda/refugo e ocorrência; à direita, o histórico das próprias ocorrências. A separação em três telas reduz a densidade e evita que o operador procure o botão certo no meio do formulário.*

A decisão de separar **fila**, **execução** e **ocorrências** veio do diagnóstico de uso: a tela única original concentrava execução, ocorrência e ordem, aumentando o custo cognitivo no chão de fábrica. No celular, a navegação vira gaveta e as tabelas viram cartões.

### 5.5 Expedição: o que pode sair

![Itens disponíveis para entrega na expedição](img/expedicao-itens.png)

*Figura 6 — Expedição. A tela mostra o que está disponível, permite registrar entrega total ou parcial e mantém o histórico. A entrega acima do disponível é bloqueada; quando há exceção, o gerente autoriza com motivo e o log registra a decisão.*

### 5.6 Administração: acesso e classificação

![Cadastro de setores e regras de classificação](img/admin-setores.png)
![Cadastro de usuários, perfis e vínculo com setores](img/admin-usuarios.png)

*Figura 7 — Administração. Acima, setores e regras de classificação; abaixo, usuários, perfis e vínculos. O vínculo usuário-setor é muitos-para-muitos, porque um operador pode atuar em mais de um setor.*

### 5.7 Ordem de produção

![Ordem de produção imprimível](img/operador-ordem.png)

*Figura 8 — Ordem de produção. A impressão preserva o artefato que a fábrica já conhece, mas com dados do sistema: cliente, pedido, item, setor, quantidade e responsável. É a ponte entre o digital e o chão de fábrica, sem exigir que todos abandonem o papel no primeiro dia.*

### 5.8 O que cada tela entrega

| Tela | Ação principal | Valor para o negócio |
| --- | --- | --- |
| Login | Autenticar | Acesso certo por perfil, sessão segura |
| Vendas | Importar e consultar | Menos digitação, resposta ao cliente |
| Detalhe do pedido | Ver saldo e disponibilidade | Fim da conta manual no papel |
| Painel | Ver alertas e produção | Decisão por exceção |
| Meus pedidos | Abrir atividade | Fila clara para o operador |
| Atividade | Apontar execução e ocorrência | Histórico no momento real |
| Ocorrências | Registrar e consultar | Causa rastreável, não impressão |
| Expedição | Entregar | Saldo confiável e exceção auditada |
| Administração | Cadastrar | Governança de acesso e classificação |
| Ordem | Imprimir | Continuidade do processo físico |

## 6. Valor agregado e indicadores

### 6.1 Ganhos por persona

| Persona | Antes | Depois | Tipo de ganho |
| --- | --- | --- | --- |
| Operador | Papel, anotação, dúvida sobre quantidade | Fila e apontamento no celular | Tempo e redução de erro |
| Gerente | Status perguntando, atraso descoberto tarde | Painel com alertas e ocorrências | Decisão e previsibilidade |
| Vendedor | Dependência do gerente | Consulta autônoma de saldo e disponibilidade | Velocidade de resposta |
| Expedição | Conferência no papel | Disponível calculado e entrega registrada | Acurácia e rastreabilidade |
| Administração | Acesso informal | Perfis e permissões no servidor | Governança |
| Técnico | Erro silencioso | Job, tentativa, log e health | Sustentação |

### 6.2 Indicadores do piloto

Nenhum número abaixo é resultado medido; são **métricas de acompanhamento** com meta a validar no piloto. Essa distinção é deliberada: o MVP instrumenta o processo, não fabrica ROI.

| Indicador | Como medir | Fonte | Linha de base | Meta do piloto |
| --- | --- | --- | --- | --- |
| Cobertura de apontamentos | Itens com apontamento ÷ itens executados | `apontamentos` | Papel, sem medição | ≥ 90% |
| Tempo de resposta ao cliente | Da pergunta à resposta com saldo | Amostra de atendimentos | Consulta verbal | ≤ 2 min |
| Pedidos com prazo definido | Pedidos com prazo ÷ pedidos ativos | `pedidos_itens.prazo_entrega` | Não medido | ≥ 80% |
| Acurácia do saldo | Itens conferidos sem divergência ÷ itens conferidos | Conferência + sistema | Papel/planilha | ≥ 98% |
| Entregas rastreadas | Entregas registradas ÷ saídas realizadas | `entregas` | 0 | 100% |
| Ocorrências com motivo | Ocorrências com motivo ÷ ocorrências | `ocorrencias` | Registro inconsistente | ≥ 90% |
| Detecção de atraso | Atrasados sinalizados ÷ atrasados reais | `GET /api/indicadores/alertas` | Sem controle | 100% após 1 semana |
| Adoção | Usuários ativos semanais ÷ cadastrados | Sessão/auditoria | — | ≥ 80% |
| Tempo de importação | p95 do job | `jobs_integracao` | — | ≤ 30 s |
| Divergência sem tratamento | Divergências abertas há mais de 7 dias | `ocorrencias` | — | 0 |

### 6.3 Como o piloto valida a hipótese

O piloto sugerido é de **8 semanas**, com um setor líder e um grupo de controle informal (pedidos acompanhados pelo processo antigo). Três hipóteses guiam a decisão:

- **H1 — Adoção:** o operador registra a execução no momento em que ela acontece, não depois. Se a cobertura ficar abaixo de 70%, o problema é de fluxo, não de treinamento.
- **H2 — Autonomia:** o vendedor responde ao cliente sem acionar o gerente. Se a consulta ainda passar pelo gerente, a tela não está clara ou o dado não é confiável.
- **H3 — Exceção:** o gerente usa o painel para decidir, não para conferir. Se ele continuar perguntando status, o alerta não está calibrado.

Cada hipótese tem um critério de **persistir, ajustar ou pivotar**. O piloto não é uma demo longa; é um experimento com decisão.

### 6.4 O que ainda não podemos afirmar

- Não há medição de economia de horas ou de aumento de receita.
- Não há operação contínua em produção na 3E; as evidências são de ambiente hospedado e demonstração.
- O custo do processo atual é qualitativo, baseado na entrevista, não em cronometragem.
- A redução de retrabalho é uma hipótese plausível, não um resultado observado.

Declarar isso não enfraquece o MVP: **protege a decisão**. Um produto que sabe o que ainda não provou é mais confiável do que uma planilha de ROI sem lastro.

## 7. Modelo de negócio

### 7.1 Business Model Canvas

![Business Model Canvas do 3E Operações como hipótese de negócio](img/business-model-canvas.png)

O canvas é uma **hipótese acadêmica** para discussão com a 3E. Ele não representa contrato, preço aprovado ou projeção financeira fechada. O objetivo é mostrar que o produto tem um caminho de sustentação econômica coerente com o problema que resolve.

### 7.2 Proposta de valor

Para a 3E Ferro e Aço:

- **visão única do pedido** entre venda, produção e entrega;
- **menos dependência de papel** e de memória operacional;
- **saldo e disponibilidade confiáveis** para o vendedor responder ao cliente;
- **exceção controlada**, com motivo e auditoria;
- **base de dados** para medir atraso, perda e produtividade.

Para um cliente externo (se o produto for ofertado):

- uma camada operacional que **convive com o ERP existente**, sem migração traumática;
- implantação menor que a de um ERP industrial;
- foco no problema real de quem produz por setor e entrega parcial.

### 7.3 Receita, custos e break-even ilustrativo

Os valores abaixo são **ilustrativos**, em reais, para discussão. Não foram praticados nem validados com o cliente.

| Item | Faixa ilustrativa | Observação |
| --- | --- | --- |
| Implantação + treinamento | R$ 8.000 – 15.000 (única) | Configuração, conectividade, treinamento por perfil |
| Assinatura mensal | R$ 1.200 – 2.500/mês | Empresa, até 30 usuários |
| Suporte e evolução | R$ 800 – 1.500/mês | Opcional, com SLA |
| Alternativa | Licença interna | Se o produto ficar restrito ao grupo 3E |

| Custo mensal ilustrativo | Valor |
| --- | --- |
| Infraestrutura (hospedagem, banco, túnel, backups) | R$ 300 – 700 |
| Sustentação (0,2 FTE de suporte/engenharia) | R$ 4.000 – 6.000 |
| Ferramentas e monitoramento | R$ 200 – 500 |
| **Custo fixo aproximado** | **R$ 5.000 – 7.000** |

Com preço de R$ 1.800/mês e custo variável de R$ 300 por cliente, a margem de contribuição é de R$ 1.500. Considerando custo fixo de R$ 6.000:

**break-even = 6.000 ÷ 1.500 = 4 clientes**

| Cenário | Clientes | Receita mensal | Custo total | Resultado |
| --- | ---: | ---: | ---: | ---: |
| Pessimista | 2 | R$ 3.600 | R$ 6.600 | −R$ 3.000 |
| Break-even | 4 | R$ 7.200 | R$ 7.200 | R$ 0 |
| Base | 6 | R$ 10.800 | R$ 7.800 | +R$ 3.000 |
| Otimista | 10 | R$ 18.000 | R$ 9.000 | +R$ 9.000 |

> **Como ler esta tabela.** É um exercício de sensibilidade, não uma previsão. O ponto importante é que o modelo não depende de escala extrema: com poucos clientes industriais, a operação se sustenta. Se o produto ficar só na 3E, o valor não é receita externa, e sim redução de retrabalho e melhoria de decisão.

### 7.4 Go-to-market e validação comercial

| Etapa | Ação | Critério de avanço |
| --- | --- | --- |
| 1. Piloto 3E | 8 semanas, um setor líder | Métricas do capítulo 6 dentro da meta |
| 2. Caso de uso | Documentar antes/depois com dados | Evidência reproduzível, não depoimento |
| 3. Oferta inicial | Implantação + assinatura | 2 clientes pagantes ou 1 contrato interno |
| 4. Expansão | Outras indústrias com ERP legado | Pipeline qualificado e custo de implantação previsível |

O risco comercial não é tecnológico; é de **padronização**. Cada cliente tem um ERP e um processo. O produto precisa provar que o núcleo — pedido, setor, execução, saldo, entrega — é comum o suficiente para justificar a implantação.

## 8. Ferramentas, tecnologias e arquitetura

### 8.1 Stack

| Camada | Tecnologia | Versão | Por que |
| --- | --- | --- | --- |
| Aplicação | Next.js | 16.4.3 | Fullstack, rotas de API e renderização no mesmo deploy |
| Interface | React | 19.3.0 | Componentização e ecossistema |
| Estilo | Tailwind CSS | 4.3.3 | Consistência visual e responsividade |
| Linguagem | TypeScript | 5.9.3 | Contratos e segurança em tempo de compilação |
| ORM | Prisma | 7.10.0 | Schema versionado e acesso tipado |
| Banco | MySQL | 8.4 | Maturidade, custo e aderência ao legado |
| Validação | Zod | 4.6.5 | Entrada validada na borda |
| Testes | Vitest | 5.0.1 | Unitários e integração rápidos |
| E2E | Playwright | 1.63.0 | Fluxos reais em navegador |
| Hospedagem | Railway | — | Deploy da aplicação e do banco |
| Integração | Cloudflare Access/Tunnel | — | Expor o conector sem expor o MySQL legado |
| Conector | Node.js | 22+ | Processo separado na rede da 3E |

### 8.2 Arquitetura

![Arquitetura: navegador, Next.js no Railway, MySQL próprio e integração read-only](img/arquitetura.png)

O desenho é um **monólito modular**: uma aplicação implantável, com fronteiras internas claras.

- `src/app/` — páginas, Route Handlers e composição de interface; camada fina.
- `src/modules/` — casos de uso, entidades e regras; não importa `next`.
- `src/shared/` — banco, validação, tempo e utilitários.
- `connector-local/` — processo separado, que conhece o schema legado.

Essa separação permite testar o domínio com fakes, trocar a fonte de dados e evoluir a interface sem reescrever regra de negócio.

### 8.3 Integração com o Top Gerente

O fluxo de importação é **sob demanda**, não uma sincronização contínua:

1. O vendedor informa o número do pedido.
2. A API cria um `jobs_integracao` e chama o conector por HTTPS autenticado.
3. O conector executa `SELECT` no MySQL do Top Gerente, com usuário somente leitura.
4. O resultado é normalizado e devolvido por callback assinado.
5. A API grava pedido e itens em transação, com chave de idempotência.
6. Falhas transitórias são retentadas com backoff; falhas permanentes ficam registradas.
7. O vendedor acompanha o job e o resultado.

| Salvaguarda | Implementação |
| --- | --- |
| Legado protegido | Usuário MySQL com `SELECT` e tabelas mapeadas |
| Sem exposição direta | MySQL legado não é acessível pela internet |
| Idempotência | Mesma chave não duplica pedido/item |
| Retentativa | Backoff para erro transitório, sem loop infinito |
| Rastreabilidade | Job, tentativa, erro e evento em auditoria |
| Observabilidade | `GET /api/health` e monitoramento de jobs |

### 8.4 Segurança e privacidade

- Sessão em cookie **httpOnly**, assinado, com expiração.
- Senha com **scrypt**; nunca em texto puro.
- Autorização por perfil **no servidor**, com matriz central.
- Segredos em cofre de ambiente; nenhuma credencial em documento.
- Dados pessoais limitados ao necessário para o pedido.
- Auditoria de ações sensíveis, com autor, antes e depois.
- Acesso ao legado por menor privilégio.

> **Lição aprendida.** Durante o projeto, uma documentação compartilhada no Notion continha credenciais em texto puro. O problema foi corrigido, mas a lição ficou: **credencial não mora em documento compartilhado**, nem em print, nem em histórico de conversa. Este relatório não reproduz nenhum segredo.

### 8.5 Operação e deploy

| Item | Situação |
| --- | --- |
| Deploy | Manual por CLI no Railway; auto-deploy desligado |
| Banco | Migração aplicada por `prisma migrate deploy` |
| Conector | Processo na rede da 3E, publicado por túnel |
| Backup | Rotina do provedor + backup lógico antes de migração |
| Monitoramento | Health check, logs de job e auditoria |
| Rollback | Reimplantar versão anterior; migrações são aditivas |
| Runbook | `docs/go-live.md` e `docs/operacao.md` |

## 9. Spec-driven development

### 9.1 Por que o método importou

O projeto tinha um risco clássico de software acadêmico: muita ambição, pouca rastreabilidade. O método **spec-driven** foi adotado para garantir que cada funcionalidade nascesse de um requisito, tivesse um desenho, fosse quebrada em tarefas e só fosse considerada pronta com evidência.

O ciclo usado foi o `tlc-spec-driven`:

| Fase | Artefato | Pergunta que responde |
| --- | --- | --- |
| Specify | `spec.md` | Qual problema, para quem, com quais critérios verificáveis? |
| Design | `design.md` | Como resolver, com quais contratos e trade-offs? |
| Tasks | `tasks.md` | O que fazer, em que ordem, com qual definição de pronto? |
| Execute | `validation.md` | O que foi executado e qual evidência prova? |

### 9.2 As 15 features

| Grupo | Features |
| --- | --- |
| Fundação e acesso | `frontend-fundacao`, `usuarios-e-permissoes` |
| Integração e pedidos | `importacao-pedido-por-numero`, `setores-e-classificacao` |
| Produção | `producao-e-fila`, `ocorrencias`, `prazos-e-alertas` |
| Expedição e saldo | `disponibilidade-e-entregas`, `alertas-remessas-e-sugestao` |
| Gestão e indicadores | `indicadores-e-consulta`, `lacunas-operacionais` |
| Interface | `frontend-prototipo`, `frontend-visual`, `frontend-perfis` |
| Qualidade | `qualidade-e-fechamento` |

Cada pasta contém `spec.md`, `design.md`, `tasks.md` e `validation.md`. Todos os `validation.md` estão em **PASS**.

### 9.3 Requisitos verificáveis e gates

Os requisitos foram escritos em **EARS** (Easy Approach to Requirements Syntax), com critérios que podem ser testados. Exemplo de forma:

> Quando o operador registrar uma execução com quantidade acima do pendente, o sistema deve bloquear o apontamento e exibir a quantidade máxima permitida.

Isso evita o requisito vago (“o sistema deve validar a quantidade”) e permite um teste direto.

Os gates eram executados antes de considerar uma feature pronta:

| Gate | Comando | Critério |
| --- | --- | --- |
| Tipos | `npm run typecheck` | Sem erro |
| Lint | `npm run lint` | Sem erro |
| Testes | `npm test` | Sem falha |
| Build | `npm run build` | Build concluído |
| Validação funcional | `validation.md` | Evidência anexada |

Além dos gates, o projeto usou **verificação independente**: um agente verificador, sem participar da implementação, confronta a entrega com o requisito e exige evidência. Se não há prova, não há PASS.

### 9.4 Trabalho paralelo com quatro pessoas

O prompt real registrado no projeto foi:

> “Como dividir essas tasks em uma equipe de 4 pessoas que usam spec driven e querem trabalhar de forma paralela?”

A resposta adotada foi **contrato primeiro, trilha depois**:

| Trilha | Dono | Fronteira |
| --- | --- | --- |
| Integração e pedidos | Pessoa 1 | Conector, job, importação e normalização |
| Produção e ocorrências | Pessoa 2 | Fila, apontamento, ocorrência e prazos |
| Expedição e saldo | Pessoa 3 | Disponibilidade, entrega, exceção e views |
| Interface e administração | Pessoa 4 | Shell, telas por perfil, usuários e setores |

As regras de convivência eram: contratos de API acordados antes de codar, ownership de arquivos por trilha, branches curtas, gates iguais para todos e uma integração diária. O verificador independente entrava no fim de cada feature, não no fim do projeto.

### 9.5 Lições aprendidas

- **Especificar reduz retrabalho.** O maior ganho não foi documental; foi impedir que cada pessoa interpretasse “saldo” de um jeito.
- **Teste sem critério vira espelho da implementação.** A revisão de testes precisou perguntar “isso prova o requisito?”, não “isso passa?”.
- **Gate determinístico vale mais que memória.** Um script que falha é mais confiável que uma checklist lembrada no fim do dia.
- **Segurança é processo.** A credencial exposta no Notion mostrou que o risco não estava no código, mas na rotina de documentar.
- **Nem tudo precisa de agente.** Subagentes somente leitura ajudaram na revisão; decisões de produto continuaram humanas.

## 10. Banco de dados

### 10.1 Visão geral

O banco próprio `3e_operacoes_v2` (MySQL 8.4) tem **14 tabelas e 5 views**, em uma única migração consolidada (`20261031000000_banco_pt_v2`). A nomenclatura é em português para aproximar o modelo do domínio e reduzir a tradução mental entre negócio e código.

| Categoria | Tabelas | Papel |
| --- | --- | --- |
| Identidade e acesso | `usuarios`, `usuarios_perfis`, `usuarios_setores`, `setores` | Quem é, o que pode e onde atua |
| Classificação | `regras_classificacao` | Produto/código/descrição → setor |
| Comercial e operação | `pedidos`, `pedidos_itens` | Cabeçalho e item com setor, status, prioridade e prazo |
| Execução | `apontamentos` | Quantidade produzida/separada, perda, pausa |
| Ocorrências | `ocorrencias`, `motivos_ocorrencia` | Evento e catálogo de causas |
| Entrega | `entregas`, `entregas_previstas` | Saída realizada e remessa programada |
| Integração | `jobs_integracao` | Importação, tentativa, erro e estado |
| Auditoria | `logs_auditoria` | Quem alterou o quê, quando e por quê |

### 10.2 Relações principais

```text
usuarios 1 ── N usuarios_perfis
usuarios 1 ── N usuarios_setores N ── 1 setores
setores 1 ── N regras_classificacao
setores 1 ── N pedidos_itens
pedidos 1 ── N pedidos_itens
pedidos_itens 1 ── N apontamentos
pedidos_itens 1 ── N ocorrencias N ── 1 motivos_ocorrencia
pedidos_itens 1 ── N entregas
pedidos_itens 1 ── N entregas_previstas
pedidos 1 ── N jobs_integracao
usuarios 1 ── N logs_auditoria
```

A regra de ouro é **não excluir histórico**: usuários e setores são inativados, não apagados. As chaves estrangeiras usam `RESTRICT` onde a exclusão quebraria a trilha e `CASCADE` apenas em vínculos que não fazem sentido sozinhos.

### 10.3 As cinco views

| View | O que entrega | Por que existe |
| --- | --- | --- |
| `vw_atividades` | Item com setor, status, prioridade e prazo | Padroniza a leitura da atividade operacional |
| `vw_item_saldos` | Solicitado, executado, entregue, pendente e disponível | Centraliza a fórmula do saldo, sem somar unidades diferentes |
| `vw_fila_setor` | Fila por setor, excluindo concluídos | Evita repetir a regra da fila em cada consulta |
| `vw_pedido_resumo` | Contagens por status e previsão | Alimenta lista e painel sem `N+1` |
| `vw_eventos_job_integracao` | Eventos de job a partir da auditoria | Preserva a leitura histórica após a consolidação |

As views não substituem o domínio; elas **reduzem duplicação de consulta** e mantêm a fórmula em um lugar só. A regra de negócio continua testada no código.

### 10.4 Modelo de dados essencial

![Modelo de dados essencial: 14 tabelas e 5 views](img/modelo-dados-essencial.png)

*Figura — Modelo de dados essencial. O MER completo, com todas as colunas, está em `docs/diagramas/mer-banco-pt-v2.png`.*

### 10.5 ETL e validação da migração

A migração para o modelo em português foi validada com dados reais de amostra:

| Verificação | Resultado |
| --- | ---: |
| Pedidos migrados | 10 |
| Itens migrados | 63 |
| Apontamentos migrados | 16 |
| Soma executada | 206 |
| Entregas migradas | 9 |
| Soma entregue | 145 |
| Registros órfãos | 0 |
| Backup pré-migração | `3e_operacoes_backup_20261031` |

A soma executada e a soma entregue foram conferidas contra a origem. O ETL não foi executado às cegas: houve backup, contagem e validação de integridade antes de considerar a migração concluída.

## 11. Qualidade e evidências

### 11.1 Estratégia de testes

| Nível | Ferramenta | O que cobre |
| --- | --- | --- |
| Unitário | Vitest | Regras de saldo, unidade, permissão, classificação |
| Integração | Vitest + banco/fakes | Rotas, casos de uso, jobs e transações |
| Componente | Testing Library | Formulários, estados de tela e acessibilidade básica |
| Ponta a ponta | Playwright | Login, perfis, fluxos principais e responsividade |
| Manual assistida | Scripts de validação | UI por perfil e melhorias |

A suíte tem **137 arquivos** e **1.239 testes**. O volume não é vaidade: ele existe porque as regras de saldo, unidade e permissão são fáceis de quebrar sem perceber.

### 11.2 Execução atual

| Métrica | Resultado |
| --- | ---: |
| Arquivos de teste | 137 |
| Testes executados | 1.239 |
| Passando | 1.195 |
| Ignorados | 42 |
| Falhando | 2 |
| Duração | ~97 s |

As duas falhas foram **timeouts de 5 s** em dois arquivos da página do vendedor, ocorridos sob carga paralela de 137 workers. Os mesmos arquivos, reexecutados isoladamente, passaram **56/56**. Isso não é um verde maquiado: é um teste instável sob contenção, e o registro correto é este.

| Verificação | Resultado |
| --- | --- |
| `npm run typecheck` | Sem erros |
| `npm run lint` | 0 erros, 10 avisos |
| `npm test` | 1.195 passando, 42 ignorados, 2 timeouts |
| Reexecução isolada | 56/56 passando |
| Build | Concluído |

### 11.3 Validação de interface e fluxos

| Evidência | Resultado |
| --- | --- |
| Validação de UI | 15/15 |
| Validação de melhorias | 16/16 |
| Playwright local | 9/9 |
| Playwright adicional | 11/11 |
| Health check hospedado | 200 |
| Login hospedado | 200 |

As capturas deste relatório vêm dessas execuções. Elas mostram o sistema real, com dados de demonstração, não uma maquete.

### 11.4 Limites da cobertura

- O teste de carga não é parte da suíte; o timeout sob paralelismo é um sinal, não uma medição de produção.
- Acessibilidade foi tratada no desenho, mas não há auditoria WCAG completa com leitor de tela.
- O conector local tem testes de contrato, mas a rede da 3E ainda não foi exercitada em produção contínua.
- O ETL foi validado com amostra; volumes maiores exigem nova rodada.
- Não há teste de invasão nem revisão externa de segurança.

## 12. Entrega, operação e roadmap

### 12.1 O que está pronto

| Área | Estado |
| --- | --- |
| Fluxo de pedido, produção e entrega | Funcional |
| Importação sob demanda | Funcional em ambiente de validação |
| Painel, alertas e ocorrências | Funcional |
| Administração e permissões | Funcional |
| Banco em português + views | Migrado e validado |
| Testes e gates | 1.195 passando; 2 timeouts sob carga |
| Deploy hospedado | Validado com health 200 |

### 12.2 O que ainda não está pronto para operação contínua

| Lacuna | Impacto | Encaminhamento |
| --- | --- | --- |
| Offline | Operação depende de rede | Decidir por cache local ou aceitar conectividade |
| Cancelamento | Pedido cancelado não tem fluxo próprio | Especificar status e reflexo no saldo |
| Divergência | Resolução é operacional, sem fluxo assistido | Desenhar aprovação e conciliação |
| Histórico de atraso | Não há indicador histórico confiável | Instrumentar e acumular linha de base |
| Deploy manual | Risco operacional e dependência de pessoa | Pipeline com aprovação e rollback |
| Conector em produção | Depende da rede e do host da 3E | Instalar, monitorar e documentar |
| Testes instáveis | Ruído sob carga | Isolar tempo, revisar workers ou ampliar timeout |

### 12.3 Riscos e mitigação

| Risco | Probabilidade | Impacto | Mitigação |
| --- | --- | --- | --- |
| Schema legado mudar | Média | Alto | Mapeamento versionado + teste de contrato |
| Conector ficar offline | Média | Alto | Monitoramento, retentativa e alerta |
| Baixa adesão do operador | Média | Alto | Piloto, treinamento curto e fluxo mobile |
| Divergência de saldo | Média | Alto | Conferência, auditoria e exceção controlada |
| Credencial exposta | Baixa | Alto | Cofre, rotação e revisão de documentação |
| Deploy manual falhar | Média | Médio | Runbook, backup e rollback |
| Escopo crescer sem critério | Alta | Médio | Backlog com fase e definição de pronto |

### 12.4 Roadmap

| Horizonte | Entrega | Critério de saída |
| --- | --- | --- |
| **Agora** | Piloto em um setor, com métricas do capítulo 6 | 8 semanas de uso e critérios H1–H3 avaliados |
| **Próximo** | Offline decidido, cancelamento, divergência assistida, histórico de atraso | Features especificadas e validadas |
| **Depois** | Pipeline de deploy, notificações, consolidação multiunidade, multiempresa | Demanda validada e custo estimado |

### 12.5 Critérios de aceite para go-live

- Conector instalado na rede da 3E, com usuário `SELECT` e túnel monitorado.
- Backup e restauração testados.
- Migração aplicada sem perda; contagens conferidas.
- Perfis e permissões revisados com o cliente.
- Treinamento mínimo por perfil concluído.
- Fluxo de exceção de entrega acordado com a gerência.
- Plano de suporte e janela de atendimento definidos.
- Métricas do piloto instrumentadas antes do primeiro dia.

## 13. Conclusão

O 3E Operações nasceu de uma constatação simples: o pedido existe no ERP, mas a **operação que o cumpre** não existe em lugar nenhum além do papel. O MVP resolveu essa ausência com um recorte deliberado — pedido, setor, execução, saldo e entrega — e com uma disciplina igualmente deliberada: cada funcionalidade nasceu de um requisito, foi desenhada, testada e verificada.

O resultado não é um ERP novo. É uma camada que **respeita o legado**, dá ao operador uma fila clara, ao gerente uma visão de exceção, ao vendedor uma resposta e à expedição um saldo confiável. É, acima de tudo, uma base para medir o que antes era opinião.

O que falta também está claro: operação offline, cancelamento, divergência assistida, histórico de atraso e deploy automatizado. Nenhuma dessas lacunas esconde o valor do que foi entregue; todas apontam para o próximo ciclo.

Se o piloto confirmar as hipóteses, o produto deixa de ser uma promessa e passa a ser uma prática. Se não confirmar, o sistema já terá produzido o dado necessário para corrigir o rumo. Em ambos os casos, a decisão será melhor do que era quando o pedido vivia no papel.

## Anexo A — Rastreabilidade

| História | Requisitos | Telas | Evidência principal |
| --- | --- | --- | --- |
| HU01 Operador | RF003, RF004, RF005, RF018 | Meus pedidos, atividade, ocorrências, ordem | Validação de UI 15/15; capturas mobile |
| HU02 Gerente | RF002, RF006, RF007, RF012, RF016 | Painel, pedidos, detalhe, ocorrências | Playwright 9/9; painel com alertas |
| HU03 Vendedor | RF001, RF008, RF009, RF011 | Lista e detalhe do pedido | Playwright 11/11; capturas de vendas |
| HU04 Expedição | RF009, RF010, RF011 | Expedição, detalhe | Validação de melhorias 16/16 |
| HU05 Administração | RF013, RF014, RF015 | Usuários, setores | Capturas de administração |
| HU06 Técnico | RF001, RF016, RF017 | Jobs, logs, health | Health 200; logs de integração |

## Anexo B — Glossário

| Termo | Significado |
| --- | --- |
| **Top Gerente** | ERP legado da 3E; fonte oficial dos dados comerciais |
| **Item operacional** | Linha do pedido com setor, unidade e saldo próprios |
| **Desmembramento** | Classificação dos itens de um pedido por setor |
| **Apontamento** | Registro de quantidade executada, perda ou pausa |
| **Ocorrência** | Evento que afeta a execução, com motivo e responsável |
| **Disponível** | Executado conforme menos entregue |
| **Pendente** | Solicitado menos executado |
| **Remessa** | Entrega programada, com número e data prevista |
| **Exceção de entrega** | Autorização do gerente para entregar acima do disponível |
| **Job de integração** | Execução de importação de um pedido do legado |
| **View** | Consulta SQL que padroniza leitura e reduz duplicação |

## Anexo C — Fontes e evidências

| Documento | Uso neste relatório |
| --- | --- |
| `docs/requisitos.md` e `docs/fontes/requisitos-original.md` | HU, RF e RFN |
| `docs/regras-negocio.md` | Fórmulas e regras de saldo, unidade e entrega |
| `docs/fontes/entrevista-original.md` | Dores, processo atual e volume operacional |
| `docs/diagnostico-operador.md` | Decisões de UX do operador |
| `docs/arquitetura.md` e `docs/relatorio-tecnico.md` | Stack, limites e integração |
| `docs/perfis-permissoes.md` | Matriz de perfis |
| `docs/banco-tabelas-relacionamentos.md` | Dicionário das 14 tabelas |
| `docs/banco-evolucao-2026-10-31.md` | ETL e validação da migração |
| `docs/wireframes/INVENTARIO-TELAS.md` | Mapa de telas e permissões |
| `docs/validacao-hospedada.md` | Health 200 e validação no Railway |
| `.specs/features/*` | Spec, design, tasks e validation |
| `docs/video/*` | Capturas reais usadas nas figuras |

## Anexo D — Checklist de demonstração

1. Login como vendedor e importação de um pedido pelo número.
2. Abertura do detalhe e leitura de solicitado, executado, entregue e disponível.
3. Login como gerente e leitura dos alertas do painel.
4. Definição de prioridade e prazo em um pedido.
5. Login como operador no celular e abertura de uma atividade.
6. Apontamento de execução com perda e ocorrência.
7. Login como expedição e registro de entrega parcial.
8. Tentativa de entrega acima do disponível e demonstração do bloqueio.
9. Autorização de exceção pelo gerente, com motivo e auditoria.
10. Consulta do vendedor ao saldo atualizado.
11. Administração de usuário, perfil e setor.
12. Impressão da ordem de produção.
