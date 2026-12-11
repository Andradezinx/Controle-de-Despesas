const CORES = [
  "#2563eb", "#16a34a", "#f59e0b", "#dc2626", "#7c3aed",
  "#0891b2", "#db2777", "#65a30d", "#ea580c", "#4b5563",
];
const NOMES_MESES = [
  "Jan", "Fev", "Mar", "Abr", "Mai", "Jun",
  "Jul", "Ago", "Set", "Out", "Nov", "Dez",
];

let graficoCategorias = null;
let graficoEvolucao = null;

async function carregarGraficos() {
  const { ano, mes } = periodoSelecionado();
  const [resumo, evolucao] = await Promise.all([
    api(`/transacoes/resumo?empresa_id=${empresaId}&ano=${ano}&mes=${mes}`),
    api(`/relatorios/evolucao?empresa_id=${empresaId}&ano=${ano}`),
  ]);
  desenharCategorias(resumo.despesas_por_categoria);
  desenharEvolucao(evolucao);
}

function desenharCategorias(dados) {
  if (graficoCategorias) graficoCategorias.destroy();
  graficoCategorias = null;

  document.getElementById("grafico-categorias-vazio").hidden = dados.length > 0;
  if (dados.length === 0) return;

  graficoCategorias = new Chart(document.getElementById("grafico-categorias"), {
    type: "doughnut",
    data: {
      labels: dados.map((d) => d.categoria),
      datasets: [
        {
          data: dados.map((d) => d.total),
          backgroundColor: dados.map((_, i) => CORES[i % CORES.length]),
        },
      ],
    },
    options: {
      maintainAspectRatio: false,
      plugins: {
        legend: { position: "bottom" },
        tooltip: {
          callbacks: {
            label: (ctx) => `${ctx.label}: ${moeda(ctx.parsed)}`,
          },
        },
      },
    },
  });
}

function desenharEvolucao(dados) {
  if (graficoEvolucao) graficoEvolucao.destroy();

  graficoEvolucao = new Chart(document.getElementById("grafico-evolucao"), {
    type: "bar",
    data: {
      labels: NOMES_MESES,
      datasets: [
        {
          label: "Receitas",
          data: dados.map((d) => d.receitas),
          backgroundColor: "#16a34a",
        },
        {
          label: "Despesas",
          data: dados.map((d) => d.despesas),
          backgroundColor: "#dc2626",
        },
      ],
    },
    options: {
      maintainAspectRatio: false,
      scales: {
        y: { ticks: { callback: (valor) => moeda(valor) } },
      },
      plugins: {
        tooltip: {
          callbacks: {
            label: (ctx) => `${ctx.dataset.label}: ${moeda(ctx.parsed.y)}`,
          },
        },
      },
    },
  });
}