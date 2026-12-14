// Revisão dos lançamentos "A classificar": marcar várias linhas e classificar de uma vez.
let pendentes = [];
const marcados = new Set(); // ids marcados pelo usuário

function mensagemRevisao(texto, classe) {
  const area = el("revisao-mensagem");
  area.replaceChildren();
  if (!texto) return;
  const p = document.createElement("p");
  p.className = classe;
  p.textContent = texto;
  area.appendChild(p);
}

// Só o que está na tela conta: linhas escondidas pelo filtro nunca são classificadas por engano
function pendentesVisiveis() {
  const busca = el("revisao-busca").value.trim().toLowerCase();
  if (!busca) return pendentes;
  return pendentes.filter(
    (t) =>
      t.descricao.toLowerCase().includes(busca) ||
      (t.historico || "").toLowerCase().includes(busca)
  );
}

function atualizarBotaoClassificar() {
  const n = pendentesVisiveis().filter((t) => marcados.has(t.id)).length;
  el("btn-classificar").textContent = n > 0 ? `Classificar (${n})` : "Classificar";
}

function desenharPendentes() {
  const corpo = el("revisao-tabela");
  corpo.replaceChildren();
  el("revisao-contagem").textContent = pendentes.length > 0 ? `(${pendentes.length} pendente(s))` : "";

  const visiveis = pendentesVisiveis();
  el("revisao-todos").checked = false;

  if (visiveis.length === 0) {
    const linha = document.createElement("tr");
    const celula = document.createElement("td");
    celula.colSpan = 4;
    celula.className = "vazio";
    celula.textContent =
      pendentes.length === 0
        ? "Nenhum lançamento pendente."
        : "Nenhum lançamento com esse texto.";
    linha.appendChild(celula);
    corpo.appendChild(linha);
    atualizarBotaoClassificar();
    return;
  }

  visiveis.forEach((t) => {
    const linha = document.createElement("tr");

    const marca = document.createElement("td");
    const caixa = document.createElement("input");
    caixa.type = "checkbox";
    caixa.checked = marcados.has(t.id);
    caixa.setAttribute("aria-label", `Marcar ${t.descricao}`);
    caixa.addEventListener("change", () => {
      if (caixa.checked) marcados.add(t.id);
      else marcados.delete(t.id);
      atualizarBotaoClassificar();
    });
    marca.appendChild(caixa);
    linha.appendChild(marca);

    const data = document.createElement("td");
    data.textContent = formatarData(t.data);
    linha.appendChild(data);

    const descricao = document.createElement("td");
    descricao.textContent = t.descricao;
    if (t.historico) {
      const historico = document.createElement("span");
      historico.className = "historico-linha";
      historico.textContent = t.historico;
      descricao.appendChild(historico);
    }
    linha.appendChild(descricao);

    const valor = document.createElement("td");
    valor.className = `direita valor-${t.tipo}`;
    valor.textContent = (t.tipo === "despesa" ? "- " : "+ ") + moeda(t.valor);
    linha.appendChild(valor);

    corpo.appendChild(linha);
  });
  atualizarBotaoClassificar();
}

async function carregarPendentes() {
  pendentes = await api(`/transacoes/pendentes?empresa_id=${empresaId}`);
  const existentes = new Set(pendentes.map((t) => t.id));
  [...marcados].forEach((id) => {
    if (!existentes.has(id)) marcados.delete(id);
  });
  desenharPendentes();
}

function marcarTodosVisiveis() {
  const marcar = el("revisao-todos").checked;
  pendentesVisiveis().forEach((t) => {
    if (marcar) marcados.add(t.id);
    else marcados.delete(t.id);
  });
  desenharPendentes();
  el("revisao-todos").checked = marcar;
}

async function classificarMarcados() {
  mensagemRevisao("");
  const categoriaId = parseInt(el("revisao-categoria").value, 10);
  const ids = pendentesVisiveis()
    .filter((t) => marcados.has(t.id))
    .map((t) => t.id);

  if (!categoriaId) {
    mensagemRevisao("Escolha a classificação.", "erro");
    return;
  }
  if (ids.length === 0) {
    mensagemRevisao("Marque ao menos um lançamento.", "erro");
    return;
  }

  try {
    const resultado = await api("/transacoes/classificar", {
      method: "POST",
      body: JSON.stringify({
        empresa_id: empresaId,
        categoria_id: categoriaId,
        transacao_ids: ids,
      }),
    });
    ids.forEach((id) => marcados.delete(id));
    await atualizarTela();
    mensagemRevisao(`${resultado.atualizadas} lançamento(s) classificado(s).`, "ok");
  } catch (erro) {
    mensagemRevisao(erro.message, "erro");
  }
}

document.getElementById("revisao-busca").addEventListener("input", () => {
  mensagemRevisao("");
  desenharPendentes();
});
document.getElementById("revisao-todos").addEventListener("change", marcarTodosVisiveis);
document.getElementById("btn-classificar").addEventListener("click", classificarMarcados);
