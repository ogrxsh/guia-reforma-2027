/**
 * Guia Reforma 2027 — Configurações e Regras Oficiais
 *
 * Edite apenas as constantes abaixo para atualizar datas, links e contato.
 * Toda a lógica de cálculo e os textos oficiais ficam isolados neste arquivo.
 */

const CONFIG = {
  DATA_VERIFICACAO: "22/12/2026",
  CHECKOUT_URL: "https://SEU_CHECKOUT_AQUI",
  BREVO_ENABLED: true,
  EMAIL_CONTATO: "SEU_EMAIL_AQUI",
};

/**
 * Compatibilidade direta caso scripts externos ou páginas leiam as constantes globais.
 */
const DATA_VERIFICACAO = CONFIG.DATA_VERIFICACAO;
const CHECKOUT_URL = CONFIG.CHECKOUT_URL;
const BREVO_ENABLED = CONFIG.BREVO_ENABLED;
const EMAIL_CONTATO = CONFIG.EMAIL_CONTATO;

/**
 * Aviso oficial exibido sempre no topo da tela de resultado.
 */
const AVISO_DATAS_OFICIAIS = {
  titulo: "Atenção às datas oficiais em vigor",
  itens: [
    {
      tipo: "alerta",
      data: "1º de janeiro de 2027",
      label: "NFS-e de locação",
      descricao: "Continua prevista para 1º de janeiro de 2027.",
    },
    {
      tipo: "oficial",
      data: "1º de março de 2027",
      label: "Cobrança de CBS / IBS / IS",
      descricao:
        "Adiada para 1º de março de 2027 por decisão do STF (ainda pendente de referendo).",
    },
  ],
};

/**
 * Definição dos perfis e perguntas do quiz (Passo 1, 2 e 3).
 */
