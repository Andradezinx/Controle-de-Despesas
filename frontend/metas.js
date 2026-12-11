async function carregarMetas() {
  const { ano, mes } = periodoSelecionado();
  const status = await api(
    `/metas/status?empresa_id=${empresaId}&ano=${ano}&mes=${mes}`
  );

  const lista = document.getElementById("lista-metas");
  lista.replaceChildren();

  if (status.length === 0) {
    const item = document.createElement("li");
    item.className = "vazio";
    item.textContent = "Nenhuma meta definida.";
    lista.appendChild(item);
    return;
  }

  status.forEach((m) => {
    const item = document.createElement("li");
    item.className = "meta";

    const topo = document.createElement("div");
    topo.className = "meta-topo";
    const nome = document.createElement("strong");
    nome.textContent = m.categoria;
    const valores = document.createElement("span");
    valores.textContent = `${moeda(m.gasto)} de ${moeda(m.meta)}`;
    topo.append(nome, valores);

    const barra = document.createElement("div");
    barra.className = "barra";
    const preenchida = document.createElement("div");
    preenchida.className = "barra-preenchida";
    if (m.estourou) preenchida.classList.add("estourou");
    else if (m.percentual >= 80) preenchida.classList.add("alerta");
    preenchida.style.width = `${Math.min(m.percentual, 100)}%`;
    barra.appendChild(preenchida);

    const rodape = document.createElement("div");
    rodape.className = "meta-rodape";
    const texto = document.createElement("span");
    if (m.estourou) texto.textContent = `Meta estourada (${m.percentual}%)`;
    else if (m.percentual >= 80) texto.textContent = `Perto do limite (${m.percentual}%)`;
    else texto.textContent = `${m.percentual}% da meta`;

    const remover = document.createElement("button");
    remover.textContent = "Remover";
    remover.className = "pequeno perigo";
    remover.addEventListener("click", () => removerMeta(m));
    rodape.append(texto, remover);

    item.append(topo, barra, rodape);
    lista.appendChild(item);
  });
}

async function salvarMeta(evento) {
  evento.preventDefault();
  mostrarMensagem("");

  try {
    await api("/metas/", {
      method: "PUT",
      body: JSON.stringify({
        empresa_id: empresaId,
        categoria_id: parseInt(document.getElementById("meta-categoria").value, 10),
        valor: parseFloat(document.getElementById("meta-valor").value),
      }),
    });
    document.getElementById("meta-valor").value = "";
    await carregarMetas();
  } catch (erro) {
    mostrarMensagem(erro.message);
  }
}

async function removerMeta(m) {
  if (!confirm(`Remover a meta de "${m.categoria}"?`)) return;

  try {
    await api(`/metas/${m.meta_id}`, { method: "DELETE" });
    await carregarMetas();
  } catch (erro) {
    mostrarMensagem(erro.message);
  }
}

document.getElementById("form-meta").addEventListener("submit", salvarMeta);