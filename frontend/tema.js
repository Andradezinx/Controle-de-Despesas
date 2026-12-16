// Tema claro/escuro e destaque da seção visível na navegação.
(function () {
  const raiz = document.documentElement;
  const metaCor = document.querySelector('meta[name="theme-color"]');

  function aplicar(tema) {
    raiz.dataset.tema = tema;
    if (metaCor) metaCor.content = tema === "dark" ? "#131b30" : "#4f46e5";
    // Os gráficos desenham com cores próprias: pedem para refazer com as do tema novo
    if (typeof redesenharGraficos === "function") redesenharGraficos();
  }

  function escolhaSalva() {
    try {
      const tema = localStorage.getItem("tema");
      return tema === "dark" || tema === "light" ? tema : null;
    } catch {
      return null;
    }
  }

  document.getElementById("btn-tema").addEventListener("click", () => {
    const novo = raiz.dataset.tema === "dark" ? "light" : "dark";
    try {
      localStorage.setItem("tema", novo);
    } catch {
      /* sem armazenamento: o tema vale só até recarregar */
    }
    aplicar(novo);
  });

  // Sem escolha do usuário, acompanha o tema do sistema
  window.matchMedia("(prefers-color-scheme: dark)").addEventListener("change", (e) => {
    if (!escolhaSalva()) aplicar(e.matches ? "dark" : "light");
  });
  if (metaCor && raiz.dataset.tema === "dark") metaCor.content = "#131b30";

  // Destaca na navegação a seção que está na tela
  const links = new Map(
    [...document.querySelectorAll(".secoes a")].map((a) => [a.getAttribute("href").slice(1), a])
  );
  const observador = new IntersectionObserver(
    (entradas) => {
      entradas.forEach((entrada) => {
        if (!entrada.isIntersecting) return;
        links.forEach((a) => a.removeAttribute("aria-current"));
        links.get(entrada.target.id)?.setAttribute("aria-current", "true");
      });
    },
    { rootMargin: "-35% 0px -55% 0px" }
  );
  links.forEach((_, id) => {
    const secao = document.getElementById(id);
    if (secao) observador.observe(secao);
  });

  // No topo da página, o destaque é sempre "Resumo"
  function destacarResumo() {
    links.forEach((a) => a.removeAttribute("aria-current"));
    links.get("resumo")?.setAttribute("aria-current", "true");
  }
  destacarResumo();
  window.addEventListener("scroll", () => { if (window.scrollY < 120) destacarResumo(); }, { passive: true });
})();