const QUIZ_CONFIG = {
  perfis: [
    {
      id: "aluguel",
      titulo: "Aluguel / Locação de imóveis (PF)",
      subtitulo: "Recebe aluguéis no CPF (residencial, comercial ou temporada)",
      icone: "home",
    },
    {
      id: "autonomo_mei",
      titulo: "Autônomo / Pessoa Física ou MEI",
      subtitulo: "Trabalha por conta própria no CPF ou possui CNPJ MEI",
      icone: "briefcase",
    },
    {
      id: "simples",
      titulo: "Simples Nacional (ME / EPP)",
      subtitulo: "Empresa optante pelo Simples Nacional",
      icone: "building",
    },
  ],
  etapas: {
    aluguel: [
      {
        id: "faturamento_aluguel",
        pergunta: "Qual é o seu faturamento anual aproximado com aluguéis?",
        ajuda: "Considere a soma bruta de todos os aluguéis recebidos no ano pelo seu CPF.",
        opcoes: [
          {
            valor: "ate_260",
            label: "Até R$ 260,5 mil por ano",
            detalhe: "Média de até ~R$ 21,7 mil por mês",
          },
          {
            valor: "acima_260",
            label: "Acima de R$ 260,5 mil por ano",
            detalhe: "Média acima de ~R$ 21,7 mil por mês",
          },
          {
            valor: "nao_sei",
            label: "Não tenho certeza agora",
            detalhe: "Quero entender o critério de referência",
          },
        ],
      },
      {
        id: "qtd_imoveis",
        pergunta: "Você possui 4 ou mais imóveis alugados no CPF?",
        ajuda: "Esse critério é combinado com o limite anual de referência atualizado.",
        opcoes: [
          {
            valor: "menos_4",
            label: "Não, tenho até 3 imóveis",
            detalhe: "1, 2 ou 3 imóveis em locação",
          },
          {
            valor: "4_ou_mais",
            label: "Sim, tenho 4 ou mais imóveis",
            detalhe: "4, 5 ou mais imóveis em locação",
          },
        ],
      },
    ],
    autonomo_mei: [
      {
        id: "tipo_atuacao",
        pergunta: "Como você atua hoje?",
        ajuda: "Escolha o formato em que você recebe a maior parte dos seus ganhos.",
        opcoes: [
          {
            valor: "pf",
            label: "Autônomo / Pessoa Física (CPF)",
            detalhe: "Sem CNPJ aberto para essa atividade",
          },
          {
            valor: "mei",
            label: "MEI (Microempreendedor Individual)",
            detalhe: "Possuo CNPJ ativo enquadrado como MEI",
          },
        ],
      },
      {
        id: "faturamento_autonomo",
        pergunta: (respostas) =>
          respostas.tipo_atuacao === "mei"
            ? "Qual é o seu faturamento anual aproximado como MEI?"
            : "Qual é o seu faturamento anual aproximado como autônomo (CPF)?",
        ajuda: (respostas) =>
          respostas.tipo_atuacao === "mei"
            ? "Limite de referência analisado para MEI: R$ 110 mil/ano."
            : "Limite de referência analisado para PF: R$ 55 mil/ano.",
        opcoes: (respostas) =>
          respostas.tipo_atuacao === "mei"
            ? [
                {
                  valor: "ate_limite",
                  label: "Até R$ 110 mil por ano",
                  detalhe: "Média de até ~R$ 9,1 mil por mês",
                },
                {
                  valor: "acima_limite",
                  label: "Acima de R$ 110 mil por ano",
                  detalhe: "Acima da faixa de referência do MEI",
                },
              ]
            : [
                {
                  valor: "ate_limite",
                  label: "Até R$ 55 mil por ano",
                  detalhe: "Média de até ~R$ 4,5 mil por mês",
                },
                {
                  valor: "acima_limite",
                  label: "Acima de R$ 55 mil por ano",
                  detalhe: "Acima da faixa de nanoempreendedor",
                },
              ],
      },
      {
        id: "atende_pj",
        pergunta: "Você presta serviço ou vende para clientes PJ (outras empresas)?",
        ajuda: "Mesmo que seja apenas parte dos seus clientes ou um único contrato.",
        opcoes: [
          {
            valor: "sim_pj",
            label: "Sim, atendo clientes PJ",
            detalhe: "Emito nota/recibo para empresas",
          },
          {
            valor: "apenas_pf",
            label: "Não, atendo apenas pessoas físicas (PF)",
            detalhe: "Todos os meus clientes são consumidores finais",
          },
        ],
      },
    ],
    simples: [
      {
        id: "clientes_simples",
        pergunta: "Quem são a maioria dos seus clientes hoje?",
        ajuda: "O tipo de cliente muda diretamente a estratégia de crédito tributário em 2027.",
        opcoes: [
          {
            valor: "pj",
            label: "Majoritariamente empresas (PJ)",
            detalhe: "Vendas ou serviços para outros CNPJs (B2B)",
          },
          {
            valor: "pf",
            label: "Majoritariamente pessoas físicas (PF)",
            detalhe: "Venda direta ao consumidor final (B2C)",
          },
          {
            valor: "misto",
            label: "Misto (tanto PF quanto PJ)",
            detalhe: "Carteira dividida entre empresas e consumidor final",
          },
        ],
      },
    ],
  },
};

/**
 * Calcula o diagnóstico com base no perfil e nas respostas do quiz.
 * @param {string} perfil - "aluguel" | "autonomo_mei" | "simples"
 * @param {Object} respostas - Respostas coletadas no quiz
 * @returns {Object} Diagnóstico estruturado para exibição
 */
function calcularDiagnostico(perfil, respostas) {
  if (perfil === "aluguel") {
    return diagnosticarAluguel(respostas);
  }

  if (perfil === "autonomo_mei") {
    return diagnosticarAutonomoMei(respostas);
  }

  if (perfil === "simples") {
    return diagnosticarSimples(respostas);
  }

  throw new Error("Perfil de diagnóstico inválido.");
}

