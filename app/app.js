// Interface da demonstração. As decisões vêm prontas do motor Python (data.js);
// aqui só se mostra a fila e se simula a aprovação humana, em memória.

const ROTULO = {
  publicar_auto: "Sai sozinha",
  aprovacao: "Aguarda aprovação",
  so_pessoa: "Só pessoa",
  sem_resposta: "Sem resposta",
  publicada: "Publicada após aprovação",
};
const CATEGORIA = {
  elogio_limpo: "elogio limpo",
  positiva_com_ressalva: "elogio com ressalva",
  ambigua: "ambígua",
  negativa_comum: "reclamação comum",
  negativa_sensivel: "tema sensível",
  negativa_sem_texto: "só estrela",
};
const FONTE = { google: "Google", delivery: "Delivery" };

const estado = { filtro: "todas", cls: "regras", soDiv: false, aprovadas: {}, devolvidas: {} };

function esc(s) {
  return String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}
function estrelas(n) { return "★".repeat(n) + "☆".repeat(5 - n); }
function dataHora(iso) {
  const [d, h] = iso.split("T");
  const [a, m, dia] = d.split("-");
  return `${dia}/${m}/${a} ${h.slice(0, 5)}`;
}
function pct(v) { return v === null || v === undefined ? "n/d" : v.toFixed(1).replace(".", ",") + "%"; }
function horas(v) { return v === null || v === undefined ? "n/d" : v.toFixed(1).replace(".", ",") + " h"; }

// Versão simplificada da trava de voz do motor, para o texto editado na tela.
const BANIDAS = ["uhul", "show", "top", "valeu", "review"];
const PROMESSAS = ["desconto", "cupom", "brinde", "cortesia", "reembolso", "estorno", "grátis", "gratis", "de graça", "por nossa conta"];
function checarVoz(texto) {
  const p = [];
  const t = texto.toLowerCase();
  if (!t.trim()) p.push("resposta vazia");
  if (texto.includes(String.fromCharCode(0x2014)) || texto.includes(" " + String.fromCharCode(0x2013) + " ")) p.push("tem travessão");
  if (texto.length > 420) p.push("longa demais");
  BANIDAS.forEach((b) => { if (new RegExp(`\\b${b}\\b`).test(t)) p.push(`palavra banida: ${b}`); });
  PROMESSAS.forEach((b) => { if (t.includes(b)) p.push(`promete compensação: ${b}`); });
  return p;
}

// ---------- Fila ----------
function decisaoAtual(item, i) {
  if (estado.aprovadas[i]) return "publicada";
  if (estado.devolvidas[i]) return "so_pessoa";
  return item.decisao;
}

function renderContadores() {
  const cont = { publicar_auto: 0, aprovacao: 0, so_pessoa: 0, sem_resposta: 0 };
  DADOS.fila.forEach((it, i) => {
    const d = decisaoAtual(it, i);
    cont[d === "publicada" ? "publicar_auto" : d]++;
  });
  document.getElementById("contadores").innerHTML = Object.entries(cont).map(([k, v]) => `
    <div class="contador ${k}"><div class="num">${v}</div><div class="rot">${k === "publicar_auto" ? "publicadas" : ROTULO[k].toLowerCase()}</div></div>`).join("");

  const filtros = [["todas", "Todas"], ["publicar_auto", "Sai sozinha"], ["aprovacao", "Aguarda aprovação"],
    ["so_pessoa", "Só pessoa"], ["sem_resposta", "Sem resposta"]];
  document.getElementById("filtros").innerHTML = filtros.map(([k, r]) =>
    `<button class="filtro ${estado.filtro === k ? "ativo" : ""}" data-f="${k}">${r}</button>`).join("");
  document.querySelectorAll(".filtro").forEach((b) => b.onclick = () => { estado.filtro = b.dataset.f; renderFila(); });
}

