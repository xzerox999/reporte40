/**
 * =====================================================================
 * WEB WORKER DE LECTURA UNIVERSAL DE EXCEL — REPORTE 40
 * Procesa .xls y .xlsx en segundo plano sin congelar la interfaz.
 * Soporta detección agnóstica por columnas:
 *   1. Acreditaciones (CO_AUTOCODE + FE_AUTODATE x CO_USERCODE + NO_USERNAME)
 *   2. SIHCE Citas de Admisión
 *   3. SIHCE Triajes de Enfermería
 *   4. Reporte 40 HIS General (Mensual ATD/ATC, APP y Diario 01-31)
 * =====================================================================
 */

/* global XLSX, importScripts */
importScripts("https://cdn.jsdelivr.net/npm/xlsx@0.18.5/dist/xlsx.full.min.js");

const MESES_ORDEN = ["ENE", "FEB", "MAR", "ABR", "MAY", "JUN", "JUL", "AGO", "SET", "OCT", "NOV", "DIC"];
const MONTH_NUM_MAP = {
  "01": "ENE", "02": "FEB", "03": "MAR", "04": "ABR",
  "05": "MAY", "06": "JUN", "07": "JUL", "08": "AGO",
  "09": "SET", "10": "OCT", "11": "NOV", "12": "DIC",
  "1": "ENE", "2": "FEB", "3": "MAR", "4": "ABR",
  "5": "MAY", "6": "JUN", "7": "JUL", "8": "AGO",
  "9": "SET", "10": "OCT", "11": "NOV", "12": "DIC"
};
const MONTH_NAME_MAP = {
  enero: "ENE", febrero: "FEB", marzo: "MAR", abril: "ABR",
  mayo: "MAY", junio: "JUN", julio: "JUL", agosto: "AGO",
  setiembre: "SET", septiembre: "SET", octubre: "OCT",
  noviembre: "NOV", diciembre: "DIC"
};

function parseDateParts(rawVal) {
  if (rawVal === null || rawVal === undefined || rawVal === "") return null;
  if (typeof rawVal === "number" && rawVal > 20000 && rawVal < 80000) {
    // Serial de fecha Excel
    const utcDays = Math.floor(rawVal - 25569);
    const dt = new Date(utcDays * 86400 * 1000);
    const y = String(dt.getUTCFullYear());
    const m = MONTH_NUM_MAP[String(dt.getUTCMonth() + 1).padStart(2, "0")];
    const d = String(dt.getUTCDate()).padStart(2, "0");
    return m ? { year: y, mKey: m, dTag: d } : null;
  }
  const s = String(rawVal).trim();
  if (s.length >= 10 && s[4] === "-" && s[7] === "-") {
    const y = s.substring(0, 4);
    const m = MONTH_NUM_MAP[s.substring(5, 7)];
    const d = s.substring(8, 10);
    return m ? { year: y, mKey: m, dTag: d } : null;
  }
  if (s.includes("/")) {
    const parts = s.substring(0, 10).split("/");
    if (parts.length >= 3) {
      const d = parts[0].padStart(2, "0");
      const m = MONTH_NUM_MAP[parts[1].padStart(2, "0")];
      const y = parts[2].length === 4 ? parts[2] : "2026";
      return m ? { year: y, mKey: m, dTag: d } : null;
    }
  }
  return null;
}

function findHeaderCols(rows, requiredUpperNames) {
  for (let r = 0; r < Math.min(rows.length, 12); r++) {
    const row = rows[r] || [];
    const colMap = {};
    for (let c = 0; c < row.length; c++) {
      const val = String(row[c] ?? "").trim().toUpperCase();
      if (val) colMap[val] = c;
    }
    const hasAll = requiredUpperNames.every((req) => Object.prototype.hasOwnProperty.call(colMap, req));
    if (hasAll) {
      return { headerRowIdx: r, colMap };
    }
  }
  return null;
}

