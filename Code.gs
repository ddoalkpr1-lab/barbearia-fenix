/**
 * Cartão fidelidade: API em Google Apps Script com Google Planilhas.
 *
 * O script acessa a planilha pelo PLANILHA_ID, então pode ser criado direto
 * em script.google.com, com a mesma conta dona da planilha.
 * Os PINs ficam em Configurações do projeto > Propriedades do script: a chave
 * "PIN" é a do dono; as dos outros barbeiros estão na lista BARBEIROS.
 */

const SHOP_NAME = "BARBEARIA FÊNIX";
const META_CORTES = 10;
const DIAS_SUMIDO = 28; // padrão; o painel pode trocar (ação "config")

// Trecho do endereço da planilha entre /d/ e /edit.
const PLANILHA_ID = "1WiPLRdgGIPQRcExKVqbNmT_-9iyNTZY2IocxxOF-nVs";
const ABA = "Clientes";
// "barbeiro" vazio quer dizer cliente do dono.
const COLUNAS = ["id", "nome", "telefone", "cortes", "ultima_visita", "criado_em", "barbeiro"];

// Cada um só vê e altera os próprios clientes; o dono vê e altera todos.
const BARBEIROS = [
  { nome: "Renan", chave: "PIN_RENAN" }
];

// ---------- Rotas ----------

/** Rota pública: ?action=card&id=XXX. Nunca devolve o telefone. */
function doGet(e) {
  return responder_(function () {
    const p = (e && e.parameter) || {};
    if (p.action !== "card") throw new Error("Ação inválida");

    const cliente = buscar_(abrirAba_(), p.id).cliente;
    return {
      shop: SHOP_NAME,
      meta: META_CORTES,
      nome: cliente.nome,
      cortes: cliente.cortes
    };
  });
}

/** Rotas do barbeiro: corpo JSON com "action" e "pin". */
function doPost(e) {
  return responder_(function () {
    const dados = lerCorpo_(e);
    const quem = identificar_(dados.pin); // "" é o dono

    switch (dados.action) {
      case "list":   return listar_(quem);
      case "add":    return comTrava_(function () { return adicionar_(dados, quem); });
      case "cut":    return comTrava_(function () { return marcarCorte_(dados.id, quem); });
      case "redeem": return comTrava_(function () { return resgatar_(dados.id, quem); });
      case "delete": soDono_(quem); return comTrava_(function () { return apagar_(dados.id); });
      case "config": soDono_(quem); return comTrava_(function () { return configurar_(dados); });
      default:       throw new Error("Ação inválida");
    }
  });
}

// ---------- Ações ----------

function listar_(quem) {
  const aba = abrirAba_();
  const clientes = lerLinhas_(aba)
    .filter(function (linha) { return String(linha[0]).trim() !== ""; })
    .map(paraCliente_)
    .filter(function (c) { return !quem || c.barbeiro === quem; })
    .sort(function (a, b) { return a.nome.localeCompare(b.nome, "pt-BR"); });
  return {
    shop: SHOP_NAME,
    meta: META_CORTES,
    diasSumido: diasSumido_(),
    dono: !quem,
    barbeiros: quem ? [] : BARBEIROS.map(function (b) { return b.nome; }),
    clientes: clientes
  };
}

function adicionar_(dados, quem) {
  // Remove sinais iniciais para o nome nunca virar fórmula na planilha.
  const nome = String(dados.nome || "").replace(/^[\s=+\-@]+/, "").trim().slice(0, 80);
  const telefone = String(dados.telefone || "").replace(/\D/g, "").replace(/^0+/, "");
  if (!nome) throw new Error("Informe o nome do cliente");
  if (telefone.length < 10 || telefone.length > 13) {
    throw new Error("Informe o WhatsApp com DDD");
  }

  const aba = abrirAba_();
  const id = "c" + Utilities.getUuid().replace(/-/g, "").slice(0, 12);
  const linha = [id, nome, telefone, 0, "", new Date(), quem];
  const numero = aba.getLastRow() + 1;
  if (numero > aba.getMaxRows()) aba.insertRowAfter(aba.getMaxRows());

  aba.getRange(numero, 3).setNumberFormat("@");
  aba.getRange(numero, 1, 1, COLUNAS.length).setValues([linha]);
  return { cliente: paraCliente_(linha) };
}

