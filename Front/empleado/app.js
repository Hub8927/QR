"use strict";
import { API_BASE, api, renderTable, badge, qs, getAuthToken, abrirReporteHTML, descargarReportePDF, preventDoubleSubmit } from "../../assets/core-v3.js";
import { validate, EMPLEADO_RULES, toIntOrNull } from "./validator.js";

const RESOURCE = "empleado";
const DELRESOURCE = "eliminar_empleado";

// -------------------- Referencias DOM --------------------
const tbody = document.querySelector("#tablaModulo tbody");
const thead = document.querySelector("#tablaModulo thead");

const btnNuevo = qs("btnNuevo");
const btnGuardar = qs("btnGuardar");
const busqueda = qs("busqueda");
const btnBuscar = qs("btnBuscar");
const btnLimpiar = qs("btnLimpiar");
const modalTitle = qs("modalTitle");

// Selects (pueden estar ocultos con d-none o incluso no existir)
const ordenCampo = qs("ordenCampo");
const ordenDireccion = qs("ordenDireccion");

// Reportes
const btnVerTodo = qs("btnVerTodo");
const btnGenerarReporte = qs("btnGenerarReporte");
const rep_busqueda = qs("rep_busqueda");
const rep_limit = qs("rep_limit");
const rep_salida = qs("rep_salida");
const rep_titulo = qs("rep_titulo");
const rep_subtitulo = qs("rep_subtitulo");
const rep_id_empleado = qs("rep_id_empleado");
const rep_codigo = qs("rep_codigo");
const rep_nombre_like = qs("rep_nombre_like");
const rep_apellido_like = qs("rep_apellido_like");
const rep_rfc = qs("rep_rfc");
const repPreviewJson = qs("repPreviewJson");
const repGenerarBtn = qs("repGenerarBtn");

// Formulario (sin id_empleado en inputs)
const formIds = [
  "codigo", "nombre", "apellido_p", "apellido_m", "rfc", "curp", 
  "telefono", "celular", "email", "direccion", "colonia", 
  "ciudad", "estado", "cp", "sexo", "estado_civil", 
  "grado_estudios", "fecha_nacimiento", "fecha_alta", "foto_path"
];

const form = Object.fromEntries(formIds.map((id) => [id, qs(id)]));



const foto_file = qs("foto_file");
const foto_preview = qs("foto_preview");
const foto_preview_img = qs("foto_preview_img");
const foto_path = qs("foto_path");

let currentFotoPath = "";

// modules/empleado/app.js

// Campos opcionales (no obligatorios). Si traen dato, se validan igual.
const OPTIONAL_FIELDS = new Set([
  "apellido_m",
  "rfc",
  "curp",
  "telefono",
  "email",
  "direccion",
  "colonia",
  "ciudad",
  "estado",
  "cp",
  "sexo",
  "estado_civil",
  "grado_estudios",
  "fecha_nacimiento",
  "fecha_alta",
  "foto_path",  // <-- AGREGAR
]);



let modoEdicion = false;
let idOriginal = null; // id en edición

// -------------------- Acciones por fila --------------------
export function buildActions(r) {
  
  return `
    <div class="text-end">
      <button type="button" class="btn btn-sm btn-outline-primary"
              data-action="edit"
              data-id="${r.id_empleado}"
              data-codigo="${r.codigo ?? ''}"
              data-nombre="${r.nombre ?? ''}"
              data-apellido_p="${r.apellido_p ?? ''}"
              data-apellido_m="${r.apellido_m ?? ''}"
              data-rfc="${r.rfc ?? ''}"
              data-curp="${r.curp ?? ''}"
              data-telefono="${r.telefono ?? ''}"
              data-celular="${r.celular ?? ''}"
              data-email="${r.email ?? ''}"
              data-direccion="${r.direccion ?? ''}"
              data-colonia="${r.colonia ?? ''}"
              data-ciudad="${r.ciudad ?? ''}"
              data-estado="${r.estado ?? ''}"
              data-cp="${r.cp ?? ''}"
              data-sexo="${r.sexo ?? ''}"
              data-estado_civil="${r.estado_civil ?? ''}"
              data-grado_estudios="${r.grado_estudios ?? ''}"
              data-fecha_nacimiento="${r.fecha_nacimiento ?? ''}"
              data-fecha_alta="${r.fecha_alta ?? ''}"
              data-foto_path="${r.foto_path ?? ''}"
              >
        <i class="bi bi-pencil"></i>
      </button>
      <button type="button" class="btn btn-sm btn-outline-danger"
              data-action="del"
              data-id="${r.id_empleado}">
        <i class="bi bi-trash"></i>
      </button>
    </div>`;
    
}