function tryParseAcreditaciones(wb, fileName) {
  let genSheet = null;
  let genMeta = null;
  let cobSheet = null;
  let cobMeta = null;

  for (const sName of wb.SheetNames) {
    const ws = wb.Sheets[sName];
    const sample = XLSX.utils.sheet_to_json(ws, { header: 1, range: 0, defval: "" }).slice(0, 12);
    if (!genSheet) {
      const m = findHeaderCols(sample, ["CO_AUTOCODE", "FE_AUTODATE"]);
      if (m) {
        genSheet = ws;
        genMeta = m;
      }
    }
    if (!cobSheet) {
      const m = findHeaderCols(sample, ["CO_AUTOCODE", "CO_USERCODE", "NO_USERNAME"]);
      if (m) {
        cobSheet = ws;
        cobMeta = m;
      }
    }
    if (genSheet && cobSheet) break;
  }

  if (!genSheet || !cobSheet) return null;

  const genRows = XLSX.utils.sheet_to_json(genSheet, { header: 1, defval: "" });
  const cobRows = XLSX.utils.sheet_to_json(cobSheet, { header: 1, defval: "" });

  const idxAutoGen = genMeta.colMap["CO_AUTOCODE"];
  const idxDateGen = genMeta.colMap["FE_AUTODATE"];
  const idxIpressGen = genMeta.colMap["CO_IPRESSCODE"];

  const autoMap = new Map();
  const ipressCodes = new Set();

  for (let i = genMeta.headerRowIdx + 1; i < genRows.length; i++) {
    const r = genRows[i];
    if (!r) continue;
    const autoCode = String(r[idxAutoGen] ?? "").trim();
    if (!autoCode) continue;
    const dt = parseDateParts(r[idxDateGen]);
    if (!dt) continue;
    const ipressCode = idxIpressGen !== undefined ? String(r[idxIpressGen] ?? "").trim() : "";
    if (ipressCode) ipressCodes.add(ipressCode);
    if (!autoMap.has(autoCode)) {
      autoMap.set(autoCode, { ...dt, ipressCode });
    }
  }

  const idxAutoCob = cobMeta.colMap["CO_AUTOCODE"];
  const idxUserCob = cobMeta.colMap["CO_USERCODE"];
  const idxNameCob = cobMeta.colMap["NO_USERNAME"];

  const staffStats = {};
  const seenPairs = new Set();
  const detectedMonths = new Set();
  const detectedDays = new Set();
  let totalValid = 0;
  let skippedSystem = 0;
  let detectedYear = "2026";

  for (let i = cobMeta.headerRowIdx + 1; i < cobRows.length; i++) {
    const r = cobRows[i];
    if (!r) continue;
    const autoCode = String(r[idxAutoCob] ?? "").trim();
    const rawUser = String(r[idxUserCob] ?? "").trim().replace(/\.0$/, "");
    const userName = String(r[idxNameCob] ?? "").trim();

    if (!autoCode || !rawUser) continue;
    // Ignorar cuentas de sistema como UP_MINSA
    if (!/^\d{6,12}$/.test(rawUser)) {
      skippedSystem++;
      continue;
    }

    const pairKey = autoCode + "|" + rawUser;
    if (seenPairs.has(pairKey)) continue;
    seenPairs.add(pairKey);

    const genInfo = autoMap.get(autoCode);
    if (!genInfo) continue;

    detectedYear = genInfo.year || detectedYear;
    detectedMonths.add(genInfo.mKey);
    detectedDays.add(genInfo.dTag);
    totalValid++;

    if (!staffStats[rawUser]) {
      staffStats[rawUser] = {
        dni: rawUser,
        nombre: userName || `PERSONAL ${rawUser}`,
        ipressCode: genInfo.ipressCode || "",
        total: 0,
        months: {}
      };
    }
    staffStats[rawUser].total++;
    if (!staffStats[rawUser].months[genInfo.mKey]) {
      staffStats[rawUser].months[genInfo.mKey] = {};
    }
    staffStats[rawUser].months[genInfo.mKey][genInfo.dTag] =
      (staffStats[rawUser].months[genInfo.mKey][genInfo.dTag] || 0) + 1;
  }

  return {
    kind: "ACREDITACIONES",
    isSihce: true,
    sihceType: "ACREDITACIONES",
    sihceLabel: "Acreditaciones (SITEDS / SUSALUD)",
    sihceData: staffStats,
    months: Array.from(detectedMonths).sort((a, b) => MESES_ORDEN.indexOf(a) - MESES_ORDEN.indexOf(b)),
    daysCount: detectedDays.size,
    totalItems: totalValid,
    skippedSystem,
    ipressCodes: Array.from(ipressCodes),
    year: detectedYear,
    fileName
  };
}