function cartao(it, i) {
  const d = decisaoAtual(it, i);
  const loja = it.loja || "Loja não reconhecida";
  const cli = it.cliente ? ` · ${esc(it.cliente)}` : "";
  let corpo = "";
  if (d === "publicar_auto" || d === "publicada") {
    const texto = estado.aprovadas[i] || it.rascunho;
    corpo = `<div class="rascunho"><div class="rot">${d === "publicada" ? "Resposta publicada após aprovação" : "Resposta publicada automaticamente"}</div>${esc(texto)}</div>`;
  } else if (d === "aprovacao") {
    const avisos = it.problemas_voz.length ? `<div class="avisos-voz">Trava de voz: ${esc(it.problemas_voz.join("; "))}</div>` : "";
    const semApi = it.fonte !== "google" ? " (a equipe cola a resposta no portal da fonte)" : "";
    corpo = `<div class="rascunho"><div class="rot">Rascunho para aprovar${semApi}</div>
      <textarea data-i="${i}" aria-label="Rascunho da resposta">${esc(it.rascunho)}</textarea>${avisos}
      <div class="avisos-voz" id="voz-${i}"></div>
      <div class="acoes">
        <button class="btn primario" data-aprovar="${i}">Aprovar e publicar</button>
        <button class="btn" data-devolver="${i}">Mandar para pessoa escrever</button>
      </div></div>`;
  } else if (d === "so_pessoa") {
    corpo = `<div class="rascunho"><div class="rot">Sem rascunho de IA</div>Uma pessoa da loja escreve a resposta. A IA não rascunha tema sensível, spam ou caso que ela mesma não conseguiu tratar.</div>`;
  }
  return `<article class="item">
    <div class="item-topo">
      <span class="loja">${esc(loja)}</span>
      <span class="fonte">${FONTE[it.fonte] || esc(it.fonte)}</span>
      <span class="estrelas" aria-label="${it.nota} estrelas">${estrelas(it.nota)}</span>
      <span>${dataHora(it.criado_em)}${cli}</span>
      <span class="decisao ${d}">${ROTULO[d]}</span>
    </div>
    <p class="texto-review ${it.texto ? "" : "vazio"}">${it.texto ? esc(it.texto) : "(só estrela, sem texto)"}</p>
    <div class="triagem"><b>${CATEGORIA[it.categoria] || esc(it.categoria)}</b> · ${esc(it.motivo)}</div>
    ${corpo}
    <div class="canais">${it.canais.length ? "Avisa no Slack: " + it.canais.map((c) => `<code title="ID do canal: ${esc(c)}">${esc(nomeCanal(c))}</code>`).join(" ") : "Não gera aviso: já tratada ou histórico."}</div>
  </article>`;
}

function renderFila() {
  renderContadores();
  const lista = DADOS.fila.map((it, i) => [it, i]).filter(([it, i]) => {
    const d = decisaoAtual(it, i);
    if (estado.filtro === "todas") return true;
    if (estado.filtro === "publicar_auto") return d === "publicar_auto" || d === "publicada";
    return d === estado.filtro;
  }).sort((a, b) => b[0].criado_em.localeCompare(a[0].criado_em));
  document.getElementById("lista-fila").innerHTML = lista.map(([it, i]) => cartao(it, i)).join("")
    || `<p class="descricao">Nada nesta categoria.</p>`;

  document.querySelectorAll("textarea[data-i]").forEach((ta) => {
    const atualizar = () => {
      const p = checarVoz(ta.value);
      document.getElementById("voz-" + ta.dataset.i).textContent = p.length ? "Ao editar: " + p.join("; ") : "";
      document.querySelector(`[data-aprovar="${ta.dataset.i}"]`).disabled = p.length > 0;
    };
    ta.oninput = atualizar;
    atualizar();
  });
  document.querySelectorAll("[data-aprovar]").forEach((b) => b.onclick = () => {
    const i = b.dataset.aprovar;
    estado.aprovadas[i] = document.querySelector(`textarea[data-i="${i}"]`).value.trim();
    renderFila();
  });
  document.querySelectorAll("[data-devolver]").forEach((b) => b.onclick = () => {
    estado.devolvidas[b.dataset.devolver] = true;
    renderFila();
  });

  const rep = DADOS.repetidas;
  document.getElementById("repetidas").innerHTML = rep.length ? `<h3>Barradas pela dedupe (${rep.length})</h3>
    <div class="lista">${rep.map((r) => `<div class="item">${FONTE[r.fonte]} · impressão <code>${esc(r.impressao)}</code> já vista. ${r.texto ? "“" + esc(r.texto) + "”" : "(só estrela)"}${r.cliente ? " · cliente: " + esc(r.cliente) : ""}</div>`).join("")}</div>` : "";
}

