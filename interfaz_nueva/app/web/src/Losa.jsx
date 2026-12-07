// Losa hidráulica: cuatro cuartos de círculo alrededor de un rombo. Es el único motivo decorativo de la interfaz.
export function Losa({ size = 28, className = "" }) {
  return (
    <svg className={className} width={size} height={size} viewBox="0 0 40 40" aria-hidden="true" focusable="false">
      <rect width="40" height="40" rx="3" fill="var(--losa-fondo)" />
      <path d="M0 0h20a20 20 0 0 1-20 20z" fill="var(--losa-a)" />
      <path d="M40 40H20a20 20 0 0 1 20-20z" fill="var(--losa-a)" />
      <path d="M40 0v20A20 20 0 0 1 20 0z" fill="var(--losa-b)" />
      <path d="M0 40V20a20 20 0 0 1 20 20z" fill="var(--losa-b)" />
      <path d="M20 12l8 8-8 8-8-8z" fill="var(--losa-c)" />
    </svg>
  );
}

export function Alfombra() {
  const filas = 3, cols = 9;
  return (
    <div className="alfombra" aria-hidden="true">
      {Array.from({ length: filas * cols }, (_, i) => <Losa key={i} size={44} />)}
    </div>
  );
}