function tryParseCitas(wb, fileName) {
  let isCitas = fileName.toLowerCase().includes("citas");
  let wsCitas = null;
  for (const sName of wb.SheetNames) {
    const rowsSample = XLSX.utils.sheet_to_json(wb.Sheets[sName], { header: 1, range: 0, defval: "" }).slice(0, 6);
    const rowText = rowsSample.map((r) => r.join(" ")).join(" ").toUpperCase();
    if (rowText.includes("PERSONAL QUE CITA") || (isCitas && rowText.includes("FECHA DE CITA"))) {
      isCitas = true;
      wsCitas = wb.Sheets[sName];
      break;
    }
  }
  if (!isCitas || !wsCitas) return null;

  const rows = XLSX.utils.sheet_to_json(wsCitas, { header: 1, defval: "" });
  if (rows.length < 2) return { error: "El archivo de citas no contiene filas de datos suficientes." };

  let colStaff = 35, colFechaCita = 10, colFechaCrea = 16, colEstab = 1;
  const headerRow = (rows[0] || []).map((c) => String(c).trim().toUpperCase());
  headerRow.forEach((h, idx) => {
    if (h.includes("PERSONAL QUE CITA")) colStaff = idx;
    if (h.includes("FECHA DE CITA")) colFechaCita = idx;
    if (h.includes("FECHA DE CREACI")) colFechaCrea = idx;
    if (h.includes("NOMBRE EESS")) colEstab = idx;
  });

  const staffStats = {};
  let totalCitas = 0;
  const detectedMonths = new Set();
  const detectedDays = new Set();

  for (let i = 1; i < rows.length; i++) {
    const r = rows[i];
    if (!r || !r[colStaff]) continue;
    const rawDni = String(r[colStaff]).trim().replace(/\.0$/, "");
    if (!rawDni || !/^\d+$/.test(rawDni)) continue;

    let dt = parseDateParts(r[colFechaCita]);
    if (!dt) dt = parseDateParts(r[colFechaCrea]);
    if (!dt) continue;

    detectedMonths.add(dt.mKey);
    detectedDays.add(dt.dTag);
    totalCitas++;

    const estab = String(r[colEstab] || "SAN SEBASTIAN").trim();
    if (!staffStats[rawDni]) {
      staffStats[rawDni] = { total: 0, months: {}, estab };
    }
    staffStats[rawDni].total++;
    if (!staffStats[rawDni].months[dt.mKey]) staffStats[rawDni].months[dt.mKey] = {};
    staffStats[rawDni].months[dt.mKey][dt.dTag] = (staffStats[rawDni].months[dt.mKey][dt.dTag] || 0) + 1;
  }

  return {
    kind: "CITAS",
    isSihce: true,
    sihceType: "CITAS",
    sihceLabel: "Citas Reservadas (Admisión SIHCE)",
    sihceData: staffStats,
    months: Array.from(detectedMonths).sort((a, b) => MESES_ORDEN.indexOf(a) - MESES_ORDEN.indexOf(b)),
    daysCount: detectedDays.size,
    totalItems: totalCitas,
    fileName
  };
}

