const el = (id) => document.getElementById(id);

let categorias = [];
let editandoId = null;
let empresaId = null;

// ---------- Utilidades ----------
const moeda = (v) =>
  v.toLocaleString("pt-BR", { style: "currency", currency: "BRL" });

const formatarData = (iso) => {
  const [ano, mes, dia] = iso.split("-");
  return `${dia}/${mes}/${ano}`;
};

const doisDigitos = (n) => String(n).padStart(2, "0");

function hoje() {
  const d = new Date();
  return `${d.getFullYear()}-${doisDigitos(d.getMonth() + 1)}-${doisDigitos(d.getDate())}`;
}

function mostrarMensagem(texto) {
  el("mensagem").textContent = texto;
}

async function api(caminho, opcoes = {}) {
  const resposta = await fetch(caminho, {
    headers: { "Content-Type": "application/json" },
    ...opcoes,
  });

  if (!resposta.ok) {
    let mensagem = "Não foi possível concluir a operação.";
    try {
      const erro = await resposta.json();
      if (typeof erro.detail === "string") mensagem = erro.detail;
      else mensagem = "Dados inválidos. Confira os campos.";
    } catch {
      // mantém a mensagem padrão
    }
    throw new Error(mensagem);
  }

  return resposta.status === 204 ? null : resposta.json();
}

function periodoSelecionado() {
  const [ano, mes] = el("mes").value.split("-").map(Number);
  const ultimoDia = new Date(ano, mes, 0).getDate();
  return {
    ano,
    mes,
    inicio: `${ano}-${doisDigitos(mes)}-01`,
    fim: `${ano}-${doisDigitos(mes)}-${doisDigitos(ultimoDia)}`,
  };
}

// ---------- Empresas ----------
async function carregarEmpresas(selecionarId) {
  const empresas = await api("/empresas/");
  const select = el("empresa");
  select.replaceChildren();

  empresas.forEach((e) => {
    const opcao = document.createElement("option");
    opcao.value = e.id;
    opcao.textContent = e.nome;
    select.appendChild(opcao);
  });

  if (empresas.length === 0) {
    empresaId = null;
    return;
  }

  const lembrada = selecionarId ?? Number(localStorage.getItem("empresaId"));
  const existe = empresas.some((e) => e.id === lembrada);
  empresaId = existe ? lembrada : empresas[0].id;
  select.value = empresaId;
}

async function trocarEmpresa() {
  empresaId = parseInt(el("empresa").value, 10);
  localStorage.setItem("empresaId", empresaId);
  limparFormulario();
  limparPreviaOfx();
  mostrarMensagem("");
  await atualizarTela();
}

async function novaEmpresa() {
  const nome = (prompt("Nome da nova empresa:") || "").trim();
  if (!nome) return;

  try {
    const criada = await api("/empresas/", {
      method: "POST",
      body: JSON.stringify({ nome }),
    });
    await carregarEmpresas(criada.id);
    localStorage.setItem("empresaId", empresaId);
    limparPreviaOfx();
    mostrarMensagem("");
    await atualizarTela();
  } catch (erro) {
    mostrarMensagem(erro.message);
  }
}

function limparTela() {
  ["total-receitas", "total-despesas", "saldo"].forEach((id) => {
    el(id).textContent = moeda(0);
  });
  ["lista-categorias", "tabela", "lista-metas", "conta-ofx", "revisao-tabela", "revisao-contagem", "revisao-resumo-sugestoes"].forEach((id) => {
    el(id).replaceChildren();
  });
}

// ---------- Categorias ----------
// Mostra o código curto na frente, como o consultor está acostumado: "DESP PES — DESPESA COM PESSOAL"
const rotuloCategoria = (c) => (c.codigo ? `${c.codigo} — ${c.nome}` : c.nome);

