(function () {
  "use strict";

  const state = {
    view: "hero", // "hero" | "quiz" | "result"
    stepIndex: 0, // 0 = seleção de perfil, 1..N = perguntas do perfil
    perfil: null,
    respostas: {},
  };

  const ICONS = {
    home: '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3 9l9-7 9 7v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"></path><polyline points="9 22 9 12 15 12 15 22"></polyline></svg>',
    briefcase: '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="7" width="20" height="14" rx="2" ry="2"></rect><path d="M16 21V5a2 2 0 0 0-2-2h-4a2 2 0 0 0-2 2v16"></path></svg>',
    building: '<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="4" y="2" width="16" height="20" rx="2" ry="2"></rect><path d="M9 22v-4h6v4"></path><path d="M8 6h.01"></path><path d="M16 6h.01"></path><path d="M12 6h.01"></path><path d="M12 10h.01"></path><path d="M12 14h.01"></path><path d="M16 10h.01"></path><path d="M16 14h.01"></path><path d="M8 10h.01"></path><path d="M8 14h.01"></path></svg>',
    chevron: '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><polyline points="9 18 15 12 9 6"></polyline></svg>',
    check: '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"></polyline></svg>',
    alert: '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="10"></circle><line x1="12" y1="8" x2="12" y2="12"></line><line x1="12" y1="16" x2="12.01" y2="16"></line></svg>',
    calendar: '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="4" width="18" height="18" rx="2" ry="2"></rect><line x1="16" y1="2" x2="16" y2="6"></line><line x1="8" y1="2" x2="8" y2="6"></line><line x1="3" y1="10" x2="21" y2="10"></line></svg>',
  };

  // DOM References
  const el = {
    headerDateBadge: document.getElementById("headerDateBadge"),
    heroSubtitle: document.getElementById("heroSubtitle"),
    footerNotice: document.getElementById("footerNotice"),
    checkoutCtaLink: document.getElementById("checkoutCtaLink"),
    brevoCard: document.getElementById("brevoCard"),
    brevoProvisionalForm: document.getElementById("brevoProvisionalForm"),
    leadName: document.getElementById("leadName"),
    leadEmail: document.getElementById("leadEmail"),
    leadFeedback: document.getElementById("leadFeedback"),

    progressBar: document.getElementById("quizProgressBar"),
    progressFill: document.getElementById("quizProgressFill"),

    viewHero: document.getElementById("viewHero"),
    viewQuiz: document.getElementById("viewQuiz"),
    viewResult: document.getElementById("viewResult"),

    btnStartQuiz: document.getElementById("btnStartQuiz"),
    btnQuizBack: document.getElementById("btnQuizBack"),
    btnRestartQuiz: document.getElementById("btnRestartQuiz"),
    brandHomeLink: document.getElementById("brandHomeLink"),

    quizStepLabel: document.getElementById("quizStepLabel"),
    quizQuestion: document.getElementById("quizQuestion"),
    quizHelp: document.getElementById("quizHelp"),
    quizOptions: document.getElementById("quizOptions"),

    datesBanner: document.getElementById("datesBanner"),
    resultProfileTag: document.getElementById("resultProfileTag"),
    resultRiskBadge: document.getElementById("resultRiskBadge"),
    resultTitle: document.getElementById("resultTitle"),
    resultSummary: document.getElementById("resultSummary"),
    resultRuleText: document.getElementById("resultRuleText"),
    resultPointsList: document.getElementById("resultPointsList"),
  };

  function hydrateConfig() {
    if (el.headerDateBadge) {
      el.headerDateBadge.textContent = "Verificado em " + DATA_VERIFICACAO;
    }
    if (el.heroSubtitle) {
      el.heroSubtitle.textContent =
        "Sem boatos e sem economês. Diagnóstico gratuito atualizado em " + DATA_VERIFICACAO + ".";
    }
    if (el.footerNotice) {
      el.footerNotice.textContent =
        "Conteúdo educativo verificado em " +
        DATA_VERIFICACAO +
        ". Não substitui orientação contábil individual.";
    }
    if (el.checkoutCtaLink) {
      el.checkoutCtaLink.href = CHECKOUT_URL;
    }
    if (el.brevoCard && !BREVO_ENABLED) {
      el.brevoCard.classList.add("hidden");
    }
  }

  function showView(viewName) {
    state.view = viewName;
    el.viewHero.classList.toggle("is-active", viewName === "hero");
    el.viewQuiz.classList.toggle("is-active", viewName === "quiz");
    el.viewResult.classList.toggle("is-active", viewName === "result");

    el.progressBar.classList.toggle("is-visible", viewName === "quiz");
    if (viewName !== "quiz") {
      el.progressFill.style.width = viewName === "result" ? "100%" : "0%";
    }

    window.scrollTo({ top: 0, behavior: "smooth" });
  }

  function getTotalSteps() {
    if (!state.perfil) {
      return 3;
    }
    return 1 + QUIZ_CONFIG.etapas[state.perfil].length;
  }

  function updateProgressBar() {
    const total = getTotalSteps();
    const current = state.stepIndex + 1;
    const percent = Math.round((current / total) * 100);
    el.progressFill.style.width = percent + "%";
    el.quizStepLabel.textContent = state.perfil
      ? "Passo " + current + " de " + total
      : "Passo 1 • Seu perfil";
  }

  function renderQuizStep() {
    updateProgressBar();
    el.quizOptions.innerHTML = "";

    // Passo 1: Escolha do perfil
    if (state.stepIndex === 0) {
      el.quizQuestion.textContent = "Qual opção melhor descreve o seu caso hoje?";
      el.quizHelp.textContent = "Escolha a fonte de renda principal que você quer verificar para 2027.";

      QUIZ_CONFIG.perfis.forEach(function (perfil) {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "option-btn";
        btn.dataset.perfil = perfil.id;
        btn.innerHTML =
          '<span class="option-icon" aria-hidden="true">' +
          (ICONS[perfil.icone] || ICONS.briefcase) +
          "</span>" +
          '<span class="option-content">' +
          '<span class="option-title">' +
          escapeHtml(perfil.titulo) +
          "</span>" +
          '<span class="option-subtitle">' +
          escapeHtml(perfil.subtitulo) +
          "</span>" +
          "</span>" +
          '<span class="option-chevron" aria-hidden="true">' +
          ICONS.chevron +
          "</span>";

        btn.addEventListener("click", function () {
          state.perfil = perfil.id;
          state.respostas = {};
          state.stepIndex = 1;
          renderQuizStep();
          window.scrollTo({ top: 0, behavior: "smooth" });
        });

        el.quizOptions.appendChild(btn);
      });
      return;
    }

    // Passos específicos do perfil
    const etapas = QUIZ_CONFIG.etapas[state.perfil];
    const etapaAtual = etapas[state.stepIndex - 1];
    if (!etapaAtual) {
      renderResult();
      return;
    }

    const perguntaTexto =
      typeof etapaAtual.pergunta === "function"
        ? etapaAtual.pergunta(state.respostas)
        : etapaAtual.pergunta;
    const ajudaTexto =
      typeof etapaAtual.ajuda === "function"
        ? etapaAtual.ajuda(state.respostas)
        : etapaAtual.ajuda;
    const opcoes =
      typeof etapaAtual.opcoes === "function"
        ? etapaAtual.opcoes(state.respostas)
        : etapaAtual.opcoes;

    el.quizQuestion.textContent = perguntaTexto;
    el.quizHelp.textContent = ajudaTexto || "";

    opcoes.forEach(function (opcao) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "option-btn";
      btn.dataset.valor = opcao.valor;
      btn.innerHTML =
        '<span class="option-content">' +
        '<span class="option-title">' +
        escapeHtml(opcao.label) +
        "</span>" +
        (opcao.detalhe
          ? '<span class="option-subtitle">' + escapeHtml(opcao.detalhe) + "</span>"
          : "") +
        "</span>" +
        '<span class="option-chevron" aria-hidden="true">' +
        ICONS.chevron +
        "</span>";

      btn.addEventListener("click", function () {
        state.respostas[etapaAtual.id] = opcao.valor;
        if (state.stepIndex < etapas.length) {
          state.stepIndex += 1;
          renderQuizStep();
          window.scrollTo({ top: 0, behavior: "smooth" });
        } else {
          renderResult();
        }
      });

      el.quizOptions.appendChild(btn);
    });
  }

  function renderDatesBanner() {
    const itemsHtml = AVISO_DATAS_OFICIAIS.itens
      .map(function (item) {
        const mod = item.tipo === "alerta" ? "date-item--alerta" : "date-item--oficial";
        const icon = item.tipo === "alerta" ? ICONS.alert : ICONS.calendar;
        return (
          '<div class="date-item ' +
          mod +
          '">' +
          '<div class="date-item-head">' +
          icon +
          "<span>" +
          escapeHtml(item.label) +
          " • " +
          escapeHtml(item.data) +
          "</span></div>" +
          '<p class="date-item-text">' +
          escapeHtml(item.descricao) +
          "</p>" +
          "</div>"
        );
      })
      .join("");

    el.datesBanner.innerHTML =
      '<h2 class="dates-banner-title">' +
      escapeHtml(AVISO_DATAS_OFICIAIS.titulo) +
      "</h2>" +
      '<div class="dates-grid">' +
      itemsHtml +
      "</div>";
  }

  function renderResult() {
    const diag = calcularDiagnostico(state.perfil, state.respostas);

    renderDatesBanner();

    el.resultProfileTag.textContent = diag.perfilLabel;
    el.resultRiskBadge.textContent = diag.riscoLabel;
    el.resultRiskBadge.className = "risk-badge risk-badge--" + diag.risco;

    el.resultTitle.textContent = diag.titulo;
    el.resultSummary.textContent = diag.resumo;
    el.resultRuleText.textContent = diag.enquadramento;

    el.resultPointsList.innerHTML = "";
    diag.pontosChave.forEach(function (ponto) {
      const li = document.createElement("li");
      li.className = "point-item";
      const isPositive = ponto.tipo === "oficial";
      li.innerHTML =
        '<span class="point-dot point-dot--' +
        escapeHtml(ponto.tipo) +
        '" aria-hidden="true">' +
        (isPositive ? ICONS.check : ICONS.alert) +
        "</span>" +
        '<div class="point-body">' +
        '<strong class="point-title">' +
        escapeHtml(ponto.titulo) +
        "</strong>" +
        '<p class="point-text">' +
        escapeHtml(ponto.texto) +
        "</p>" +
        "</div>";
      el.resultPointsList.appendChild(li);
    });

    clearLeadFeedback();
    showView("result");
  }

  function handleBack() {
    if (state.stepIndex === 0) {
      showView("hero");
      return;
    }

    state.stepIndex -= 1;
    if (state.stepIndex === 0) {
      state.perfil = null;
      state.respostas = {};
    }
    renderQuizStep();
  }

  function restartQuiz() {
    state.perfil = null;
    state.respostas = {};
    state.stepIndex = 0;
    renderQuizStep();
    showView("quiz");
  }

  function clearLeadFeedback() {
    if (!el.leadFeedback) return;
    el.leadFeedback.textContent = "";
    el.leadFeedback.className = "lead-feedback";
  }

  function showLeadFeedback(message, type) {
    if (!el.leadFeedback) return;
    el.leadFeedback.textContent = message;
    el.leadFeedback.className = "lead-feedback is-visible lead-feedback--" + type;
  }

  function bindEvents() {
    el.btnStartQuiz.addEventListener("click", function () {
      state.perfil = null;
      state.respostas = {};
      state.stepIndex = 0;
      renderQuizStep();
      showView("quiz");
    });

    el.btnQuizBack.addEventListener("click", handleBack);
    el.btnRestartQuiz.addEventListener("click", restartQuiz);

    el.brandHomeLink.addEventListener("click", function (event) {
      if (state.view !== "hero") {
        event.preventDefault();
        showView("hero");
      }
    });

    if (el.brevoProvisionalForm) {
      el.brevoProvisionalForm.addEventListener("submit", function (event) {
        event.preventDefault();
        const nome = el.leadName.value.trim();
        const email = el.leadEmail.value.trim();

        if (!nome) {
          showLeadFeedback("Informe seu nome para continuar.", "error");
          el.leadName.focus();
          return;
        }

        if (!email || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) {
          showLeadFeedback("Informe um endereço de e-mail válido.", "error");
          el.leadEmail.focus();
          return;
        }

        showLeadFeedback(
          "Tudo certo, " +
            nome +
            "! Este é o formulário visual provisório. Para ativar o envio automático, cole o código do <form> da Brevo no local indicado em index.html.",
          "success"
        );
        el.brevoProvisionalForm.reset();
      });
    }
  }

  function escapeHtml(text) {
    return String(text)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;")
      .replace(/'/g, "&#39;");
  }

  hydrateConfig();
  bindEvents();
})();
