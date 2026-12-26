// Jauge semi-circulaire : zones accord / étude manuelle / refus + aiguille.

const CX = 120;
const CY = 120;
const R = 95;

function point(p, radius = R) {
  const angle = Math.PI * (1 - p); // p=0 à gauche, p=1 à droite
  return [CX + radius * Math.cos(angle), CY - radius * Math.sin(angle)];
}

function arc(from, to) {
  const [x0, y0] = point(from);
  const [x1, y1] = point(to);
  return `M ${x0} ${y0} A ${R} ${R} 0 0 1 ${x1} ${y1}`;
}

export default function RiskGauge({ proba, approveBelow, refuseFrom }) {
  const value = Math.min(Math.max(proba, 0), 1);
  const [nx, ny] = point(value, R - 28);

  return (
    <svg viewBox="0 0 240 140" className="mx-auto w-full max-w-xs" role="img"
      aria-label={`Probabilité de défaut : ${Math.round(value * 100)} %`}>
      <path d={arc(0, approveBelow)} stroke="#10b981" strokeWidth="18" fill="none" />
      <path d={arc(approveBelow, refuseFrom)} stroke="#f59e0b" strokeWidth="18" fill="none" />
      <path d={arc(refuseFrom, 1)} stroke="#ef4444" strokeWidth="18" fill="none" />
      <line x1={CX} y1={CY} x2={nx} y2={ny} stroke="#0f172a" strokeWidth="4" strokeLinecap="round" />
      <circle cx={CX} cy={CY} r="7" fill="#0f172a" />
      <text x="20" y="138" fontSize="10" fill="#64748b">0 %</text>
      <text x="200" y="138" fontSize="10" fill="#64748b">100 %</text>
    </svg>
  );
}