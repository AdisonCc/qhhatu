/*
  Formulario de avisos:
  - Muestra miniaturas de las fotos elegidas, con un botón para quitar cada una.
  - Avisa antes de enviar si hay demasiadas fotos o alguna pesa más de 8 MB.
  (El servidor vuelve a revisar todo: esto solo ahorra tiempo y datos a la persona.)
*/
(() => {
  const entrada = document.querySelector("[data-fotos-nuevas]");
  if (!entrada) return;
  const vista = document.querySelector("[data-vista-fotos]");
  const aviso = document.querySelector("[data-aviso-fotos]");
  const contador = document.querySelector("[data-contador]");
  const maximo = parseInt(entrada.dataset.max || "0", 10);
  const MAX_BYTES = 8 * 1024 * 1024;
  let urls = [];

  const avisar = (texto) => {
    aviso.textContent = texto || "";
    aviso.classList.toggle("hidden", !texto);
  };

  const pintar = () => {
    urls.forEach(URL.revokeObjectURL);
    urls = [];
    vista.replaceChildren();
    const fotos = [...entrada.files];
    fotos.forEach((foto, i) => {
      const url = URL.createObjectURL(foto);
      urls.push(url);
      const li = document.createElement("li");
      li.className = "relative overflow-hidden rounded-xl ring-1 ring-stone-200";
      li.innerHTML = `<img alt="" class="aspect-square w-full object-cover">
        <button type="button" class="absolute right-1.5 top-1.5 flex h-7 w-7 items-center justify-center rounded-full bg-stone-950/70 text-white backdrop-blur hover:bg-stone-950" aria-label="Quitar esta foto">
          <svg viewBox="0 0 24 24" class="h-4 w-4" fill="none" stroke="currentColor" stroke-width="2.25" stroke-linecap="round"><path d="M18 6 6 18M6 6l12 12"/></svg>
        </button>`;
      li.querySelector("img").src = url;
      if (i === 0 && maximo > 0 && !document.querySelector("[name=quitar_fotos]")) {
        li.insertAdjacentHTML("beforeend", '<span class="absolute bottom-1.5 left-1.5 rounded-md bg-white/95 px-1.5 py-0.5 text-[11px] font-semibold text-tinta">Portada</span>');
      }
      li.querySelector("button").addEventListener("click", () => quitar(i));
      vista.append(li);
    });
    contador.textContent = fotos.length
      ? `${fotos.length} ${fotos.length === 1 ? "foto elegida" : "fotos elegidas"} · toca para agregar otras`
      : "Puedes elegir varias a la vez";

    const pesadas = fotos.filter((f) => f.size > MAX_BYTES).map((f) => `«${f.name}»`);
    if (pesadas.length) avisar(`${pesadas.join(", ")} pesa más de 8 MB. Quítala o elige una más liviana.`);
    else if (fotos.length > maximo) avisar(`Puedes subir hasta ${maximo} ${maximo === 1 ? "foto" : "fotos"} más. Quita ${fotos.length - maximo}.`);
    else avisar("");
  };

  const quitar = (indice) => {
    const nuevas = new DataTransfer();
    [...entrada.files].forEach((f, i) => i !== indice && nuevas.items.add(f));
    entrada.files = nuevas.files;
    pintar();
  };

  // Elegir más fotos suma a las que ya estaban, en vez de reemplazarlas.
  let anteriores = [];
  entrada.addEventListener("click", () => { anteriores = [...entrada.files]; });
  entrada.addEventListener("change", () => {
    const todas = new DataTransfer();
    const clave = (f) => `${f.name}|${f.size}|${f.lastModified}`;
    const vistas = new Set();
    [...anteriores, ...entrada.files].forEach((f) => {
      if (!vistas.has(clave(f))) { vistas.add(clave(f)); todas.items.add(f); }
    });
    entrada.files = todas.files;
    anteriores = [];
    pintar();
  });

  entrada.form.addEventListener("submit", (e) => {
    if (!aviso.classList.contains("hidden")) {
      e.preventDefault();
      e.stopImmediatePropagation();  // no se bloquea el botón: la persona debe corregir
      aviso.scrollIntoView({ block: "center" });
    }
  });
})();