// Delegación de eventos en <tbody>
tbody.addEventListener("click", (ev) => {
  const btn = ev.target.closest("[data-action]");
  if (!btn) return;

  const action = btn.dataset.action;
  if (action === "edit") {
    abrirEditar({
      id_empleado: Number(btn.dataset.id),
      codigo: btn.dataset.codigo ?? "",
      nombre: btn.dataset.nombre ?? "",
      apellido_p: btn.dataset.apellido_p ?? "",
      apellido_m: btn.dataset.apellido_m ?? "",
      rfc: btn.dataset.rfc ?? "",
      curp: btn.dataset.curp ?? "",
      telefono: btn.dataset.telefono ?? "",
      celular: btn.dataset.celular ?? "",
      email: btn.dataset.email ?? "",
      direccion: btn.dataset.direccion ?? "",
      colonia: btn.dataset.colonia ?? "",
      ciudad: btn.dataset.ciudad ?? "",
      estado: btn.dataset.estado ?? "",
      cp: btn.dataset.cp ?? "",
      sexo: btn.dataset.sexo ?? "",
      estado_civil: btn.dataset.estado_civil ?? "",
      grado_estudios: btn.dataset.grado_estudios ?? "",
      fecha_nacimiento: btn.dataset.fecha_nacimiento ?? "",
      fecha_alta: btn.dataset.fecha_alta ?? "",
      foto_path: btn.dataset.foto_path ?? "",
    });
    
    return;
  }

  if (action === "del") {
    const id = Number(btn.dataset.id);
    if (!Number.isFinite(id)) {
      console.error("ID inválido para eliminar:", btn.dataset.id);
      return;
    }
    eliminar(id);
  }
});


// -------------------- Click en fila para abrir reporte --------------------
tbody.addEventListener("click", (ev) => {
  const fila = ev.target.closest("tr");
  if (!fila || ev.target.closest("[data-action]")) return;
  const id = fila.dataset.idEmpleado;
  if (!id) return;
  const url = `${API_BASE}/reportes/empleado/html?view=cedula&id_empleado=${id}`;
  // ✅ Usar función con autenticación en lugar de window.open directo
  abrirReporteHTML(url);
});



// -------------------- Orden con encabezados --------------------
// Estado de orden: inicial desde selects si existen, si no defaults
let sortCampo = (ordenCampo?.value || "id_empleado");
let sortDir   = (ordenDireccion?.value || "desc");

// Marca visual de encabezado activo e ícono
function actualizarEncabezadoActivo() {
  if (!thead) return;

  thead.querySelectorAll("th.sortable").forEach(th => {
    th.classList.remove("active");
    const icon = th.querySelector("i");
    if (icon) icon.className = "bi bi-arrow-down-up ms-1"; // neutro
  });

  const activo = thead.querySelector(`th.sortable[data-sort="${sortCampo}"]`);
  if (activo) {
    activo.classList.add("active");
    const icon = activo.querySelector("i");
    if (icon) {
      icon.className = (sortDir === "asc")
        ? "bi bi-sort-up ms-1"
        : "bi bi-sort-down ms-1";
    }
  }
}

// Click en encabezados: alterna orden
if (thead) {
  thead.addEventListener("click", (e) => {
    const th = e.target.closest("th.sortable");
    if (!th) return;

    const campo = th.dataset.sort;
    if (campo === sortCampo) {
      sortDir = (sortDir === "asc" ? "desc" : "asc");
    } else {
      sortCampo = campo;
      sortDir = "asc";
    }

    // Sincroniza selects si existen (no obligatorio)
    if (ordenCampo) ordenCampo.value = sortCampo;
    if (ordenDireccion) ordenDireccion.value = sortDir;

    actualizarEncabezadoActivo();
    listar();
  });
}

// -------------------- Listar --------------------