function diagnosticarAluguel(respostas) {
  const faturamento = respostas.faturamento_aluguel;
  const qtdImoveis = respostas.qtd_imoveis;
  const acimaValor = faturamento === "acima_260";
  const quatroOuMais = qtdImoveis === "4_ou_mais";

  if (acimaValor && quatroOuMais) {
    return {
      perfilLabel: "Aluguel / Locação de imóveis (PF)",
      risco: "alto",
      riscoLabel: "Risco Alto",
      titulo: "Você atinge os dois critérios de atenção na locação PF",
      resumo:
        "Seu cenário combina faturamento acima de ~R$ 260,5 mil/ano e 4 ou mais imóveis alugados no CPF. Além da NFS-e de locação prevista para 1º de janeiro de 2027, é prioridade revisar o impacto da CBS/IBS a partir de 1º de março de 2027 (adiada pelo STF, ainda pendente de referendo).",
      enquadramento:
        "O limite de referência atualizado é de ~R$ 260,5 mil/ano (e não mais o antigo R$ 240 mil), analisado em conjunto com o critério de 4 ou mais imóveis.",
      pontosChave: [
        {
          tipo: "mito",
          titulo: "Correção de mito",
          texto: "O limite antigo de R$ 240 mil/ano não é mais a referência atualizada — o valor de referência é ~R$ 260,5 mil/ano.",
        },
        {
          tipo: "alerta",
          titulo: "Atenção imediata (1º/jan)",
          texto: "Organize o cadastro e a emissão da NFS-e de locação antes de 1º de janeiro de 2027.",
        },
        {
          tipo: "oficial",
          titulo: "Planejamento até 1º/mar",
          texto: "Avalie com dados reais se faz sentido manter os imóveis no CPF ou comparar alternativas após o referendo do STF.",
        },
      ],
    };
  }

  if (acimaValor || quatroOuMais || faturamento === "nao_sei") {
    return {
      perfilLabel: "Aluguel / Locação de imóveis (PF)",
      risco: "atencao",
      riscoLabel: "Atenção",
      titulo: "Seu caso pede conferência antes de 1º de janeiro de 2027",
      resumo:
        acimaValor
          ? "Você está acima da faixa de ~R$ 260,5 mil/ano, mas informou até 3 imóveis. Como o enquadramento considera o limite atualizado em conjunto com o critério de 4 ou mais imóveis, vale confirmar os detalhes dos contratos e a exigência da NFS-e de locação."
          : quatroOuMais
          ? "Você possui 4 ou mais imóveis, mas está dentro do limite de ~R$ 260,5 mil/ano. Fique atento ao somatório anual atualizado e às regras da NFS-e de locação prevista para 1º de janeiro de 2027."
          : "Como você não tem certeza do total anual, o primeiro passo é somar todos os aluguéis brutos do CPF e checar a faixa de ~R$ 260,5 mil/ano junto com o número de imóveis.",
      enquadramento:
        "O limite de referência atualizado é de ~R$ 260,5 mil/ano (e não mais o antigo R$ 240 mil) + critério de 4 ou mais imóveis.",
      pontosChave: [
        {
          tipo: "mito",
          titulo: "Correção de mito",
          texto: "Não use o número antigo de R$ 240 mil/ano nas suas contas. A referência atualizada é ~R$ 260,5 mil/ano.",
        },
        {
          tipo: "alerta",
          titulo: "Calendário separado",
          texto: "Mesmo com o adiamento de CBS/IBS/IS para 1º/mar (pendente de referendo no STF), a NFS-e de locação segue prevista para 1º/jan.",
        },
        {
          tipo: "oficial",
          titulo: "Próximo passo prático",
          texto: "Liste cada imóvel, valor mensal bruto e titularidade para evitar surpresas na declaração e na emissão de nota.",
        },
      ],
    };
  }

  return {
    perfilLabel: "Aluguel / Locação de imóveis (PF)",
    risco: "baixo",
    riscoLabel: "Risco Baixo",
    titulo: "Você está abaixo dos dois critérios principais de referência",
    resumo:
      "Com faturamento anual até ~R$ 260,5 mil/ano e menos de 4 imóveis, seu cenário tende a ter menor exposição à nova cobrança. Mesmo assim, acompanhe a regra da NFS-e de locação prevista para 1º de janeiro de 2027.",
    enquadramento:
      "O limite de referência atualizado é de ~R$ 260,5 mil/ano (e não mais o antigo R$ 240 mil) + critério de 4 ou mais imóveis.",
    pontosChave: [
      {
        tipo: "oficial",
        titulo: "Alívio confirmado",
        texto: "A referência atualizada (~R$ 260,5 mil/ano) deu uma folga maior em relação ao antigo parâmetro de R$ 240 mil.",
      },
      {
        tipo: "alerta",
        titulo: "Não ignore o 1º/jan",
        texto: "Verifique a obrigação operacional da NFS-e de locação para os seus contratos ativos em 2027.",
      },
      {
        tipo: "oficial",
        titulo: "Acompanhamento leve",
        texto: "Reavalie seu caso apenas se houver reajuste forte de aluguéis ou aquisição de novo imóvel.",
      },
    ],
  };
}

