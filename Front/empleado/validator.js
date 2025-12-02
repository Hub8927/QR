// modules/empleado/validator.js

export function safeTrim(v){ return (v ?? "").toString().trim(); }
export function toIntOrNull(v){ const n = Number(v); return Number.isInteger(n) && n > 0 ? n : null; }

function isValidDate(d){ return d instanceof Date && !isNaN(d.valueOf()); }

function coerceByType(value, rule) {
  // nullables / default
  if (value === undefined || value === null || value === "") {
    if (rule.default !== undefined) return rule.default;
    if (rule.nullable) return null;
    return value;
  }

  const t = rule.type || "string";
  switch (t) {
    case "int": {
      const n = parseInt(String(value), 10);
      return Number.isInteger(n) ? n : NaN;
    }
    case "number": {
      const n = Number(value);
      return Number.isFinite(n) ? n : NaN;
    }
    case "boolean": {
      if (typeof value === "boolean") return value;
      const s = String(value).trim().toLowerCase();
      if (["true","1","sí","si","yes","y","on"].includes(s)) return true;
      if (["false","0","no","off","n"].includes(s)) return false;
      return undefined; // inválido
    }
    case "date": {
      // acepta ISO (YYYY-MM-DD) o Date aceptable por Date.parse
      const d = new Date(value);
      return isValidDate(d) ? new Date(d.getFullYear(), d.getMonth(), d.getDate()) : undefined;
    }
    case "datetime": {
      const d = new Date(value);
      return isValidDate(d) ? d : undefined;
    }
    case "array": {
      if (Array.isArray(value)) return value;
      if (typeof value === "string" && rule.splitBy) {
        return value.split(rule.splitBy).map(s => s.trim()).filter(s => s.length || rule.keepEmpty === true);
      }
      return undefined;
    }
    case "object": {
      if (value && typeof value === "object" && !Array.isArray(value)) return value;
      try { return JSON.parse(value); } catch { return undefined; }
    }
    case "string":
    default: {
      let s = safeTrim(value);
      if (rule.toUpper) s = s.toUpperCase();
      if (rule.toLower) s = s.toLowerCase();
      return s;
    }
  }
}

// modules/empleado/validator.js

