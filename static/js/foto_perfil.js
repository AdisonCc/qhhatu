/*
  Editor de foto de perfil de QHHATU (sin librerías).
  1. La persona elige una foto  →  se abre el editor.
  2. Arrastra para encuadrar y usa el control (o la rueda, o pellizca en el celular) para acercar.
  3. Al guardar, se recorta un cuadrado de 512 px en el navegador y se envía al servidor,
     que lo vuelve a procesar (WebP, sin GPS). Sin JavaScript, el formulario funciona igual
     y el servidor recorta al centro.
*/
(() => {
  const archivo = document.querySelector("[data-foto-archivo]");
  const editor = document.querySelector("[data-editor-foto]");
  if (!archivo || !editor) return;

  const formulario = document.querySelector("[data-form-foto]");
  const recorte = editor.querySelector("[data-recorte]");
  const img = editor.querySelector("[data-recorte-img]");
  const zoom = editor.querySelector("[data-zoom-control]");
  const guardar = editor.querySelector("[data-guardar-foto]");
  const guardarTexto = editor.querySelector("[data-guardar-texto]");
  const error = editor.querySelector("[data-editor-error]");
  const aviso = editor.querySelector("[data-editor-aviso]");
  const zona = editor.querySelector("[data-zona-recorte]");
  const MAX_BYTES = 8 * 1024 * 1024;
  const SALIDA = 512;
  const ZOOM_MAX = 4;

  // Estado: desplazamiento (x, y) del centro de la foto respecto al centro del recuadro, y zoom.
  let estado = { x: 0, y: 0, z: 1 };
  let base = 1;          // escala para que la foto cubra el recuadro con zoom 1
  let lado = 0;          // tamaño del recuadro en pantalla
  let urlTemporal = null;

  const mostrarError = (texto) => {
    error.textContent = texto || "";
    aviso.classList.toggle("hidden", !texto);
  };

  // Archivo que no sirve: se explica el motivo y se ofrece elegir otro (sin recuadro vacío).
  const rechazar = (texto) => {
    img.removeAttribute("src");
    zona.classList.add("hidden");
    guardar.disabled = true;
    mostrarError(texto);
    if (!editor.open) editor.showModal();
    archivo.value = "";
  };

  const limitar = () => {
    // La foto siempre cubre todo el círculo: no se puede dejar un hueco vacío.
    const ancho = img.naturalWidth * base * estado.z;
    const alto = img.naturalHeight * base * estado.z;
    const mx = Math.max(0, (ancho - lado) / 2);
    const my = Math.max(0, (alto - lado) / 2);
    estado.x = Math.min(mx, Math.max(-mx, estado.x));
    estado.y = Math.min(my, Math.max(-my, estado.y));
  };

  const pintar = () => {
    limitar();
    img.style.width = `${img.naturalWidth * base}px`;
    img.style.transform = `translate(-50%, -50%) translate(${estado.x}px, ${estado.y}px) scale(${estado.z})`;
    zoom.value = estado.z;
  };

  const medir = () => {
    lado = recorte.clientWidth;
    base = lado / Math.min(img.naturalWidth, img.naturalHeight);
    pintar();
  };

  // Zoom alrededor de un punto (el centro, el puntero o el medio de los dos dedos).
  const acercar = (nuevoZ, px = 0, py = 0) => {
    nuevoZ = Math.min(ZOOM_MAX, Math.max(1, nuevoZ));
    const factor = nuevoZ / estado.z;
    estado.x = px - (px - estado.x) * factor;
    estado.y = py - (py - estado.y) * factor;
    estado.z = nuevoZ;
    pintar();
  };

  const cerrar = () => {
    editor.close();
    archivo.value = "";
    if (urlTemporal) URL.revokeObjectURL(urlTemporal);
    urlTemporal = null;
  };

  // 1) Elegir foto ---------------------------------------------------------
  archivo.addEventListener("change", () => {
    const foto = archivo.files[0];
    if (!foto) return;
    mostrarError("");
    if (!/^image\/(jpeg|png|webp)$/.test(foto.type))
      return rechazar("Ese archivo no es una foto compatible. Usa una imagen JPG, PNG o WebP.");
    if (foto.size > MAX_BYTES)
      return rechazar("La foto pesa más de 8 MB. Elige una más liviana.");
    if (urlTemporal) URL.revokeObjectURL(urlTemporal);
    urlTemporal = URL.createObjectURL(foto);
    img.onload = () => {
      estado = { x: 0, y: 0, z: 1 };
      zona.classList.remove("hidden");
      guardar.disabled = false;
      if (!editor.open) editor.showModal();
      requestAnimationFrame(() => { medir(); recorte.focus(); });
    };
    img.onerror = () => rechazar("No pudimos abrir esa foto. Prueba con otra.");
    img.src = urlTemporal;
  });

  // 2) Mover y acercar -----------------------------------------------------
  const punteros = new Map();
  let pellizco = null;

  recorte.addEventListener("pointerdown", (e) => {
    if (!img.src) return;
    recorte.setPointerCapture(e.pointerId);
    punteros.set(e.pointerId, { x: e.clientX, y: e.clientY });
    recorte.classList.add("arrastrando");
    if (punteros.size === 2) {
      const [a, b] = [...punteros.values()];
      pellizco = { distancia: Math.hypot(a.x - b.x, a.y - b.y), z: estado.z };
    }
  });
  recorte.addEventListener("pointermove", (e) => {
    const antes = punteros.get(e.pointerId);
    if (!antes) return;
    const ahora = { x: e.clientX, y: e.clientY };
    punteros.set(e.pointerId, ahora);
    if (punteros.size === 2 && pellizco) {
      const [a, b] = [...punteros.values()];
      const caja = recorte.getBoundingClientRect();
      const cx = (a.x + b.x) / 2 - caja.left - lado / 2;
      const cy = (a.y + b.y) / 2 - caja.top - lado / 2;
      acercar(pellizco.z * (Math.hypot(a.x - b.x, a.y - b.y) / pellizco.distancia), cx, cy);
    } else if (punteros.size === 1) {
      estado.x += ahora.x - antes.x;
      estado.y += ahora.y - antes.y;
      pintar();
    }
  });
  const soltar = (e) => {
    punteros.delete(e.pointerId);
    if (punteros.size < 2) pellizco = null;
    if (!punteros.size) recorte.classList.remove("arrastrando");
  };
  recorte.addEventListener("pointerup", soltar);
  recorte.addEventListener("pointercancel", soltar);

  recorte.addEventListener("wheel", (e) => {
    if (!img.src) return;
    e.preventDefault();
    const caja = recorte.getBoundingClientRect();
    acercar(estado.z * Math.exp(-e.deltaY * 0.0015), e.clientX - caja.left - lado / 2, e.clientY - caja.top - lado / 2);
  }, { passive: false });

  recorte.addEventListener("keydown", (e) => {
    const paso = e.shiftKey ? 30 : 8;
    const acciones = {
      ArrowLeft: () => (estado.x += paso), ArrowRight: () => (estado.x -= paso),
      ArrowUp: () => (estado.y += paso), ArrowDown: () => (estado.y -= paso),
      "+": () => acercar(estado.z + 0.1), "=": () => acercar(estado.z + 0.1), "-": () => acercar(estado.z - 0.1),
    };
    if (!acciones[e.key]) return;
    e.preventDefault();
    acciones[e.key]();
    pintar();
  });

  zoom.addEventListener("input", () => acercar(parseFloat(zoom.value)));
  editor.querySelectorAll("[data-zoom]").forEach((b) =>
    b.addEventListener("click", () => acercar(estado.z + parseFloat(b.dataset.zoom) * 0.25)));
  addEventListener("resize", () => editor.open && img.src && medir());

  // 3) Guardar ------------------------------------------------------------
  guardar.addEventListener("click", async () => {
    if (!img.src || guardar.disabled) return;
    guardar.disabled = true;
    guardarTexto.textContent = "Guardando…";
    mostrarError("");

    // Parte de la foto original que se ve dentro del recuadro.
    const escala = base * estado.z;
    const tam = lado / escala;
    const sx = img.naturalWidth / 2 - estado.x / escala - tam / 2;
    const sy = img.naturalHeight / 2 - estado.y / escala - tam / 2;
    const lienzo = document.createElement("canvas");
    lienzo.width = lienzo.height = SALIDA;
    const ctx = lienzo.getContext("2d");
    ctx.imageSmoothingQuality = "high";
    ctx.drawImage(img, sx, sy, tam, tam, 0, 0, SALIDA, SALIDA);
    const blob = await new Promise((r) => lienzo.toBlob(r, "image/jpeg", 0.92));

    const datos = new FormData(formulario);
    datos.set("foto", blob, "perfil.jpg");
    try {
      const r = await fetch(formulario.action, { method: "POST", body: datos, headers: { "X-Requested-With": "fetch" } });
      const json = await r.json().catch(() => ({}));
      if (!r.ok) throw new Error(json.error || "No se pudo guardar la foto. Inténtalo de nuevo.");
      location.replace(location.pathname);  // vuelve arriba y muestra la foto nueva en toda la página y el mensaje de confirmación
    } catch (err) {
      mostrarError(err.message);
      guardar.disabled = false;
      guardarTexto.textContent = "Guardar foto";
    }
  });

  // El campo de archivo está fuera del diálogo (bloqueado mientras el diálogo está abierto):
  // primero se cierra el editor y luego se abre el selector de fotos.
  editor.querySelector("[data-elegir-otra]").addEventListener("click", () => { cerrar(); archivo.click(); });

  // Cerrar diálogos -------------------------------------------------------
  editor.querySelectorAll("[data-cerrar]").forEach((b) => b.addEventListener("click", cerrar));
  editor.addEventListener("cancel", (e) => { e.preventDefault(); cerrar(); });   // tecla Esc
  editor.addEventListener("click", (e) => { if (e.target === editor) cerrar(); }); // clic fuera

  const quitar = document.querySelector("[data-dialogo-quitar]");
  const abrirQuitar = document.querySelector("[data-abrir-quitar]");
  if (quitar && abrirQuitar) {
    abrirQuitar.addEventListener("click", () => quitar.showModal());
    quitar.querySelectorAll("[data-cerrar]").forEach((b) => b.addEventListener("click", () => quitar.close()));
    quitar.addEventListener("click", (e) => { if (e.target === quitar) quitar.close(); });
  }
})();