// ⬇️ Sustituye COMPLETO listar() por esta versión
async function listar() {
  try {
    const campo = sortCampo || "id_empleado";
    const dir   = (sortDir === "asc" || sortDir === "desc") ? sortDir : "desc";

    const qp = new URLSearchParams();
    qp.set("orderby", campo);
    qp.set("orderdir", dir);

    // (1) Usa fetch directo para ver el URL y el status con detalle
    const listUrl = `${API_BASE}/${RESOURCE}?${qp.toString()}`;
    console.log("[empleado] GET:", listUrl);  // 👈 inspecciona en consola

    // Obtener token de autenticación
    const token = getAuthToken();
    const headers = { "Accept": "application/json" };
    if (token) {
      headers["Authorization"] = `Bearer ${token}`;
    }

    const res = await fetch(listUrl, {
      method: "GET",
      headers: headers,
      // credentials: "include", // 👈 descomenta si hay cookies/sesión
    });

    if (!res.ok) {
      const text = await res.text().catch(() => "");
      // Muestra el status real y primeros chars del cuerpo
      throw new Error(`HTTP ${res.status} ${res.statusText} — ${text.slice(0, 400)}`);
    }

    const data = await res.json().catch(e => {
      throw new Error(`JSON inválido: ${e?.message || e}`);
    });

    const rows = Array.isArray(data) ? data : (data.items || []);

    // (2) Sanitiza null/undefined -> "" (sin tocar id_empleado)
    const sanitizeRow = (r) => {
      const out = { ...r };
      Object.keys(out).forEach(k => {
        if (k === "id_empleado") return;
        if (out[k] === null || out[k] === undefined) out[k] = "";
      });
      return out;
    };
    const safeRows = rows.map(sanitizeRow);

    // (3) Filtro cliente
    const q = (busqueda?.value || "").trim();
    const norm = (s) =>
      (s ?? "")
        .toString()
        .normalize("NFD")
        .replace(/\p{Diacritic}/gu, "")
        .toLowerCase();

    const terms = norm(q).split(/\s+/).filter(Boolean);

    const filtered = terms.length === 0
      ? safeRows
      : safeRows.filter((r) => {
          const haystack = [r.codigo, r.nombre, r.apellido_p, r.apellido_m, r.rfc]
            .map(norm).join(" ");
          return terms.every((t) => haystack.includes(t));
        });

    // (4) Render
    renderTable(
      tbody,
      filtered,
      "",
      [
        { key: "codigo",     value: (r) => badge(r.codigo || "", "bg-info text-dark") },
        { key: "nombre",     value: (r) => r.nombre || "" },
        { key: "apellido_p", value: (r) => r.apellido_p || "" },
        { key: "apellido_m", value: (r) => r.apellido_m || "" },
        { key: "rfc",        value: (r) => r.rfc || "" },
        /*{ key: "curp", value: (r) => r.curp ?? "" },
        { key: "telefono", value: (r) => r.telefono ?? "" },
        { key: "celular", value: (r) => r.celular ?? "" },
        { key: "email", value: (r) => r.email ?? "" },
        { key: "direccion", value: (r) => r.direccion ?? "" },
        { key: "colonia", value: (r) => r.colonia ?? "" },
        { key: "ciudad", value: (r) => r.ciudad ?? "" },
        { key: "estado", value: (r) => r.estado ?? "" },
        { key: "cp", value: (r) => r.cp ?? "" },
        { key: "sexo", value: (r) => r.sexo ?? "" }, 
        { key: "estado_civil", value: (r) => r.estado_civil ?? "" },
        { key: "grado_estudios", value: (r) => r.grado_estudios ?? "" }, 
        { key: "fecha_nacimiento", value: (r) => r.fecha_nacimiento ?? "" },
        { key: "fecha_alta", value: (r) => r.fecha_alta ?? "" },*/
      ],
      (r) => buildActions(r)
    );

    // (5) ID en fila para abrir cédula
    tbody.querySelectorAll("tr").forEach((tr) => {
      const id = tr.querySelector("[data-action='edit']")?.dataset.id;
      if (id) {
        tr.dataset.idEmpleado = id;
        tr.style.cursor = "pointer";
      }
    });

  } catch (err) {
    console.error("❌ Error al cargar datos:", err);
    alert("Error cargando datos:\n" + (err?.message || err));
  }
}




async function deleteFoto(fotoPath) {
  if (!fotoPath || fotoPath === "/uploads/placeholder.png") return true;

  try {
    console.log("Intentando eliminar foto:", fotoPath);

    const token = getAuthToken();
    const headers = { "Content-Type": "application/json" };
    if (token) {
      headers["Authorization"] = `Bearer ${token}`;
    }

    const response = await fetch(`${API_BASE}/delete_foto_empleado`, {
      method: "POST",
      headers: headers,
      body: JSON.stringify({ path: fotoPath })
    });

    const result = await response.json();
    console.log("Respuesta del servidor al eliminar:", result);

    if (!response.ok) {
      console.warn("No se pudo eliminar la foto anterior:", result.error);
    }
    return true;
  } catch (error) {
    console.warn("Error al eliminar foto anterior:", error);
    return true; // Continuar de todos modos
  }
}