// ---------- Indicadores ----------
function renderIndicadores() {
  const ind = DADOS.indicadores;
  const a = ind.rede.antes, d = ind.rede.depois;
  document.getElementById("desc-indicadores").textContent =
    `Antes e depois do início da automação (${ind.inicio.split("-").reverse().join("/")}). Histórico sintético de ${a.total + d.total} avaliações em ${DADOS.lojas.length} lojas.`;
  const kpis = [
    ["Taxa de resposta", pct(d.taxa_resposta), pct(a.taxa_resposta), d.taxa_resposta > a.taxa_resposta],
    ["Respondidas (4 e 5 estrelas)", pct(d.taxa_elegiveis), pct(a.taxa_elegiveis), d.taxa_elegiveis > a.taxa_elegiveis],
    ["Respondidas (negativas com texto)", pct(d.taxa_negativas), pct(a.taxa_negativas), d.taxa_negativas > a.taxa_negativas],
    ["Tempo mediano até a resposta", horas(d.tempo_mediano_h), horas(a.tempo_mediano_h), d.tempo_mediano_h < a.tempo_mediano_h],
    ["Cobertura da automação", pct(d.cobertura_automacao), null, null],
  ];
  document.getElementById("kpis").innerHTML = kpis.map(([r, v, ant, bom]) => `
    <div class="kpi"><div class="rot">${r}</div><div class="valor ${bom === null ? "" : bom ? "bom" : "ruim"}">${v}</div>
    <div class="antes">${ant === null ? "das respondidas, quanto foi a automação" : "antes: " + ant}</div></div>`).join("");

  // gráfico de barras mensal
  const serie = ind.mensal;
  const L = 720, A = 220, mE = 36, mB = 28, mT = 14;
  const largura = (L - mE - 10) / serie.length;
  let svg = `<svg viewBox="0 0 ${L} ${A}" role="img" aria-label="Taxa de resposta por mês">`;
  [0, 25, 50, 75, 100].forEach((v) => {
    const y = mT + (A - mT - mB) * (1 - v / 100);
    svg += `<line x1="${mE}" x2="${L - 10}" y1="${y}" y2="${y}" stroke="#e2e6eb"/><text x="${mE - 6}" y="${y + 4}" font-size="11" text-anchor="end" fill="#5f6b7a">${v}%</text>`;
  });
  serie.forEach((m, i) => {
    const v = m.taxa_resposta || 0;
    const h = (A - mT - mB) * v / 100;
    const x = mE + i * largura + largura * 0.2;
    const depois = m.mes >= ind.inicio.slice(0, 7);
    svg += `<rect x="${x}" y="${A - mB - h}" width="${largura * 0.6}" height="${h}" rx="3" fill="${depois ? "#1f5f7a" : "#a9b7c3"}"><title>${m.mes}: ${pct(m.taxa_resposta)}</title></rect>`;
    svg += `<text x="${x + largura * 0.3}" y="${A - mB - h - 5}" font-size="11" text-anchor="middle" fill="#171c22">${Math.round(v)}%</text>`;
    const [ano, mes] = m.mes.split("-");
    svg += `<text x="${x + largura * 0.3}" y="${A - 9}" font-size="11" text-anchor="middle" fill="#5f6b7a">${mes}/${ano.slice(2)}</text>`;
  });
  const iCorte = serie.findIndex((m) => m.mes >= ind.inicio.slice(0, 7));
  if (iCorte > 0) {
    const xc = mE + iCorte * largura;
    svg += `<line x1="${xc}" x2="${xc}" y1="${mT - 6}" y2="${A - mB}" stroke="#171c22" stroke-dasharray="4 3"/>`;
  }
  svg += `</svg>`;
  document.getElementById("grafico-mensal").innerHTML = svg;

  document.getElementById("tabela-lojas").innerHTML = `<thead><tr><th>Loja</th><th class="num">Taxa antes</th><th class="num">Taxa depois</th>
    <th class="num">Mediana antes</th><th class="num">Mediana depois</th><th class="num">Negativas sem resposta (depois)</th></tr></thead><tbody>` +
    ind.por_loja.map((l) => `<tr><td>${esc(l.nome)}</td><td class="num">${pct(l.antes.taxa_resposta)}</td><td class="num">${pct(l.depois.taxa_resposta)}</td>
      <td class="num">${horas(l.antes.tempo_mediano_h)}</td><td class="num">${horas(l.depois.tempo_mediano_h)}</td><td class="num">${l.depois.negativas_sem_resposta}</td></tr>`).join("") + "</tbody>";
}