function diagnosticarAutonomoMei(respostas) {
  const isMei = respostas.tipo_atuacao === "mei";
  const acimaLimite = respostas.faturamento_autonomo === "acima_limite";
  const atendePj = respostas.atende_pj === "sim_pj";

  if (!isMei) {
    // Regra PF (Autônomo): limite de R$ 55 mil/ano
    if (acimaLimite) {
      return {
        perfilLabel: "Autônomo / Pessoa Física (CPF)",
        risco: "alto",
        riscoLabel: "Risco Alto",
        titulo: "Acima de R$ 55 mil/ano, você sai da faixa de alívio do CPF",
        resumo:
          "Como autônomo Pessoa Física faturando acima de R$ 55 mil/ano, você deixa a faixa de nanoempreendedor e precisa se planejar para a nova dinâmica de tributação prevista para 1º de março de 2027 (pendente de referendo no STF)." +
          (atendePj ? " Como você atende clientes PJ, vale checar também como a emissão de documentos e o repasse de crédito afetam seus contratos." : ""),
        enquadramento:
          "Regra PF: limite de R$ 55 mil/ano (abaixo disso tende a ficar na faixa de nanoempreendedor / fora da regra geral).",
        pontosChave: [
          {
            tipo: "alerta",
            titulo: "Fora da faixa de nanoempreendedor",
            texto: "Faturamento acima de R$ 55 mil/ano no CPF exige atenção redobrada à organização fiscal em 2027.",
          },
          {
            tipo: "oficial",
            titulo: "Compare antes de agir",
            texto: "Verifique se formalizar como MEI ou outro formato reduz sua carga e simplifica o recebimento.",
          },
          {
            tipo: "oficial",
            titulo: "Data de atenção",
            texto: "A cobrança de CBS/IBS/IS está adiada para 1º de março de 2027 pelo STF, ainda pendente de referendo.",
          },
        ],
      };
    }

    return {
      perfilLabel: "Autônomo / Pessoa Física (CPF)",
      risco: atendePj ? "atencao" : "baixo",
      riscoLabel: atendePj ? "Atenção Leve" : "Risco Baixo",
      titulo: "Você está na faixa de referência de R$ 55 mil/ano",
      resumo:
        "Abaixo de R$ 55 mil/ano como Pessoa Física, você tende a permanecer na faixa de nanoempreendedor / fora da regra geral." +
        (atendePj
          ? " Ainda assim, por atender clientes PJ, vale confirmar se alguma empresa contratante vai exigir documentação ou formalização específica."
          : " Mantenha o controle mensal do faturamento para garantir que não ultrapasse o limite anual sem perceber."),
      enquadramento:
        "Regra PF: limite de R$ 55 mil/ano (abaixo disso tende a ficar na faixa de nanoempreendedor / fora da regra geral).",
      pontosChave: [
        {
          tipo: "oficial",
          titulo: "Faixa de proteção",
          texto: "Quem fatura até R$ 55 mil/ano na PF tende a ficar fora da regra geral (nanoempreendedor).",
        },
        {
          tipo: atendePj ? "alerta" : "oficial",
          titulo: atendePj ? "Olho nos clientes PJ" : "Rotina simplificada",
          texto: atendePj
            ? "Empresas contratantes podem pedir CNPJ ou nota fiscal padronizada; alinhe isso antes da virada."
            : "Mantenha seus comprovantes organizados para comprovar o teto anual com tranquilidade.",
        },
      ],
    };
  }

  // Regra MEI: limite de R$ 110 mil/ano, com alerta especial se atender cliente PJ
  if (acimaLimite) {
    return {
      perfilLabel: "MEI (Microempreendedor Individual)",
      risco: "alto",
      riscoLabel: "Risco Alto",
      titulo: "Seu MEI ultrapassa a referência de R$ 110 mil/ano",
      resumo:
        "Acima de R$ 110 mil/ano, é necessário revisar seu desenquadramento e planejar a transição para não pagar mais imposto do que o necessário." +
        (atendePj
          ? " Atenção redobrada: como você vende ou presta serviço para clientes PJ, o tema de créditos tributários entra diretamente na sua negociação de preço."
          : ""),
      enquadramento:
        "Regra MEI: limite de R$ 110 mil/ano, com alerta especial caso venda ou preste serviço para cliente PJ.",
      pontosChave: [
        {
          tipo: "alerta",
          titulo: "Acima do limite MEI",
          texto: "Faturar mais de R$ 110 mil/ano exige planejamento de transição de regime.",
        },
        {
          tipo: atendePj ? "alerta" : "oficial",
          titulo: atendePj ? "Alerta especial para cliente PJ" : "Atenção ao fluxo de caixa",
          texto: atendePj
            ? "Clientes PJ podem questionar o aproveitamento de crédito tributário na hora de renovar contratos."
            : "Acompanhe o cronograma da cobrança de CBS/IBS/IS (1º de março de 2027, pendente de referendo no STF).",
        },
      ],
    };
  }

  if (atendePj) {
    return {
      perfilLabel: "MEI (Microempreendedor Individual)",
      risco: "atencao",
      riscoLabel: "Atenção",
      titulo: "MEI dentro do limite, mas com alerta especial para cliente PJ",
      resumo:
        "Mesmo faturando até R$ 110 mil/ano, quem vende ou presta serviço para empresas (PJ) precisa ficar atento à competitividade: clientes PJ passam a olhar com mais cuidado para o crédito tributário gerado nas compras e contratos.",
      enquadramento:
        "Regra MEI: limite de R$ 110 mil/ano, com alerta especial caso venda ou preste serviço para cliente PJ.",
      pontosChave: [
        {
          tipo: "alerta",
          titulo: "Alerta especial: vendas/serviços para PJ",
          texto: "Antecipe conversas com seus principais clientes PJ para entender se exigirão mudanças na emissão de nota ou no preço.",
        },
        {
          tipo: "oficial",
          titulo: "Faturamento dentro da referência",
          texto: "Até R$ 110 mil/ano você permanece dentro do limite de referência do MEI.",
        },
        {
          tipo: "oficial",
          titulo: "Prazo de referência",
          texto: "Cobrança de CBS/IBS/IS adiada para 1º de março de 2027 pelo STF (pendente de referendo).",
        },
      ],
    };
  }

  return {
    perfilLabel: "MEI (Microempreendedor Individual)",
    risco: "baixo",
    riscoLabel: "Risco Baixo",
    titulo: "MEI dentro de R$ 110 mil/ano atendendo apenas pessoa física",
    resumo:
      "Seu cenário é um dos mais tranquilos na transição de 2027: faturamento dentro da referência de R$ 110 mil/ano e clientes exclusivamente pessoa física (PF), sem a pressão imediata de transferência de crédito para PJ.",
    enquadramento:
      "Regra MEI: limite de R$ 110 mil/ano, com alerta especial caso venda ou preste serviço para cliente PJ.",
    pontosChave: [
      {
        tipo: "oficial",
        titulo: "Sem pressão de crédito B2B",
        texto: "Como você atende apenas PF, o impacto competitivo sobre créditos tributários costuma ser menor.",
      },
      {
        tipo: "oficial",
        titulo: "Controle simples",
        texto: "Continue monitorando seu faturamento anual acumulado para permanecer dentro dos R$ 110 mil/ano.",
      },
    ],
  };
}