async function uploadFoto(file) {
  console.log("¿modoEdicion?", modoEdicion);
console.log("currentFotoPath:", currentFotoPath);
console.log("¿Es placeholder?", currentFotoPath === "/uploads/placeholder.png");
  if (!file) {
    alert("Por favor selecciona una imagen");
    return null;
  }

  const allowedTypes = ["image/jpeg", "image/png"];
  if (!allowedTypes.includes(file.type)) {
    alert("Solo se permiten imágenes JPG o PNG");
    return null;
  }

  const maxSize = 5 * 1024 * 1024; // 5MB
  if (file.size > maxSize) {
    alert("La imagen no debe superar 5MB");
    return null;
  }

  // Si estamos editando y el usuario seleccionó un nuevo archivo, eliminar el anterior PRIMERO
  if (modoEdicion && currentFotoPath && currentFotoPath !== "/uploads/placeholder.png") {
    const deleted = await deleteFoto(currentFotoPath);
    console.log("Foto anterior eliminada:", deleted);
  }

  try {
    const formData = new FormData();
    formData.append("file", file);

    const token = getAuthToken();
    const headers = {};
    if (token) {
      headers["Authorization"] = `Bearer ${token}`;
    }

    const response = await fetch(`${API_BASE}/upload_foto_empleado`, {
      method: "POST",
      headers: headers,
      body: formData
    });

    const result = await response.json();

    if (!response.ok || result.error) {
      alert(`Error al subir imagen: ${result.error || "Error desconocido"}`);
      return null;
    }

    return result.path;
  } catch (error) {
    console.error("Error al subir foto:", error);
    alert("Error al subir la imagen: " + error.message);
    return null;
  }
}

function mostrarPreviewFoto(file) {
  if (!file || !foto_preview_img) return;

  const reader = new FileReader();
  reader.onload = (e) => {
    foto_preview_img.src = e.target.result;
    if (foto_preview) show(foto_preview);
  };
  reader.readAsDataURL(file);
}

function limpiarFoto() {
  if (foto_file) foto_file.value = "";
  if (foto_path) foto_path.value = "";
  currentFotoPath = "";
  if (foto_preview_img) foto_preview_img.src = "";
  if (foto_preview) hide(foto_preview);
}





// -------------------- Modal: nuevo / editar --------------------
function abrirNuevo() {
  modoEdicion = false;
  idOriginal = null;
  modalTitle.textContent = "Nuevo";
  for (const id of formIds) form[id].value = "";
  limpiarFoto();  // <-- AGREGAR ESTA LÍNEA
  const modal = bootstrap.Modal.getOrCreateInstance(document.getElementById("modalForm"));
  modal.show();
}

function abrirEditar(r) {
  modoEdicion = true;
  idOriginal = Number(r.id_empleado);
  modalTitle.textContent = "Editar";
  
  form.codigo.value = r.codigo ?? "";
  form.nombre.value = r.nombre ?? "";
  form.apellido_p.value = r.apellido_p ?? "";
  form.apellido_m.value = r.apellido_m ?? "";
  form.rfc.value = r.rfc ?? "";
  form.curp.value = r.curp ?? "";
  form.telefono.value = r.telefono ?? "";
  form.celular.value = r.celular ?? "";
  form.email.value = r.email ?? "";
  form.direccion.value = r.direccion ?? "";
  form.colonia.value = r.colonia ?? "";
  form.ciudad.value = r.ciudad ?? "";
  form.estado.value = r.estado ?? "";
  form.cp.value = r.cp ?? "";
  form.sexo.value = r.sexo ?? "";
  form.estado_civil.value = r.estado_civil ?? "";
  form.grado_estudios.value = r.grado_estudios ?? "";
  form.fecha_nacimiento.value = r.fecha_nacimiento ?? "";
  form.fecha_alta.value = r.fecha_alta ?? "";

  currentFotoPath = r.foto_path || "";
  if (foto_path) foto_path.value = currentFotoPath;
  
  // ✅ CORRECCIÓN: Usar URL completa del backend
  if (currentFotoPath && currentFotoPath !== "/uploads/placeholder.png" && foto_preview_img) {
    // Si la ruta ya incluye el dominio, úsala directamente
    if (currentFotoPath.startsWith("http")) {
      foto_preview_img.src = currentFotoPath;
    } else {
      // Si es ruta relativa, agregar el dominio del backend
      foto_preview_img.src = `${API_BASE}/${currentFotoPath}`;
    }
    
    if (foto_preview) {
      show(foto_preview);
    }
  } else {
    // Si no hay foto, ocultar preview
    if (foto_preview) hide(foto_preview);
  }

  const modal = bootstrap.Modal.getOrCreateInstance(document.getElementById("modalForm"));
  modal.show();
}