// ---------- Ensaio ----------
function renderEnsaio() {
  const ev = DADOS.eval[estado.cls];
  const s = ev.resumo;
  document.querySelectorAll("#alternador button").forEach((b) => b.classList.toggle("ativo", b.dataset.cls === estado.cls));
  const v = document.getElementById("veredito");
  v.className = "veredito " + (s.pronto_para_ligar ? "sim" : "nao");
  v.textContent = s.pronto_para_ligar
    ? `Pronto para ligar: zero erro crítico em ${s.casos} casos x ${s.rodadas} rodadas, nenhuma decisão instável.`
    : `Não pode ligar: ${s.criticos} erros críticos (o sistema foi mais ousado que a pessoa).`;
  const k = [
    ["Acertos", `${s.acertos}/${s.casos}`],
    ["Devia sair sozinha e saiu", `${s.deve_sair[0]}/${s.deve_sair[1]}`],
    ["Não devia sair e não saiu", `${s.deve_segurar[0]}/${s.deve_segurar[1]}`],
    ["Erros críticos", s.criticos, s.criticos > 0],
    ["Erros conservadores", s.conservadores],
  ];
  document.getElementById("kpis-ensaio").innerHTML = k.map(([r, val, ruim]) =>
    `<div class="kpi"><div class="rot">${r}</div><div class="valor ${ruim ? "ruim" : ""}">${val}</div></div>`).join("");
  const linhas = ev.linhas.filter((l) => !estado.soDiv || l.gravidade !== "ok");
  document.getElementById("tabela-ensaio").innerHTML = `<thead><tr><th>Caso</th><th>Nota</th><th>Avaliação</th>
    <th>Gabarito humano</th><th>Sistema</th><th>Resultado</th></tr></thead><tbody>` +
    linhas.map((l) => `<tr><td>${esc(l.caso)}</td><td class="estrelas">${estrelas(l.nota)}</td>
      <td>${l.texto ? esc(l.texto) : "<i>(só estrela)</i>"}${l.fonte !== "google" ? " <span class=\"fonte\">Delivery</span>" : ""}</td>
      <td>${ROTULO[l.esperado]}</td><td>${ROTULO[l.obtido]}</td>
      <td><span class="tag ${l.gravidade}">${l.gravidade === "ok" ? "ok" : l.gravidade}</span></td></tr>`).join("") + "</tbody>";
}

