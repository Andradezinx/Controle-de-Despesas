// Importação de extrato no formato OFX: escolher conta, ver a prévia e confirmar.
let ofxPendente = null; // { empresaId, contaId, conteudo } à espera da confirmação

const areaOfx = () => document.getElementById("previa-ofx");

function paragrafoOfx(texto, classe) {
  const p = document.createElement("p");
  if (classe) p.className = classe;
  p.textContent = texto;
  return p;
}

function mostrarErroOfx(texto) {
  const area = areaOfx();
  area.replaceChildren(paragrafoOfx(texto, "erro"));
}

function limparPreviaOfx() {
  ofxPendente = null;
  areaOfx().replaceChildren();
}

async function carregarContas() {
  const select = document.getElementById("conta-ofx");
  const anterior = select.value;
  select.replaceChildren();
  if (!empresaId) return;

  const contas = await api(`/empresas/${empresaId}/contas`);
  if (contas.length === 0) {
    const vazia = document.createElement("option");
    vazia.value = "";
    vazia.textContent = "Nenhuma conta cadastrada";
    select.appendChild(vazia);
    return;
  }
  contas.forEach((c) => {
    const opcao = document.createElement("option");
    opcao.value = c.id;
    opcao.textContent = c.nome;
    select.appendChild(opcao);
  });
  if (contas.some((c) => String(c.id) === anterior)) select.value = anterior;
}

async function novaConta() {
  if (!empresaId) {
    mostrarErroOfx("Cadastre uma empresa antes de criar uma conta.");
    return;
  }
  const nome = (prompt("Nome da conta (ex.: Conta principal Sicoob):") || "").trim();
  if (!nome) return;
  const banco = confirm("Essa conta é de banco?\n\nOK = conta de banco\nCancelar = dinheiro em espécie");

  try {
    const criada = await api(`/empresas/${empresaId}/contas`, {
      method: "POST",
      body: JSON.stringify({ nome, tipo: banco ? "banco" : "especie" }),
    });
    await carregarContas();
    document.getElementById("conta-ofx").value = criada.id;
    areaOfx().replaceChildren();
  } catch (erro) {
    mostrarErroOfx(erro.message);
  }
}

// Arquivos OFX antigos costumam vir em windows-1252; os novos, em UTF-8
async function lerTextoOfx(arquivo) {
  const bytes = await arquivo.arrayBuffer();
  try {
    return new TextDecoder("utf-8", { fatal: true }).decode(bytes);
  } catch {
    return new TextDecoder("windows-1252").decode(bytes);
  }
}

function mostrarPreviaOfx(previa) {
  const area = areaOfx();
  area.replaceChildren();

  const periodo =
    previa.periodo_inicio && previa.periodo_fim
      ? `Período: ${formatarData(previa.periodo_inicio)} a ${formatarData(previa.periodo_fim)}`
      : "Período não informado no arquivo";
  const saldo =
    previa.saldo_final !== null ? ` · Saldo final do banco: ${moeda(previa.saldo_final)}` : "";
  area.appendChild(paragrafoOfx(periodo + saldo));
  area.appendChild(
    paragrafoOfx(
      `Entradas: ${moeda(previa.total_creditos)} · Saídas: ${moeda(previa.total_debitos)}`
    )
  );
  area.appendChild(
    paragrafoOfx(
      `${previa.novos} lançamento(s) novo(s) e ${previa.duplicados} já importado(s).`,
      previa.novos > 0 ? "ok" : "erro"
    )
  );

  if (previa.avisos.length > 0) {
    const lista = document.createElement("ul");
    previa.avisos.slice(0, 5).forEach((aviso) => {
      const item = document.createElement("li");
      item.textContent = aviso;
      lista.appendChild(item);
    });
    area.appendChild(lista);
  }

  const novos = previa.lancamentos.filter((l) => !l.duplicado);
  if (novos.length === 0) return;

  const exemplo = document.createElement("ul");
  novos.slice(0, 8).forEach((l) => {
    const item = document.createElement("li");
    const sinal = l.tipo === "receita" ? "+" : "−";
    item.textContent = `${formatarData(l.data)}  ${sinal}${moeda(l.valor)}  ${l.descricao}`;
    exemplo.appendChild(item);
  });
  if (novos.length > 8) {
    const mais = document.createElement("li");
    mais.textContent = `... e mais ${novos.length - 8} lançamento(s).`;
    exemplo.appendChild(mais);
  }
  area.appendChild(exemplo);

  const botao = document.createElement("button");
  botao.type = "button";
  botao.textContent = `Importar ${novos.length} lançamento(s)`;
  botao.addEventListener("click", confirmarImportacaoOfx);
  area.appendChild(botao);
}

async function lerArquivoOfx(evento) {
  evento.preventDefault();
  limparPreviaOfx();

  const arquivo = document.getElementById("arquivo-ofx").files[0];
  if (!arquivo) return;
  if (!empresaId) {
    mostrarErroOfx("Escolha ou cadastre uma empresa antes de importar.");
    return;
  }
  const contaId = parseInt(document.getElementById("conta-ofx").value, 10);
  if (!contaId) {
    mostrarErroOfx('Escolha a conta do extrato (ou crie uma em "+ Nova conta").');
    return;
  }

  try {
    const conteudo = await lerTextoOfx(arquivo);
    const previa = await api("/ofx/previa", {
      method: "POST",
      body: JSON.stringify({ empresa_id: empresaId, conta_id: contaId, conteudo }),
    });
    ofxPendente = { empresaId, contaId, conteudo };
    mostrarPreviaOfx(previa);
  } catch (erro) {
    mostrarErroOfx(erro.message);
  }
}

async function confirmarImportacaoOfx() {
  if (!ofxPendente) return;
  const { empresaId: empresa, contaId, conteudo } = ofxPendente;

  try {
    const resultado = await api("/ofx/importar", {
      method: "POST",
      body: JSON.stringify({ empresa_id: empresa, conta_id: contaId, conteudo }),
    });
    ofxPendente = null;
    document.getElementById("form-ofx").reset();
    areaOfx().replaceChildren(
      paragrafoOfx(
        `${resultado.importadas} lançamento(s) importado(s) na categoria "A classificar"` +
          (resultado.duplicadas > 0 ? `; ${resultado.duplicadas} já existiam.` : "."),
        "ok"
      )
    );
    await carregarCategorias();
    await atualizarTela();
  } catch (erro) {
    mostrarErroOfx(erro.message);
  }
}

document.getElementById("form-ofx").addEventListener("submit", lerArquivoOfx);
document.getElementById("btn-nova-conta").addEventListener("click", novaConta);
document.getElementById("arquivo-ofx").addEventListener("change", limparPreviaOfx);
