// Hoja que solo se ve al imprimir (el CSS oculta el resto). Sin ventanas emergentes ni scripts en línea: funciona con la política de seguridad del servidor.
export function Imprimible({ datos }) {
  if (!datos) return null;
  const fecha = new Date().toLocaleDateString("es", { day: "numeric", month: "long", year: "numeric" });
  return (
    <div className="hoja-impresion">
      <h1>Trámites de vivienda</h1>
      <p className="imp-sub">Lista de pasos, {fecha}</p>
      <p className="imp-pregunta"><strong>Su pregunta:</strong> {datos.pregunta}</p>
      {datos.corta && <p>{datos.corta}</p>}
      {datos.pasos.length > 0 && (
        <>
          <h2>Qué debería hacer</h2>
          <ul className="imp-pasos">{datos.pasos.map((p, i) => <li key={i}><span className="casilla" />{p.texto}{p.n ? ` [${p.n}]` : ""}</li>)}</ul>
        </>
      )}
      {datos.fuentes.length > 0 && (
        <>
          <h2>Dónde lo dice la norma</h2>
          <ol className="imp-fuentes">
            {datos.fuentes.map((f) => (
              <li key={f.n} value={f.n}><strong>{f.norma}</strong>{f.pagina ? `, pág. ${f.pagina}` : ""}{f.gaceta ? ` (${f.gaceta})` : ""}<br /><em>«{f.cita}»</em></li>
            ))}
          </ol>
        </>
      )}
      <p className="imp-pie">Orientación basada en las normas cargadas; no sustituye a un abogado. Confirme cada paso en la oficina que corresponda.</p>
    </div>
  );
}