function diagnosticarSimples(respostas) {
  const clientes = respostas.clientes_simples;

  if (clientes === "pj") {
    return {
      perfilLabel: "Simples Nacional (ME / EPP)",
      risco: "alto",
      riscoLabel: "Decisão Crítica",
      titulo: "Você precisa comparar recolhimento unificado/híbrido vs. regime regular",
      resumo:
        "Como a maioria dos seus clientes é PJ, permanecer no recolhimento unificado ou optar pelo regime regular afeta diretamente o quanto de crédito tributário seus clientes conseguem aproveitar — e isso pesa na hora de manter contratos e margens.",
      enquadramento:
        "Simples Nacional (ME/EPP): precisa avaliar a opção entre permanecer no recolhimento unificado/híbrido ou optar pelo regime regular para transferência de créditos aos clientes PJ.",
      pontosChave: [
        {
          tipo: "alerta",
          titulo: "Impacto comercial direto",
          texto: "Empresas compradoras (PJ) tendem a preferir fornecedores que permitam maior transferência de crédito.",
        },
        {
          tipo: "oficial",
          titulo: "Simule os dois cenários",
          texto: "Compare o custo total e o fluxo de caixa do modelo unificado/híbrido frente ao regime regular.",
        },
        {
          tipo: "oficial",
          titulo: "Calendário STF",
          texto: "A cobrança de CBS/IBS/IS está adiada para 1º de março de 2027, ainda pendente de referendo.",
        },
      ],
    };
  }

  if (clientes === "misto") {
    return {
      perfilLabel: "Simples Nacional (ME / EPP)",
      risco: "atencao",
      riscoLabel: "Atenção",
      titulo: "Sua carteira mista exige simulação antes de escolher o modelo",
      resumo:
        "Atendendo tanto PF quanto PJ, a melhor escolha entre permanecer no recolhimento unificado/híbrido ou migrar para o regime regular depende do peso real da receita PJ no seu faturamento e da margem de cada frente.",
      enquadramento:
        "Simples Nacional (ME/EPP): precisa avaliar a opção entre permanecer no recolhimento unificado/híbrido ou optar pelo regime regular para transferência de créditos aos clientes PJ.",
      pontosChave: [
        {
          tipo: "alerta",
          titulo: "Separe sua receita",
          texto: "Meça qual percentual do seu faturamento vem de clientes PJ e quais clientes dependem de crédito.",
        },
        {
          tipo: "oficial",
          titulo: "Sem decisão no escuro",
          texto: "A opção entre recolhimento unificado/híbrido e regime regular deve ser feita com planilha comparativa.",
        },
      ],
    };
  }

  return {
    perfilLabel: "Simples Nacional (ME / EPP)",
    risco: "baixo",
    riscoLabel: "Risco Baixo",
    titulo: "Menor pressão competitiva, mas ainda vale checar o modelo",
    resumo:
      "Atendendo majoritariamente pessoas físicas (PF), você sofre menos pressão imediata por transferência de créditos tributários. Ainda assim, vale comparar o recolhimento unificado/híbrido com o regime regular para confirmar qual mantém sua carga menor.",
    enquadramento:
      "Simples Nacional (ME/EPP): precisa avaliar a opção entre permanecer no recolhimento unificado/híbrido ou optar pelo regime regular para transferência de créditos aos clientes PJ.",
    pontosChave: [
      {
        tipo: "oficial",
        titulo: "Vantagem na simplicidade",
        texto: "Sem exigência forte de crédito por parte de clientes PJ, o modelo unificado costuma ser mais simples de operar.",
      },
      {
        tipo: "oficial",
        titulo: "Acompanhe o cronograma",
        texto: "Cobrança de CBS/IBS/IS adiada para 1º de março de 2027 por decisão do STF (pendente de referendo).",
      },
    ],
  };
}