function tryParseTriajes(wb, fileName) {
  let isTriaje = fileName.toLowerCase().includes("triaje");
  let wsTriaje = null;
  for (const sName of wb.SheetNames) {
    if (/triaje/i.test(sName)) {
      isTriaje = true;
      wsTriaje = wb.Sheets[sName];
      break;
    }
    const rowsSample = XLSX.utils.sheet_to_json(wb.Sheets[sName], { header: 1, range: 0, defval: "" }).slice(0, 15);
    const rowText = rowsSample.map((r) => r.join(" ")).join(" ").toUpperCase();
    if (rowText.includes("PERSONAL QUE REGISTR") || rowText.includes("PACIENTES TRIADOS")) {
      isTriaje = true;
      wsTriaje = wb.Sheets[sName];
      break;
    }
  }
  if (!isTriaje || !wsTriaje) return null;

  const rows = XLSX.utils.sheet_to_json(wsTriaje, { header: 1, defval: "" });
  if (rows.length < 14) return { error: "El archivo de triajes no contiene filas de datos suficientes." };

  let colStaff = 22, colFechaAten = 21, estabHeader = "SAN SEBASTIAN";
  for (let r = 0; r < Math.min(rows.length, 12); r++) {
    const rowStr = (rows[r] || []).join(" ").toUpperCase();
    if (rowStr.includes("ESTABLECIMIENTO") && rows[r][1]) {
      estabHeader = String(rows[r][1]).trim();
    }
    if (rowStr.includes("PERSONAL QUE REGISTR")) {
      (rows[r] || []).forEach((c, idx) => {
        if (String(c).toUpperCase().includes("PERSONAL QUE REGISTR")) colStaff = idx;
        if (String(c).toUpperCase().includes("FECHA DE ATENCION")) colFechaAten = idx;
      });
    }
  }

  const staffStats = {};
  let totalTriajes = 0;
  const detectedMonths = new Set();
  const detectedDays = new Set();

  for (let i = 13; i < rows.length; i++) {
    const r = rows[i];
    if (!r || !r[colStaff]) continue;
    const rawDni = String(r[colStaff]).trim().replace(/\D/g, "");
    if (!rawDni || rawDni.length < 6) continue;

    const dt = parseDateParts(r[colFechaAten]);
    if (!dt) continue;

    detectedMonths.add(dt.mKey);
    detectedDays.add(dt.dTag);
    totalTriajes++;

    if (!staffStats[rawDni]) {
      staffStats[rawDni] = { total: 0, months: {}, estab: estabHeader };
    }
    staffStats[rawDni].total++;
    if (!staffStats[rawDni].months[dt.mKey]) staffStats[rawDni].months[dt.mKey] = {};
    staffStats[rawDni].months[dt.mKey][dt.dTag] = (staffStats[rawDni].months[dt.mKey][dt.dTag] || 0) + 1;
  }

  return {
    kind: "TRIAJES",
    isSihce: true,
    sihceType: "TRIAJES",
    sihceLabel: "Triajes de Enfermería (SIHCE)",
    sihceData: staffStats,
    months: Array.from(detectedMonths).sort((a, b) => MESES_ORDEN.indexOf(a) - MESES_ORDEN.indexOf(b)),
    daysCount: detectedDays.size,
    totalItems: totalTriajes,
    fileName
  };
}