export function validate(data, rules, ctx = {}) {
  const errors = [];
  const out = {};

  for (const [field, rule] of Object.entries(rules)) {
    const label = rule.label || field;

    let raw = data[field];

    // === OBLIGATORIEDAD DINÁMICA =========================================
    // Calcula si es requerido según la regla...
    let required = typeof rule.requiredIf === "function" ? !!rule.requiredIf(ctx) : !!rule.required;
    // ...pero permite volver opcional por contexto (Set de campos opcionales).
    if (ctx.optional && ctx.optional.has(field)) required = false; // NEW

    const empty = raw === undefined || raw === null || String(raw).trim() === "";

    // Si está vacío y es requerido -> error
    if (empty && required && !rule.nullable && rule.default === undefined) {
      errors.push(`${label}: es obligatorio`);
      continue;
    }

    // Si está vacío y NO es requerido -> no apliques más validaciones
    if (empty && !required) { // NEW
      if (rule.default !== undefined) out[field] = rule.default;
      else if (rule.nullable) out[field] = null;
      else out[field] = "";
      continue;
    }

    // A partir de aquí, ya hay valor => sí validamos tipo y reglas
    let value = coerceByType(raw, rule);

    const t = rule.type || "string";
    const bad =
      (t === "int" && !Number.isInteger(value)) ||
      (t === "number" && !Number.isFinite(value)) ||
      (t === "boolean" && typeof value !== "boolean") ||
      (t === "date" && !(value instanceof Date)) ||
      (t === "datetime" && !(value instanceof Date)) ||
      (t === "array" && !Array.isArray(value)) ||
      (t === "object" && !(value && typeof value === "object" && !Array.isArray(value))) ||
      (t === "string" && typeof value !== "string");

    if (bad) {
      errors.push(`${label}: tipo inválido (${t})`);
      continue;
    }

    // Reglas por tipo (igual que ya tenías)
    if (t === "int" || t === "number") {
      if (rule.min !== undefined && value < rule.min) errors.push(`${label}: debe ser ≥ ${rule.min}`);
      if (rule.max !== undefined && value > rule.max) errors.push(`${label}: debe ser ≤ ${rule.max}`);
      if (rule.step !== undefined) {
        const base = rule.base || 0;
        const diff = Math.abs((value - base) % rule.step);
        const epsilon = 1e-9;
        if (diff > epsilon && Math.abs(diff - rule.step) > epsilon) {
          errors.push(`${label}: debe seguir el paso ${rule.step}`);
        }
      }

    } else if (t === "string") {
      if (!rule.allowEmpty) {
        if (rule.min !== undefined && value.length < rule.min) errors.push(`${label}: mínimo ${rule.min} caracteres`);
      }
      if (rule.max !== undefined && value.length > rule.max) errors.push(`${label}: máximo ${rule.max} caracteres`);

      if (rule.pattern instanceof RegExp && !rule.pattern.test(value)) errors.push(`${label}: formato no válido`);

      if (rule.format === "email") {
        const re = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;
        if (!re.test(value)) errors.push(`${label}: email no válido`);
      }
      if (rule.format === "url") {
        try { new URL(value); } catch { errors.push(`${label}: URL no válida`); }
      }
      if (rule.format === "uuid") {
        const re = /^[0-9a-f]{8}-[0-9a-f]{4}-[1-5][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i;
        if (!re.test(value)) errors.push(`${label}: UUID no válido`);
      }

    } else if (t === "date" || t === "datetime") {
      const ms = (d) => (d instanceof Date ? d.getTime() : NaN);
      if (rule.min && ms(value) < ms(new Date(rule.min))) errors.push(`${label}: debe ser ≥ ${rule.min}`);
      if (rule.max && ms(value) > ms(new Date(rule.max))) errors.push(`${label}: debe ser ≤ ${rule.max}`);

    } else if (t === "array") {
      if (rule.lenMin !== undefined && value.length < rule.lenMin) errors.push(`${label}: mínimo ${rule.lenMin} elementos`);
      if (rule.lenMax !== undefined && value.length > rule.lenMax) errors.push(`${label}: máximo ${rule.lenMax} elementos`);
      if (rule.arrayOf) {
        value.forEach((el, i) => {
          const { ok, errors: subErrs, data: subData } = validate({ el }, { el: rule.arrayOf }, ctx);
          if (!ok) errors.push(`${label}[${i}]: ${subErrs.join("; ")}`);
          else value[i] = subData.el;
        });
      }
    }

    if (Array.isArray(rule.oneOf) && !rule.oneOf.includes(value)) {
      errors.push(`${label}: valor no permitido`);
    }

    if (typeof rule.custom === "function") {
      const msg = rule.custom(value, { data: out, raw: data, ctx });
      if (typeof msg === "string" && msg) errors.push(`${label}: ${msg}`);
    }

    out[field] = value;
  }

  return { ok: errors.length === 0, errors, data: out };
}


// === REGLAS DEL MÓDULO empleado (igual que antes, no cambian) ===
export const EMPLEADO_RULES = {
  codigo: {
    label: "Codigo",
    type: "string",
    requiredIf: (ctx) => ctx.mode !== "delete",
    min: 1, max: 20,
    pattern: /^[A-Za-z0-9._-]+$/,
    toUpper: false
  },
  nombre: {
    label: "Nombre",
    type: "string",
    requiredIf: (ctx) => ctx.mode !== "delete",
    min: 1, max: 120,
    // Unicode friendly en la mayoría de navegadores modernos
    pattern: /^[\w\s\-_.(),:/#áéíóúÁÉÍÓÚñÑüÜ]+$/u
  },
  apellido_p: {
    label: "Apellido Paterno",
    type: "string",
    requiredIf: (ctx) => ctx.mode !== "delete",
    min: 1, max: 120,
    // Unicode friendly en la mayoría de navegadores modernos
    pattern: /^[\w\s\-_.(),:/#áéíóúÁÉÍÓÚñÑüÜ]+$/u
  },
  apellido_m: {
    label: "Apellido Materno",
    type: "string",
    requiredIf: (ctx) => ctx.mode !== "delete",
    min: 1, max: 120,
    // Unicode friendly en la mayoría de navegadores modernos
    pattern: /^[\w\s\-_.(),:/#áéíóúÁÉÍÓÚñÑüÜ]+$/u
  },
  rfc: {
    label: "RFC",
    type: "string",
    requiredIf: (ctx) => ctx.mode !== "delete",
    min: 1, max: 120,
    // Unicode friendly en la mayoría de navegadores modernos
    pattern: /^[\p{L}\p{N}\s\-_.(),:/#]+$/u

  },
  curp: {
    label: "CURP",
    type: "string",
    requiredIf: (ctx) => ctx.mode !== "delete",
    min: 1, max: 120,
    // Unicode friendly en la mayoría de navegadores modernos
    pattern: /^[\p{L}\p{N}\s\-_.(),:/#]+$/u

  },
  telefono: {
    label: "Telefono",
    type: "string",
    requiredIf: (ctx) => ctx.mode !== "delete",
    min: 1, max: 120,
    // Unicode friendly en la mayoría de navegadores modernos
    pattern: /^[\p{L}\p{N}\s\-_.(),:/#]+$/u

  },
  celular: {
    label: "Celular",
    type: "string",
    requiredIf: (ctx) => ctx.mode !== "delete",
    min: 1, max: 120,
    // Unicode friendly en la mayoría de navegadores modernos
    pattern: /^[\p{L}\p{N}\s\-_.(),:/#]+$/u

  },
  email: {
    label: "Correo Electronico",
    type: "string",
    requiredIf: (ctx) => ctx.mode !== "delete",
    min: 1, max: 120,
    // Unicode friendly en la mayoría de navegadores modernos
    pattern: "email"
  },
  direccion: {
    label: "Direccion",
    type: "string",
    requiredIf: (ctx) => ctx.mode !== "delete",
    min: 1, max: 120,
    // Unicode friendly en la mayoría de navegadores modernos
    pattern: /^[\w\s\-_.(),:/#áéíóúÁÉÍÓÚñÑüÜ]+$/u
  },
  colonia: {
    label: "Colonia",
    type: "string",
    requiredIf: (ctx) => ctx.mode !== "delete",
    min: 1, max: 120,
    // Unicode friendly en la mayoría de navegadores modernos
    pattern: /^[\w\s\-_.(),:/#áéíóúÁÉÍÓÚñÑüÜ]+$/u
  },
  ciudad: {
    label: "Ciudad",
    type: "string",
    requiredIf: (ctx) => ctx.mode !== "delete",
    min: 1, max: 120,
    // Unicode friendly en la mayoría de navegadores modernos
    pattern: /^[\w\s\-_.(),:/#áéíóúÁÉÍÓÚñÑüÜ]+$/u
  },
  estado: {
    label: "Estado",
    type: "string",
    requiredIf: (ctx) => ctx.mode !== "delete",
    min: 1, max: 120,
    // Unicode friendly en la mayoría de navegadores modernos
    pattern: /^[\w\s\-_.(),:/#áéíóúÁÉÍÓÚñÑüÜ]+$/u
  },
  cp: {
    label: "Codigo Postal",
    type: "string",
    requiredIf: (ctx) => ctx.mode !== "delete",
    min: 1, max: 120,
    // Unicode friendly en la mayoría de navegadores modernos
    pattern: /^[\p{L}\p{N}\s\-_.(),:/#]+$/u

  },

  sexo: {
    label: "Sexo",
    type: "string",
    requiredIf: (ctx) => ctx.mode !== "delete",
    min: 1, max: 120,
    // Unicode friendly en la mayoría de navegadores modernos
    pattern: /^[\w\s\-_.(),:/#áéíóúÁÉÍÓÚñÑüÜ]+$/u
  },

  estado_civil: {
    label: "Estado Civil",
    type: "string",
    requiredIf: (ctx) => ctx.mode !== "delete",
    min: 1, max: 120,
    // Unicode friendly en la mayoría de navegadores modernos
    pattern: /^[\w\s\-_.(),:/#áéíóúÁÉÍÓÚñÑüÜ]+$/u
  },

  grado_estudios: {
    label: "Grado de Estudios",
    type: "string",
    requiredIf: (ctx) => ctx.mode !== "delete",
    min: 1, max: 120,
    // Unicode friendly en la mayoría de navegadores modernos
    pattern: /^[\w\s\-_.(),:/#áéíóúÁÉÍÓÚñÑüÜ]+$/u
  },


  fecha_nacimiento: {
    label: "Fecha de Nacimiento",
    type: "string",
    requiredIf: (ctx) => ctx.mode !== "delete",
    pattern: /^\d{4}-\d{2}-\d{2}$/, // YYYY-MM-DD
  },
  fecha_alta: {
    label: "Fecha de Alta",
    type: "string",
    requiredIf: (ctx) => ctx.mode !== "delete",
    pattern: /^\d{4}-\d{2}-\d{2}$/, // YYYY-MM-DD
  },

  foto_path: {
  label: "Ubicación foto",
  type: "string",
  requiredIf: (ctx) => ctx.mode !== "delete",
  min: 1,
  max: 120,
  pattern: /^[\p{L}\p{N}\s\-_.(),:/#]+$/u

},

  id_empleado: {
    label: "ID",
    type: "int",
    requiredIf: (ctx) => ctx.mode === "update" || ctx.mode === "delete",
    min: 1
  }
};