function preencherSelect(select, opcaoVazia, filtro) {
  const valorAtual = select.value;
  select.replaceChildren();

  if (opcaoVazia) {
    const vazia = document.createElement("option");
    vazia.value = "";
    vazia.textContent = opcaoVazia;
    select.appendChild(vazia);
  }

  (filtro ? categorias.filter(filtro) : categorias).forEach((c) => {
    const opcao = document.createElement("option");
    opcao.value = c.id;
    opcao.textContent = rotuloCategoria(c);
    select.appendChild(opcao);
  });

  if ([...select.options].some((o) => o.value === valorAtual)) {
    select.value = valorAtual;
  }
}

async function carregarCategorias() {
  categorias = await api("/categorias/");
  categorias.sort((a, b) => rotuloCategoria(a).localeCompare(rotuloCategoria(b), "pt-BR"));
  preencherSelect(el("categoria"));
  preencherSelect(el("revisao-categoria"), "Escolha a classificação", (c) => c.nome !== "A classificar");
  preencherSelect(el("filtro-categoria"), "Todas as categorias");
  preencherSelect(el("meta-categoria"));
}

// ---------- Resumo ----------
async function carregarResumo() {
  const { ano, mes } = periodoSelecionado();
  const resumo = await api(
    `/transacoes/resumo?empresa_id=${empresaId}&ano=${ano}&mes=${mes}`
  );

  el("total-receitas").textContent = moeda(resumo.total_receitas);
  el("total-despesas").textContent = moeda(resumo.total_despesas);
  el("saldo").textContent = moeda(resumo.saldo);

  const lista = el("lista-categorias");
  lista.replaceChildren();

  if (resumo.despesas_por_categoria.length === 0) {
    const item = document.createElement("li");
    item.textContent = "Nenhuma despesa neste mês.";
    lista.appendChild(item);
    return;
  }

  resumo.despesas_por_categoria.forEach((c) => {
    const item = document.createElement("li");
    const nome = document.createElement("span");
    const total = document.createElement("strong");
    nome.textContent = c.categoria;
    total.textContent = moeda(c.total);
    item.append(nome, total);
    lista.appendChild(item);
  });
}

// ---------- Transações ----------
async function carregarTransacoes() {
  const { inicio, fim } = periodoSelecionado();
  const params = new URLSearchParams({
    empresa_id: empresaId,
    data_inicio: inicio,
    data_fim: fim,
  });

  if (el("filtro-tipo").value) params.set("tipo", el("filtro-tipo").value);
  if (el("filtro-categoria").value) {
    params.set("categoria_id", el("filtro-categoria").value);
  }

  const transacoes = await api(`/transacoes/?${params}`);
  const corpo = el("tabela");
  corpo.replaceChildren();

  if (transacoes.length === 0) {
    const linha = document.createElement("tr");
    const celula = document.createElement("td");
    celula.colSpan = 6;
    celula.className = "vazio";
    celula.textContent = "Nenhuma transação encontrada.";
    linha.appendChild(celula);
    corpo.appendChild(linha);
    return;
  }

  const nomesCategorias = Object.fromEntries(categorias.map((c) => [c.id, rotuloCategoria(c)]));

  transacoes.forEach((t) => {
    const linha = document.createElement("tr");

    const celulas = [
      formatarData(t.data),
      t.descricao,
      nomesCategorias[t.categoria_id] ?? "-",
      t.tipo === "receita" ? "Receita" : "Despesa",
    ];
    const rotulos = ["Data", "Descrição", "Categoria", "Tipo"];
    celulas.forEach((texto, i) => {
      const td = document.createElement("td");
      td.dataset.label = rotulos[i];
      if (i === 3) {
        const selo = document.createElement("span");
        selo.className = `selo selo-${t.tipo}`;
        selo.textContent = texto;
        td.appendChild(selo);
      } else {
        td.textContent = texto;
      }
      linha.appendChild(td);
    });

    const valor = document.createElement("td");
    valor.className = `direita valor-${t.tipo}`;
    valor.dataset.label = "Valor";
    valor.textContent = (t.tipo === "despesa" ? "- " : "+ ") + moeda(t.valor);
    linha.appendChild(valor);

    const acoes = document.createElement("td");
    acoes.className = "acoes";

    const editar = document.createElement("button");
    editar.textContent = "Editar";
    editar.className = "pequeno secundario";
    editar.addEventListener("click", () => iniciarEdicao(t));

    const excluir = document.createElement("button");
    excluir.textContent = "Excluir";
    excluir.className = "pequeno perigo";
    excluir.addEventListener("click", () => excluirTransacao(t));

    acoes.append(editar, excluir);
    linha.appendChild(acoes);
    corpo.appendChild(linha);
  });
}

