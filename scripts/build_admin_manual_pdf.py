# -*- coding: utf-8 -*-
"""
Generador del Manual Oficial del Módulo Administrador
Sistema de Reporte 40 — Red de Servicios de Salud Cusco Sur
Hecho por xzerox99
"""

import os
import subprocess


def create_admin_manual_html():
    html_content = """<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8">
  <title>Manual del Administrador — Sistema Reporte 40</title>
  <style>
    @page {
      size: A4 portrait;
      margin: 11mm 13mm 13mm 13mm;
    }

    * {
      box-sizing: border-box;
      -webkit-print-color-adjust: exact !important;
      print-color-adjust: exact !important;
    }

    body {
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
      margin: 0;
      padding: 0;
      color: #1e293b;
      background: #ffffff;
      font-size: 10pt;
      line-height: 1.42;
    }

    .page {
      page-break-after: always;
      position: relative;
      min-height: 268mm;
      display: flex;
      flex-direction: column;
      justify-content: space-between;
    }

    .page:last-child {
      page-break-after: avoid;
    }

    /* Encabezado */
    .header-bar {
      border-bottom: 2px solid #d97706;
      padding-bottom: 7px;
      margin-bottom: 14px;
      display: flex;
      justify-content: space-between;
      align-items: center;
    }

    .header-title-left {
      font-size: 8.5pt;
      font-weight: 800;
      color: #b45309;
      letter-spacing: 0.5px;
      text-transform: uppercase;
    }

    .header-title-right {
      font-size: 8pt;
      color: #64748b;
      font-weight: 600;
    }

    /* Pie de página */
    .footer-bar {
      border-top: 1px solid #cbd5e1;
      padding-top: 6px;
      margin-top: 12px;
      display: flex;
      justify-content: space-between;
      font-size: 8pt;
      color: #64748b;
    }

    /* Portada */
    .cover-container {
      text-align: center;
      padding: 18px 10px 8px 10px;
      flex-grow: 1;
      display: flex;
      flex-direction: column;
      justify-content: center;
      align-items: center;
    }

    .cover-badge {
      display: inline-block;
      background: #fffbeb;
      color: #b45309;
      border: 1px solid #fde68a;
      padding: 6px 16px;
      border-radius: 20px;
      font-size: 9.5pt;
      font-weight: 800;
      letter-spacing: 0.9px;
      margin-bottom: 14px;
      text-transform: uppercase;
    }

    .cover-title {
      font-size: 24pt;
      font-weight: 900;
      color: #0f172a;
      line-height: 1.15;
      margin: 0 0 8px 0;
    }

    .cover-subtitle {
      font-size: 12.5pt;
      color: #2563eb;
      font-weight: 700;
      margin: 0 0 18px 0;
    }

    .cover-desc-box {
      background: #f8fafc;
      border-left: 4px solid #d97706;
      border-radius: 8px;
      padding: 13px 18px;
      max-width: 640px;
      text-align: left;
      color: #334155;
      font-size: 9.8pt;
      line-height: 1.48;
      margin-bottom: 18px;
      border: 1px solid #e2e8f0;
      border-left-width: 4px;
    }

    .index-grid {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 9px;
      max-width: 640px;
      width: 100%;
      text-align: left;
      margin-bottom: 16px;
    }

    .index-card {
      background: #ffffff;
      border: 1px solid #e2e8f0;
      border-radius: 8px;
      padding: 8px 12px;
      display: flex;
      align-items: center;
      gap: 10px;
    }

    .index-num {
      background: linear-gradient(135deg, #d97706, #b45309);
      color: #ffffff;
      font-weight: 800;
      font-size: 10pt;
      width: 26px;
      height: 26px;
      border-radius: 50%;
      display: flex;
      align-items: center;
      justify-content: center;
      flex-shrink: 0;
    }

    .index-text {
      font-size: 9pt;
      font-weight: 700;
      color: #0f172a;
    }

    .index-sub {
      font-size: 7.8pt;
      color: #64748b;
    }

    /* Secciones */
    .section-card {
      background: #ffffff;
      border: 1px solid #e2e8f0;
      border-radius: 10px;
      padding: 12px 14px;
      margin-bottom: 11px;
    }

    .section-header {
      display: flex;
      align-items: center;
      gap: 9px;
      margin-bottom: 7px;
    }

    .step-circle {
      background: linear-gradient(135deg, #2563eb, #1d4ed8);
      color: #ffffff;
      font-weight: 900;
      font-size: 10.5pt;
      width: 28px;
      height: 28px;
      border-radius: 50%;
      display: flex;
      align-items: center;
      justify-content: center;
      flex-shrink: 0;
    }

    .step-circle.amber {
      background: linear-gradient(135deg, #d97706, #b45309);
    }

    .step-circle.green {
      background: linear-gradient(135deg, #10b981, #059669);
    }

    .section-title {
      font-size: 11.5pt;
      font-weight: 800;
      color: #0f172a;
      margin: 0;
    }

    .section-desc {
      font-size: 9.3pt;
      color: #334155;
      margin: 0 0 8px 0;
    }

    /* Cajas informativas */
    .tip-box {
      background: #f0fdf4;
      border: 1px solid #bbf7d0;
      border-left: 4px solid #16a34a;
      border-radius: 6px;
      padding: 8px 11px;
      font-size: 8.8pt;
      color: #166534;
      margin-top: 7px;
    }

    .info-box {
      background: #eff6ff;
      border: 1px solid #bfdbfe;
      border-left: 4px solid #2563eb;
      border-radius: 6px;
      padding: 8px 11px;
      font-size: 8.8pt;
      color: #1e40af;
      margin-top: 7px;
    }

    .warning-box {
      background: #fffbeb;
      border: 1px solid #fde68a;
      border-left: 4px solid #d97706;
      border-radius: 6px;
      padding: 8px 11px;
      font-size: 8.8pt;
      color: #92400e;
      margin-top: 7px;
    }

    .danger-box {
      background: #fef2f2;
      border: 1px solid #fecaca;
      border-left: 4px solid #dc2626;
      border-radius: 6px;
      padding: 8px 11px;
      font-size: 8.8pt;
      color: #991b1b;
      margin-top: 7px;
    }

    /* Mockups de UI */
    .mock-container {
      background: #f8fafc;
      border: 1px solid #cbd5e1;
      border-radius: 8px;
      padding: 10px 12px;
      margin-top: 6px;
    }

    .kpi-grid {
      display: grid;
      grid-template-columns: repeat(4, 1fr);
      gap: 8px;
      margin: 6px 0;
    }

    .kpi-box {
      background: #ffffff;
      border: 1px solid #e2e8f0;
      border-radius: 8px;
      padding: 8px;
      text-align: center;
    }

    .kpi-val {
      font-size: 13pt;
      font-weight: 900;
      color: #0f172a;
    }

    .kpi-lbl {
      font-size: 7.5pt;
      font-weight: 700;
      color: #64748b;
    }

    .pill-row {
      display: flex;
      flex-wrap: wrap;
      gap: 5px;
      margin: 6px 0;
    }

    .ui-pill {
      font-size: 7.6pt;
      font-weight: 700;
      padding: 4px 8px;
      border-radius: 6px;
      background: #ffffff;
      border: 1px solid #cbd5e1;
      color: #334155;
    }

    .ui-pill.active {
      background: #2563eb;
      color: #ffffff;
      border-color: #1d4ed8;
    }

    .ui-pill.amber {
      background: #d97706;
      color: #ffffff;
      border-color: #b45309;
    }

    /* Terminal Simulada */
    .terminal-box {
      background: #0f172a;
      color: #e2e8f0;
      font-family: Consolas, "Courier New", monospace;
      font-size: 8pt;
      line-height: 1.4;
      border-radius: 8px;
      padding: 10px 12px;
      border: 1px solid #334155;
      margin-top: 6px;
      white-space: pre-wrap;
    }

    .term-head {
      color: #38bdf8;
      font-weight: 700;
    }

    .term-ok {
      color: #34d399;
      font-weight: 700;
    }

    .term-warn {
      color: #fbbf24;
      font-weight: 700;
    }

    .term-input {
      color: #ffffff;
      background: rgba(56, 189, 248, 0.18);
      padding: 0 4px;
      border-radius: 3px;
      font-weight: 700;
    }

    /* Tablas */
    .clean-table {
      width: 100%;
      border-collapse: collapse;
      font-size: 8.5pt;
      margin-top: 6px;
    }

    .clean-table th {
      background: #1e293b;
      color: #ffffff;
      padding: 6px 8px;
      text-align: left;
      font-weight: 700;
    }

    .clean-table td {
      padding: 6px 8px;
      border-bottom: 1px solid #e2e8f0;
      vertical-align: top;
      color: #334155;
    }

    .clean-table tr:nth-child(even) td {
      background: #f8fafc;
    }

    code {
      background: #e2e8f0;
      color: #0f172a;
      padding: 1px 5px;
      border-radius: 4px;
      font-family: Consolas, monospace;
      font-size: 8.5pt;
      font-weight: 700;
    }

    .grid-2 {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 10px;
    }

    .grid-3 {
      display: grid;
      grid-template-columns: 1fr 1fr 1fr;
      gap: 8px;
    }

    .faq-item {
      background: #f8fafc;
      border: 1px solid #e2e8f0;
      border-radius: 7px;
      padding: 9px 12px;
      margin-bottom: 8px;
    }

    .faq-q {
      font-weight: 800;
      font-size: 9.4pt;
      color: #1e40af;
      margin-bottom: 3px;
    }

    .faq-a {
      font-size: 8.8pt;
      color: #334155;
    }
  </style>
</head>
<body>

  <!-- ============================================================= -->
  <!-- PÁGINA 1: PORTADA Y MAPA DEL SISTEMA ADMINISTRADOR -->
  <!-- ============================================================= -->
  <div class="page">
    <div class="header-bar">
      <span class="header-title-left">Red de Servicios de Salud Cusco Sur • Panel Administrador</span>
      <span class="header-title-right">Oficina de Estadística e Informática</span>
    </div>

    <div class="cover-container">
      <div class="cover-badge">Manual Oficial del Administrador • Versión 2.4</div>
      <h1 class="cover-title">PANEL ADMINISTRADOR<br>Y CARGA DE DATOS</h1>
      <div class="cover-subtitle">Guía Completa de Operación, Subida de Excel y Actualización Diaria (actualizar_diario.py)</div>

      <div class="cover-desc-box">
        <strong>Objetivo de este manual:</strong><br>
        Brindar al responsable administrativo y de estadística una guía clara, visual y paso a paso para dominar el <strong>Panel Administrador</strong> de Reporte 40: supervisar descargas, emitir constancias SERUMS, controlar establecimientos (IPRESS), publicar comunicados, cargar archivos Excel (HIS / SIHCE) y ejecutar correctamente la actualización de producción diaria con <code>actualizar_diario.py</code>.
      </div>

      <div class="index-grid">
        <div class="index-card">
          <div class="index-num">1</div>
          <div>
            <div class="index-text">Acceso, KPIs y Atajo Ctrl+K</div>
            <div class="index-sub">Tablero principal y búsqueda rápida</div>
          </div>
        </div>
        <div class="index-card">
          <div class="index-num">2</div>
          <div>
            <div class="index-text">Auditoría, Ranking y Personal</div>
            <div class="index-sub">Logs, Top 10 IPRESS, SERUMS y claves</div>
          </div>
        </div>
        <div class="index-card">
          <div class="index-num">3</div>
          <div>
            <div class="index-text">Comunicados, IPRESS y Años</div>
            <div class="index-sub">Avisos, bloqueos y periodos fiscales</div>
          </div>
        </div>
        <div class="index-card">
          <div class="index-num">4</div>
          <div>
            <div class="index-text">Subida de Datos vía Web</div>
            <div class="index-sub">Reporte 40 HIS, Citas y Triajes SIHCE</div>
          </div>
        </div>
        <div class="index-card">
          <div class="index-num">5</div>
          <div>
            <div class="index-text">Uso de actualizar_diario.py (1/2)</div>
            <div class="index-sub">Inicio rápido, selección de Excel y mes</div>
          </div>
        </div>
        <div class="index-card">
          <div class="index-num">6</div>
          <div>
            <div class="index-text">Uso de actualizar_diario.py (2/2)</div>
            <div class="index-sub">Subida a Google Sheets y respaldo local</div>
          </div>
        </div>
      </div>

      <!-- Cuadro resumen de herramientas -->
      <div class="section-card" style="width:100%; max-width:640px; text-align:left; margin-bottom:0;">
        <div style="font-weight:800; font-size:9.5pt; color:#0f172a; margin-bottom:5px;">
          ¿Qué herramienta debo usar según lo que necesito actualizar?
        </div>
        <table class="clean-table">
          <thead>
            <tr>
              <th>Necesidad</th>
              <th>Herramienta a usar</th>
              <th>Dónde se guarda</th>
            </tr>
          </thead>
          <tbody>
            <tr>
              <td><strong>Subir producción diaria (01 al 31) de un mes</strong></td>
              <td><code>ACTUALIZAR_DIARIO.bat</code> (<code>actualizar_diario.py</code>)</td>
              <td>Google Sheets (<code>DATA_DIARIO</code>) + <code>demo_data.js</code> / CSV</td>
            </tr>
            <tr>
              <td><strong>Incorporar Citas o Triajes SIHCE</strong></td>
              <td>Pestaña 4 en <code>admin.html</code> (Subida Web)</td>
              <td>Navegador local (exportable a <code>demo_data.js</code>)</td>
            </tr>
            <tr>
              <td><strong>Carga completa inicial mensual HIS + APP</strong></td>
              <td><code>scripts/prepare_sheets_data.py</code> + CSVs</td>
              <td>Hojas <code>USUARIOS</code>, <code>DATA_ATD_ATC</code>, <code>DATA_APP</code></td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <div class="footer-bar">
      <span>Manual del Administrador • Sistema Reporte 40 — Red Cusco Sur</span>
      <span>Página 1</span>
    </div>
  </div>

  <!-- ============================================================= -->
  <!-- PÁGINA 2: ACCESO, KPIS, BARRA DE ESTADO Y PALETA CTRL+K -->
  <!-- ============================================================= -->
  <div class="page">
    <div class="header-bar">
      <span class="header-title-left">Módulo 1 • Acceso, Tablero Principal y Búsqueda Rápida</span>
      <span class="header-title-right">Panel Administrador</span>
    </div>

    <div class="section-card">
      <div class="section-header">
        <div class="step-circle amber">1</div>
        <h2 class="section-title">Ingreso al Panel Administrador</h2>
      </div>
      <p class="section-desc">
        Ingresa desde la pantalla principal (<code>index.html</code>) con el DNI de Administrador (<strong>46638223</strong>) y tu contraseña institucional. El sistema te redirigirá automáticamente a <code>admin.html</code>. Desde la barra superior también puedes alternar el <strong>Modo Claro/Oscuro</strong> o ir a <strong>Mi Producción</strong>.
      </p>
      <div class="info-box">
        <strong>Seguridad:</strong> El acceso administrativo valida credenciales contra Google Sheets y genera un token de sesión temporal para proteger todas las operaciones (reseteo de claves, bloqueos de IPRESS y carga diaria).
      </div>
    </div>

    <div class="section-card">
      <div class="section-header">
        <div class="step-circle">2</div>
        <h2 class="section-title">Tarjetas KPI y Barra de Estado de Base de Datos</h2>
      </div>
      <p class="section-desc">
        En la parte superior verás el resumen general en tiempo real y la barra de estado que confirma qué meses diarios están cargados actualmente en el paquete local:
      </p>

      <div class="mock-container">
        <div class="kpi-grid">
          <div class="kpi-box">
            <div class="kpi-val" style="color:#2563eb;">482</div>
            <div class="kpi-lbl">Personal Registrado</div>
          </div>
          <div class="kpi-box">
            <div class="kpi-val" style="color:#10b981;">1,240</div>
            <div class="kpi-lbl">Descargas Totales</div>
          </div>
          <div class="kpi-box">
            <div class="kpi-val" style="color:#d97706;">71</div>
            <div class="kpi-lbl">Establecimientos</div>
          </div>
          <div class="kpi-box">
            <div class="kpi-val" style="color:#6366f1;">18</div>
            <div class="kpi-lbl">Descargas de Hoy</div>
          </div>
        </div>
        <div style="background:#ffffff; border:1px solid #cbd5e1; border-radius:6px; padding:6px 10px; font-size:8pt; display:flex; justify-content:space-between; align-items:center; margin-top:6px;">
          <span>✅ <strong>Última actualización local:</strong> 01/12/2026</span>
          <span><strong>Meses diarios cargados:</strong> <code>ENE</code> <code>FEB</code> ... <code>OCT</code> <code>NOV</code></span>
        </div>
      </div>

      <div class="tip-box">
        <strong>Exportación Total:</strong> El botón superior <strong>"Exportar Toda la Información a Excel"</strong> descarga un libro <code>.xlsx</code> multi-hoja (<code>USUARIOS</code>, <code>DATA_ATD_ATC</code>, <code>DATA_APP</code> y <code>LOG_DESCARGAS</code>) con autoajuste de columnas y autofiltros listos.
      </div>
    </div>

    <div class="section-card">
      <div class="section-header">
        <div class="step-circle green">3</div>
        <h2 class="section-title">Paleta de Comandos Rápidos (Ctrl + K) y Ficha Rápida</h2>
      </div>
      <p class="section-desc">
        Presiona <strong><code>Ctrl + K</code></strong> (o haz clic en el botón <strong>Buscar</strong> arriba a la derecha) desde cualquier pestaña para encontrar a cualquier profesional en menos de 1 segundo:
      </p>
      <div class="mock-container">
        <div style="background:#ffffff; border:1.5px solid #2563eb; border-radius:6px; padding:6px 10px; font-size:8.5pt; margin-bottom:6px; display:flex; justify-content:space-between;">
          <span>🔍 <strong>gamarra</strong></span>
          <span style="color:#64748b;">Usa ↑ ↓ y Enter • ESC para cerrar</span>
        </div>
        <div style="background:#eff6ff; border:1px solid #93c5fd; border-radius:6px; padding:7px 10px; display:flex; justify-content:space-between; align-items:center; font-size:8.2pt;">
          <div>
            <strong>GAMARRA PURE, MONICA VIRGINIA</strong><br>
            <span style="color:#64748b;">DNI: 46469690 • C.S. RONDOCAN</span>
          </div>
          <div style="display:flex; gap:4px;">
            <span class="ui-pill">👁 Simular</span>
            <span class="ui-pill">🎓 SERUMS</span>
            <span class="ui-pill">🔑 Clave</span>
          </div>
        </div>
      </div>
      <p class="section-desc" style="margin-top:7px; margin-bottom:0;">
        Además, al hacer clic sobre el <strong>nombre</strong> de un profesional (en la tabla de personal o presionando <code>Enter</code> en <code>Ctrl + K</code>), se abre una <strong>Ficha Rápida lateral</strong> con sus totales acumulados (ATC, ATD, APP) y botones de acción directa.
      </p>
    </div>

    <div class="footer-bar">
      <span>Manual del Administrador • Sistema Reporte 40 — Red Cusco Sur</span>
      <span>Página 2</span>
    </div>
  </div>

  <!-- ============================================================= -->
  <!-- PÁGINA 3: AUDITORÍA, ANALÍTICA Y GESTIÓN DE PERSONAL / SERUMS -->
  <!-- ============================================================= -->
  <div class="page">
    <div class="header-bar">
      <span class="header-title-left">Módulo 2 • Auditoría, Analítica y Gestión de Personal</span>
      <span class="header-title-right">Pestañas 1, 2 y 3</span>
    </div>

    <div class="section-card">
      <div class="section-header">
        <div class="step-circle">1</div>
        <h2 class="section-title">Pestaña 1: Log de Auditoría de Descargas</h2>
      </div>
      <p class="section-desc">
        Registra en tiempo real cada reporte PDF descargado por el personal (quién lo descargó, DNI, establecimiento, meses incluidos y modalidad). Incluye filtros rápidos por <strong>fecha</strong> (Hoy, Últimos 7 días, Este mes), <strong>tipo de PDF</strong> (Diario, Mensual, SERUMS) y buscador de texto, más un botón para exportar solo el log a Excel.
      </p>
    </div>

    <div class="section-card">
      <div class="section-header">
        <div class="step-circle">2</div>
        <h2 class="section-title">Pestaña 2: Analítica y Ranking IPRESS</h2>
      </div>
      <p class="section-desc">
        Ofrece una vista gerencial automática de la Red Cusco Sur sin necesidad de cálculos manuales:
      </p>
      <div class="grid-3">
        <div class="mock-container" style="margin-top:0;">
          <strong style="font-size:8.5pt; color:#b45309;">🏆 Podio Top 3 IPRESS</strong>
          <p style="font-size:8pt; margin:4px 0 0; color:#475569;">Muestra los 3 establecimientos con mayor volumen de atenciones (ATC).</p>
        </div>
        <div class="mock-container" style="margin-top:0;">
          <strong style="font-size:8.5pt; color:#1e40af;">📊 Gráficos Exportables</strong>
          <p style="font-size:8pt; margin:4px 0 0; color:#475569;">Top 10 IPRESS (barras) y participación por MicroRed (dona) descargables en <strong>PNG</strong>.</p>
        </div>
        <div class="mock-container" style="margin-top:0;">
          <strong style="font-size:8.5pt; color:#dc2626;">🚦 Semáforo de Cobertura</strong>
          <p style="font-size:8pt; margin:4px 0 0; color:#475569;">Detecta al instante qué IPRESS figuran en el padrón con <strong>0 atenciones</strong>.</p>
        </div>
      </div>
    </div>

    <div class="section-card">
      <div class="section-header">
        <div class="step-circle">3</div>
        <h2 class="section-title">Pestaña 3: Gestión de Personal, Claves, Simulación y SERUMS</h2>
      </div>
      <p class="section-desc">
        Filtra el padrón por DNI, nombre, IPRESS o MicroRed. Por cada trabajador dispones de 3 herramientas clave:
      </p>
      <table class="clean-table">
        <thead>
          <tr>
            <th style="width:24%;">Botón / Acción</th>
            <th>¿Para qué sirve y cómo se usa?</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td><strong>🔑 Clave</strong></td>
            <td>Abre el modal para asignar una nueva contraseña. <strong>Tip:</strong> Si dejas el campo en blanco y confirmas, la clave se restaura automáticamente a su propio número de DNI.</td>
          </tr>
          <tr>
            <td><strong>👁 Simular</strong></td>
            <td>Abre en una pestaña nueva el Portal del Personal (<code>dashboard.html</code>) en <em>Modo Simulación Auditor</em> para ver exactamente lo mismo que ve el trabajador (gráficos, meses y PDF) sin saber su contraseña.</td>
          </tr>
          <tr>
            <td><strong>🎓 SERUMS</strong></td>
            <td>Abre el <strong>Generador Multi-Anual SERUMS</strong>: eliges el profesional, el ámbito (Consolidado o una IPRESS), y el rango exacto de inicio y término (ej. <em>Mayo 2026 a Mayo 2027</em>). Emite un PDF oficial consolidado de <strong>Reporte 40 HIS exclusivo</strong> (sin citas de admisión ni triajes).</td>
          </tr>
        </tbody>
      </table>
    </div>

    <div class="footer-bar">
      <span>Manual del Administrador • Sistema Reporte 40 — Red Cusco Sur</span>
      <span>Página 3</span>
    </div>
  </div>

  <!-- ============================================================= -->
  <!-- PÁGINA 4: COMUNICADO, CONTROL DE IPRESS Y CONTROL DE AÑOS -->
  <!-- ============================================================= -->
  <div class="page">
    <div class="header-bar">
      <span class="header-title-left">Módulo 3 • Comunicados, Control de IPRESS y Años</span>
      <span class="header-title-right">Pestañas 5, 6 y 7</span>
    </div>

    <div class="section-card">
      <div class="section-header">
        <div class="step-circle">5</div>
        <h2 class="section-title">Pestaña 5: Comunicado Institucional</h2>
      </div>
      <p class="section-desc">
        Permite publicar avisos oficiales (por ejemplo, fechas límite de regularización HIS o mantenimiento) en la parte superior del panel de todo el personal de salud.
      </p>
      <ul style="font-size:9pt; color:#334155; margin:4px 0 0 18px; padding:0;">
        <li>Activa o desactiva la visibilidad con el interruptor superior.</li>
        <li>Redacta el <strong>Título</strong> y el <strong>Mensaje</strong>; verás una <strong>Vista Previa en Tiempo Real</strong> antes de publicar.</li>
        <li>Al hacer clic en <strong>"Guardar y Publicar Comunicado"</strong>, se sincroniza con Google Sheets para todos los usuarios.</li>
      </ul>
    </div>

    <div class="section-card">
      <div class="section-header">
        <div class="step-circle amber">6</div>
        <h2 class="section-title">Pestaña 6: Control de Establecimientos (IPRESS)</h2>
      </div>
      <p class="section-desc">
        Controla qué establecimientos pueden visualizar y descargar sus reportes. Es ideal durante procesos de <strong>auditoría, cierre administrativo o conciliación de datos</strong>.
      </p>
      <div class="grid-2">
        <div class="warning-box" style="margin-top:0;">
          <strong>¿Qué pasa cuando bloqueas una IPRESS?</strong><br>
          El personal de esa sede verá un aviso de *"Establecimiento en Auditoría"*, su producción aparecerá en 0 y <strong>no podrá descargar PDFs</strong> de esa IPRESS hasta que la reactives.
        </div>
        <div class="info-box" style="margin-top:0;">
          <strong>Acciones en lote y Barra Flotante:</strong><br>
          Puedes filtrar por <strong>MicroRed</strong> y activar/desactivar toda la MicroRed en 1 clic. Al mover switches, aparece abajo una barra flotante con el botón <strong>"Guardar en Nube"</strong>.
        </div>
      </div>
    </div>

    <div class="section-card">
      <div class="section-header">
        <div class="step-circle green">7</div>
        <h2 class="section-title">Pestaña 7: Control de Años y Periodos Disponibles</h2>
      </div>
      <p class="section-desc">
        Define qué periodos anuales están habilitados para el personal:
      </p>
      <ul style="font-size:9pt; color:#334155; margin:4px 0 0 18px; padding:0;">
        <li><strong>Un solo año activo (ej. 2026):</strong> El personal ingresa directo a ese año sin ver selector adicional.</li>
        <li><strong>Dos o más años activos (ej. 2026 y 2027):</strong> Aparece automáticamente el selector de años en el Dashboard del personal.</li>
        <li>Puedes agregar nuevos años con <strong>"Añadir Año"</strong> y guardar los cambios en Google Sheets con <strong>"Guardar Cambios"</strong>.</li>
      </ul>
    </div>

    <div class="footer-bar">
      <span>Manual del Administrador • Sistema Reporte 40 — Red Cusco Sur</span>
      <span>Página 4</span>
    </div>
  </div>

  <!-- ============================================================= -->
  <!-- PÁGINA 5: SUBIDA DE DATOS DESDE EL PANEL WEB (PESTAÑA 4) -->
  <!-- ============================================================= -->
  <div class="page">
    <div class="header-bar">
      <span class="header-title-left">Módulo 4 • Subida de Datos desde el Panel Web (Excel)</span>
      <span class="header-title-right">Pestaña 4: Actualizar Base de Datos</span>
    </div>

    <div class="section-card">
      <div class="section-header">
        <div class="step-circle amber">4</div>
        <h2 class="section-title">Carga Inteligente de Excel (Drag &amp; Drop)</h2>
      </div>
      <p class="section-desc">
        En la pestaña <strong>"Actualizar Base de Datos (Excel)"</strong> puedes arrastrar un archivo <code>.xlsx</code> o <code>.xls</code>. El sistema <strong>detecta automáticamente</strong> de qué tipo de archivo se trata y te muestra una tarjeta de previsualización antes de aplicar cambios:
      </p>

      <table class="clean-table">
        <thead>
          <tr>
            <th style="width:26%;">Tipo de Archivo Excel</th>
            <th style="width:28%;">Cómo lo detecta</th>
            <th>Qué actualiza exactamente</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td><strong>1. Reporte 40 HIS General</strong><br><code>REPORTE 40 2026.xlsx</code></td>
            <td>Busca hojas con <code>ipress / atd / atc / personal x mes</code> y <code>app</code>.</td>
            <td>Reemplaza el padrón completo de <code>usuarios</code>, <code>atd_atc</code> mensual y <code>app</code> mensual. Sincroniza usuarios con Google Sheets.</td>
          </tr>
          <tr>
            <td><strong>2. SIHCE Admisión</strong><br><code>citas_reservadas_*.xlsx</code></td>
            <td>Nombre con <code>citas</code> o columna <code>PERSONAL QUE CITA</code>.</td>
            <td>Suma las citas por día y DNI al desglose diario y total ATC (respetando atenciones HIS y triajes previos).</td>
          </tr>
          <tr>
            <td><strong>3. SIHCE Triaje</strong><br><code>Reporte_Triajes_*.xlsx</code></td>
            <td>Hoja/nombre <code>triaje</code> o columna <code>PERSONAL QUE REGISTR...</code>.</td>
            <td>Suma los triajes de enfermería por día y DNI al desglose diario y total ATC.</td>
          </tr>
        </tbody>
      </table>
    </div>

    <div class="section-card">
      <div class="section-header">
        <div class="step-circle">2</div>
        <h2 class="section-title">Pasos para Subir y Publicar desde la Web</h2>
      </div>
      <ol style="font-size:9.1pt; color:#334155; margin:4px 0 0 18px; padding:0;">
        <li style="margin-bottom:4px;">Arrastra tu archivo Excel a la zona punteada (o haz clic en <strong>"Seleccionar Archivo"</strong>).</li>
        <li style="margin-bottom:4px;">Revisa la tarjeta de resumen: verifica cantidad de registros, personal único y meses detectados.</li>
        <li style="margin-bottom:4px;">Haz clic en <strong>"Aplicar y Guardar a la Base de Datos"</strong>. Los cambios se guardan al instante en el navegador (<code>DEMO_DATA_OVERRIDE</code>).</li>
        <li><strong>Para que aplique a todos en la web/GitHub Pages:</strong> Haz clic en <strong>"Descargar demo_data.js"</strong> y reemplaza el archivo <code>data/demo_data.js</code> en tu proyecto antes de subirlo al repositorio.</li>
      </ol>

      <div class="danger-box">
        <strong>⚠️ ¡ATENCIÓN MUY IMPORTANTE!</strong><br>
        • Si subes un <strong>Reporte 40 HIS General</strong> que fue exportado con filtro de solo 1 o 2 establecimientos (en lugar de <em>"Todos los establecimientos"</em> de la Red), <strong>reemplazarás y perderás al resto de IPRESS</strong> en el catálogo local.<br>
        • La subida web <strong>NO extrae la hoja <code>ipress personal x dia</code></strong> del Reporte 40. Para actualizar la producción diaria (días 01 al 31) de Reporte 40 HIS, usa siempre <strong><code>actualizar_diario.py</code></strong> (explicado en las páginas 6 y 7).
      </div>
    </div>

    <div class="footer-bar">
      <span>Manual del Administrador • Sistema Reporte 40 — Red Cusco Sur</span>
      <span>Página 5</span>
    </div>
  </div>

  <!-- ============================================================= -->
  <!-- PÁGINA 6: ACTUALIZAR_DIARIO.PY (PARTE 1) -->
  <!-- ============================================================= -->
  <div class="page">
    <div class="header-bar">
      <span class="header-title-left">Módulo 5 • Guía Maestra de actualizar_diario.py (Parte 1)</span>
      <span class="header-title-right">Producción Día a Día (01 al 31)</span>
    </div>

    <div class="section-card">
      <div class="section-header">
        <div class="step-circle green">1</div>
        <h2 class="section-title">¿Qué es y para qué sirve <code>actualizar_diario.py</code>?</h2>
      </div>
      <p class="section-desc">
        Es el script oficial en Python diseñado para procesar archivos pesados de Reporte 40 sin congelar el navegador. Lee la hoja <strong><code>ipress personal x dia</code></strong>, extrae la producción diaria (<strong>días 01 al 31</strong>) de cada profesional por mes, actualiza tus archivos locales (<code>DATA_DIARIO.csv</code>, <code>demo_data.json</code>, <code>demo_data.js</code>) y <strong>sube el mes directamente a Google Sheets</strong> en lotes seguros sin duplicar registros.
      </p>
      <div class="info-box">
        <strong>Requisitos en tu PC:</strong> Tener instalado <strong>Python 3</strong> con la librería <code>openpyxl</code> (<code>pip install openpyxl</code>) y contar con la contraseña de Administrador (DNI <code>46638223</code>) para autorizar la subida a Google Sheets.
      </div>
    </div>

    <div class="section-card">
      <div class="section-header">
        <div class="step-circle green">2</div>
        <h2 class="section-title">Cómo ejecutarlo (2 formas fáciles)</h2>
      </div>
      <div class="grid-2">
        <div class="mock-container" style="margin-top:0;">
          <strong style="font-size:8.8pt; color:#0f172a;">Opción A: Doble clic (Más fácil)</strong>
          <p style="font-size:8.3pt; color:#475569; margin:4px 0 0;">
            Haz doble clic en el archivo <strong><code>ACTUALIZAR_DIARIO.bat</code></strong> ubicado en la carpeta raíz del proyecto.<br>
            <em>Tip:</em> También puedes <strong>arrastrar tu Excel</strong> y soltarlo encima del icono de <code>ACTUALIZAR_DIARIO.bat</code>.
          </p>
        </div>
        <div class="mock-container" style="margin-top:0;">
          <strong style="font-size:8.8pt; color:#0f172a;">Opción B: Desde Terminal / PowerShell</strong>
          <p style="font-size:8.3pt; color:#475569; margin:4px 0 0;">
            Abre una terminal en la carpeta del proyecto y ejecuta:<br>
            <code>python scripts/actualizar_diario.py</code><br>
            o indicando el archivo:<br>
            <code>python scripts/actualizar_diario.py "REPORTE 40 2026.xlsx"</code>
          </p>
        </div>
      </div>
    </div>

    <div class="section-card">
      <div class="section-header">
        <div class="step-circle green">3</div>
        <h2 class="section-title">Paso a Paso en Pantalla: Selección de Excel y Mes</h2>
      </div>
      <p class="section-desc">
        Al iniciar sin pasar archivo, se abrirá una ventana clásica de Windows para que elijas tu Excel. Luego el script escaneará los bloques de meses disponibles y te mostrará un menú interactivo como este:
      </p>
      <div class="terminal-box"><span class="term-head">======================================================================
   ACTUALIZADOR INTERACTIVO DE PRODUCCION DIARIA (DATA_DIARIO)
======================================================================</span>
[+] Analizando hoja 'ipress personal x dia'...

======================================================================
                 SELECCIÓN DE MES A PROCESAR
======================================================================
  Meses ya guardados en tu base de datos: ENE, FEB, MAR, ..., OCT

  Meses encontrados en este archivo Excel:
    [1] AGOSTO (AGO) — 420 profesionales disponibles
    [2] SETIEMBRE (SET) — 431 profesionales disponibles
    [3] OCTUBRE (OCT) — 438 profesionales disponibles
    [4] NOVIEMBRE (NOV) — 445 profesionales disponibles
    [S] Salir / Terminar proceso
----------------------------------------------------------------------

  &gt;&gt;&gt; ¿Qué mes deseas procesar?: <span class="term-input">4</span></div>
      <div class="tip-box">
        <strong>Tip rápido:</strong> Puedes escribir el número de la lista (ej. <code>4</code>) o el nombre/código del mes (ej. <code>noviembre</code> o <code>nov</code>). Si el mes ya existía, el script <strong>reemplaza</strong> sus valores sin crear duplicados.
      </div>
    </div>

    <div class="footer-bar">
      <span>Manual del Administrador • Sistema Reporte 40 — Red Cusco Sur</span>
      <span>Página 6</span>
    </div>
  </div>

  <!-- ============================================================= -->
  <!-- PÁGINA 7: ACTUALIZAR_DIARIO.PY (PARTE 2) -->
  <!-- ============================================================= -->
  <div class="page">
    <div class="header-bar">
      <span class="header-title-left">Módulo 5 • Guía Maestra de actualizar_diario.py (Parte 2)</span>
      <span class="header-title-right">Subida a Google Sheets y Cierre</span>
    </div>

    <div class="section-card">
      <div class="section-header">
        <div class="step-circle green">4</div>
        <h2 class="section-title">Resumen de Extracción, Guardado Local y Subida a Google Sheets</h2>
      </div>
      <p class="section-desc">
        Una vez elegido el mes, el script procesa los 31 días, guarda automáticamente los 3 archivos locales y te pregunta si deseas subir ese mes directamente a la nube (Google Sheets):
      </p>
      <div class="terminal-box">[+] Extrayendo datos día a día (01 al 31) de NOVIEMBRE...

------------------------------------------------------------
  RESUMEN DE EXTRACCIÓN — MES: NOVIEMBRE (NOV)
------------------------------------------------------------
  • Total profesionales procesados:        445
  • Registros existentes actualizados:    120 (reemplazados sin duplicar)
  • Nuevos profesionales agregados:       325
------------------------------------------------------------
  <span class="term-ok">[✓] Archivos locales actualizados ('data/DATA_DIARIO.csv', 'demo_data.js').</span>

------------------------------------------------------------
  &gt;&gt;&gt; ¿Deseas subir NOVIEMBRE directo a Google Sheets ahora? (si/no): <span class="term-input">si</span>
  &gt;&gt;&gt; Contraseña de Administrador (DNI 46638223): <span class="term-input">********</span>
  [+] Enviando 445 filas en 2 lotes de 400...
      Lote 1/2 (400 filas)... <span class="term-ok">[OK]</span>
      Lote 2/2 (45 filas)... <span class="term-ok">[OK]</span>
  <span class="term-ok">[✓] ¡Mes NOVIEMBRE sincronizado exitosamente en Google Sheets!</span>

------------------------------------------------------------
  &gt;&gt;&gt; ¿Deseas procesar otro mes? (si/no): <span class="term-input">no</span></div>
    </div>

    <div class="section-card">
      <div class="section-header">
        <div class="step-circle green">5</div>
        <h2 class="section-title">¿Qué archivos actualiza localmente y qué hacer después?</h2>
      </div>
      <table class="clean-table">
        <thead>
          <tr>
            <th>Archivo generado/actualizado</th>
            <th>Propósito en el sistema</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td><code>data/DATA_DIARIO.csv</code></td>
            <td>Respaldo tabular CSV de toda la producción diaria consolidada (<code>ENE</code>–<code>DIC</code>).</td>
          </tr>
          <tr>
            <td><code>data/demo_data.json</code></td>
            <td>Base de datos JSON usada cuando la app corre sobre servidor HTTP / GitHub Pages.</td>
          </tr>
          <tr>
            <td><code>data/demo_data.js</code></td>
            <td>Base de datos JS para modo offline y doble clic directo (<code>file://</code>). Incluye marca de fecha <code>updated_diario_at</code> que se ve en el Panel Admin.</td>
          </tr>
        </tbody>
      </table>

      <div class="warning-box">
        <strong>Paso final si publicas en GitHub Pages:</strong><br>
        La subida a Google Sheets hace que el personal conectado a internet vea los días nuevos <strong>de inmediato</strong>. Sin embargo, recuerda hacer <code>git add .</code>, <code>git commit</code> y <code>git push</code> para que <code>data/demo_data.js</code> y <code>demo_data.json</code> también queden actualizados en el repositorio como respaldo offline.
      </div>
    </div>

    <div class="footer-bar">
      <span>Manual del Administrador • Sistema Reporte 40 — Red Cusco Sur</span>
      <span>Página 7</span>
    </div>
  </div>

  <!-- ============================================================= -->
  <!-- PÁGINA 8: PREGUNTAS FRECUENTES (FAQ) Y BUENAS PRÁCTICAS -->
  <!-- ============================================================= -->
  <div class="page">
    <div class="header-bar">
      <span class="header-title-left">Módulo 6 • Solución de Problemas y Buenas Prácticas</span>
      <span class="header-title-right">Referencia Rápida</span>
    </div>

    <div class="section-card">
      <div class="section-header">
        <div class="step-circle amber">?</div>
        <h2 class="section-title">Preguntas Frecuentes y Solución de Errores Comunes</h2>
      </div>

      <div class="faq-item">
        <div class="faq-q">1. ¿Por qué <code>actualizar_diario.py</code> dice "No se encontraron datos diarios en el Excel"?</div>
        <div class="faq-a">
          El script busca en la hoja <code>ipress personal x dia</code> filas separadoras con el formato estándar del Reporte 40 completo (columna A = <code>mes</code>, columna B = nombre del mes, ej. <code>noviembre</code>). Si exportaste un reporte parcial donde el mes solo figura en el título superior (fila 2: <em>Período: Mes: Noviembre 2026</em>) sin la fila <code>mes | noviembre</code>, el script actual no lo detectará hasta adaptar el Excel o el lector.
        </div>
      </div>

      <div class="faq-item">
        <div class="faq-q">2. ¿Cuándo debo usar <code>prepare_sheets_data.py</code> en lugar de <code>actualizar_diario.py</code>?</div>
        <div class="faq-a">
          • Usa <strong><code>prepare_sheets_data.py</code></strong> cuando necesites regenerar desde cero los archivos CSV mensuales (<code>USUARIOS.csv</code>, <code>DATA_ATD_ATC.csv</code>, <code>DATA_APP.csv</code>) a partir del Excel maestro <code>REPORTE 40 2026.xlsx</code>.<br>
          • Usa <strong><code>actualizar_diario.py</code></strong> cada vez que quieras cargar o actualizar el detalle <strong>día a día (01 al 31)</strong> de uno o varios meses en <code>DATA_DIARIO</code> y subirlo directo a Google Sheets.
        </div>
      </div>

      <div class="faq-item">
        <div class="faq-q">3. Si subo Citas o Triajes SIHCE desde la web (<code>admin.html</code>), ¿se borran las atenciones HIS?</div>
        <div class="faq-a">
          <strong>No.</strong> Los archivos SIHCE (<code>citas_reservadas_*.xlsx</code> y <code>Reporte_Triajes_*.xlsx</code>) se fusionan sumando las citas y triajes sobre las atenciones HIS existentes por día y DNI. Recuerda pulsar <strong>"Descargar demo_data.js"</strong> si deseas conservar esa fusión en el proyecto.
        </div>
      </div>

      <div class="faq-item">
        <div class="faq-q">4. Un trabajador olvidó su contraseña o aparece bloqueado, ¿qué hago?</div>
        <div class="faq-a">
          Presiona <strong><code>Ctrl + K</code></strong>, escribe su DNI o apellido, presiona <code>Enter</code> (o clic en <strong>🔑 Clave</strong>) y deja el campo de nueva contraseña vacío para restaurarla a su DNI. Si su pantalla indica <em>"Establecimiento en Auditoría"</em>, revisa la pestaña <strong>Control de IPRESS</strong> y activa su establecimiento.
        </div>
      </div>
    </div>

    <div class="section-card">
      <div class="section-header">
        <div class="step-circle green">✓</div>
        <h2 class="section-title">Checklist Mensual Recomendado (Cierre de Mes)</h2>
      </div>
      <ol style="font-size:9pt; color:#334155; margin:4px 0 0 18px; padding:0;">
        <li style="margin-bottom:3px;">Exportar el <strong>Reporte 40 completo</strong> (Ámbito: <em>Todos los establecimientos</em>) con sus hojas mensuales y diarias.</li>
        <li style="margin-bottom:3px;">Ejecutar <code>ACTUALIZAR_DIARIO.bat</code>, seleccionar el mes cerrado y confirmar la subida a Google Sheets.</li>
        <li style="margin-bottom:3px;">Verificar en <code>admin.html</code> → <strong>Analítica y Ranking IPRESS</strong> el semáforo de cobertura (0 atenciones).</li>
        <li>Actualizar el <strong>Comunicado Institucional</strong> con la fecha del próximo corte HIS y hacer push de <code>data/demo_data.js</code> si usas GitHub Pages.</li>
      </ol>
    </div>

    <div style="background:#fffbeb; border:1px solid #fde68a; border-radius:8px; padding:10px; text-align:center; font-size:8.3pt; color:#92400e;">
      <strong>RED DE SERVICIOS DE SALUD CUSCO SUR — GOBIERNO REGIONAL CUSCO</strong><br>
      Panel Administrativo Reporte 40 • Oficina de Estadística e Informática<br>
      <span style="color:#64748b; font-size:7.5pt;">Manual y Sistema desarrollados por xzerox99 • 2026</span>
    </div>

    <div class="footer-bar">
      <span>Manual del Administrador • Sistema Reporte 40 — Red Cusco Sur</span>
      <span>Página 8</span>
    </div>
  </div>

</body>
</html>
"""
    file_path = os.path.abspath("manual_administrador.html")
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(html_content)
    print(f"HTML generado exitosamente en: {file_path}")
    return file_path


def convert_html_to_pdf(html_path):
    pdf_path = os.path.abspath("Manual_Administrador_Reporte40_RedCuscoSur.pdf")
    edge_exe = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
    if not os.path.exists(edge_exe):
        edge_exe = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

    cmd = [
        edge_exe,
        "--headless=new",
        "--disable-gpu",
        "--no-pdf-header-footer",
        f"--print-to-pdf={pdf_path}",
        f"file:///{html_path.replace(os.sep, '/')}",
    ]

    print("Compilando PDF con Edge Headless...")
    res = subprocess.run(cmd, capture_output=True, text=True)
    if os.path.exists(pdf_path) and os.path.getsize(pdf_path) > 1000:
        print("PDF generado exitosamente!")
        print(f"Archivo: {pdf_path}")
        print(f"Tamaño: {os.path.getsize(pdf_path):,} bytes")
        return pdf_path
    else:
        print(f"Error al compilar PDF: {res.stderr}")
        return None


if __name__ == "__main__":
    html_file = create_admin_manual_html()
    convert_html_to_pdf(html_file)