function marcarCorte_(id, quem) {
  const aba = abrirAba_();
  const achado = buscar_(aba, id, quem);
  const cortes = achado.cliente.cortes + 1;
  const agora = new Date();

  aba.getRange(achado.numero, 4, 1, 2).setValues([[cortes, agora]]); // D e E
  achado.linha[3] = cortes;
  achado.linha[4] = agora;
  return { cliente: paraCliente_(achado.linha) };
}

function resgatar_(id, quem) {
  const aba = abrirAba_();
  const achado = buscar_(aba, id, quem);

  aba.getRange(achado.numero, 4).setValue(0);
  achado.linha[3] = 0;
  return { cliente: paraCliente_(achado.linha) };
}

/** Apaga a linha do cliente. O link do cartão deixa de funcionar. */
function apagar_(id) {
  const aba = abrirAba_();
  const achado = buscar_(aba, id);
  aba.deleteRow(achado.numero);
  return { id: achado.cliente.id };
}

/** Troca os dias sem vir que colocam o cliente nos lembretes. */
function configurar_(dados) {
  const dias = Number(dados.diasSumido);
  if (!Number.isInteger(dias) || dias < 1 || dias > 365) {
    throw new Error("Informe um número de dias entre 1 e 365");
  }
  PropertiesService.getScriptProperties().setProperty("DIAS_SUMIDO", String(dias));
  diasSumidoLido_ = dias;
  return listar_("");
}

let diasSumidoLido_ = null; // lê a propriedade uma vez só por execução

function diasSumido_() {
  if (diasSumidoLido_ === null) {
    diasSumidoLido_ = Number(
      PropertiesService.getScriptProperties().getProperty("DIAS_SUMIDO")
    ) || DIAS_SUMIDO;
  }
  return diasSumidoLido_;
}

// ---------- Planilha ----------

let planilha_ = null; // abre a planilha uma vez só por execução

function abrirPlanilha_() {
  if (!planilha_) planilha_ = SpreadsheetApp.openById(PLANILHA_ID);
  return planilha_;
}

/** Abre a aba "Clientes" e a cria, com cabeçalho e formatos, se não existir. */
function abrirAba_() {
  const planilha = abrirPlanilha_();
  const existente = planilha.getSheetByName(ABA);
  if (existente && existente.getLastRow() > 0) {
    if (existente.getLastColumn() < COLUNAS.length) {
      comTrava_(function () { completarColunas_(existente); });
    }
    return existente;
  }

  // Trava para dois acessos simultâneos não criarem a aba duas vezes.
  return comTrava_(function () {
    const aba = planilha.getSheetByName(ABA) || planilha.insertSheet(ABA);
    if (aba.getLastRow() === 0) {
      aba.getRange("C:C").setNumberFormat("@"); // telefone como texto
      aba.getRange("E:F").setNumberFormat("dd/mm/yyyy hh:mm");
      aba.getRange(1, 1, 1, COLUNAS.length).setValues([COLUNAS]).setFontWeight("bold");
      aba.setFrozenRows(1);
    }
    return aba;
  });
}

/** Planilha criada antes da coluna "barbeiro": acrescenta o que falta à direita. */
function completarColunas_(aba) {
  const tem = aba.getLastColumn();
  const falta = COLUNAS.length - tem;
  if (falta <= 0) return;
  const semEspaco = COLUNAS.length - aba.getMaxColumns();
  if (semEspaco > 0) aba.insertColumnsAfter(aba.getMaxColumns(), semEspaco);
  aba.getRange(1, tem + 1, 1, falta).setValues([COLUNAS.slice(tem)]).setFontWeight("bold");
}