function parseDiarioSheetFromWb(wb) {
  const sheetName = wb.SheetNames.find((n) => /personal.*dia/i.test(n));
  if (!sheetName) return {};
  const rows = XLSX.utils.sheet_to_json(wb.Sheets[sheetName], { header: 1, defval: "" });
  const bloques = {};
  let currentMKey = null;
  let headerDays = null;
  let dayCols = [];

  for (let i = 0; i < rows.length; i++) {
    const r = rows[i];
    if (!r || !r.some((x) => x !== "" && x !== null && x !== undefined)) continue;

    const c0 = String(r[0] ?? "").trim();
    const c1 = String(r[1] ?? "").trim();

    // Formato A: "Período: Mes: Noviembre 2026"
    const mPer = c0.match(/Mes:\s*([A-Za-zÁÉÍÓÚáéíóúñÑ]+)/i);
    if (mPer && !currentMKey) {
      const mL = mPer[1].toLowerCase();
      if (MONTH_NAME_MAP[mL]) {
        currentMKey = MONTH_NAME_MAP[mL];
        if (!bloques[currentMKey]) bloques[currentMKey] = {};
        continue;
      }
    }

    // Formato B: fila "mes | <nombre o numero>"
    if (c0.toLowerCase() === "mes" && c1) {
      const c1Low = c1.toLowerCase();
      currentMKey = MONTH_NUM_MAP[c1Low] || MONTH_NAME_MAP[c1Low] || c1.toUpperCase().slice(0, 3);
      headerDays = null;
      dayCols = [];
      if (!bloques[currentMKey]) bloques[currentMKey] = {};
      continue;
    }

    if (currentMKey && dayCols.length === 0 && !headerDays) {
      const rStrs = r.map((x) => String(x ?? "").trim());
      const numsFound = rStrs.filter((x) => /^\d+$/.test(x) && Number(x) >= 1 && Number(x) <= 31);
      if (numsFound.length >= 5) {
        headerDays = rStrs;
        continue;
      }
    }

    if (currentMKey && headerDays && dayCols.length === 0) {
      const rStrs = r.map((x) => String(x ?? "").trim());
      if (rStrs.some((x) => /ATC|ATD/i.test(x))) {
        let lastDNorm = "";
        for (let idx = 2; idx < r.length; idx++) {
          const dVal = headerDays[idx] || "";
          const tVal = rStrs[idx] || "";
          if (/^\d+$/.test(dVal)) {
            lastDNorm = dVal.padStart(2, "0");
          } else if (dVal) {
            lastDNorm = "";
          }
          const tNorm = /ATC/i.test(tVal) ? "atc" : (/ATD/i.test(tVal) ? "atd" : "");
          if (lastDNorm && tNorm) {
            dayCols.push([idx, lastDNorm, tNorm]);
          }
        }
        headerDays = null;
        continue;
      }
    }

    if (currentMKey && dayCols.length > 0 && c0 && !/total|numero/i.test(c0)) {
      const dDni = c0.replace(/\.0$/, "").replace(/,/g, "").trim();
      if (/^\d{6,12}$/.test(dDni)) {
        const diasDict = {};
        for (let d = 1; d <= 31; d++) {
          diasDict[String(d).padStart(2, "0")] = { atc: 0, atd: 0, citas: 0, triajes: 0 };
        }
        let sumAtc = 0, sumAtd = 0;
        for (const [cIdx, dStr, tStr] of dayCols) {
          const v = Math.round(Number(r[cIdx]) || 0);
          if (diasDict[dStr]) {
            diasDict[dStr][tStr] = v;
            if (tStr === "atc") sumAtc += v;
            else sumAtd += v;
          }
        }
        bloques[currentMKey][dDni] = {
          dni: dDni,
          nombre: c1,
          mes: currentMKey,
          dias: diasDict,
          total_atc: sumAtc,
          total_atd: sumAtd
        };
      }
    }
  }
  return bloques;
}

