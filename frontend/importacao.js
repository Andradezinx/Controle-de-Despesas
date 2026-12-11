function mostrarResultadoImportacao(importadas, erros) {
  const area = document.getElementById("resultado-importacao");
  area.replaceChildren();

  const resumo = document.createElement("p");
  resumo.className = "ok";
  resumo.textContent = `${importadas} transação(ões) importada(s).`;
  area.appendChild(resumo);

  if (erros.length === 0) return;

  const aviso = document.createElement("p");
  aviso.className = "erro";
  aviso.textContent = `${erros.length} linha(s) ignorada(s):`;
  area.appendChild(aviso);

  const lista = document.createElement("ul");
  erros.slice(0, 10).forEach((e) => {
    const item = document.createElement("li");
    item.textContent = `Linha ${e.linha}: ${e.motivo}`;
    lista.appendChild(item);
  });
  if (erros.length > 10) {
    const item = document.createElement("li");
    item.textContent = `... e mais ${erros.length - 10} linha(s).`;
    lista.appendChild(item);
  }
  area.appendChild(lista);
}

function mostrarErroImportacao(texto) {
  const area = document.getElementById("resultado-importacao");
  area.replaceChildren();
  const p = document.createElement("p");
  p.className = "erro";
  p.textContent = texto;
  area.appendChild(p);
}

async function importarCSV(evento) {
  evento.preventDefault();

  const arquivo = document.getElementById("arquivo-csv").files[0];
  if (!arquivo) return;
  if (!empresaId) {
    mostrarErroImportacao("Escolha ou cadastre uma empresa antes de importar.");
    return;
  }

  try {
    const conteudo = await arquivo.text();
    const resultado = await api("/transacoes/importar", {
      method: "POST",
      body: JSON.stringify({ empresa_id: empresaId, conteudo }),
    });

    mostrarResultadoImportacao(resultado.importadas, resultado.erros);
    document.getElementById("form-importacao").reset();
    await carregarCategorias();
    await atualizarTela();
  } catch (erro) {
    mostrarErroImportacao(erro.message);
  }
}

document.getElementById("form-importacao").addEventListener("submit", importarCSV);