async function atualizarTela() {
  if (!empresaId) {
    limparTela();
    mostrarMensagem("Cadastre uma empresa para começar (botão \"+ Nova empresa\").");
    return;
  }

  try {
    await Promise.all([
      carregarResumo(),
      carregarTransacoes(),
      carregarGraficos(),
      carregarMetas(),
      carregarContas(),
      carregarPendentes(),
    ]);
  } catch (erro) {
    mostrarMensagem(erro.message);
  }
}

// ---------- Formulário de transação ----------
function limparFormulario() {
  editandoId = null;
  el("form-transacao").reset();
  el("data").value = hoje();
  el("titulo-form").textContent = "Nova transação";
  el("btn-salvar").textContent = "Salvar";
  el("btn-cancelar").hidden = true;
}

function iniciarEdicao(t) {
  editandoId = t.id;
  el("descricao").value = t.descricao;
  el("valor").value = t.valor;
  el("data").value = t.data;
  el("tipo").value = t.tipo;
  el("categoria").value = t.categoria_id;
  el("titulo-form").textContent = "Editar transação";
  el("btn-salvar").textContent = "Atualizar";
  el("btn-cancelar").hidden = false;
  mostrarMensagem("");
  el("descricao").focus();
  window.scrollTo({ top: 0, behavior: "smooth" });
}

async function salvarTransacao(evento) {
  evento.preventDefault();
  mostrarMensagem("");

  const dados = {
    descricao: el("descricao").value.trim(),
    valor: parseFloat(el("valor").value),
    data: el("data").value,
    tipo: el("tipo").value,
    categoria_id: parseInt(el("categoria").value, 10),
    empresa_id: empresaId,
  };

  try {
    if (editandoId) {
      await api(`/transacoes/${editandoId}`, {
        method: "PUT",
        body: JSON.stringify(dados),
      });
    } else {
      await api("/transacoes/", {
        method: "POST",
        body: JSON.stringify(dados),
      });
    }
    limparFormulario();
    await atualizarTela();
  } catch (erro) {
    mostrarMensagem(erro.message);
  }
}

async function excluirTransacao(t) {
  if (!confirm(`Excluir "${t.descricao}"?`)) return;

  try {
    await api(`/transacoes/${t.id}`, { method: "DELETE" });
    if (editandoId === t.id) limparFormulario();
    await atualizarTela();
  } catch (erro) {
    mostrarMensagem(erro.message);
  }
}

// ---------- Formulário de categoria ----------
async function salvarCategoria(evento) {
  evento.preventDefault();
  mostrarMensagem("");

  try {
    await api("/categorias/", {
      method: "POST",
      body: JSON.stringify({ nome: el("nome-categoria").value.trim() }),
    });
    el("nome-categoria").value = "";
    await carregarCategorias();
  } catch (erro) {
    mostrarMensagem(erro.message);
  }
}

// ---------- Inicialização ----------
async function iniciar() {
  el("mes").value = hoje().slice(0, 7);
  el("data").value = hoje();

  el("form-transacao").addEventListener("submit", salvarTransacao);
  el("form-categoria").addEventListener("submit", salvarCategoria);
  el("btn-cancelar").addEventListener("click", limparFormulario);
  el("mes").addEventListener("change", atualizarTela);
  el("empresa").addEventListener("change", trocarEmpresa);
  el("btn-nova-empresa").addEventListener("click", novaEmpresa);
  el("filtro-tipo").addEventListener("change", carregarTransacoes);
  el("filtro-categoria").addEventListener("change", carregarTransacoes);

  try {
    await carregarEmpresas();
    await carregarCategorias();
    await atualizarTela();
  } catch (erro) {
    mostrarMensagem(erro.message);
  }
}

iniciar();