function parseReporte40(wb, fileName) {
  const sheetNames = wb.SheetNames;
  const atdSheetName = sheetNames.find((n) => /ipress.*mes|atd|atc/i.test(n)) || sheetNames[0];
  const appSheetName = sheetNames.find((n) => /app/i.test(n));

  if (!atdSheetName) return { error: "No se encontró la hoja de atenciones en el libro Excel." };

  const atdRows = XLSX.utils.sheet_to_json(wb.Sheets[atdSheetName], { header: 1, defval: "" });
  const appRows = (appSheetName && wb.Sheets[appSheetName])
    ? XLSX.utils.sheet_to_json(wb.Sheets[appSheetName], { header: 1, defval: "" })
    : [];

  const colegioMap = {};
  const hoja1Name = sheetNames.find((n) => /hoja1/i.test(n));
  if (hoja1Name && wb.Sheets[hoja1Name]) {
    const h1Rows = XLSX.utils.sheet_to_json(wb.Sheets[hoja1Name], { header: 1, defval: "" });
    for (let i = 1; i < h1Rows.length; i++) {
      const r = h1Rows[i];
      if (r && r[4]) {
        const dniK = String(r[4]).trim();
        const colK = r[6] ? String(r[6]).trim() : "";
        if (colK) colegioMap[dniK] = colK;
      }
    }
  }

  const MESES_KEYS = MESES_ORDEN.slice(0, 11);
  let atdStartRow = 0;
  for (let i = 0; i < Math.min(atdRows.length, 20); i++) {
    const rowStr = (atdRows[i] || []).join(" ").toLowerCase();
    if (rowStr.includes("documento") || rowStr.includes("personal") || rowStr.includes("ene")) {
      atdStartRow = i + 1;
    }
  }
  if (atdStartRow === 0 && atdRows.length > 10) atdStartRow = 10;

  const atdByDni = {};
  const dniMeta = {};
  const estabSet = new Set();
  let atdValidCount = 0;

  for (let i = atdStartRow; i < atdRows.length; i++) {
    const r = atdRows[i];
    if (!r || r.length < 3) continue;
    const estab = String(r[0] || "").trim();
    const dni = String(r[1] || "").trim().replace(/\.0$/, "");
    const nombre = String(r[2] || "").trim();
    if (!estab || !dni || !nombre) continue;
    if (/total/i.test(estab) || /total/i.test(dni) || /total/i.test(nombre)) continue;

    estabSet.add(estab);
    const mesesDict = {};
    let rowTotAtc = 0, rowTotAtd = 0;
    MESES_KEYS.forEach((mKey, idx) => {
      const atc = Number(r[3 + idx * 2]) || 0;
      const atd = Number(r[4 + idx * 2]) || 0;
      mesesDict[mKey] = { atc, atd };
      rowTotAtc += atc;
      rowTotAtd += atd;
    });
    const exTotAtc = Number(r[25]) || rowTotAtc;
    const exTotAtd = Number(r[26]) || rowTotAtd;

    if (!atdByDni[dni]) atdByDni[dni] = [];
    atdByDni[dni].push({ establecimiento: estab, meses: mesesDict, total_atc: exTotAtc, total_atd: exTotAtd });

    if (!dniMeta[dni]) {
      dniMeta[dni] = { dni, nombre, establecimientos: new Set([estab]), microred: "", colegio: colegioMap[dni] || "" };
    } else {
      dniMeta[dni].establecimientos.add(estab);
    }
    atdValidCount++;
  }

  let appStartRow = 0;
  for (let i = 0; i < Math.min(appRows.length, 20); i++) {
    const rowStr = (appRows[i] || []).join(" ").toLowerCase();
    if (rowStr.includes("documento") || rowStr.includes("personal") || rowStr.includes("microred")) {
      appStartRow = i + 1;
    }
  }
  if (appStartRow === 0 && appRows.length > 7) appStartRow = 7;

  const appByDni = {};
  let appValidCount = 0;
  for (let i = appStartRow; i < appRows.length; i++) {
    const r = appRows[i];
    if (!r || r.length < 4) continue;
    const microred = String(r[0] || "").trim();
    const estab = String(r[1] || "").trim();
    const dni = String(r[2] || "").trim().replace(/\.0$/, "");
    const nombre = String(r[3] || "").trim();
    if (!estab || !dni || !nombre) continue;
    if (/total/i.test(estab) || /total/i.test(dni) || /total/i.test(nombre)) continue;

    estabSet.add(estab);
    const mesesAppDict = {};
    let rowTotApp = 0;
    MESES_KEYS.forEach((mKey, idx) => {
      const val = Number(r[4 + idx]) || 0;
      mesesAppDict[mKey] = val;
      rowTotApp += val;
    });
    const exTotApp = Number(r[15]) || rowTotApp;

    if (!appByDni[dni]) appByDni[dni] = [];
    appByDni[dni].push({ microred, establecimiento: estab, meses: mesesAppDict, total: exTotApp });

    if (dniMeta[dni]) {
      if (!dniMeta[dni].microred && microred) dniMeta[dni].microred = microred;
      dniMeta[dni].establecimientos.add(estab);
    } else {
      dniMeta[dni] = { dni, nombre, establecimientos: new Set([estab]), microred, colegio: colegioMap[dni] || "" };
    }
    appValidCount++;
  }

  const structuredAtd = {};
  Object.keys(atdByDni).forEach((dni) => {
    const rows = atdByDni[dni];
    const meta = dniMeta[dni] || {};
    let bestEstab = rows[0].establecimiento, maxAtc = -1;
    rows.forEach((r) => { if (r.total_atc > maxAtc) { maxAtc = r.total_atc; bestEstab = r.establecimiento; } });
    const consMeses = {};
    MESES_KEYS.forEach((mKey) => {
      consMeses[mKey] = {
        atc: rows.reduce((acc, r) => acc + (r.meses[mKey]?.atc || 0), 0),
        atd: rows.reduce((acc, r) => acc + (r.meses[mKey]?.atd || 0), 0)
      };
    });
    const porEst = {};
    rows.forEach((r) => { porEst[r.establecimiento] = { meses: r.meses, total_atc: r.total_atc, total_atd: r.total_atd }; });
    structuredAtd[dni] = {
      dni,
      personal: meta.nombre || "",
      establecimiento_principal: bestEstab,
      total_establecimientos: rows.length,
      consolidado: {
        meses: consMeses,
        total_atc: rows.reduce((acc, r) => acc + r.total_atc, 0),
        total_atd: rows.reduce((acc, r) => acc + r.total_atd, 0)
      },
      por_establecimiento: porEst
    };
  });

  const structuredApp = {};
  Object.keys(appByDni).forEach((dni) => {
    const rows = appByDni[dni];
    const meta = dniMeta[dni] || {};
    let bestEstab = rows[0].establecimiento, bestMicrored = rows[0].microred, maxApp = -1;
    rows.forEach((r) => { if (r.total > maxApp) { maxApp = r.total; bestEstab = r.establecimiento; bestMicrored = r.microred; } });
    const consMeses = {};
    MESES_KEYS.forEach((mKey) => { consMeses[mKey] = rows.reduce((acc, r) => acc + (r.meses[mKey] || 0), 0); });
    const porEst = {};
    rows.forEach((r) => { porEst[r.establecimiento] = { microred: r.microred, meses: r.meses, total: r.total }; });
    structuredApp[dni] = {
      dni,
      personal: meta.nombre || "",
      microred: bestMicrored,
      establecimiento_principal: bestEstab,
      total_establecimientos: rows.length,
      consolidado: { meses: consMeses, total: rows.reduce((acc, r) => acc + r.total, 0) },
      por_establecimiento: porEst
    };
  });

  const structuredUsuarios = {};
  Object.keys(dniMeta).forEach((dni) => {
    const m = dniMeta[dni];
    const atdObj = structuredAtd[dni];
    const appObj = structuredApp[dni];
    structuredUsuarios[dni] = {
      dni,
      nombre: m.nombre,
      establecimiento: (atdObj && atdObj.establecimiento_principal) || (appObj && appObj.establecimiento_principal) || Array.from(m.establecimientos)[0] || "",
      establecimientos: Array.from(m.establecimientos),
      microred: m.microred || (appObj && appObj.microred) || "",
      colegio: m.colegio || ""
    };
  });

  const diarioBlocks = parseDiarioSheetFromWb(wb);

  return {
    kind: "REPORTE40",
    isSihce: false,
    sheetsCount: sheetNames.length,
    atdValidCount,
    appValidCount,
    estabs: Array.from(estabSet).sort(),
    usuarios: structuredUsuarios,
    atd_atc: structuredAtd,
    app: structuredApp,
    diarioBlocks,
    diarioMonths: Object.keys(diarioBlocks).sort((a, b) => MESES_ORDEN.indexOf(a) - MESES_ORDEN.indexOf(b)),
    fileName
  };
}

self.onmessage = function (e) {
  const { buffer, fileName } = e.data || {};
  try {
    const data = new Uint8Array(buffer);
    const wb = XLSX.read(data, { type: "array" });

    let result = tryParseAcreditaciones(wb, fileName || "");
    if (!result) result = tryParseCitas(wb, fileName || "");
    if (!result) result = tryParseTriajes(wb, fileName || "");
    if (!result) result = parseReporte40(wb, fileName || "");

    if (result && result.error) {
      self.postMessage({ ok: false, error: result.error });
    } else {
      self.postMessage({ ok: true, result });
    }
  } catch (err) {
    self.postMessage({ ok: false, error: err && err.message ? err.message : String(err) });
  }
};