function lerLinhas_(aba) {
  const total = aba.getLastRow() - 1;
  return total > 0 ? aba.getRange(2, 1, total, COLUNAS.length).getValues() : [];
}

/** Com "quem", só encontra os clientes daquele barbeiro. */
function buscar_(aba, id, quem) {
  const procurado = String(id || "").trim();
  const linhas = procurado ? lerLinhas_(aba) : [];
  for (let i = 0; i < linhas.length; i++) {
    if (String(linhas[i][0]) === procurado) {
      const cliente = paraCliente_(linhas[i]);
      if (quem && cliente.barbeiro !== quem) break;
      return { numero: i + 2, linha: linhas[i], cliente: cliente };
    }
  }
  throw new Error("Cliente não encontrado");
}

function paraCliente_(linha) {
  // Quem ainda não cortou conta os dias a partir do cadastro.
  const dias = diasDesde_(linha[4] || linha[5]);
  return {
    id: String(linha[0]),
    nome: String(linha[1]),
    telefone: String(linha[2]),
    cortes: Number(linha[3]) || 0,
    diasSemVir: dias,
    sumido: dias >= diasSumido_(),
    barbeiro: String(linha[6] || "").trim()
  };
}

/** Dias de calendário, no fuso da planilha, entre a data e hoje. */
function diasDesde_(valor) {
  if (Object.prototype.toString.call(valor) !== "[object Date]" || isNaN(valor)) return 0;
  const fuso = abrirPlanilha_().getSpreadsheetTimeZone();
  const dia = function (data) {
    return Date.parse(Utilities.formatDate(data, fuso, "yyyy-MM-dd") + "T00:00:00Z");
  };
  return Math.max(0, Math.round((dia(new Date()) - dia(valor)) / 86400000));
}

// ---------- Apoio ----------

/** Diz de quem é o PIN: "" para o dono ou o nome do barbeiro. */
function identificar_(pin) {
  const digitado = String(pin == null ? "" : pin).trim();
  const propriedades = PropertiesService.getScriptProperties();
  const confere = function (chave) {
    const correto = String(propriedades.getProperty(chave) || "").trim();
    return correto !== "" && digitado === correto;
  };
  if (confere("PIN")) return "";
  for (let i = 0; i < BARBEIROS.length; i++) {
    if (confere(BARBEIROS[i].chave)) return BARBEIROS[i].nome;
  }
  throw new Error("PIN inválido");
}

function soDono_(quem) {
  if (quem) throw new Error("Só o dono da barbearia pode fazer isso");
}

function lerCorpo_(e) {
  let dados = null;
  try {
    dados = JSON.parse(e.postData.contents);
  } catch (erro) {
    // Tratado abaixo.
  }
  if (!dados || typeof dados !== "object") throw new Error("Requisição inválida");
  return dados;
}

let travado_ = false; // vale só para a execução atual

/** Executa uma gravação por vez, para dois toques não perderem um corte. */
function comTrava_(funcao) {
  if (travado_) return funcao(); // já estamos dentro da trava
  const trava = LockService.getScriptLock();
  if (!trava.tryLock(10000)) throw new Error("Sistema ocupado, tente de novo");
  travado_ = true;
  try {
    const resultado = funcao();
    SpreadsheetApp.flush();
    return resultado;
  } finally {
    travado_ = false;
    trava.releaseLock();
  }
}

/** Toda resposta é JSON; qualquer erro vira { erro: "mensagem" }. */
function responder_(funcao) {
  let saida;
  try {
    saida = funcao();
  } catch (erro) {
    saida = { erro: (erro && erro.message) || "Erro inesperado" };
  }
  return ContentService
    .createTextOutput(JSON.stringify(saida))
    .setMimeType(ContentService.MimeType.JSON);
}