async function guardar() {
  const mode = modoEdicion ? "update" : "create";
  
  // Validar campos obligatorios
  if (!form.codigo.value.trim()) {
    alert("El código es obligatorio");
    return;
  }
  
  if (!form.nombre.value.trim()) {
    alert("El nombre es obligatorio");
    return;
  }
  
  if (!form.apellido_p.value.trim()) {
    alert("El apellido paterno es obligatorio");
    return;
  }
  
  if (!form.celular.value.trim()) {
    alert("El celular es obligatorio");
    return;
  }

  let fotoPathFinal = currentFotoPath;

  // Si el usuario seleccionó un nuevo archivo, subirlo
  if (foto_file && foto_file.files.length > 0) {
    const uploadedPath = await uploadFoto(foto_file.files[0]);
    if (uploadedPath) {
      fotoPathFinal = uploadedPath;
    } else {
      return;
    }
  }

  const vals = {
    codigo: form.codigo.value,
    nombre: form.nombre.value,
    apellido_p: form.apellido_p.value,
    apellido_m: form.apellido_m.value,
    rfc: form.rfc.value,
    curp: form.curp.value,
    telefono: form.telefono.value,
    celular: form.celular.value,
    email: form.email.value,
    direccion: form.direccion.value,
    colonia: form.colonia.value,
    ciudad: form.ciudad.value,
    estado: form.estado.value,
    cp: form.cp.value,
    sexo: form.sexo.value,
    estado_civil: form.estado_civil.value,
    grado_estudios: form.grado_estudios.value,
    fecha_nacimiento: form.fecha_nacimiento.value,
    fecha_alta: form.fecha_alta.value,
    foto_path: fotoPathFinal || "/uploads/placeholder.png",  // <-- AGREGAR ESTA LÍNEA
    ...(modoEdicion ? { id_empleado: idOriginal } : {}),
  };

  const { ok, errors, data } = validate(vals, EMPLEADO_RULES, { mode, optional: OPTIONAL_FIELDS });
  if (!ok) {
    alert("Corrige estos campos:\n\n" + errors.join("\n"));
    return;
  }

  const params = new URLSearchParams();
  params.append("codigo", data.codigo);
  params.append("nombre", data.nombre);
  params.append("apellido_p", data.apellido_p);
  params.append("apellido_m", data.apellido_m);
  params.append("rfc", data.rfc);
  params.append("curp", data.curp);
  params.append("telefono", data.telefono);
  params.append("celular", data.celular);
  params.append("email", data.email);
  params.append("direccion", data.direccion);
  params.append("colonia", data.colonia);
  params.append("ciudad", data.ciudad);
  params.append("estado", data.estado);
  params.append("cp", data.cp);
  params.append("sexo", data.sexo);
  params.append("estado_civil", data.estado_civil);
  params.append("grado_estudios", data.grado_estudios);
  params.append("fecha_nacimiento", data.fecha_nacimiento);
  params.append("fecha_alta", data.fecha_alta);
  params.append("foto_path", data.foto_path);  // <-- AGREGAR ESTA LÍNEA
  if (modoEdicion) params.append("id_empleado", data.id_empleado);

  if (!modoEdicion) {
    await api.createQS(RESOURCE, params);
  } else {
    await api.updateQS(RESOURCE, params);
  }

  bootstrap.Modal.getOrCreateInstance(document.getElementById("modalForm")).hide();
  await listar();
}

async function eliminar(idVal) {
  const DELETE_RULES = { id_empleado: EMPLEADO_RULES.id_empleado };
  const { ok, errors, data } = validate({ id_empleado: idVal }, DELETE_RULES, { mode: "delete" });
  if (!ok) {
    alert(errors.join("\n"));
    return;
  }
  if (!confirm("Eliminar a" + data.id_empleado + "?")) return;

  await api.delete(DELRESOURCE, "id_empleado", data.id_empleado);
  await listar();
}