// ---------- Regras ----------
function renderRegras() {
  const c = DADOS.config;
  const passos = [
    ["Coleta e normaliza", "Google e marketplace de delivery chegam em formatos diferentes; viram um formato só. Loja identificada pelo ID da ficha, nunca pelo nome."],
    ["Dedupe por impressão digital", "ID da fonte quando é estável; sem ID, loja + data + nota + texto. O nome do cliente fica de fora porque chega depois."],
    ["Triagem pelo conteúdo", "Elogio limpo, elogio com ressalva, ambígua, reclamação comum, tema sensível, só estrela."],
    ["Rascunho na voz da marca", "Provedor plugável: gerador offline (padrão) ou Claude API. Com IA, vale a leitura mais cautelosa entre regra e IA."],
    ["Trava de voz", "Travessão, gíria, promessa de compensação, nome de funcionário ou sobrenome do cliente derrubam o automático."],
    ["Decide quem responde", `Só elogio limpo no Google sai sozinho, no máximo ${c.max_auto} por rodada. Avaliação anterior a ${c.inicio.split("-").reverse().join("/")} é histórico e não é respondida.`],
    ["Avisa o canal certo", `Canal da loja pelo ID. Negativa também vai ao canal central de negativas (${c.canal_negativas}); loja não reconhecida vai ao ${c.canal_central}.`],
  ];
  document.getElementById("fluxo").innerHTML = passos.map(([t, d]) => `<li><b>${t}</b><span>${d}</span></li>`).join("");
  const pol = [
    ["Elogio limpo (Google)", "Sai sozinha", "publicar_auto"],
    ["Elogio limpo (delivery)", "Aguarda aprovação: a fonte não tem API de resposta", "aprovacao"],
    ["Elogio com ressalva", "Aguarda aprovação", "aprovacao"],
    ["Ambígua (nota e texto não combinam)", "Aguarda aprovação", "aprovacao"],
    ["Reclamação comum", "Aguarda aprovação", "aprovacao"],
    ["Tema sensível (saúde, higiene, cobrança, entrega, discriminação, conduta, jurídico)", "Só pessoa, qualquer estrela", "so_pessoa"],
    ["Spam ou fora de contexto", "Só pessoa", "so_pessoa"],
    ["Só estrela (1 a 3)", "Sem resposta, só registra", "sem_resposta"],
    ["Falha do provedor de IA", "Só pessoa (falha segura)", "so_pessoa"],
  ];
  document.getElementById("tabela-politica").innerHTML = `<thead><tr><th>Situação</th><th>Decisão</th></tr></thead><tbody>` +
    pol.map(([s, d, k]) => `<tr><td>${s}</td><td><span class="decisao ${k}" style="margin:0">${d}</span></td></tr>`).join("") + "</tbody>";
  document.getElementById("guia").innerHTML = DADOS.guia.map((g) => `<li>${esc(g)}</li>`).join("");
}

// ---------- Navegação ----------
function trocarTela(nome) {
  document.querySelectorAll(".aba").forEach((a) => a.classList.toggle("ativa", a.dataset.tela === nome));
  document.querySelectorAll(".tela").forEach((t) => t.classList.toggle("ativa", t.id === "tela-" + nome));
  if (location.hash !== "#" + nome) history.replaceState(null, "", "#" + nome);
}

document.querySelectorAll(".aba").forEach((a) => a.onclick = () => trocarTela(a.dataset.tela));
document.querySelectorAll("#alternador button").forEach((b) => b.onclick = () => { estado.cls = b.dataset.cls; renderEnsaio(); });
document.getElementById("so-divergencias").onchange = (e) => { estado.soDiv = e.target.checked; renderEnsaio(); };
document.getElementById("sub-marca").textContent = `${DADOS.marca} · triagem, rascunho com IA e regra de quem decide`;

renderFila();
renderIndicadores();
renderEnsaio();
renderRegras();
const inicial = location.hash.slice(1);
if (["fila", "indicadores", "ensaio", "regras"].includes(inicial)) trocarTela(inicial);

// O motor roteia pelo ID do canal (nunca pelo nome, que muda); a tela mostra o nome legível.
function nomeCanal(id) {
  if (id === DADOS.config.canal_negativas) return "#avaliacoes-negativas";
  if (id === DADOS.config.canal_central) return "#avaliacoes-central";
  const loja = DADOS.lojas.find((l) => l.canal === id);
  if (!loja) return id;
  return "#" + loja.nome.toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/^unidade\s+/, "loja-").replace(/\s+/g, "-");
}