// -------------------- Eventos UI --------------------
btnNuevo.addEventListener("click", abrirNuevo);
const guardarProtegido = preventDoubleSubmit(guardar, {
  button: btnGuardar,
  loadingText: 'Guardando...'
});
btnGuardar.addEventListener("click", () => {
  guardarProtegido().catch((e) => alert(e?.message || "Error"));
});
btnBuscar.addEventListener("click", () => listar());
btnLimpiar.addEventListener("click", () => {
  busqueda.value = "";
  listar();
});

// Si mantienes selects ocultos, sincroniza cambios (opcional)
ordenCampo?.addEventListener("change", () => {
  sortCampo = ordenCampo.value;
  actualizarEncabezadoActivo();
  listar();
});
ordenDireccion?.addEventListener("change", () => {
  sortDir = ordenDireccion.value;
  actualizarEncabezadoActivo();
  listar();
});

window.addEventListener("DOMContentLoaded", () => {
  listar()
    .then(() => actualizarEncabezadoActivo())
    .catch(() => alert("Error cargando datos"));
});

// -------------------- Reportes --------------------
function openReporteModal() {
  const modal = bootstrap.Modal.getOrCreateInstance(document.getElementById("modalReporte"));
  modal.show();
}

function buildReportParamsSimple() {
  const qp = new URLSearchParams();

  const q = (rep_busqueda?.value || "").trim();
  if (q) {
    
    qp.set("nombre__like", q);
  }

  const lim = toIntOrNull(rep_limit?.value);
  if (lim) qp.set("limit", String(lim));

  const titulo = (rep_titulo?.value || "").trim();
  const subtitulo = (rep_subtitulo?.value || "").trim();
  if (titulo) qp.set("titulo", titulo);
  if (subtitulo) qp.set("subtitulo", subtitulo);

  const id = toIntOrNull(rep_id_empleado?.value);
  if (id) qp.set("id_empleado", String(id));

  const c = (rep_codigo?.value || "").trim();
  if (c) qp.set("codigo", c);

 const nlike = (rep_nombre_like?.value || "").trim();
  if (nlike) qp.set("nombre__like", nlike);

  const alike = (rep_apellido_like?.value || "").trim();
  if (alike) qp.set("apellido_p__like", alike);

  const r = (rep_rfc?.value || "").trim();
  if (r) qp.set("rfc", r);

  return qp;
}

// -------------------- Vista previa de foto --------------------
foto_file?.addEventListener("change", (e) => {
  const file = e.target.files?.[0];
  if (file) {
    mostrarPreviewFoto(file);
  }
});

// -------------------- Helpers de visibilidad --------------------
function show(element) {
  if (element) element.style.display = "";
}

function hide(element) {
  if (element) element.style.display = "none";
}


btnVerTodo?.addEventListener("click", () => {
  const url = `${API_BASE}/reportes/empleado/html`;
  // ✅ Usar función con autenticación en lugar de window.open directo
  abrirReporteHTML(url);
});

btnGenerarReporte?.addEventListener("click", openReporteModal);

repPreviewJson?.addEventListener("click", async () => {
  try {
    const qp = buildReportParamsSimple();
    const url = `${API_BASE}/reportes/empleado?${qp.toString()}`;

    // ✅ Incluir token de autenticación
    const token = getAuthToken();
    const headers = { "Accept": "application/json" };
    if (token) {
      headers["Authorization"] = `Bearer ${token}`;
    }

    const res = await fetch(url, {
      method: "GET",
      headers: headers
    });

    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();
    alert(`Previsualización JSON\nTotal: ${data.total}\nEjemplo: ${JSON.stringify(data.items?.[0] || {}, null, 2)}`);
  } catch (e) {
    alert("Error al previsualizar JSON: " + (e?.message || e));
  }
});

repGenerarBtn?.addEventListener("click", () => {
  const qp = buildReportParamsSimple();
  const salida = rep_salida?.value || "html";
  const endpoint = salida === "pdf" ? "pdf" : "html";
  const url = `${API_BASE}/reportes/empleado/${endpoint}?${qp.toString()}`;

  // ✅ Usar funciones con autenticación según el tipo de salida
  if (salida === "pdf") {
    descargarReportePDF(url, "reporte_empleados.pdf");
  } else {
    abrirReporteHTML(url);
  }
});

